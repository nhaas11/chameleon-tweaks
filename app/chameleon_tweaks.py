#!/usr/bin/env python3
"""Chameleon Tweaks: lists apps from catalogs and installs, opens or removes them.

Everyday system settings for openSUSE. The built-in catalog is the Chameleon Tweaks repository itself (every
chameleon-* package), so new apps appear without updating this one. Administrators can add catalogs of their
own: JSON files in /usr/share/chameleon-tweaks/catalogs.d or /etc/chameleon-tweaks/catalogs.d (a file in /etc
replaces one of the same name in /usr/share). Each catalog names a repository and the apps to show from it.
Only files owned by root and writable by no one else are read, because a catalog adds repositories.

System changes run zypper through pkexec (the desktop password dialog); this app never handles a password.
"""
import json
import os
import re
import shlex
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from PyQt6.QtCore import QProcess, Qt, QTimer
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

APP_NAME = "Chameleon Tweaks"
VERSION = "0.3"
INTRO = ("Everyday system settings for openSUSE: items I created for myself to make KDE and Tumbleweed more "
         "productive. I thought I would share them with everyone. I hope they can help you.")
INTRO_CATALOGS_ONLY = "Apps made available for this computer. Install, open or remove them here."
OWN_PACKAGE = "chameleon-tweaks"
PACKAGE_PREFIX = "chameleon-"
REPO_PATH = "/repositories/home:/nhaas1234:/ChameleonTweaks/"
REPO_BASE = "https://download.opensuse.org/repositories/home:/nhaas1234:/ChameleonTweaks/"
REPO_ALIAS = "home_nhaas1234_ChameleonTweaks"
ZYPPER = "/usr/bin/zypper"
CATALOG_DIRS = (Path("/usr/share/chameleon-tweaks/catalogs.d"), Path("/etc/chameleon-tweaks/catalogs.d"))
CATALOG_MAX_BYTES = 256 * 1024

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,99}$")            # packages and repository aliases
URL_RE = re.compile(r"^https?://[A-Za-z0-9._~:/?#@!&+,;=%$-]+$")
URL_VARIABLES = {"folder", "releasever", "basearch", "arch"}           # $folder is ours; zypper expands the rest
FINGERPRINT_RE = re.compile(r"^(?:[0-9A-F]{40}|[0-9A-F]{64})$")


# ----- the system -----
def os_release() -> dict:
    info = {}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                info[key] = value.strip().strip('"')
    except OSError:
        pass
    return info


def read_only_system(info: dict) -> bool:
    """MicroOS, Aeon and Kalpa install software with transactional-update, not zypper."""
    text = " ".join(info.get(k, "") for k in ("ID", "ID_LIKE", "NAME", "PRETTY_NAME", "VARIANT_ID")).lower()
    return "micro" in text or "kalpa" in text or "aeon" in text


def repo_folder(info: dict) -> str | None:
    """The repository folder for this openSUSE version ($folder in catalog URLs), or None."""
    if read_only_system(info):
        return None
    text = " ".join(info.get(k, "") for k in ("ID", "ID_LIKE", "NAME", "PRETTY_NAME", "VARIANT_ID")).lower()
    if "slowroll" in text:
        return "openSUSE_Slowroll"
    if "tumbleweed" in text:
        return "openSUSE_Tumbleweed"
    if "leap" in text:
        version = info.get("VERSION_ID", "")
        if version in ("16.0", "16.1"):
            return "openSUSE_Leap_" + version
    return None


