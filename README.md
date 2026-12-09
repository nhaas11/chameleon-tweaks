# Geeko Tweaks

**Everyday system settings for openSUSE.**

Geeko Tweaks is a set of small desktop apps for openSUSE Tumbleweed, Slowroll
and Leap. Each app does one job and is its own package, so you install only
the ones you want, the way YaST modules work.

## Apps

| Package | App | What it does |
|---|---|---|
| `geeko-tweaks-updater` | openSUSE Updater | Checks for and installs system and Flatpak updates, with a tray icon and notifications ([source](https://github.com/nhaas11/leap-tumbleweed-updater)) |

More apps follow as they're ready.

## Install

Add the Geeko Tweaks repository once, then install the apps you want. On
Tumbleweed:

```bash
sudo zypper addrepo https://download.opensuse.org/repositories/home:/nhaas1234:/GeekoTweaks/openSUSE_Tumbleweed/home:nhaas1234:GeekoTweaks.repo
sudo zypper refresh
sudo zypper install geeko-tweaks-updater
```

On other versions, replace `openSUSE_Tumbleweed` in the address with
`openSUSE_Slowroll`, `openSUSE_Leap_16.1` or `openSUSE_Leap_16.0`.

The first `zypper refresh` asks you to trust the repository's signing key
(`home:nhaas1234 OBS Project`). Answer **a** (always trust). The packages are
built and signed by the openSUSE Build Service:
[home:nhaas1234:GeekoTweaks](https://build.opensuse.org/project/show/home:nhaas1234:GeekoTweaks).

You can also browse and install them in Myrlyn or Discover. Updates arrive
with your normal system updates. To remove an app:
`sudo zypper remove geeko-tweaks-updater`.

If you installed the updater earlier with its `install.sh`, run its
`uninstall.sh` first. Otherwise the old timer files in `/etc/systemd/system`
shadow the packaged ones.

## How this project is organized

Each app lives in its own git repository. This repository holds the packaging:

```text
packages/<package>/<package>.spec      the RPM recipe for each app
packages/<package>/<package>.changes   its change log in openSUSE format
build-local.sh                         test-builds the packages on this computer
```

Package names start with `geeko-tweaks-`. Apps need only what openSUSE
provides (Python 3, Qt 6 through PyQt6), and make system changes through the
desktop password dialog (`pkexec`), never by handling passwords themselves.

### Test-build locally

```bash
./build-local.sh                     # all packages
./build-local.sh geeko-tweaks-updater
```

It packs each app's git folder (next to this one in `~/Projects`), including
uncommitted changes to tracked files, and writes the RPMs to
`build/RPMS/noarch/`.

### Release an app

1. In the app's repository, update its version and tag it: `git tag v0.8`, then
   `git push --tags`.
2. Here, update `Version:` in its `.spec` and add an entry to its `.changes`.
3. In the OBS checkout (`osc co home:nhaas1234:GeekoTweaks <package>`), copy in the
   new `.spec`, `.changes` and the tagged source tarball from GitHub (`osc rm` the
   old tarball, `osc add` the new one), then `osc ci`. OBS builds for
   each openSUSE version, signs the packages and publishes the repository.

## License

MIT. Copyright (c) 2026 Gumshoe.Tech. Each app carries its own license.

openSUSE and the Geeko are trademarks of SUSE LLC. Geeko Tweaks is a community
project, not an official openSUSE or SUSE product.
