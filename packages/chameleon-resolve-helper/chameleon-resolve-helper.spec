#
# spec file for package chameleon-resolve-helper
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-resolve-helper
Version:        0.4.0
Release:        0
Summary:        Install and manage DaVinci Resolve on openSUSE
License:        MIT
Group:          Productivity/Multimedia/Video/Editors and Convertors
URL:            https://codeberg.org/gumshoetech/Chameleon-Resolve-Helper
Source0:        %{url}/archive/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  desktop-file-utils
BuildRequires:  python3
Requires:       pciutils
Requires:       python3
Requires:       python3-qt6
# The window: Kirigami and Kirigami Addons (QML), with Plasma's look for the controls
Requires:       kf6-kirigami-imports
Requires:       kf6-qqc2-desktop-style
Requires:       kirigami-addons6
Requires:       qt6-declarative-imports
Requires:       sudo
Requires:       zypper
# The helper's steps run in a terminal window (sudo password, typed confirmations)
Recommends:     konsole
BuildArch:      noarch

%description
Part of Chameleon Tweaks: everyday system settings for openSUSE.

A window for installing, upgrading and managing DaVinci Resolve on openSUSE
Tumbleweed, Slowroll and Leap: it finds the Resolve download from Blackmagic
Design, installs the libraries Resolve needs in one step, can set up NVIDIA's
driver, runs Blackmagic's installer, and checks, repairs and uninstalls.
Resolve itself is not included; download it from Blackmagic Design.

DaVinci Resolve is a trademark of Blackmagic Design. This project is not
affiliated with Blackmagic Design.

%prep
# Codeberg's archive folder has no version in its name: unpack whatever the top folder is called
%setup -q -c -T
tar xf %{SOURCE0} --strip-components=1
sed -i '1s|^#!/usr/bin/env python3$|#!/usr/bin/python3|' resolve_helper_gui.py resolve_installer.py
sed -i '1s|^#!/usr/bin/env bash$|#!/usr/bin/bash|' install-resolve.sh

%build
# Nothing to build: Python scripts.

%install
d=%{buildroot}%{_libexecdir}/%{name}
install -Dm755 resolve_helper_gui.py $d/resolve_helper_gui.py
install -Dm644 qml/Main.qml $d/qml/Main.qml
install -Dm755 resolve_installer.py $d/resolve_installer.py
install -Dm755 install-resolve.sh $d/install-resolve.sh
install -Dm644 chameleon-resolve-helper.svg $d/chameleon-resolve-helper.svg
install -Dm644 chameleon-resolve-helper.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/chameleon-resolve-helper.svg
install -Dm644 chameleon-resolve-helper.desktop %{buildroot}%{_datadir}/applications/chameleon-resolve-helper.desktop
mkdir -p %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/chameleon-resolve-helper <<'EOF'
#!/bin/sh
exec /usr/bin/python3 %{_libexecdir}/chameleon-resolve-helper/resolve_helper_gui.py "$@"
EOF
chmod 755 %{buildroot}%{_bindir}/chameleon-resolve-helper

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/chameleon-resolve-helper.desktop
# The logic tests (the window tests need a desktop session)
QT_QPA_PLATFORM=offscreen python3 -m unittest -v tests.test_installer

%files
%license LICENSE
%doc README.md
%{_bindir}/chameleon-resolve-helper
%{_libexecdir}/%{name}/
%{_datadir}/applications/chameleon-resolve-helper.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-resolve-helper.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps

%changelog
