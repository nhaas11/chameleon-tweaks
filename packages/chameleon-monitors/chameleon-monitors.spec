#
# spec file for package chameleon-monitors
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-monitors
Version:        0.4
Release:        0
Summary:        Choose which monitor and desktop an app opens on, from its window menu
License:        MIT
Group:          System/GUI/KDE
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  desktop-file-utils
BuildRequires:  kf6-kconfig
BuildRequires:  python3-qt6
Requires:       kf6-kconfig
Requires:       kwin6
Requires:       python3-qt6
# The window: Kirigami, Kirigami Addons (FormCard) and Plasma's controls style
Requires:       kf6-kirigami-imports
Requires:       kf6-qqc2-desktop-style
Requires:       kirigami-addons6
Requires:       qt6-declarative-imports
BuildArch:      noarch

%description
Part of Chameleon Tweaks: everyday system settings for openSUSE.

Adds "Always Open on Left Monitor", "Always Open on Right Monitor",
"Always Open on Desktop 2" and "Open on Any Monitor/Desktop" to every window's
menu (right-click the title bar, Extensions). Choosing one moves the window
there and saves an ordinary KDE window rule, so the app opens there from then
on. A small window lists the remembered apps.

%prep
%autosetup
sed -i '1s|^#!/usr/bin/env python3$|#!/usr/bin/python3|' chameleon_monitors.py

%build
# Nothing to build: a KWin script and a Python program.

%install
install -Dm755 chameleon_monitors.py %{buildroot}%{_libexecdir}/%{name}/chameleon_monitors.py
install -Dm644 qml/Main.qml %{buildroot}%{_libexecdir}/%{name}/qml/Main.qml
install -Dm644 kwin/metadata.json %{buildroot}%{_datadir}/kwin/scripts/%{name}/metadata.json
install -Dm644 kwin/contents/code/main.js %{buildroot}%{_datadir}/kwin/scripts/%{name}/contents/code/main.js
install -Dm644 tech.gumshoe.ChameleonMonitors.service %{buildroot}%{_datadir}/dbus-1/services/tech.gumshoe.ChameleonMonitors.service
install -Dm644 chameleon-monitors.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/chameleon-monitors.svg
install -Dm644 chameleon-monitors.desktop %{buildroot}%{_datadir}/applications/chameleon-monitors.desktop
mkdir -p %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/chameleon-monitors <<'SCRIPT'
#!/bin/sh
exec /usr/bin/python3 %{_libexecdir}/chameleon-monitors/chameleon_monitors.py "$@"
SCRIPT
chmod 755 %{buildroot}%{_bindir}/chameleon-monitors

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/chameleon-monitors.desktop
# The logic tests (the window tests need a desktop session)
QT_QPA_PLATFORM=offscreen python3 -m unittest -v tests.test_rules

%files
%license LICENSE
%doc README.md
%{_bindir}/chameleon-monitors
%{_libexecdir}/%{name}/
%{_datadir}/kwin/scripts/%{name}/
%dir %{_datadir}/kwin
%dir %{_datadir}/kwin/scripts
%{_datadir}/dbus-1/services/tech.gumshoe.ChameleonMonitors.service
%dir %{_datadir}/dbus-1
%dir %{_datadir}/dbus-1/services
%{_datadir}/applications/chameleon-monitors.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-monitors.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps

%changelog
