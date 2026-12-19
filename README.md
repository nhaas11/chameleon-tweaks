# Chameleon Tweaks

**Everyday system settings for openSUSE.**

Chameleon Tweaks is a set of small desktop apps for openSUSE Tumbleweed, Slowroll
and Leap. Each app does one job and is its own package, so you install only
the ones you want, the way YaST modules work.

## Apps

| Package | App | What it does |
|---|---|---|
| `chameleon-tweaks` | Chameleon Tweaks | Lists the Chameleon apps in the repository and installs, opens or removes them; new apps appear on their own. IT departments can add catalogs of their own apps ([source](app/)) |
| `chameleon-carry` | Chameleon Carry | Backs up your Plasma desktop (panels, widgets, themes, shortcuts, app settings) and restores it on another PC, with undo ([source](https://github.com/nhaas11/chameleon-carry)) |
| `chameleon-monitors` | Chameleon Monitors | Choose which monitor an app opens on, right from its window menu (right-click the title bar, Extensions); saves a normal KDE window rule ([source](https://github.com/nhaas11/chameleon-monitors)) |
| `chameleon-resolve-helper` | Chameleon Resolve Helper | Installs, upgrades and manages DaVinci Resolve: finds the Blackmagic download, installs the libraries, NVIDIA setup ([source](https://codeberg.org/gumshoetech/Chameleon-Resolve-Helper)) |
| `chameleon-updater` | Chameleon Updater | Checks for and installs system and Flatpak updates, with a tray icon and notifications ([source](https://github.com/nhaas11/chameleon-updater)) |
| `chameleon-usb` | Chameleon USB Formatter | Formats USB drives and memory cards as exFAT, FAT32, NTFS or ext4; erase and eject ([source](https://github.com/nhaas11/chameleon-usb)) |
| `chameleon-xterm` | Chameleon Xterm | Your SSH servers in a list; click one to connect in a Konsole tab, with passwords remembered in KWallet ([source](https://github.com/nhaas11/chameleon-xterm)) |

More apps follow as they're ready.

## Install

Add the Chameleon Tweaks repository once, then install the apps you want. On
Tumbleweed:

```bash
sudo zypper addrepo https://download.opensuse.org/repositories/home:/nhaas1234:/ChameleonTweaks/openSUSE_Tumbleweed/home:nhaas1234:ChameleonTweaks.repo
sudo zypper refresh
sudo zypper install chameleon-tweaks
```

Then open **Chameleon Tweaks** from the application menu and install the apps
you want from there. Or install an app directly, for example
`sudo zypper install chameleon-updater`.

On other versions, replace `openSUSE_Tumbleweed` in the address with
`openSUSE_Slowroll`, `openSUSE_Leap_16.1` or `openSUSE_Leap_16.0`.

The first `zypper refresh` asks you to trust the repository's signing key
(`home:nhaas1234 OBS Project`). Answer **a** (always trust). The packages are
built and signed by the openSUSE Build Service:
[home:nhaas1234:ChameleonTweaks](https://build.opensuse.org/project/show/home:nhaas1234:ChameleonTweaks).

You can also browse and install them in Myrlyn or Discover. Updates arrive
with your normal system updates. To remove an app:
`sudo zypper remove chameleon-updater`.

If you installed the updater earlier with its `install.sh`, the package removes
the old timer files it left in `/etc/systemd/system`, unless you edited them.

## For IT departments: your own app catalog

Chameleon Tweaks can offer your organization's apps next to (or instead of)
the Chameleon apps. Users install, open and remove them in the same window,
with their own password through the usual desktop password dialog.

Put a catalog file in `/etc/chameleon-tweaks/catalogs.d/`, for example
`acme.json`:

```json
{
  "name": "Acme IT",
  "description": "Apps approved by the IT department.",
  "repository": {
    "alias": "acme-apps",
    "url": "https://repo.acme.example/apps/$folder/",
    "gpg_fingerprint": "0123 4567 89AB CDEF 0123  4567 89AB CDEF 0123 4567"
  },
  "apps": [
    {"package": "acme-vpn", "name": "Company VPN", "description": "Connect to the office network"},
    {"package": "remmina", "name": "Remote Desktop"},
    "MozillaThunderbird"
  ]
}
```

| Key | Required | Meaning |
|---|---|---|
| `name` | yes | The title of the catalog's box |
| `description` | no | A line under the title |
| `apps` | yes | A list of packages (names, or objects with `package`, `name`, `description`, `icon`), or a prefix such as `"acme-*"` to show every package in the repository that starts with it |
| `repository` | no | Leave it out to offer packages from the repositories the computer already has |
| `repository.alias` | with a repository | The zypper alias the repository is added under |
| `repository.url` | with a repository | Its address; `$folder` becomes `openSUSE_Tumbleweed`, `openSUSE_Slowroll`, `openSUSE_Leap_16.0` or `openSUSE_Leap_16.1` (the Open Build Service layout). zypper's own `$releasever` and `$basearch` work too |
| `repository.gpg_fingerprint` | recommended | The signing key's full fingerprint. Before the repository is added, its key (`repodata/repomd.xml.key`) is downloaded and checked against it; a different key stops the setup. Without a fingerprint the key is trusted when the repository is added |
| `repository.gpg_key` | no | Where to download the key, if not from the repository |
| `repository.name` | no | The repository's name in zypper; the catalog's name if left out |
| `hide_chameleon_apps` | no | `true` shows only your catalogs; users can't turn the Chameleon apps back on |

- Users choose which lists they see in the **Settings** menu. That only
  changes their view (saved in `~/.config/chameleon-tweaks/settings.json`);
  it installs and removes nothing.
- Catalogs appear in file-name order, the Chameleon apps last. Use `10-…`,
  `20-…` to order several.
- Files must be owned by root and writable only by root: a catalog adds
  repositories. Others are ignored, and the window says so, as it does for
  files with mistakes.
- To ship a catalog in a package of your own, install it to
  `/usr/share/chameleon-tweaks/catalogs.d/`. A file of the same name in
  `/etc/chameleon-tweaks/catalogs.d/` replaces it.
- A full example is in `/usr/share/doc/packages/chameleon-tweaks/example.json`.

## How this project is organized

Each app lives in its own git repository, except Chameleon Tweaks itself, whose
source is in `app/` here. This repository holds the packaging:

```text
app/                                   the Chameleon Tweaks app
catalogs/example.json                  an example app catalog
tests/                                 tests: python3 -m unittest discover tests
packages/<package>/<package>.spec      the RPM recipe for each app
packages/<package>/<package>.changes   its change log in openSUSE format
build-local.sh                         test-builds the packages on this computer
```

Each app is called Chameleon <Name>, and its package `chameleon-<name>`. Apps need only what openSUSE
provides (Python 3, Qt 6 through PyQt6), and make system changes through the
desktop password dialog (`pkexec`), never by handling passwords themselves.

### Test-build locally

```bash
./build-local.sh                     # all packages
./build-local.sh chameleon-updater
```

It packs each app's git folder (next to this one in `~/Projects`), including
uncommitted changes to tracked files, and writes the RPMs to
`build/RPMS/noarch/`.

### Release an app

1. In the app's repository, update its version and tag it: `git tag v0.8`, then
   `git push --tags`.
2. Here, update `Version:` in its `.spec` and add an entry to its `.changes`.
3. In the OBS checkout (`osc co home:nhaas1234:ChameleonTweaks <package>`), copy in the
   new `.spec`, `.changes` and the tagged source tarball from GitHub (`osc rm` the
   old tarball, `osc add` the new one), then `osc ci`. OBS builds for
   each openSUSE version, signs the packages and publishes the repository.

## License

MIT. Copyright (c) 2026 Gumshoe.Tech. Each app carries its own license.

openSUSE and the Geeko are trademarks of SUSE LLC. Chameleon Tweaks is a community
project, not an official openSUSE or SUSE product. It was called Geeko Tweaks
for its first release (0.8); `chameleon-updater` replaces `geeko-tweaks-updater`
automatically.
