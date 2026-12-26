#
# spec file for package chameleon-updater
#
# Copyright (c) 2026 Gumshoe.Tech
# Released under the MIT License.
#

Name:           chameleon-updater
Version:        0.94
Release:        0
Summary:        Desktop updater for openSUSE Tumbleweed and Leap
License:        MIT
Group:          System/Management
URL:            https://github.com/nhaas11/%{name}
Source0:        %{url}/archive/refs/tags/v%{version}.tar.gz#/%{name}-%{version}.tar.gz
BuildRequires:  systemd-rpm-macros
# owns %%{_datadir}/polkit-1/actions (Leap 16.0's build root lacks it otherwise)
BuildRequires:  polkit
BuildRequires:  desktop-file-utils
BuildRequires:  python3
Requires:       polkit
Requires:       python3-qt6
# The window: Kirigami and Kirigami Addons (QML), with Plasma's look for the controls
Requires:       kf6-kirigami-imports
Requires:       kf6-qqc2-desktop-style
Requires:       kirigami-addons6
Requires:       qt6-declarative-imports
Requires:       util-linux
Requires:       zypper
# reads signing keys before they are imported
Requires:       gpg2
Recommends:     snapper
# the TV notice in Plasma Bigscreen is drawn above full-screen apps with it
Recommends:     layer-shell-qt6-imports
Recommends:     btrfsprogs
Requires(post): coreutils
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
every 6 hours. Before an update it checks that the update fits on the system
drive, and its Disk Space & Snapshots window sets snapper's limits, lists and
deletes snapshots and frees up space. System changes go through the desktop
password dialog (pkexec).

%prep
%autosetup
sed -i '1s|^#!/usr/bin/env python3$|#!/usr/bin/python3|' tumbleweed_updater.py

%build
# Nothing to build: a Python script.

%install
install -Dm755 tumbleweed_updater.py %{buildroot}%{_libexecdir}/tumbleweed-updater/tumbleweed_updater.py
install -Dm644 qml/Main.qml %{buildroot}%{_libexecdir}/tumbleweed-updater/qml/Main.qml
install -Dm644 qml/TvNotice.qml %{buildroot}%{_libexecdir}/tumbleweed-updater/qml/TvNotice.qml
install -Dm644 qml/TvNoticeLayer.qml %{buildroot}%{_libexecdir}/tumbleweed-updater/qml/TvNoticeLayer.qml
install -Dm644 qml/TvUpdate.qml %{buildroot}%{_libexecdir}/tumbleweed-updater/qml/TvUpdate.qml
install -Dm644 chameleon-updater-tv.desktop %{buildroot}%{_datadir}/applications/chameleon-updater-tv.desktop
install -Dm644 chameleon-updater-tv-notice.desktop %{buildroot}%{_sysconfdir}/xdg/autostart/chameleon-updater-tv-notice.desktop
install -Dm755 chameleon-updater-helper %{buildroot}%{_libexecdir}/tumbleweed-updater/chameleon-updater-helper
install -Dm755 chameleon-updater-install %{buildroot}%{_libexecdir}/tumbleweed-updater/chameleon-updater-install
install -Dm644 tumbleweed-updater.svg %{buildroot}%{_libexecdir}/tumbleweed-updater/tumbleweed-updater.svg
install -Dm644 tech.gumshoe.chameleon-updater.policy %{buildroot}%{_datadir}/polkit-1/actions/tech.gumshoe.chameleon-updater.policy
install -Dm644 CHANGELOG.txt %{buildroot}%{_libexecdir}/tumbleweed-updater/CHANGELOG.txt
install -Dm644 tumbleweed-updater.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/tumbleweed-updater.svg
install -Dm644 tumbleweed-updater.desktop %{buildroot}%{_datadir}/applications/tumbleweed-updater.desktop
# Cockpit shows its Software Updates page only while PackageKit is on
install -Dm644 cockpit-packagekit.override.json %{buildroot}%{_sysconfdir}/cockpit/packagekit.override.json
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
mkdir -p /run/%{name} || :
if [ "$1" -eq 1 ]; then
    touch /run/%{name}/first-install || :
