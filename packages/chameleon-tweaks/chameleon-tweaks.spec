#
# spec file for package chameleon-tweaks
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-tweaks
Version:        0.4
Release:        0
Summary:        Install apps from Chameleon Tweaks: everyday system settings for openSUSE
License:        MIT
Group:          System/Management
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  desktop-file-utils
BuildRequires:  gpg2
BuildRequires:  python3-qt6
Requires:       curl
Requires:       gpg2
Requires:       polkit
Requires:       python3-qt6
# The window: Kirigami, Kirigami Addons (FormCard) and Plasma's controls style
Requires:       kf6-kirigami-imports
Requires:       kf6-qqc2-desktop-style
Requires:       kirigami-addons6
Requires:       qt6-declarative-imports
Requires:       rpm
Requires:       zypper
BuildArch:      noarch

%description
Chameleon Tweaks: everyday system settings for openSUSE.

A small window that lists the apps of the Chameleon Tweaks repository, such as
Chameleon Updater, and installs, opens or removes them. New apps appear as
soon as they are in the repository. System changes go through the desktop
password dialog (pkexec).

Administrators can add catalogs of their own apps: small JSON files in
/etc/chameleon-tweaks/catalogs.d that name a repository and the packages to
offer, for example in a company setting.

%prep
%autosetup
sed -i '1s|^#!/usr/bin/env python3$|#!/usr/bin/python3|' app/chameleon_tweaks.py

%build
# Nothing to build: a Python script.

%install
install -Dm755 app/chameleon_tweaks.py %{buildroot}%{_libexecdir}/%{name}/chameleon_tweaks.py
install -Dm644 app/qml/Main.qml %{buildroot}%{_libexecdir}/%{name}/qml/Main.qml
install -Dm644 app/chameleon-tweaks.svg %{buildroot}%{_libexecdir}/%{name}/chameleon-tweaks.svg
install -Dm644 app/chameleon-tweaks.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/chameleon-tweaks.svg
install -Dm644 app/chameleon-tweaks.desktop %{buildroot}%{_datadir}/applications/chameleon-tweaks.desktop
mkdir -p %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/chameleon-tweaks <<'EOF'
#!/bin/sh
exec /usr/bin/python3 %{_libexecdir}/chameleon-tweaks/chameleon_tweaks.py "$@"
EOF
chmod 755 %{buildroot}%{_bindir}/chameleon-tweaks
mkdir -p %{buildroot}%{_datadir}/%{name}/catalogs.d %{buildroot}%{_sysconfdir}/%{name}/catalogs.d

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/chameleon-tweaks.desktop
# The logic tests (the window tests need a desktop session)
QT_QPA_PLATFORM=offscreen python3 -m unittest -v tests.test_catalogs

%files
%license LICENSE
%doc README.md catalogs/example.json
%{_bindir}/chameleon-tweaks
%{_libexecdir}/%{name}/
%{_datadir}/applications/chameleon-tweaks.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-tweaks.svg
%dir %{_datadir}/%{name}
%dir %{_datadir}/%{name}/catalogs.d
%dir %{_sysconfdir}/%{name}
%dir %{_sysconfdir}/%{name}/catalogs.d
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps

%changelog