def zypper_xml(*args: str) -> ET.Element | None:
    """Run a read-only zypper command as the user, with XML output."""
    try:
        result = subprocess.run([ZYPPER, "--xmlout", "--quiet", "--no-refresh", *args],
                                capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    try:
        return ET.fromstring(result.stdout)
    except ET.ParseError:
        return None


def system_repos() -> list[dict] | None:
    root = zypper_xml("repos", "--uri")
    if root is None:
        return None
    return [{"alias": repo.get("alias", ""), "url": repo.findtext("url") or "",
             "enabled": repo.get("enabled") == "1"} for repo in root.iter("repo")]


# ----- catalogs -----
@dataclass
class Catalog:
    name: str
    source: str                         # the file it came from, or "built in"
    id: str = ""                        # the file name without .json, or "chameleon"; user settings use it
    description: str = ""
    alias: str | None = None            # None: the packages come from the repositories already set up
    repo_name: str = ""
    url: str | None = None
    key_url: str | None = None
    fingerprint: str | None = None
    prefix: str | None = None           # show every package starting with this, or …
    apps: list = field(default_factory=list)   # … these: {"package", "name", "description", "icon"}
    hide_chameleon: bool = False
    builtin: bool = False
    admin_hidden: bool = False          # the built-in list, when a catalog hides it: users can't show it


def builtin_catalog() -> Catalog:
    return Catalog(name="Chameleon Apps", source="built in", id="chameleon", alias=REPO_ALIAS,
                   repo_name="Chameleon Tweaks ($folder)", url=REPO_BASE + "$folder/",
                   prefix=PACKAGE_PREFIX, builtin=True)


def _text(data: dict, key: str, limit: int = 300) -> str:
    value = data.get(key, "")
    if not isinstance(value, str):
        raise ValueError(f'"{key}" must be text')
    value = " ".join(value.split())
    if len(value) > limit:
        raise ValueError(f'"{key}" is longer than {limit} characters')
    return value


def _url(value, key: str) -> str:
    if not isinstance(value, str) or not URL_RE.match(value):
        raise ValueError(f'"{key}" must be an http or https address without spaces or quotes')
    unknown = set(re.findall(r"\$\{?(\w*)\}?", value)) - URL_VARIABLES
    if unknown:
        raise ValueError(f'"{key}" uses an unknown variable: ${sorted(unknown)[0]}')
    return value


def parse_catalog(data, source: str) -> Catalog:
    """Check one catalog file's contents; raises ValueError with a readable reason."""
    if not isinstance(data, dict):
        raise ValueError("the file must contain a JSON object")
    name = _text(data, "name", 80)
    if not name:
        raise ValueError('"name" is missing')
    catalog = Catalog(name=name, source=source, id=Path(source).stem, description=_text(data, "description"))
    hide = data.get("hide_chameleon_apps", False)
    if not isinstance(hide, bool):
        raise ValueError('"hide_chameleon_apps" must be true or false')
    catalog.hide_chameleon = hide

    repo = data.get("repository")
    if repo is not None:
        if not isinstance(repo, dict):
            raise ValueError('"repository" must be an object')
        alias = repo.get("alias")
        if not isinstance(alias, str) or not NAME_RE.match(alias):
            raise ValueError('"repository.alias" must be a short name of letters, digits and . _ + -')
        catalog.alias = alias
        catalog.url = _url(repo.get("url"), "repository.url")
        catalog.repo_name = _text(repo, "name", 80) or name
        if repo.get("gpg_key") is not None:
            catalog.key_url = _url(repo["gpg_key"], "repository.gpg_key")
        if repo.get("gpg_fingerprint") is not None:
            if not isinstance(repo["gpg_fingerprint"], str):
                raise ValueError('"repository.gpg_fingerprint" must be text')
            fingerprint = re.sub(r"\s", "", repo["gpg_fingerprint"]).upper()
            if not FINGERPRINT_RE.match(fingerprint):
                raise ValueError('"repository.gpg_fingerprint" must be a full key fingerprint (40 hex digits)')
            catalog.fingerprint = fingerprint
        elif catalog.key_url:
            raise ValueError('"repository.gpg_key" needs "repository.gpg_fingerprint" so the key can be checked')

    apps = data.get("apps")
    if isinstance(apps, str):
        if not apps.endswith("*") or not NAME_RE.match(apps[:-1]):
            raise ValueError('"apps" as text must be a package prefix ending in *, such as "acme-*"')
        if catalog.alias is None:
            raise ValueError('"apps" as a prefix needs a "repository" to search')
        catalog.prefix = apps[:-1]
    elif isinstance(apps, list) and apps:
        seen = set()
        for item in apps:
            entry = {"package": item} if isinstance(item, str) else item
            if not isinstance(entry, dict):
                raise ValueError('each entry in "apps" must be a package name or an object')
            package = entry.get("package")
            if not isinstance(package, str) or not NAME_RE.match(package):
                raise ValueError(f'"{package}" is not a valid package name')
            if package not in seen:
                seen.add(package)
                catalog.apps.append({"package": package, "name": _text(entry, "name", 80),
                                     "description": _text(entry, "description"), "icon": _text(entry, "icon", 100)})
    else:
        raise ValueError('"apps" is missing: a list of packages, or a prefix such as "acme-*"')
    return catalog


def safe_file(path: Path) -> bool:
    """Owned by root and writable by no one else (a catalog adds repositories, so it must come from root)."""
    try:
        info = path.stat()
    except OSError:
        return False
    return info.st_uid == 0 and not info.st_mode & 0o022


def load_catalogs(dirs=CATALOG_DIRS, require_root: bool = True) -> tuple[list[Catalog], list[str]]:
    """The administrators' catalogs in file-name order, then the built-in one (marked when a catalog hides it)."""
    files: dict[str, Path] = {}
    for folder in dirs:
        try:
            for path in sorted(Path(folder).glob("*.json")):
                files[path.name] = path        # a later folder (/etc) replaces an earlier one (/usr/share)
        except OSError:
            continue
    catalogs, problems = [], []
    for name in sorted(files):
        path = files[name]
        try:
            if require_root and not (safe_file(path) and safe_file(path.parent)):
                raise ValueError("ignored: the file and its folder must be owned by root and writable only by root")
            if path.stat().st_size > CATALOG_MAX_BYTES:
                raise ValueError("ignored: the file is too large")
            catalogs.append(parse_catalog(json.loads(path.read_text(encoding="utf-8")), str(path)))
        except json.JSONDecodeError as error:
            problems.append(f"{path}: not valid JSON (line {error.lineno}: {error.msg})")
        except (OSError, UnicodeDecodeError, ValueError) as error:
            problems.append(f"{path}: {error}")
    aliases = [c.alias for c in catalogs if c.alias]
    for alias in {a for a in aliases if aliases.count(a) > 1}:
        problems.append(f'Several catalogs use the repository alias "{alias}"; they share one repository.')
    builtin = builtin_catalog()
    builtin.admin_hidden = any(c.hide_chameleon for c in catalogs)
    catalogs.append(builtin)
    return catalogs, problems


def settings_file() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "chameleon-tweaks" / "settings.json"


def load_hidden(path: Path | None = None) -> set[str]:
    """The lists this user chose to hide (only what they see; nothing is installed or removed)."""
    try:
        data = json.loads((path or settings_file()).read_text(encoding="utf-8"))
        return {item for item in data.get("hidden", []) if isinstance(item, str)}
    except (OSError, ValueError, AttributeError):
        return set()


def save_hidden(hidden: set[str], path: Path | None = None) -> bool:
    path = path or settings_file()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps({"hidden": sorted(hidden)}, indent=2) + "\n", encoding="utf-8")
        temp.replace(path)
        return True
    except OSError:
        return False