fi
# The updater's install.sh put copies of the timer files in /etc/systemd/system, which override this package's.
# Remove them, but only if they are unchanged copies of a released version (checksums below); keep edited ones.
etc=/etc/systemd/system
for unit in tumbleweed-updater-refresh.service tumbleweed-updater-refresh.timer; do
    [ -f "$etc/$unit" ] && [ ! -L "$etc/$unit" ] || continue
    case "$(sha256sum "$etc/$unit" 2>/dev/null | cut -d' ' -f1)" in
        1bfb280fcf787403605b0533f3c09bdddc097782f41cfa8dee11897f8dfd4a10|\
        aa531016cff1c44b61c76899cc62577001bc3210c718ce7ffc38858ee912d40e|\
        487302789716f9dec1a983bf276ccead65b067bfd0412c52ec7596e96547562b|\
        5ac1a4fbeec5bea3a12179268fd7cb9e8187cf14b5d191964dfb6fa78200cae8|\
        acf545e463727e684280e9730a7fcf5f6fb1902ae2d5f71f95f938f765680799)
            rm -f "$etc/$unit"
            echo "Removed $etc/$unit, an old copy from the updater's install.sh."
            ;;
        *)
            echo "Note: $etc/$unit was changed by hand; it overrides the packaged one. Left as it is."
            ;;
    esac
done
# If the timer was enabled through the removed copy, its link now points nowhere: enable it again below
wants="$etc/timers.target.wants/tumbleweed-updater-refresh.timer"
if [ -L "$wants" ] && [ ! -e "$wants" ]; then
    rm -f "$wants"
    touch /run/%{name}/reenable || :
fi

%posttrans
if [ -d /run/%{name} ]; then
    if [ -d /run/systemd/system ] && { [ -e /run/%{name}/first-install ] || [ -e /run/%{name}/reenable ]; }; then
        # systemd reloads its units only after the whole transaction, so reload first
        systemctl daemon-reload >/dev/null 2>&1 || :
        if [ -e /run/%{name}/first-install ]; then
            systemctl preset tumbleweed-updater-refresh.timer >/dev/null 2>&1 || :
        else
            systemctl enable tumbleweed-updater-refresh.timer >/dev/null 2>&1 || :
        fi
        systemctl start tumbleweed-updater-refresh.timer >/dev/null 2>&1 || :
    fi
    rm -rf /run/%{name}
fi

%preun
%service_del_preun tumbleweed-updater-refresh.service tumbleweed-updater-refresh.timer

%postun
# Removing the package: remove the password-free rule it may have written (Preferences)
if [ "$1" = 0 ]; then
    rm -f /etc/polkit-1/rules.d/49-chameleon-updater.rules /var/lib/chameleon-updater/password-free-users
    rmdir /var/lib/chameleon-updater 2>/dev/null || :
fi
%service_del_postun_without_restart tumbleweed-updater-refresh.service tumbleweed-updater-refresh.timer

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/tumbleweed-updater.desktop
desktop-file-validate %{buildroot}%{_datadir}/applications/chameleon-updater-tv.desktop
desktop-file-validate %{buildroot}%{_sysconfdir}/xdg/autostart/chameleon-updater-tv-notice.desktop
# the update installer's arguments and the password-free rule (no root or Qt needed)
python3 tests/test_install.py

%files
%license LICENSE
%doc README.md
%{_bindir}/tumbleweed-updater
%{_libexecdir}/tumbleweed-updater/
%{_datadir}/applications/tumbleweed-updater.desktop
%{_datadir}/applications/chameleon-updater-tv.desktop
%config %{_sysconfdir}/xdg/autostart/chameleon-updater-tv-notice.desktop
%{_datadir}/polkit-1/actions/tech.gumshoe.chameleon-updater.policy
%{_datadir}/icons/hicolor/scalable/apps/tumbleweed-updater.svg
%dir %{_datadir}/icons/hicolor
%dir %{_datadir}/icons/hicolor/scalable
%dir %{_datadir}/icons/hicolor/scalable/apps
%{_unitdir}/tumbleweed-updater-refresh.service
%{_unitdir}/tumbleweed-updater-refresh.timer
%{_presetdir}/90-%{name}.preset
%dir %{_sysconfdir}/cockpit
%config(noreplace) %{_sysconfdir}/cockpit/packagekit.override.json

%changelog
