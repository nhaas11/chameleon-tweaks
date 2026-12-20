#
# spec file for package chameleon-partitioner
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the GNU General Public License, version 2 only.
#

Name:           chameleon-partitioner
Version:        0.2
Release:        0
Summary:        Partition and format disks, build RAID arrays and LVM
License:        GPL-2.0-only
Group:          System/Filesystems
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  polkit
BuildRequires:  desktop-file-utils
BuildRequires:  libstorage-ng-python3
BuildRequires:  python3-qt6
Requires:       kf6-kirigami-imports
Requires:       kf6-qqc2-desktop-style
Requires:       libstorage-ng-python3
Requires:       polkit
Requires:       python3-qt6
Requires:       qt6-declarative-imports
Recommends:     btrfsprogs
Recommends:     cryptsetup
Recommends:     dosfstools
Recommends:     e2fsprogs
Recommends:     exfatprogs
Recommends:     lvm2
Recommends:     mdadm
Recommends:     ntfsprogs
Recommends:     smartmontools
Recommends:     xfsprogs
BuildArch:      noarch

%description
Part of Chameleon Tweaks: everyday system settings for openSUSE.

A window for the computer's own disks, built on libstorage-ng, the storage
library of YaST's Partitioner. It shows partitions, encryption, LVM, RAID,
Btrfs subvolumes and snapshots, and each drive's health. It creates,
formats (optionally with LUKS2 encryption) and deletes partitions, sets
mount points, builds RAID arrays and LVM volumes, and adds, replaces or
removes RAID drives. Every change is planned first and written only when
you apply it; anything in use is protected.

%prep
%autosetup
# The window's module is started by the launcher, not run directly
sed -i '1{/^#!/d}' chameleon_partitioner.py

%build
# Nothing to build: Python scripts.

%install
install -Dm644 chameleon_partitioner.py %{buildroot}%{_datadir}/%{name}/chameleon_partitioner.py
install -Dm644 qml/Main.qml %{buildroot}%{_datadir}/%{name}/qml/Main.qml
install -Dm755 chameleon-partitioner-helper %{buildroot}%{_libexecdir}/%{name}/chameleon-partitioner-helper
install -Dm755 chameleon-partitioner %{buildroot}%{_bindir}/chameleon-partitioner
install -Dm644 chameleon-partitioner.desktop %{buildroot}%{_datadir}/applications/chameleon-partitioner.desktop
install -Dm644 chameleon-partitioner.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/chameleon-partitioner.svg
install -Dm644 tech.gumshoe.chameleon-partitioner.policy %{buildroot}%{_datadir}/polkit-1/actions/tech.gumshoe.chameleon-partitioner.policy

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/chameleon-partitioner.desktop
# The logic tests (the window tests need a desktop session)
QT_QPA_PLATFORM=offscreen python3 -m unittest -v tests.test_partitioner

%files
%license LICENSE
%doc README.md
%{_bindir}/chameleon-partitioner
%{_datadir}/%{name}/
%{_libexecdir}/%{name}/
%{_datadir}/applications/chameleon-partitioner.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-partitioner.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps
%{_datadir}/polkit-1/actions/tech.gumshoe.chameleon-partitioner.policy

%changelog
