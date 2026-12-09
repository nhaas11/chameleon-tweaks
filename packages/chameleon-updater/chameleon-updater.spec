#
# spec file for package chameleon-updater
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-updater
Version:        0.9
Release:        0
Summary:        Desktop updater for openSUSE Tumbleweed and Leap
License:        MIT
Group:          System/Management
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  systemd-rpm-macros
Requires:       polkit
Requires:       python3-qt6
Requires:       zypper
Suggests:       flatpak
# Called geeko-tweaks-updater before the rename to Chameleon Tweaks
Provides:       geeko-tweaks-updater = %{version}-%{release}
Obsoletes:      geeko-tweaks-updater < %{version}-%{release}
BuildArch:      noarch
%{?systemd_ordering}

%description
Part of Chameleon Tweaks: everyday system settings for openSUSE.

A Qt 6 window for checking and installing updates on openSUSE Tumbleweed
(zypper dup) and Leap (zypper update), with Flatpak updates, a system tray
icon with update notifications, and a timer that refreshes the repositories
every 6 hours. System changes go through the desktop password dialog (pkexec).

%prep
%autosetup

%build
# Nothing to build: a Python script.

%install
install -Dm755 tumbleweed_updater.py %{buildroot}%{_libexecdir}/tumbleweed-updater/tumbleweed_updater.py
install -Dm644 tumbleweed-updater.svg %{buildroot}%{_libexecdir}/tumbleweed-updater/tumbleweed-updater.svg
install -Dm644 CHANGELOG.txt %{buildroot}%{_libexecdir}/tumbleweed-updater/CHANGELOG.txt
install -Dm644 tumbleweed-updater.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/tumbleweed-updater.svg
install -Dm644 tumbleweed-updater.desktop %{buildroot}%{_datadir}/applications/tumbleweed-updater.desktop
install -Dm644 tumbleweed-updater-refresh.service %{buildroot}%{_unitdir}/tumbleweed-updater-refresh.service
install -Dm644 tumbleweed-updater-refresh.timer %{buildroot}%{_unitdir}/tumbleweed-updater-refresh.timer
# Turn the refresh timer on when the package is first installed
mkdir -p %{buildroot}%{_presetdir}
echo 'enable tumbleweed-updater-refresh.timer' > %{buildroot}%{_presetdir}/90-%{name}.preset
mkdir -p %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/tumbleweed-updater <<'EOF'
#!/bin/sh
exec /usr/bin/python3 %{_libexecdir}/tumbleweed-updater/tumbleweed_updater.py "$@"
EOF
chmod 755 %{buildroot}%{_bindir}/tumbleweed-updater

%pre
%service_add_pre tumbleweed-updater-refresh.service tumbleweed-updater-refresh.timer

%post
%service_add_post tumbleweed-updater-refresh.service tumbleweed-updater-refresh.timer
# On a first install, enable and start the timer at the end of the transaction (%%posttrans): when this
# package replaces geeko-tweaks-updater, removing that package afterwards disables and stops the same timer.
if [ "$1" -eq 1 ]; then
    mkdir -p /run/%{name} && touch /run/%{name}/first-install || :
fi

%posttrans
if [ -e /run/%{name}/first-install ]; then
    rm -rf /run/%{name}
    if [ -d /run/systemd/system ]; then
        # systemd reloads its units only after the whole transaction, so reload first
        systemctl daemon-reload >/dev/null 2>&1 || :
        systemctl preset tumbleweed-updater-refresh.timer >/dev/null 2>&1 || :
        systemctl start tumbleweed-updater-refresh.timer >/dev/null 2>&1 || :
    fi
fi

%preun
%service_del_preun tumbleweed-updater-refresh.service tumbleweed-updater-refresh.timer

%postun
%service_del_postun_without_restart tumbleweed-updater-refresh.service tumbleweed-updater-refresh.timer

%files
%license LICENSE
%doc README.md
%{_bindir}/tumbleweed-updater
%{_libexecdir}/tumbleweed-updater/
%{_datadir}/applications/tumbleweed-updater.desktop
%{_datadir}/icons/hicolor/scalable/apps/tumbleweed-updater.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps
%{_unitdir}/tumbleweed-updater-refresh.service
%{_unitdir}/tumbleweed-updater-refresh.timer
%{_presetdir}/90-%{name}.preset

%changelog
