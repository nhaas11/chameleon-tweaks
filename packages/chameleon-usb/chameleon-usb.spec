#
# spec file for package chameleon-usb
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-usb
Version:        0.2.1
Release:        0
Summary:        Format USB drives and memory cards
License:        MIT
Group:          System/Filesystems
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  desktop-file-utils
BuildRequires:  python3-gobject
BuildRequires:  python3-qt6
BuildRequires:  typelib(Gio) = 2.0
Requires:       dosfstools
Requires:       e2fsprogs
Requires:       exfatprogs
# The window: Kirigami, Kirigami Addons (FormCard) and Plasma's controls style
Requires:       kf6-kirigami-imports
Requires:       kf6-qqc2-desktop-style
Requires:       kirigami-addons6
Requires:       qt6-declarative-imports
Requires:       python3-gobject
Requires:       python3-qt6
Requires:       typelib(Gio) = 2.0
Requires:       udisks2
Recommends:     ntfsprogs
BuildArch:      noarch

%description
Part of Chameleon Tweaks: everyday system settings for openSUSE.

A small window for formatting USB drives and memory cards as exFAT, FAT32,
NTFS or ext4. It lists only USB drives and memory cards, asks before erasing,
and formats through UDisks with the desktop password dialog. It can also
erase a drive completely and eject it.

%prep
%autosetup
sed -i '1s|^#!/usr/bin/env python3$|#!/usr/bin/python3|' chameleon_usb.py

%build
# Nothing to build: a Python script.

%install
install -Dm755 chameleon_usb.py %{buildroot}%{_libexecdir}/%{name}/chameleon_usb.py
install -Dm644 qml/Main.qml %{buildroot}%{_libexecdir}/%{name}/qml/Main.qml
install -Dm644 chameleon-usb.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/chameleon-usb.svg
install -Dm644 chameleon-usb.desktop %{buildroot}%{_datadir}/applications/chameleon-usb.desktop
mkdir -p %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/chameleon-usb <<'SCRIPT'
#!/bin/sh
exec /usr/bin/python3 %{_libexecdir}/chameleon-usb/chameleon_usb.py "$@"
SCRIPT
chmod 755 %{buildroot}%{_bindir}/chameleon-usb

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/chameleon-usb.desktop
# The logic tests (the window tests need a desktop session)
QT_QPA_PLATFORM=offscreen python3 -m unittest -v tests.test_logic

%files
%license LICENSE
%doc README.md
%{_bindir}/chameleon-usb
%{_libexecdir}/%{name}/
%{_datadir}/applications/chameleon-usb.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-usb.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps

%changelog
