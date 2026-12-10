#
# spec file for package chameleon-xterm
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-xterm
Version:        0.2
Release:        0
Summary:        SSH server list with Konsole and saved passwords
License:        MIT
Group:          System/X11/Terminals
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  cmake >= 3.20
BuildRequires:  gcc-c++
BuildRequires:  kf6-extra-cmake-modules
BuildRequires:  cmake(KF6CoreAddons)
BuildRequires:  cmake(KF6Parts)
BuildRequires:  cmake(KF6Wallet)
BuildRequires:  cmake(Qt6Core)
BuildRequires:  cmake(Qt6Widgets)
Requires:       konsole-part
Requires:       ksshaskpass6
Requires:       openssh-clients

%description
Part of Chameleon Tweaks: everyday system settings for openSUSE.

Your SSH servers in a list on the left and Konsole on the right: click a
server to connect in its own tab. Passwords can be remembered in KWallet
(through KDE's ksshaskpass) and are filled in on the next connection.
Lists servers you add, plus hosts from ~/.ssh/config and Konsole's SSH
Manager.

%prep
%autosetup

%build
%cmake -DBUILD_TESTING=ON
%cmake_build

%install
%cmake_install

%check
%ctest

%files
%license LICENSE
%doc README.md
%{_bindir}/chameleon-xterm
%{_datadir}/applications/chameleon-xterm.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-xterm.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps

%changelog
