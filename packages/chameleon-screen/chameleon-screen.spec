#
# spec file for package chameleon-screen
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-screen
Version:        0.4
Release:        0
Summary:        Screen savers for KDE Plasma
License:        MIT
Group:          System/GUI/KDE
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  cmake >= 3.20
BuildRequires:  gcc-c++
BuildRequires:  kf6-extra-cmake-modules
BuildRequires:  cmake(KF6Config)
BuildRequires:  cmake(KF6IdleTime)
BuildRequires:  cmake(Qt6Core)
BuildRequires:  cmake(Qt6DBus)
BuildRequires:  cmake(Qt6Network)
BuildRequires:  cmake(Qt6Qml)
BuildRequires:  cmake(Qt6Quick)
BuildRequires:  cmake(Qt6Test)
BuildRequires:  cmake(Qt6Widgets)
# The screen savers' QML: Qt Quick Shapes (Aurora) and the folder model (Photo Frame)
Requires:       qt6-declarative-imports
# The settings window: Kirigami and Kirigami Addons, with Plasma's look for the controls
Requires:       kf6-kirigami-imports
Requires:       kf6-qqc2-desktop-style
Requires:       kirigami-addons6

%description
Part of Chameleon Tweaks: everyday system settings for openSUSE.

Screen savers for KDE Plasma 6: Aurora (drifting glows and ribbons of
colour), Gecko (a little gecko that comes out of the dark), Drifting
Clock, Message (your own text on a colour you choose) and Photo Frame (a
slideshow from a folder). After the minutes you choose without input, a
screen saver fills every monitor; any key, click or mouse movement ends
it. It doesn't start while something keeps the screen on, such as a
video, and closes when the screen locks.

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
%{_bindir}/chameleon-screen
%{_datadir}/applications/chameleon-screen.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-screen.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps

%changelog
