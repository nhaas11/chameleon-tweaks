"""Tests for catalog files: reading, checking, finding repositories and the add-repository script."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import chameleon_tweaks as ct  # noqa: E402

FPR = "0123456789ABCDEF0123456789ABCDEF01234567"


def catalog(**changes):
    data = {"name": "Acme IT",
            "repository": {"alias": "acme", "url": "https://repo.acme.example/$folder/",
                           "gpg_fingerprint": "0123 4567 89ab cdef 0123  4567 89AB CDEF 0123 4567"},
            "apps": [{"package": "acme-vpn", "name": "VPN"}, "thunderbird", "thunderbird"]}
    data.update(changes)
    return data


class ParseTests(unittest.TestCase):
    def test_full_catalog(self):
        c = ct.parse_catalog(catalog(), "x.json")
        self.assertEqual(c.alias, "acme")
        self.assertEqual(c.fingerprint, FPR)
        self.assertEqual([a["package"] for a in c.apps], ["acme-vpn", "thunderbird"])   # duplicate dropped
        self.assertEqual(c.apps[0]["name"], "VPN")
        self.assertEqual(c.repo_name, "Acme IT")

    def test_prefix_and_no_repository(self):
        self.assertEqual(ct.parse_catalog(catalog(apps="acme-*"), "x").prefix, "acme-")
        plain = ct.parse_catalog({"name": "Office", "apps": ["libreoffice"]}, "x")
        self.assertIsNone(plain.alias)
        with self.assertRaises(ValueError):
            ct.parse_catalog({"name": "Office", "apps": "lib*"}, "x")      # a prefix needs a repository

    def test_rejected(self):
        bad = [
            [],                                                             # not an object
            catalog(name=""),
            catalog(apps=[]),
            catalog(apps="acme"),                                           # prefix without *
            catalog(apps=["-oProxy"]),                                      # option injection
            catalog(apps=["a;reboot"]),
            catalog(apps=[{"package": "ok", "name": 5}]),
            catalog(repository={"alias": "a b", "url": "https://x/"}),
            catalog(repository={"alias": "a", "url": "ftp://x/"}),
            catalog(repository={"alias": "a", "url": "https://x/'$(reboot)'"}),
            catalog(repository={"alias": "a", "url": "https://x/$HOME/"}),  # unknown variable
            catalog(repository={"alias": "a", "url": "https://x/", "gpg_fingerprint": "1234"}),
            catalog(repository={"alias": "a", "url": "https://x/", "gpg_key": "https://x/key"}),  # key, no fpr
            catalog(hide_chameleon_apps="yes"),
        ]
        for data in bad:
            with self.subTest(data=data), self.assertRaises(ValueError):
                ct.parse_catalog(data, "x")

    def test_zypper_variables_allowed(self):
        c = ct.parse_catalog(catalog(repository={"alias": "a", "url": "https://x/$releasever/$basearch/"}), "x")
        self.assertEqual(ct.expand(c.url, None), "https://x/$releasever/$basearch/")


class LoadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vendor = Path(self.tmp.name, "usr")
        self.admin = Path(self.tmp.name, "etc")
        self.vendor.mkdir()
        self.admin.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def load(self, **kw):
        return ct.load_catalogs((self.vendor, self.admin), require_root=kw.get("require_root", False))

    def test_order_override_and_builtin_last(self):
        (self.vendor / "20-acme.json").write_text(json.dumps(catalog(name="Vendor")))
        (self.admin / "20-acme.json").write_text(json.dumps(catalog(name="Admin")))
        (self.admin / "10-office.json").write_text(json.dumps({"name": "Office", "apps": ["libreoffice"]}))
        (self.admin / "notes.txt").write_text("ignored")
        catalogs, problems = self.load()
        self.assertEqual([c.name for c in catalogs], ["Office", "Admin", "Chameleon Apps"])
        self.assertEqual([c.id for c in catalogs], ["10-office", "20-acme", "chameleon"])
        self.assertTrue(catalogs[-1].builtin and not catalogs[-1].admin_hidden)
        self.assertEqual(problems, [])

    def test_hide_and_problems(self):
        (self.admin / "a.json").write_text(json.dumps(catalog(hide_chameleon_apps=True)))
        (self.admin / "b.json").write_text("{ not json")
        (self.admin / "c.json").write_text(json.dumps(catalog(apps=[])))
        catalogs, problems = self.load()
        self.assertEqual([c.name for c in catalogs], ["Acme IT", "Chameleon Apps"])
        self.assertTrue(catalogs[-1].admin_hidden)
        self.assertEqual([c.name for c in ct.visible_catalogs(catalogs, set())], ["Acme IT"])
        self.assertEqual(ct.visible_catalogs(catalogs, {"a"}), [])
        self.assertEqual(len(problems), 2)
        self.assertIn("not valid JSON", problems[0])

    def test_user_owned_files_ignored(self):
        (self.admin / "a.json").write_text(json.dumps(catalog()))
        catalogs, problems = self.load(require_root=True)          # these temporary files belong to the user
        self.assertEqual([c.name for c in catalogs], ["Chameleon Apps"])
        self.assertIn("owned by root", problems[0])

    def test_example_catalog_is_valid(self):
        example = Path(__file__).resolve().parent.parent / "catalogs" / "example.json"
        c = ct.parse_catalog(json.loads(example.read_text()), str(example))
        self.assertTrue(c.fingerprint and c.apps)


class SettingsTests(unittest.TestCase):
    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "deep", "settings.json")
            self.assertEqual(ct.load_hidden(path), set())                 # no file yet
            self.assertTrue(ct.save_hidden({"chameleon", "10-office"}, path))
            self.assertEqual(ct.load_hidden(path), {"chameleon", "10-office"})
            path.write_text("[1, 2]")                                    # damaged: shows everything
            self.assertEqual(ct.load_hidden(path), set())
            path.write_text('{"hidden": ["ok", 5]}')
            self.assertEqual(ct.load_hidden(path), {"ok"})

    def test_user_hides_builtin(self):
        catalogs = [ct.parse_catalog(catalog(), "/etc/x/acme.json"), ct.builtin_catalog()]
        self.assertEqual([c.id for c in ct.visible_catalogs(catalogs, {"chameleon"})], ["acme"])


class RepositoryTests(unittest.TestCase):
    repos = [{"alias": "home_nhaas1234_ChameleonTweaks-x", "enabled": True,
              "url": "https://download.opensuse.org/repositories/home:/nhaas1234:/ChameleonTweaks/openSUSE_Tumbleweed/"},
             {"alias": "company", "enabled": True, "url": "https://repo.acme.example/openSUSE_Tumbleweed"},
             {"alias": "acme-off", "enabled": False, "url": "https://other/"}]

    def test_find_alias(self):
        self.assertEqual(ct.find_alias(ct.builtin_catalog(), self.repos, "openSUSE_Tumbleweed"),
                         "home_nhaas1234_ChameleonTweaks-x")
        acme = ct.parse_catalog(catalog(), "x")
        self.assertEqual(ct.find_alias(acme, self.repos, "openSUSE_Tumbleweed"), "company")     # by address
        self.assertIsNone(ct.find_alias(acme, self.repos, "openSUSE_Leap_16.0"))
        off = ct.parse_catalog(catalog(repository={"alias": "acme-off", "url": "https://other/"}), "x")
        self.assertIsNone(ct.find_alias(off, self.repos, None))                                  # disabled

    def test_expand(self):
        self.assertIsNone(ct.expand("https://x/$folder/", None))
        self.assertEqual(ct.expand("https://x/${folder}/", "F"), "https://x/F/")

    def test_add_script(self):
        acme = ct.parse_catalog(catalog(), "x")
        script = ct.add_repo_script(acme, "openSUSE_Tumbleweed")
        self.assertIn("https://repo.acme.example/openSUSE_Tumbleweed/repodata/repomd.xml.key", script)
        self.assertIn(FPR, script)
        self.assertNotIn("--gpg-auto-import-keys", script)
        self.assertEqual(subprocess.run(["sh", "-n", "-c", script]).returncode, 0)
        builtin = ct.add_repo_script(ct.builtin_catalog(), "openSUSE_Leap_16.0")
        self.assertIn("--gpg-auto-import-keys", builtin)
        self.assertIn("'Chameleon Tweaks (openSUSE_Leap_16.0)'", builtin)

    def test_fingerprint_check_runs(self):
        """The key check in the script: a real key passes only with its own fingerprint."""
        home = tempfile.mkdtemp()
        env = {"GNUPGHOME": home, "PATH": "/usr/bin:/bin"}
        gen = subprocess.run(["gpg", "--batch", "--passphrase", "", "--quick-gen-key", "test@example.invalid",
                              "ed25519", "sign", "never"], env=env, capture_output=True)
        if gen.returncode:
            self.skipTest("gpg can't make a test key here")
        key = Path(home, "key.asc")
        key.write_bytes(subprocess.run(["gpg", "--armor", "--export"], env=env, capture_output=True).stdout)
        colons = subprocess.run(["gpg", "--with-colons", "--list-keys"], env=env, capture_output=True, text=True)
        fpr = next(line.split(":")[9] for line in colons.stdout.splitlines() if line.startswith("fpr"))
        for fingerprint, ok in ((fpr, True), (FPR, False)):
            acme = ct.parse_catalog(catalog(), "x")
            acme.fingerprint = fingerprint
            script = ct.add_repo_script(acme, "F")
            # Run only the key check: fetch from the local file, stop before rpm and zypper
            script = script.replace("curl -fsSL --proto =https,http -o \"$tmp/key\" "
                                    "https://repo.acme.example/F/repodata/repomd.xml.key", f'cp {key} "$tmp/key"')
            script = script.split('rpm --import')[0] + "echo MATCH"
            result = subprocess.run(["sh", "-c", script], capture_output=True, text=True)
            self.assertEqual("MATCH" in result.stdout, ok, result.stderr)


class WindowTests(unittest.TestCase):
    def test_qml_file_is_shipped(self):
        self.assertTrue(ct.qml_file().is_file())

    def test_app_row_before_install(self):
        row = ct.app_row({"package": "chameleon-carry", "summary": "Back up", "installed": False, "available": True})
        self.assertEqual((row["name"], row["state"], row["canOpen"]), ("Chameleon Carry", "Not installed", False))
        self.assertEqual(row["icon"], "applications-system")


if __name__ == "__main__":
    unittest.main()
