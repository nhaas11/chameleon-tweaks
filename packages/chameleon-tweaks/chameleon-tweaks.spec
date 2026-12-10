#
# spec file for package chameleon-tweaks
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-tweaks
Version:        0.2
Release:        0
Summary:        Install apps from Chameleon Tweaks: everyday system settings for openSUSE
License:        MIT
Group:          System/Management
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
Requires:       polkit
Requires:       python3-qt6
Requires:       rpm
Requires:       zypper
BuildArch:      noarch

%description
Chameleon Tweaks: everyday system settings for openSUSE.

A small window that lists the apps of the Chameleon Tweaks repository, such as
Chameleon Updater, and installs, opens or removes them. New apps appear as
soon as they are in the repository. System changes go through the desktop
password dialog (pkexec).

%prep
%autosetup

%build
# Nothing to build: a Python script.

%install
install -Dm755 app/chameleon_tweaks.py %{buildroot}%{_libexecdir}/%{name}/chameleon_tweaks.py
install -Dm644 app/chameleon-tweaks.svg %{buildroot}%{_libexecdir}/%{name}/chameleon-tweaks.svg
install -Dm644 app/chameleon-tweaks.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/chameleon-tweaks.svg
install -Dm644 app/chameleon-tweaks.desktop %{buildroot}%{_datadir}/applications/chameleon-tweaks.desktop
mkdir -p %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/chameleon-tweaks <<'EOF'
#!/bin/sh
exec /usr/bin/python3 %{_libexecdir}/chameleon-tweaks/chameleon_tweaks.py "$@"
EOF
chmod 755 %{buildroot}%{_bindir}/chameleon-tweaks

%files
%license LICENSE
%doc README.md
%{_bindir}/chameleon-tweaks
%{_libexecdir}/%{name}/
%{_datadir}/applications/chameleon-tweaks.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-tweaks.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps

%changelog
