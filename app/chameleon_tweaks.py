#!/usr/bin/env python3
"""Chameleon Tweaks: lists the apps of the Chameleon Tweaks repository and installs, opens or removes them.

Everyday system settings for openSUSE. The list comes from the repository itself (every chameleon-* package),
so new apps appear without updating this one. System changes run zypper through pkexec (the desktop password
dialog); this app never handles a password.
"""
import os
import re
import shlex
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PyQt6.QtCore import QProcess, Qt, QTimer
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton,
    QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

APP_NAME = "Chameleon Tweaks"
VERSION = "0.2"
INTRO = ("Everyday system settings for openSUSE: items I created for myself to make KDE and Tumbleweed more "
         "productive. I thought I would share them with everyone. I hope they can help you.")
OWN_PACKAGE = "chameleon-tweaks"
PACKAGE_PREFIX = "chameleon-"
REPO_PATH = "/repositories/home:/nhaas1234:/ChameleonTweaks/"
REPO_BASE = "https://download.opensuse.org/repositories/home:/nhaas1234:/ChameleonTweaks/"
REPO_ALIAS = "home_nhaas1234_ChameleonTweaks"
ZYPPER = "/usr/bin/zypper"


def os_release() -> dict:
    info = {}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                info[key] = value.strip().strip('"')
    except OSError:
        pass
    return info


def repo_folder(info: dict) -> str | None:
    """The repository folder for this openSUSE version, or None when Chameleon Tweaks isn't built for it."""
    text = " ".join(info.get(k, "") for k in ("ID", "ID_LIKE", "NAME", "PRETTY_NAME", "VARIANT_ID")).lower()
    if "micro" in text or "kalpa" in text or "aeon" in text:
        return None                     # read-only systems install with transactional-update
    if "slowroll" in text:
        return "openSUSE_Slowroll"
    if "tumbleweed" in text:
        return "openSUSE_Tumbleweed"
    if "leap" in text:
        version = info.get("VERSION_ID", "")
        if version in ("16.0", "16.1"):
            return "openSUSE_Leap_" + version
    return None


def zypper_xml(*args: str) -> ET.Element | None:
    """Run a read-only zypper command as the user, with XML output."""
    try:
        result = subprocess.run([ZYPPER, "--xmlout", "--quiet", "--no-refresh", *args],
                                capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    try:
        return ET.fromstring(result.stdout)
    except ET.ParseError:
        return None


def find_repo_alias() -> str | None:
    """The alias of the Chameleon Tweaks repository, whatever the user called it."""
    root = zypper_xml("repos", "--uri")
    if root is None:
        return None
    for repo in root.iter("repo"):
        url = repo.findtext("url") or ""
        if REPO_PATH in url and repo.get("enabled") == "1":
            return repo.get("alias")
    return None


def list_apps(alias: str) -> list[dict]:
    root = zypper_xml("search", "--type", "package", "--repo", alias, PACKAGE_PREFIX + "*")
    apps = {}
    if root is None:
        return []
    for item in root.iter("solvable"):
        name = item.get("name", "")
        if not name.startswith(PACKAGE_PREFIX) or name == OWN_PACKAGE or name.endswith(("-debuginfo", "-debugsource")):
            continue
        apps[name] = {"package": name, "summary": item.get("summary", ""),
                      # "other-version": installed, but not the repository's build (older, newer, or a local one)
                      "installed": item.get("status") in ("installed", "other-version")}
    return sorted(apps.values(), key=lambda a: a["package"])


def desktop_file(package: str) -> Path | None:
    """The menu entry an installed package ships."""
    try:
        files = subprocess.run(["rpm", "-ql", package], capture_output=True, text=True, timeout=20).stdout.split()
    except (OSError, subprocess.TimeoutExpired):
        return None
    for name in files:
        if name.startswith("/usr/share/applications/") and name.endswith(".desktop"):
            return Path(name)
    return None


def desktop_entry(path: Path) -> dict:
    entry, in_main = {}, False
    try:
        for line in path.read_text().splitlines():
            line = line.strip()
            if line.startswith("["):
                in_main = line == "[Desktop Entry]"
            elif in_main and "=" in line:
                key, value = line.split("=", 1)
                entry.setdefault(key.strip(), value.strip())
    except OSError:
        pass
    return entry


def display_name(package: str) -> str:
    """chameleon-resolve-helper -> Chameleon Resolve Helper (used until the app is installed)."""
    return " ".join(word.capitalize() for word in package.split("-"))


class AppCard(QFrame):
    def __init__(self, window: "TweaksWindow", app: dict) -> None:
        super().__init__()
        self.window, self.app = window, app
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setObjectName("card")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)

        entry = desktop_entry(path) if app["installed"] and (path := desktop_file(app["package"])) else {}
        self.desktop = path if entry else None
        icon = QIcon.fromTheme(entry.get("Icon", "")) if entry.get("Icon") else QIcon()
        if icon.isNull():
            icon = QIcon.fromTheme("applications-system")
        icon_label = QLabel()
        icon_label.setPixmap(icon.pixmap(40, 40))
        icon_label.setFixedWidth(48)
        layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignTop)

        text = QVBoxLayout()
        title = QLabel(entry.get("Name") or display_name(app["package"]))
        font = title.font()
        font.setPointSizeF(font.pointSizeF() * 1.15)
        font.setBold(True)
        title.setFont(font)
        text.addWidget(title)
        summary = QLabel(entry.get("Comment") or app["summary"] or app["package"])
        summary.setWordWrap(True)
        text.addWidget(summary)
        status = QLabel(("Installed" if app["installed"] else "Not installed") + f"  ·  {app['package']}")
        status.setStyleSheet("color: palette(placeholder-text);")
        text.addWidget(status)
        layout.addLayout(text, 1)

        buttons = QVBoxLayout()
        if app["installed"]:
            if self.desktop:
                open_button = QPushButton("Open")
                open_button.clicked.connect(self.open_app)
                buttons.addWidget(open_button)
            remove = QPushButton("Remove")
            remove.clicked.connect(lambda: window.change_package("remove", app["package"], title.text()))
            buttons.addWidget(remove)
        else:
            install = QPushButton("Install")
            install.setDefault(True)
            install.clicked.connect(lambda: window.change_package("install", app["package"], title.text()))
            buttons.addWidget(install)
        buttons.addStretch(1)
        layout.addLayout(buttons)

    def open_app(self) -> None:
        entry = desktop_entry(self.desktop)
        command = re.sub(r"%[a-zA-Z]", "", entry.get("Exec", "")).strip()
        try:
            argv = shlex.split(command)
        except ValueError:
            argv = []
        if not argv or not QProcess.startDetached(argv[0], argv[1:]):
            QMessageBox.warning(self, APP_NAME, f"Couldn't start {entry.get('Name', self.app['package'])}.")


class TweaksWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(720, 640)
        self.process: QProcess | None = None
        self.after_success = None
        self.alias: str | None = None
        self.folder = repo_folder(os_release())

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(12)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        title = QLabel(APP_NAME)
        font = title.font()
        font.setPointSizeF(font.pointSizeF() * 1.8)
        font.setBold(True)
        title.setFont(font)
        titles.addWidget(title)
        tagline = QLabel(INTRO)
        tagline.setWordWrap(True)
        tagline.setStyleSheet("color: palette(placeholder-text);")
        titles.addWidget(tagline)
        head.addLayout(titles, 1)
        self.refresh_button = QPushButton("Check for New Apps")
        self.refresh_button.setToolTip("Download the current list of Chameleon apps (asks for your password)")
        self.refresh_button.clicked.connect(self.refresh_repository)
        head.addWidget(self.refresh_button, 0, Qt.AlignmentFlag.AlignTop)
        outer.addLayout(head)

        self.notice = QLabel()
        self.notice.setWordWrap(True)
        self.notice.setVisible(False)
        outer.addWidget(self.notice)
        self.add_repo_button = QPushButton("Add the Chameleon Tweaks Repository")
        self.add_repo_button.clicked.connect(self.add_repository)
        self.add_repo_button.setVisible(False)
        outer.addWidget(self.add_repo_button, 0, Qt.AlignmentFlag.AlignLeft)

        # The apps, in a box of their own; the box scrolls when the list is longer than the window
        box = QFrame()
        box.setObjectName("AppsBox")
        # An explicit border: the theme's own frame is too faint to see
        box.setStyleSheet("#AppsBox { border: 2px solid palette(mid); border-radius: 10px; }")
        box_layout = QVBoxLayout(box)
        box_layout.setContentsMargins(12, 10, 4, 10)
        box_layout.setSpacing(8)
        box_title = QLabel("Apps")
        box_font = box_title.font()
        box_font.setPointSizeF(box_font.pointSizeF() * 1.15)
        box_font.setBold(True)
        box_title.setFont(box_font)
        box_layout.addWidget(box_title)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        box_layout.addWidget(self.scroll, 1)
        outer.addWidget(box, 1)

        self.status = QLabel()
        self.status.setStyleSheet("color: palette(placeholder-text);")
        outer.addWidget(self.status)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setFont(QFont("monospace"))
        self.output.setMaximumHeight(160)
        self.output.setVisible(False)
        outer.addWidget(self.output)

        footer = QLabel(f"{APP_NAME} {VERSION} · a community project, not an official openSUSE product")
        footer.setStyleSheet("color: palette(placeholder-text); font-size: small;")
        outer.addWidget(footer)

        QTimer.singleShot(0, self.load)

    # ----- the list -----
    def load(self) -> None:
        self.alias = find_repo_alias()
        holder = QWidget()
        column = QVBoxLayout(holder)
        column.setContentsMargins(0, 0, 8, 0)      # room between the cards and the scroll bar
        column.setSpacing(10)
        self.add_repo_button.setVisible(False)
        self.refresh_button.setEnabled(self.alias is not None and not self.busy())
        if self.alias is None:
            if self.folder:
                self.show_notice("The Chameleon Tweaks repository isn't set up on this computer. Add it to see "
                                 "the apps you can install (asks for your password).")
                self.add_repo_button.setVisible(True)
                self.add_repo_button.setEnabled(not self.busy())
            else:
                self.show_notice("Chameleon Tweaks apps are built for openSUSE Tumbleweed, Slowroll and Leap 16. "
                                 "This system isn't one of them, or has a read-only system (MicroOS, Aeon, Kalpa).")
            apps = []
        else:
            self.notice.setVisible(False)
            apps = list_apps(self.alias)
            if not apps:
                self.show_notice("No apps found in the Chameleon Tweaks repository yet. "
                                 "Click Check for New Apps to download the current list.")
        for app in apps:
            column.addWidget(AppCard(self, app))
        column.addStretch(1)
        self.scroll.setWidget(holder)
        if apps:
            installed = sum(a["installed"] for a in apps)
            self.status.setText(f"{len(apps)} app{'s' if len(apps) != 1 else ''} available, {installed} installed.")
        else:
            self.status.setText("")

    def show_notice(self, text: str) -> None:
        self.notice.setText(text)
        self.notice.setVisible(True)

    # ----- system changes -----
    def busy(self) -> bool:
        return self.process is not None and self.process.state() != QProcess.ProcessState.NotRunning

    def change_package(self, action: str, package: str, name: str) -> None:
        if self.busy():
            QMessageBox.information(self, APP_NAME, "Wait until the running operation has finished.")
            return
        verb = "Install" if action == "install" else "Remove"
        answer = QMessageBox.question(self, f"{verb} {name}",
                                      f"{verb} {name} ({package})?\n\nThis runs:\nsudo zypper {action} {package}")
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.run_root([ZYPPER, "--non-interactive", action, package],
                      f"{'Installing' if action == 'install' else 'Removing'} {name}…")

    def refresh_repository(self) -> None:
        if self.alias and not self.busy():
            self.run_root([ZYPPER, "--non-interactive", "refresh", self.alias], "Checking for new apps…")

    def add_repository(self) -> None:
        if not self.folder or self.busy():
            return
        url = f"{REPO_BASE}{self.folder}/"
        answer = QMessageBox.question(
            self, "Add the repository",
            "Add the Chameleon Tweaks repository?\n\n"
            f"{url}\n\n"
            "Its packages are built and signed by the openSUSE Build Service (project home:nhaas1234). "
            "The repository's signing key is trusted when it's added.")
        if answer != QMessageBox.StandardButton.Yes:
            return
        # One password prompt: add the repository, then download its list and trust its signing key
        script = (f"{ZYPPER} --non-interactive addrepo --refresh --name 'Chameleon Tweaks ({self.folder})' "
                  f"{shlex.quote(url)} {REPO_ALIAS} && "
                  f"{ZYPPER} --non-interactive --gpg-auto-import-keys refresh {REPO_ALIAS}")
        self.run_root(["/bin/sh", "-c", script], "Adding the Chameleon Tweaks repository…")

    def run_root(self, command: list[str], message: str) -> None:
        if not Path("/usr/bin/pkexec").exists():
            QMessageBox.critical(self, APP_NAME, "pkexec is required for the password dialog.")
            return
        self.output.clear()
        self.output.setVisible(True)
        self.status.setText(message)
        self.refresh_button.setEnabled(False)
        self.add_repo_button.setEnabled(False)
        self.scroll.setEnabled(False)
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.finished.connect(self.finished)
        self.process.start("/usr/bin/pkexec", command)

    def read_output(self) -> None:
        text = bytes(self.process.readAllStandardOutput()).decode(errors="replace")
        self.output.appendPlainText(text.rstrip("\n"))

    def finished(self, code: int, _status) -> None:
        self.scroll.setEnabled(True)
        if code == 0:
            self.output.setVisible(False)
            self.load()
            self.status.setText("Done. " + self.status.text())
        elif code in (126, 127):
            self.load()
            self.status.setText("Cancelled: no password was given.")
        else:
            self.load()
            self.output.setVisible(True)
            self.status.setText(f"That didn't work (exit code {code}). The details are below.")

    def closeEvent(self, event) -> None:
        if self.busy():
            QMessageBox.information(self, APP_NAME, "An operation is still running. Wait until it has finished.")
            event.ignore()
            return
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("Gumshoe.Tech")
    app.setDesktopFileName("chameleon-tweaks")
    icon = Path(__file__).with_name("chameleon-tweaks.svg")
    app.setWindowIcon(QIcon.fromTheme("chameleon-tweaks", QIcon(str(icon)) if icon.exists() else QIcon()))
    window = TweaksWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