def visible_catalogs(catalogs: list[Catalog], hidden: set[str]) -> list[Catalog]:
    return [c for c in catalogs if not c.admin_hidden and c.id not in hidden]


def expand(template: str | None, folder: str | None) -> str | None:
    """Fill in $folder; None when the template needs it and this system has none."""
    if template is None:
        return None
    if "$folder" in template or "${folder}" in template:
        if not folder:
            return None
        return template.replace("${folder}", folder).replace("$folder", folder)
    return template


def find_alias(catalog: Catalog, repos: list[dict], folder: str | None) -> str | None:
    """The alias of the catalog's repository on this computer, whatever the user called it."""
    if catalog.builtin:
        return next((r["alias"] for r in repos if r["enabled"] and REPO_PATH in r["url"]), None)
    url = (expand(catalog.url, folder) or "").rstrip("/")
    for repo in repos:
        if repo["enabled"] and (repo["alias"] == catalog.alias or (url and repo["url"].rstrip("/") == url)):
            return repo["alias"]
    return None


def list_apps(catalog: Catalog, alias: str | None) -> list[dict] | None:
    """The catalog's apps with their status; None when zypper couldn't be asked."""
    if catalog.prefix:
        root = zypper_xml("search", "--type", "package", "--repo", alias, catalog.prefix + "*")
    else:
        names = [app["package"] for app in catalog.apps]
        root = zypper_xml("search", "--type", "package", "--match-exact",
                          *(["--repo", alias] if alias else []), *names)
    if root is None:
        return None
    found: dict[str, dict] = {}
    for item in root.iter("solvable"):
        name = item.get("name", "")
        if name.endswith(("-debuginfo", "-debugsource")):
            continue
        if catalog.prefix and (not name.startswith(catalog.prefix) or name == OWN_PACKAGE):
            continue
        app = found.setdefault(name, {"package": name, "summary": item.get("summary", ""), "installed": False,
                                      "available": True, "name": "", "description": "", "icon": ""})
        # "other-version": installed, but not the repository's build (older, newer, or a local one)
        app["installed"] |= item.get("status") in ("installed", "other-version")
    if catalog.prefix:
        return sorted(found.values(), key=lambda a: a["package"])
    apps = []
    for wanted in catalog.apps:            # the administrator's order and wording
        app = dict(found.get(wanted["package"]) or {"package": wanted["package"], "summary": "",
                                                    "installed": False, "available": False})
        app.update({k: wanted[k] for k in ("name", "description", "icon")})
        apps.append(app)
    return apps


