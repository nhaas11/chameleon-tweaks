#
# spec file for package chameleon-sounds
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-sounds
Version:        0.1
Release:        0
Summary:        Sound library browser for KDE Plasma: search sounds by their metadata
License:        MIT
Group:          Productivity/Multimedia/Sound/Utilities
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  cmake >= 3.20
BuildRequires:  gcc-c++
BuildRequires:  kf6-extra-cmake-modules
BuildRequires:  pkgconfig
BuildRequires:  cmake(KF6KIO)
BuildRequires:  cmake(KF6Kirigami)
BuildRequires:  cmake(Qt6Concurrent)
BuildRequires:  cmake(Qt6Core)
BuildRequires:  cmake(Qt6DBus)
BuildRequires:  cmake(Qt6Gui)
BuildRequires:  cmake(Qt6Multimedia)
BuildRequires:  cmake(Qt6Qml)
BuildRequires:  cmake(Qt6Quick)
BuildRequires:  cmake(Qt6QuickControls2)
BuildRequires:  cmake(Qt6Sql)
BuildRequires:  cmake(Qt6Widgets)
BuildRequires:  pkgconfig(taglib)
# The tests use the SQLite driver too
BuildRequires:  qt6-sql-sqlite
# The window's QML: Kirigami, Plasma's controls style, Qt Quick Dialogs and Layouts
Requires:       kf6-kirigami-imports
Requires:       kf6-qqc2-desktop-style
Requires:       qt6-declarative-imports
# The library index
Requires:       qt6-sql-sqlite

%description
Part of Chameleon Tweaks: everyday apps and settings for openSUSE.

A minimalist, colourful sound library browser for KDE Plasma, built with
Qt 6 and Kirigami. It finds sound effects and music in your library
folders by their names, folders and metadata: sound libraries' metadata
CSV files, ID3 and RIFF INFO tags, broadcast-wave descriptions, iXML,
XMP and UCS file names. Each sound shows a compact waveform in its
category's colour and plays as you move through the list; drag it into
your video editor, DAW or a folder. The panel's media controls (MPRIS)
and media keys control playback.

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
%{_bindir}/chameleon-sounds
%{_datadir}/applications/chameleon-sounds.desktop
%{_datadir}/icons/hicolor/scalable/apps/chameleon-sounds.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps

%changelog
