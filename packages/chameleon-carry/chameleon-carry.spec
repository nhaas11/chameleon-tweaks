#
# spec file for package chameleon-carry
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-carry
Version:        0.3
Release:        0
Summary:        Back up your Plasma desktop and bring it to another PC
License:        MIT
Group:          System/GUI/KDE
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  desktop-file-utils
BuildRequires:  python3
BuildRequires:  python3-qt6
Requires:       python3
Requires:       python3-qt6
# The window: Kirigami and Kirigami Addons (QML), with Plasma's look for the controls
Requires:       kf6-kirigami-imports
Requires:       kf6-qqc2-desktop-style
Requires:       kirigami-addons6
Requires:       qt6-declarative-imports
Recommends:     dbus-1-tools
Recommends:     kde-cli-tools6
Recommends:     konsole
BuildArch:      noarch

%description
Part of Chameleon Tweaks: everyday system settings for openSUSE.

Back up your KDE Plasma desktop into one file and restore it on a fresh
install or another PC: panels and widgets, appearance, fonts, window
settings, shortcuts, app settings, and keyboard and mouse settings.
Wallpapers come along, paths are fixed for a different username, and a
restore can be undone. Backups never contain passwords, KDE Connect keys,
recent-files history or monitor layouts.

%prep
%autosetup
sed -i '1s|^#!/usr/bin/env python3$|#!/usr/bin/python3|' chameleon_carry.py

%build
# Nothing to build: a Python script.

%install
install -Dm755 chameleon_carry.py %{buildroot}%{_libexecdir}/%{name}/chameleon_carry.py
install -Dm644 qml/Main.qml %{buildroot}%{_libexecdir}/%{name}/qml/Main.qml
install -Dm644 chameleon-carry.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/chameleon-carry.svg
install -Dm644 chameleon-carry.desktop %{buildroot}%{_datadir}/applications/chameleon-carry.desktop
mkdir -p %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/chameleon-carry <<'SCRIPT'
#!/bin/sh
exec /usr/bin/python3 %{_libexecdir}/chameleon-carry/chameleon_carry.py "$@"
SCRIPT
chmod 755 %{buildroot}%{_bindir}/chameleon-carry

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/chameleon-carry.desktop
# The logic tests (the window tests need a desktop session)
QT_QPA_PLATFORM=offscreen python3 -m unittest -v tests.test_carry tests.test_software

%files
%license LICENSE
%doc README.md
%{_bindir}/chameleon-carry
%{_libexecdir}/%{name}/
%{_datadir}/applications/chameleon-carry.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-carry.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps

%changelog