def add_repo_script(catalog: Catalog, folder: str | None) -> str:
    """The root shell script that adds a catalog's repository and downloads its list."""
    q = shlex.quote
    url = expand(catalog.url, folder)
    name = expand(catalog.repo_name, folder) or catalog.name
    lines = ["set -e"]
    auto_import = "--gpg-auto-import-keys "
    if catalog.fingerprint:
        auto_import = ""
        key = expand(catalog.key_url, folder) if catalog.key_url else url.rstrip("/") + "/repodata/repomd.xml.key"
        lines += [
            'tmp=$(mktemp -d)',
            "trap 'rm -rf \"$tmp\"' EXIT",
            f'curl -fsSL --proto =https,http -o "$tmp/key" {q(key)}',
            'keys=$(GNUPGHOME="$tmp" gpg --batch --quiet --with-colons --show-keys "$tmp/key")',
            # one fingerprint per primary key: a file with several keys never matches one fingerprint
            'found=$(printf "%s\\n" "$keys" | awk -F: \'$1=="pub"{p=1;next} p&&$1=="fpr"{print $10;p=0}\')',
            f'if [ "$found" != {q(catalog.fingerprint)} ]; then',
            '  echo "The repository signing key does not match the fingerprint in the catalog:" >&2',
            '  echo "$found" >&2; exit 1',
            'fi',
            'rpm --import "$tmp/key"',
        ]
    lines.append(f"{ZYPPER} --non-interactive addrepo --refresh --name {q(name)} {q(url)} {q(catalog.alias)}")
    lines.append(f"{ZYPPER} --non-interactive {auto_import}refresh {q(catalog.alias)}")
    return "\n".join(lines)


def desktop_file(package: str) -> Path | None:
    """The menu entry an installed package ships."""
    try:
        files = subprocess.run(["rpm", "-ql", package], capture_output=True, text=True, timeout=20).stdout.split()
    except (OSError, subprocess.TimeoutExpired):
        return None
    entries = [Path(name) for name in files
               if name.startswith("/usr/share/applications/") and name.endswith(".desktop")]
    # Several entries (konsole also ships konsolesu): prefer the one named after the package, then a visible one
    named = [p for p in entries if p.stem.lower() == package.lower() or p.stem.lower().endswith("." + package.lower())]
    visible = [p for p in entries if desktop_entry(p).get("NoDisplay", "").lower() != "true"]
    return (named or visible or entries or [None])[0]


def desktop_entry(path: Path) -> dict:
    entry, in_main = {}, False
    try:
        for line in path.read_text().splitlines():
            line = line.strip()
            if line.startswith("["):
                in_main = line == "[Desktop Entry]"
            elif in_main and "=" in line:
                key, value = line.split("=", 1)
                entry.setdefault(key.strip(), value.strip())
    except OSError:
        pass
    return entry


def display_name(package: str) -> str:
    """chameleon-resolve-helper -> Chameleon Resolve Helper (used until the app is installed)."""
    return " ".join(word.capitalize() for word in package.split("-"))


# ----- the window -----
def bold_label(text: str, scale: float) -> QLabel:
    label = QLabel(text)
    font = label.font()
    font.setPointSizeF(font.pointSizeF() * scale)
    font.setBold(True)
    label.setFont(font)
    return label


def faint_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet("color: palette(placeholder-text);")
    return label


class AppCard(QFrame):
    def __init__(self, window: "TweaksWindow", app: dict) -> None:
        super().__init__()
        self.window, self.app = window, app
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setObjectName("card")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)

        entry = desktop_entry(path) if app["installed"] and (path := desktop_file(app["package"])) else {}
        self.desktop = path if entry else None
        icon = QIcon()
        for name in (entry.get("Icon"), app.get("icon"), "applications-system"):
            if name and not (icon := QIcon.fromTheme(name)).isNull():
                break
        icon_label = QLabel()
        icon_label.setPixmap(icon.pixmap(40, 40))
        icon_label.setFixedWidth(48)
        layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)

        text = QVBoxLayout()
        title = bold_label(app.get("name") or entry.get("Name") or display_name(app["package"]), 1.15)
        text.addWidget(title)
        summary = QLabel(app.get("description") or entry.get("Comment") or app["summary"] or app["package"])
        summary.setWordWrap(True)
        text.addWidget(summary)
        state = ("Installed" if app["installed"] else
                 "Not installed" if app.get("available", True) else "Not in the repositories")
        status = QLabel(f"{state}  ·  {app['package']}")
        status.setStyleSheet("color: palette(placeholder-text);")
        text.addWidget(status)
        layout.addLayout(text, 1)

        buttons = QVBoxLayout()
        if app["installed"]:
            if self.desktop:
                open_button = QPushButton("Open")
                open_button.clicked.connect(self.open_app)
                buttons.addWidget(open_button)
            remove = QPushButton("Remove")
            remove.clicked.connect(lambda: window.change_package("remove", app["package"], title.text()))
            buttons.addWidget(remove)
        elif app.get("available", True):
            install = QPushButton("Install")
            install.setDefault(True)
            install.clicked.connect(lambda: window.change_package("install", app["package"], title.text()))
            buttons.addWidget(install)
        buttons.addStretch(1)
        layout.addLayout(buttons)

    def open_app(self) -> None:
        entry = desktop_entry(self.desktop)
        command = re.sub(r"%[a-zA-Z]", "", entry.get("Exec", "")).strip()
        try:
            argv = shlex.split(command)
        except ValueError:
            argv = []
        if not argv or not QProcess.startDetached(argv[0], argv[1:]):
            QMessageBox.warning(self, APP_NAME, f"Couldn't start {entry.get('Name', self.app['package'])}.")


class CatalogBox(QFrame):
    """One catalog: its apps in a bordered box that scrolls when the list is longer than the space."""

    def __init__(self, window: "TweaksWindow", catalog: Catalog, title: str, apps: list[dict],
                 notice: str = "", can_add: bool = False) -> None:
        super().__init__()
        self.setObjectName("AppsBox")
        # An explicit border: the theme's own frame is too faint to see
        self.setStyleSheet("#AppsBox { border: 2px solid palette(mid); border-radius: 10px; }")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 4, 10)
        layout.setSpacing(8)
        layout.addWidget(bold_label(title, 1.15))
        if catalog.description:
            layout.addWidget(faint_label(catalog.description))
        if notice:
            label = QLabel(notice)
            label.setWordWrap(True)
            layout.addWidget(label)
        if can_add:
            add = QPushButton("Add the Chameleon Tweaks Repository" if catalog.builtin
                              else f"Add the {catalog.name} Repository")
            add.setEnabled(not window.busy())
            add.clicked.connect(lambda: window.add_repository(catalog))
            layout.addWidget(add, 0, Qt.AlignmentFlag.AlignLeft)
        if apps:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            # The boxes share the window by their stretch, not by how long their lists are; at least one card shows
            scroll.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Ignored)
            scroll.setMinimumHeight(110)
            holder = QWidget()
            column = QVBoxLayout(holder)
            column.setContentsMargins(0, 0, 8, 0)      # room between the cards and the scroll bar
            column.setSpacing(10)
            for app in apps:
                column.addWidget(AppCard(window, app))
            column.addStretch(1)
            scroll.setWidget(holder)
            layout.addWidget(scroll, 1)
        else:
            layout.addStretch(1)


class TweaksWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(720, 640)
        self.process: QProcess | None = None
        self.info = os_release()
        self.folder = repo_folder(self.info)
        self.refresh_targets: list[str] | None = None    # aliases to refresh; [] means all repositories
        self.hidden = load_hidden()
        # Settings: which lists to show; filled in by load(), since catalogs can come and go
        self.settings_menu = self.menuBar().addMenu("&Settings")

        central = QWidget()
        self.setCentralWidget(central)
        self.outer = QVBoxLayout(central)
        self.outer.setContentsMargins(20, 18, 20, 18)
        self.outer.setSpacing(12)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.addWidget(bold_label(APP_NAME, 1.8))
        self.intro = faint_label(INTRO)
        titles.addWidget(self.intro)
        head.addLayout(titles, 1)
        self.refresh_button = QPushButton("Check for New Apps")
        self.refresh_button.setToolTip("Download the current list of apps (asks for your password)")
        self.refresh_button.clicked.connect(self.refresh_repository)
        head.addWidget(self.refresh_button, 0, Qt.AlignmentFlag.AlignTop)
        self.outer.addLayout(head)

        self.notice = QLabel()
        self.notice.setWordWrap(True)
        self.notice.setVisible(False)
        self.outer.addWidget(self.notice)
        self.boxes = QWidget()
        self.outer.addWidget(self.boxes, 1)

        self.status = faint_label("")
        self.outer.addWidget(self.status)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setFont(QFont("monospace"))
        self.output.setMaximumHeight(160)
        self.output.setVisible(False)
        self.outer.addWidget(self.output)

        footer = QLabel(f"{APP_NAME} {VERSION} · a community project, not an official openSUSE product")
        footer.setStyleSheet("color: palette(placeholder-text); font-size: small;")
        self.outer.addWidget(footer)

        QTimer.singleShot(0, self.load)

    # ----- the lists -----
    def load(self) -> None:
        all_catalogs, problems = load_catalogs()
        self.fill_settings_menu(all_catalogs)
        catalogs = visible_catalogs(all_catalogs, self.hidden)
        builtin_only = len(catalogs) == 1 and catalogs[0].builtin
        self.intro.setText(INTRO if any(c.builtin for c in catalogs) or not catalogs else INTRO_CATALOGS_ONLY)
        notices = list(problems)
        if not catalogs and all_catalogs:
            notices.append("All app lists are hidden. Show them again in the Settings menu.")
        repos = system_repos()
        if read_only_system(self.info):
            notices.insert(0, "This computer has a read-only system (MicroOS, Aeon, Kalpa): install software "
                              "with transactional-update instead.")
            catalogs = []
        elif repos is None:
            notices.insert(0, "Couldn't read this computer's repositories with zypper.")
            catalogs = []

        boxes = QWidget()
        column = QVBoxLayout(boxes)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(12)
        targets: set[str] = set()
        all_repos = False
        total = installed = 0
        for catalog in catalogs:
            title = "Apps" if builtin_only else catalog.name
            notice, can_add, apps = "", False, []
            alias = find_alias(catalog, repos, self.folder) if catalog.alias else None
            if catalog.alias and alias is None:
                if expand(catalog.url, self.folder) is None:
                    notice = ("Chameleon Tweaks apps are built for openSUSE Tumbleweed, Slowroll and Leap 16; this "
                              "system isn't one of them." if catalog.builtin else
                              "This catalog's repository isn't available for this version of openSUSE.")
                else:
                    notice = (f"The {'Chameleon Tweaks' if catalog.builtin else catalog.name} repository isn't set "
                              "up on this computer. Add it to see the apps you can install (asks for your password).")
                    can_add = True
            else:
                if alias:
                    targets.add(alias)
                else:
                    all_repos = True
                listed = list_apps(catalog, alias)
                if listed is None:
                    notice = "Couldn't read the list of apps with zypper."
                elif not listed:
                    notice = "No apps found yet. Click Check for New Apps to download the current list."
                apps = listed or []
            total += sum(a.get("available", True) for a in apps)
            installed += sum(a["installed"] for a in apps)
            box = CatalogBox(self, catalog, title, apps, notice, can_add)
            column.addWidget(box, min(len(apps), 4))   # longer lists get more of the window; empty ones none
        if not catalogs:
            column.addStretch(1)

        self.outer.replaceWidget(self.boxes, boxes)
        self.boxes.deleteLater()
        self.boxes = boxes
        self.notice.setText("\n".join(notices))
        self.notice.setVisible(bool(notices))
        self.refresh_targets = [] if all_repos else sorted(targets) if targets else None
        self.refresh_button.setEnabled(self.refresh_targets is not None and not self.busy())
        if total:
            self.status.setText(f"{total} app{'s' if total != 1 else ''} available, {installed} installed.")
        else:
            self.status.setText("")

    def fill_settings_menu(self, catalogs: list[Catalog]) -> None:
        self.settings_menu.clear()
        self.settings_menu.setEnabled(not self.busy())
        heading = self.settings_menu.addAction("Show These Lists")
        heading.setEnabled(False)
        for catalog in catalogs:
            if catalog.admin_hidden:
                action = self.settings_menu.addAction(f"{catalog.name} (hidden by your administrator)")
                action.setCheckable(True)
                action.setChecked(False)
                action.setEnabled(False)
                continue
            action = self.settings_menu.addAction(catalog.name)
            action.setCheckable(True)
            action.setChecked(catalog.id not in self.hidden)
            action.setToolTip(catalog.source)
            action.toggled.connect(lambda shown, ident=catalog.id: self.show_list(ident, shown))

    def show_list(self, ident: str, shown: bool) -> None:
        self.hidden.discard(ident) if shown else self.hidden.add(ident)
        if not save_hidden(self.hidden):
            QMessageBox.warning(self, APP_NAME, f"Couldn't save the setting in {settings_file()}.")
        QTimer.singleShot(0, self.load)        # not while the menu that sent this is being rebuilt

    # ----- system changes -----
    def busy(self) -> bool:
        return self.process is not None and self.process.state() != QProcess.ProcessState.NotRunning

    def change_package(self, action: str, package: str, name: str) -> None:
        if self.busy():
            QMessageBox.information(self, APP_NAME, "Wait until the running operation has finished.")
            return
        verb = "Install" if action == "install" else "Remove"
        answer = QMessageBox.question(self, f"{verb} {name}",
                                      f"{verb} {name} ({package})?\n\nThis runs:\nsudo zypper {action} {package}")
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.run_root([ZYPPER, "--non-interactive", action, package],
                      f"{'Installing' if action == 'install' else 'Removing'} {name}…")

    def refresh_repository(self) -> None:
        if self.refresh_targets is not None and not self.busy():
            self.run_root([ZYPPER, "--non-interactive", "refresh", *self.refresh_targets], "Checking for new apps…")

    def add_repository(self, catalog: Catalog) -> None:
        url = expand(catalog.url, self.folder)
        if not url or self.busy():
            return
        if catalog.builtin:
            trust = ("Its packages are built and signed by the openSUSE Build Service (project home:nhaas1234). "
                     "The repository's signing key is trusted when it's added.")
        elif catalog.fingerprint:
            trust = f"The repository's signing key is checked against the catalog's fingerprint:\n{catalog.fingerprint}"
        else:
            trust = "The catalog gives no key fingerprint: the repository's signing key is trusted when it's added."
        answer = QMessageBox.question(
            self, "Add the repository",
            f"Add the {catalog.repo_name.replace('$folder', self.folder or '')} repository?\n\n{url}\n\n{trust}"
            + ("" if catalog.builtin else f"\n\nFrom the catalog {catalog.source}"))
        if answer != QMessageBox.StandardButton.Yes:
            return
        # One password prompt: add the repository, then download its list
        self.run_root(["/bin/sh", "-c", add_repo_script(catalog, self.folder)], f"Adding {catalog.name}…")

    def run_root(self, command: list[str], message: str) -> None:
        if not Path("/usr/bin/pkexec").exists():
            QMessageBox.critical(self, APP_NAME, "pkexec is required for the password dialog.")
            return
        self.output.clear()
        self.output.setVisible(True)
        self.status.setText(message)
        self.refresh_button.setEnabled(False)
        self.settings_menu.setEnabled(False)
        self.boxes.setEnabled(False)
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.finished.connect(self.finished)
        self.process.start("/usr/bin/pkexec", command)

    def read_output(self) -> None:
        text = bytes(self.process.readAllStandardOutput()).decode(errors="replace")
        self.output.appendPlainText(text.rstrip("\n"))

    def finished(self, code: int, _status) -> None:
        self.load()
        if code == 0:
            self.output.setVisible(False)
            self.status.setText("Done. " + self.status.text())
        elif code in (126, 127):
            self.status.setText("Cancelled: no password was given.")
        else:
            self.output.setVisible(True)
            self.status.setText(f"That didn't work (exit code {code}). The details are below.")

    def closeEvent(self, event) -> None:
        if self.busy():
            QMessageBox.information(self, APP_NAME, "An operation is still running. Wait until it has finished.")
            event.ignore()
            return
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("Gumshoe.Tech")
    app.setDesktopFileName("chameleon-tweaks")
    icon = Path(__file__).with_name("chameleon-tweaks.svg")
    app.setWindowIcon(QIcon.fromTheme("chameleon-tweaks", QIcon(str(icon)) if icon.exists() else QIcon()))
    window = TweaksWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
