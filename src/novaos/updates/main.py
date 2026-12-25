"""Nova Updates – system (Debian) and app (Flatpak) updates in one place."""

from __future__ import annotations

import datetime
import html
import importlib.util
import os
import shutil
import subprocess
import sys
import threading
import time

from PyQt6.QtCore import QProcess, Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QIcon
from PyQt6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from novaos.common.app import (already_open, back_again, create_app, goes_on, nova_icon, notify, only_window, run,
                               themed_icon, white_icon)
from novaos.common.i18n import _, amount
from novaos.store import worker
from novaos.common.sysinfo import edition, is_live_session, os_release
from novaos.updates import apt, editions, scheduled



def flatpak_updates():
    try:
        from novaos.store.flatpak_backend import FlatpakBackend

        return FlatpakBackend().list_updates()
    except Exception:  # noqa: BLE001 - flatpak missing or offline
        return []


def flatpak_update_all(progress):
    from novaos.store.flatpak_backend import FlatpakBackend

    b = FlatpakBackend()
    ups = b.list_updates()
    for scope in ("system", "user"):
        refs = [u.ref for u in ups if u.scope == scope]
        if refs:
            b.update(refs, scope, progress=progress)
    return len(ups)


WHATSNEW = "/usr/share/novaos/whatsnew-pc.txt"
WEBSITE = "/usr/share/novaos/website"   # built into Nova Browser (package novaos-browser)
WEBSITE_ONLINE = "https://superali99-tech.github.io/Hanse-1-Betriebssystem-/"


def update_details_url(website: str | None = None) -> str:
    """The page of the current update on the NovaOS website: the copy built into Nova Browser
    (works offline), else the online version."""
    website = website or WEBSITE
    for rel in ("updates/aktuell.html", "index.html"):
        path = os.path.join(website, rel)
        if os.path.exists(path):
            return "file://" + path
    return WEBSITE_ONLINE + "updates/aktuell.html"


def open_in_browser(url: str) -> None:
    """Nova Browser (Firefox) when it is there, otherwise the default browser."""
    for b in ("firefox-esr", "firefox"):
        if shutil.which(b):
            try:
                subprocess.Popen([b, "--new-tab", url], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except OSError:
                break
    QDesktopServices.openUrl(QUrl(url))


def novaos_build() -> str:
    """The installed NovaOS version, e.g. 0.1.1.88 (the version of the Nova apps package)."""
    try:
        out = subprocess.run(["dpkg-query", "-W", "-f=${Version}", "novaos-apps"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
        if out:
            return out
    except (OSError, subprocess.SubprocessError):
        pass
    from novaos import __version__
    return __version__


def whatsnew(path: str | None = None, german: bool | None = None, have: int | None = None) -> list[str]:
    """Lines "Deutsch|English" of the newest NovaOS changes (comments start with #). A line that
    ends with "|<3" is for computers that do not have NovaOS 3 yet."""
    path = path or WHATSNEW
    if german is None:
        german = (os.environ.get("LANGUAGE") or os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES")
                  or os.environ.get("LANG") or "").startswith("de")
    items = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                de, en, only = (line.split("|") + ["", ""])[:3]
                if only.startswith("<") and (edition() if have is None else have) >= int(only[1:]):
                    continue
                items.append((de if german or not en else en).strip())
    except OSError:
        pass
    return items


class UpdatesWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(_("Nova Updates"))
        self.resize(900, 680)
        self.pkg_updates: list[apt.PackageUpdate] = []
        self.app_updates = []
        self.proc: QProcess | None = None
        self._queue: list[str] = []
        self._errors: list[str] = []
        self.installing = False   # with the password: from now on it is not cut off any more

        self.area = area = QScrollArea()
        area.setWidgetResizable(True)
        self.setCentralWidget(area)
        host = QWidget()
        area.setWidget(host)
        lay = QVBoxLayout(host)
        lay.setContentsMargins(28, 22, 28, 22)
        lay.setSpacing(14)
        self.main_layout = lay
        self.edition_card: editions.EditionCard | None = None

        # Status hero
        hero = QFrame()
        hero.setObjectName("NovaHero")
        hero.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(26, 22, 26, 22)
        icon = QLabel()
        icon.setPixmap(nova_icon("nova-updates").pixmap(72, 72))
        hl.addWidget(icon)
        tl = QVBoxLayout()
        self.headline = QLabel(_("Checking for updates…"))
        self.headline.setStyleSheet("font-size: 20pt; font-weight: 800;")
        self.subline = QLabel("")
        self.subline.setWordWrap(True)
        self.build = novaos_build()
        self.version_label = QLabel(self._version_text())
        self.version_label.setStyleSheet("font-size: 10pt; color: rgba(255,255,255,0.78);")
        tl.addWidget(self.version_label)
        tl.addWidget(self.headline)
        tl.addWidget(self.subline)
        hl.addLayout(tl, 1)
        lay.addWidget(hero)

        # Actions
        row = QHBoxLayout()
        self.btn_check = QPushButton(_("Check for updates"))
        self.btn_check.clicked.connect(self.check_online)
        self.btn_install = QPushButton(_("Install all updates"))
        self.btn_install.clicked.connect(self.install_all)
        self.btn_reboot = QPushButton(_("Restart now"))
        self.btn_reboot.clicked.connect(self.reboot)
        self.button_icons = {b: (themed_icon(name), white_icon(name)) for b, name in (
            (self.btn_check, "view-refresh"), (self.btn_install, "system-software-update"),
            (self.btn_reboot, "system-reboot"))}
        self._main_action(self.btn_install)
        self.btn_reboot.hide()
        row.addWidget(self.btn_check)
        row.addStretch(1)
        row.addWidget(self.btn_reboot)
        row.addWidget(self.btn_install)
        lay.addLayout(row)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress_label = QLabel()
        self.progress_label.setObjectName("NovaMuted")
        self.progress.hide()
        self.progress_label.hide()
        lay.addWidget(self.progress)
        lay.addWidget(self.progress_label)

        # Lists
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([_("Update"), _("Installed"), _("New"), _("Type")])
        self.tree.setRootIsDecorated(True)
        self.tree.setMinimumHeight(260)
        self.tree.setColumnWidth(0, 300)
        lay.addWidget(self.tree, 1)

        # nothing to update: a calm card instead of an empty table
        self.uptodate = QFrame()
        self.uptodate.setObjectName("NovaPanel")
        ul = QHBoxLayout(self.uptodate)
        ul.setContentsMargins(22, 18, 22, 18)
        ul.setSpacing(16)
        check = QLabel("✓")
        check.setFixedSize(52, 52)
        check.setAlignment(Qt.AlignmentFlag.AlignCenter)
        check.setStyleSheet("background: #22A06B; color: white; border-radius: 26px; font-size: 24pt; font-weight: 800;")
        ul.addWidget(check)
        ut = QVBoxLayout()
        t1 = QLabel(_("Everything is up to date"))
        t1.setObjectName("NovaSubtitle")
        self.uptodate_text = QLabel("")
        self.uptodate_text.setObjectName("NovaMuted")
        self.uptodate_text.setWordWrap(True)
        ut.addWidget(t1)
        ut.addWidget(self.uptodate_text)
        ul.addLayout(ut, 1)
        self.uptodate.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self.uptodate.hide()
        lay.addWidget(self.uptodate)

        news = whatsnew()[:5]   # the most important points - everything else on the website ("See all details")
        if news:
            np_ = QFrame()
            np_.setObjectName("NovaPanel")
            nl = QVBoxLayout(np_)
            nl.setContentsMargins(20, 14, 20, 14)
            nh = QLabel(_("What's new in NovaOS {v}").format(v=self.build))
            nh.setObjectName("NovaSubtitle")
            nl.addWidget(nh)
            body = QLabel("<ul style='margin-left:-18px'>" + "".join(
                "<li style='margin-bottom:4px'>" + html.escape(n) + "</li>" for n in news) + "</ul>")
            body.setTextFormat(Qt.TextFormat.RichText)
            body.setWordWrap(True)
            nl.addWidget(body)
            more = QPushButton(_("See all details") + "  →")
            more.setObjectName("NovaLink")
            more.setCursor(Qt.CursorShape.PointingHandCursor)
            more.setFlat(True)
            more.setStyleSheet("QPushButton { color: #7C5CFF; font-weight: 700; border: none; padding: 2px 0;"
                               " text-align: left; background: transparent; }"
                               "QPushButton:hover { color: #22B8D9; text-decoration: underline; }")
            more.clicked.connect(lambda: open_in_browser(update_details_url()))
            nl.addWidget(more, 0, Qt.AlignmentFlag.AlignLeft)
            np_.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            lay.addWidget(np_)
        # takes the free space while the table is hidden (nothing to update)
        self.filler = QWidget()
        self.filler.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        lay.addWidget(self.filler, 1)

        # Settings
        panel = QFrame()
        panel.setObjectName("NovaPanel")
        panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(16, 12, 16, 12)
        h = QLabel(_("Automatic updates"))
        h.setObjectName("NovaSubtitle")
        pl.addWidget(h)
        self.schedule_label = QLabel()
        self.schedule_label.setWordWrap(True)
        pl.addWidget(self.schedule_label)
        self.cb_auto = QCheckBox(_("Additionally install security updates daily in the background"))
        self.cb_auto.setChecked(apt.auto_updates_enabled())
        self.cb_auto.toggled.connect(self.toggle_auto)
        pl.addWidget(self.cb_auto)
        note = QLabel(_("NovaOS is based on Debian 13 “trixie”. Security fixes come from the Debian security team, "
                        "apps from Flathub. Interval and settings: /etc/novaos/updates.conf"))
        note.setWordWrap(True)
        note.setObjectName("NovaMuted")
        pl.addWidget(note)
        lay.addWidget(panel)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(2000)
        self.log.setFixedHeight(160)
        self.log.hide()
        self.btn_log = QPushButton(_("Show details"))
        self.btn_log.setCheckable(True)
        self.btn_log.toggled.connect(lambda on: (self.log.setVisible(on),
                                                 self.btn_log.setText(_("Hide details") if on else _("Show details"))))
        lay.addWidget(self.btn_log, 0, Qt.AlignmentFlag.AlignLeft)
        lay.addWidget(self.log)

        QTimer.singleShot(50, self.check_local)

    def _version_text(self) -> str:
        code = os_release().get("NOVAOS_CODENAME", "")
        if edition() >= 2 and code:
            return _("NovaOS {n} “{code}” · build {v} · based on Debian 13").format(n=edition(), code=code, v=self.build)
        return _("NovaOS {v} · based on Debian 13").format(v=self.build)

    # ------------------------------------------------- the next NovaOS generation
    def _show_edition(self, new: editions.Edition | None) -> None:
        if self.edition_card:
            self.edition_card.deleteLater()
            self.edition_card = None
        if new:
            self.edition_card = editions.EditionCard(new, self.get_edition)
            self.edition_card.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
            self.main_layout.insertWidget(1, self.edition_card)   # right below the status

    def get_edition(self) -> None:
        name = self.edition_card.new.name
        box = QMessageBox(self)
        box.setWindowTitle(name)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText("<b>" + _("Get {name} now?").format(name=name) + "</b>")
        box.setInformativeText(_("{name} is now downloaded in the background – this can take a few minutes. "
                                 "It is installed at the next restart, with the progress on the start screen. "
                                 "Your files, settings and apps stay.").format(name=name))
        go = box.addButton(_("Get {name}").format(name=name), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(_("Not now"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is not go:
            return
        self._errors = []
        self._run_helper(["edition", str(self.edition_card.new.number)], then=self._edition_prepared)
        self.edition_card.set_busy(self.proc is not None)

    def _edition_prepared(self) -> None:
        name = self.edition_card.new.name
        self.installing = False
        self._busy(False)
        back_again(self)
        if self._errors:
            QMessageBox.warning(self, name, _("{name} could not be prepared:").format(name=name)
                                + "\n\n" + "\n".join(self._errors[:5]))
            return
        self.check_local()
        box = QMessageBox(self)
        box.setWindowTitle(name)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText("<b>" + _("{name} is ready").format(name=name) + "</b>")
        box.setInformativeText(_("Restart now to install {name}. Please do not turn off the computer while it is "
                                 "being installed. Save your work first.").format(name=name))
        now = box.addButton(_("Restart and install"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(_("Later"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is now:
            subprocess.Popen(["systemctl", "reboot"])

    # --------------------------------------------------------------- checking
    def check_local(self) -> None:
        """List updates from the current package lists (no password needed)."""
        self.headline.setText(_("Checking for updates…"))
        self._busy(True, _("Reading package lists…"), indeterminate=True)
        worker.run(lambda: (apt.list_upgradable(), flatpak_updates(), editions.available()), on_done=self._loaded,
                   on_error=lambda e: self._loaded(([], [], None)))

    def check_online(self) -> None:
        """Refresh the Debian package lists (needs administrator rights)."""
        self._run_helper(["refresh"], then=self.check_local)

    def _loaded(self, result) -> None:
        self.pkg_updates, self.app_updates = result[0], result[1]
        new_edition = result[2]
        self._busy(False)
        self.tree.clear()
        sec = sum(1 for p in self.pkg_updates if p.security)
        if self.pkg_updates:
            top = QTreeWidgetItem([_("System packages ({n})").format(n=len(self.pkg_updates)), "", "", ""])
            top.setIcon(0, nova_icon("novaos"))
            for p in self.pkg_updates:
                it = QTreeWidgetItem([p.name, p.old, p.new, _("Security update") if p.security else _("Update")])
                if p.security:
                    it.setIcon(3, themed_icon("security-high", "dialog-warning"))
                top.addChild(it)
            self.tree.addTopLevelItem(top)
            top.setExpanded(len(self.pkg_updates) < 30)
        if self.app_updates:
            top = QTreeWidgetItem([_("Apps and runtimes ({n})").format(n=len(self.app_updates)), "", "", ""])
            top.setIcon(0, nova_icon("nova-store"))
            for u in self.app_updates:
                it = QTreeWidgetItem([u.title or u.name, u.version or u.branch, _("new version"), "Flatpak"])
                ic = QIcon.fromTheme(u.name)
                if not ic.isNull():
                    it.setIcon(0, ic)
                top.addChild(it)
            self.tree.addTopLevelItem(top)
            top.setExpanded(True)
        total = len(self.pkg_updates) + len(self.app_updates)
        age = apt.lists_age_seconds()
        checked = (datetime.datetime.now() - datetime.timedelta(seconds=age)).strftime("%d.%m.%Y %H:%M") if age is not None else _("never")
        lists = _("Package lists from {when}.").format(when=checked) if age is not None else _("Not searched for updates yet.")
        if total:
            self.headline.setText(amount(total, "1 update available", "{n} updates available"))
            txt = amount(sec, "1 security update.", "{n} security updates.") + " " if sec else ""
            self.subline.setText(txt + lists)
        else:
            self.headline.setText(_("Your system is up to date"))
            self.subline.setText(lists)
        self.tree.setVisible(total > 0)
        self.uptodate.setVisible(total == 0)
        self.filler.setVisible(total == 0)
        self.uptodate_text.setText(_("NovaOS {v} – last search: {when}.").format(v=self.build, when=checked))
        self.btn_install.setVisible(total > 0)
        self.btn_install.setEnabled(total > 0)
        # with nothing to install, searching is the main action
        self._main_action(self.btn_install if total else self.btn_reboot if apt.reboot_required() else self.btn_check)
        self.btn_reboot.setText(_("Restart now"))
        self.btn_reboot.setVisible(apt.reboot_required())
        if apt.reboot_required():
            self.subline.setText(self.subline.text() + " " + _("A restart is required to finish previous updates."))
            if not total:
                self.headline.setText(_("Done – please restart"))
                self.subline.setText(lists)
                self.uptodate_text.setText(_("The updates are installed. Restart the computer so that everything new is used."))
        prepared = scheduled.pending()
        self._show_edition(None if prepared and prepared.get("title") else new_edition)
        if prepared and prepared.get("title"):
            self.headline.setText(_("{title} is ready – please restart").format(title=prepared["title"]))
            self.subline.setText(_("{title} has been downloaded and will be installed when you restart the computer.")
                                 .format(title=prepared["title"]))
            self.btn_reboot.setText(_("Restart and install"))
            self.btn_reboot.show()
            self._main_action(self.btn_reboot)
        elif prepared:
            self.headline.setText(_("Update available – please restart"))
            self.subline.setText(amount(
                prepared.get("count", 0),
                "1 update has been downloaded and will be installed when you restart the computer.",
                "{n} updates have been downloaded and will be installed when you restart the computer."))
            self.btn_reboot.setText(_("Restart and install"))
            self.btn_reboot.show()
            self._main_action(self.btn_reboot)
        result = scheduled.last_result()
        if result and not result.get("ok", True) and not prepared:
            self.subline.setText(self.subline.text() + " " + _("The last automatic installation reported errors: "
                                                               "{e}").format(e="; ".join(result.get("errors", []))))
        self._show_schedule()
        # the list disappears after installing, the focus moves on and Qt scrolls down to it
        self.area.verticalScrollBar().setValue(0)

    def _main_action(self, main: QPushButton) -> None:
        """One button has the colour gradient, with a white symbol."""
        for button, (icon, white) in self.button_icons.items():
            button.setObjectName("NovaPrimary" if button is main else "")
            button.setIcon(white if button is main else icon)
            button.style().unpolish(button)
            button.style().polish(button)

    def _show_schedule(self) -> None:
        cfg = scheduled.read_config()
        fmt = lambda t: datetime.datetime.fromtimestamp(t).strftime("%d.%m.%Y") if t else _("never")  # noqa: E731
        if scheduled.is_yes(cfg["ENABLED"]):
            text = _("NovaOS searches for updates every {d} days, downloads them in the background and installs "
                     "them at the next restart. All users are notified.").format(d=scheduled.interval_days(cfg))
            text += " " + _("Last search: {last} · next search: {next}.").format(
                last=fmt(scheduled.last_check()), next=fmt(scheduled.next_check()))
        else:
            text = _("The automatic update search is switched off.")
        self.schedule_label.setText(text)

    # ------------------------------------------------------------- installing
    def install_all(self) -> None:
        self._errors = []
        steps = []
        if self.pkg_updates:
            steps.append("system")
        if self.app_updates:
            steps.append("apps")
        self._queue = steps
        self._next_step()

    def _next_step(self) -> None:
        if not self._queue:
            self._finished()
            return
        step = self._queue.pop(0)
        if step == "system":
            self._run_helper(["upgrade"], then=self._next_step)
        else:
            self.installing = True
            self._busy(True, _("Updating apps…"))
            worker.run(flatpak_update_all, with_progress=True,
                       on_progress=lambda p, t: self._progress(p, t),
                       on_done=lambda n: self._next_step(),
                       on_error=lambda e: (self._errors.append(str(e)), self._next_step()))

    def _finished(self) -> None:
        self.installing = False
        self._busy(False)
        self.build = novaos_build()  # a NovaOS update changes the version shown at the top
        self.version_label.setText(self._version_text())
        restart = apt.reboot_required()
        back_again(self, show=bool(self._errors or restart))
        if not self._errors:
            notify(_("Updates installed"), _("Your system is up to date."), "nova-updates")
        elif self.isVisible():
            QMessageBox.warning(self, _("Nova Updates"), _("Some updates failed:") + "\n\n" + "\n".join(self._errors[:5]))
        self.check_local()
        if restart and not self._errors and self.isVisible():   # not when the desktop is being closed anyway
            self.ask_restart()

    def ask_restart(self) -> None:
        """After installing: "Restart now" or "Later", like on a phone."""
        box = QMessageBox(self)
        box.setWindowTitle(_("Updates installed"))
        box.setIcon(QMessageBox.Icon.Information)
        box.setText("<b>" + _("Updates installed – restart to finish") + "</b>")
        box.setInformativeText(_("NovaOS needs a restart so that everything new is used. Save your work first."))
        now = box.addButton(_("Restart now"), QMessageBox.ButtonRole.AcceptRole)
        now.setObjectName("NovaPrimary")
        box.addButton(_("Later"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        if box.clickedButton() is now:
            subprocess.Popen(["systemctl", "reboot"])

    def _run_helper(self, args: list[str], then=None) -> None:
        if not os.path.exists(apt.HELPER):
            QMessageBox.warning(self, _("Nova Updates"), _("The update helper is not installed."))
            return
        self._busy(True, _("Waiting for authorization…"))
        self.log.appendPlainText("$ pkexec nova-apt-helper " + " ".join(args))
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self._read_helper)
        self.proc.finished.connect(lambda code, _status: self._helper_done(code, then))
        self.proc.start(apt.PKEXEC, [apt.HELPER, *args])

    def _read_helper(self) -> None:
        while self.proc and self.proc.canReadLine():
            self.installing = self.proc.arguments()[1] in ("upgrade", "edition")
            line = bytes(self.proc.readLine()).decode(errors="replace")
            kind, pct, text = apt.parse_helper_line(line)
            if kind == "progress":
                self._progress(pct, apt.progress_text(text))
            elif kind == "error":
                self._errors.append(apt.error_text(text))
                self.log.appendPlainText("ERROR: " + text)
            elif kind == "log":
                self.log.appendPlainText(text)

    def _helper_done(self, code: int, then) -> None:
        self._read_helper()
        self.proc = None
        if code in (126, 127):  # pkexec: dismissed / not authorized
            self._busy(False)
            self.progress_label.setText(_("Authorization was cancelled."))
            self.progress_label.show()
            self._queue = []
            return
        if code != 0 and not self._errors:
            self._errors.append(_("The update helper exited with code {c}.").format(c=code))
        if then:
            then()
        else:
            self._busy(False)

    def toggle_auto(self, on: bool) -> None:
        self._run_helper(["auto-updates", "on" if on else "off"],
                         then=lambda: (self._busy(False), self.cb_auto.blockSignals(True),
                                       self.cb_auto.setChecked(apt.auto_updates_enabled()),
                                       self.cb_auto.blockSignals(False)))

    def reboot(self) -> None:
        if QMessageBox.question(self, _("Restart"), _("Restart the computer now? Save your work first.")) \
                == QMessageBox.StandardButton.Yes:
            subprocess.Popen(["systemctl", "reboot"])

    def closeEvent(self, event) -> None:
        if not goes_on(self, event, self.installing, _("The installation goes on"),
                       _("Just carry on with what you are doing. The window comes back as soon as everything is ready.")) \
                and self.proc:
            self.proc.kill()   # the password question; the helper itself is not ours and finishes its work

    # ---------------------------------------------------------------- helpers
    def _busy(self, on: bool, text: str = "", indeterminate: bool = False) -> None:
        self.btn_check.setEnabled(not on)
        self.btn_install.setEnabled(not on and bool(self.pkg_updates or self.app_updates))
        self.cb_auto.setEnabled(not on)
        if self.edition_card:   # one job at a time - and free again after a cancelled password question
            self.edition_card.button.setEnabled(not on)
            if not on:
                self.edition_card.set_busy(False)
        self.progress.setVisible(on)
        self.progress_label.setVisible(on)
        self.progress.setRange(0, 0 if indeterminate else 100)
        if on:
            self.progress.setValue(0)
            self.progress_label.setText(text)

    def _progress(self, pct: int, text: str) -> None:
        self.progress.setRange(0, 100)
        self.progress.setValue(max(0, min(100, pct)))
        self.progress_label.setText(html.unescape(text))


def _open_window() -> None:
    """Nova Updates from the notification, as a program of its own: the notifier is a systemd
    service, and whatever it starts itself is ended together with it."""
    try:
        if subprocess.run(["systemd-run", "--user", "--collect", "--quiet", "--property=ExitType=cgroup", "nova-updates"],
                          capture_output=True, timeout=30).returncode == 0:
            return
    except (OSError, subprocess.TimeoutExpired):
        pass
    subprocess.Popen(["nova-updates"], start_new_session=True)


def _restart_prompt() -> None:
    """Plasma's own restart dialog (lets the user save work); Nova Updates as fallback."""
    # The dialog is started by this message: D-Bus drops it if the sender does not wait for the answer
    rc = subprocess.run(["dbus-send", "--session", "--print-reply", "--reply-timeout=60000", "--dest=org.kde.LogoutPrompt",
                         "/LogoutPrompt", "org.kde.LogoutPrompt.promptReboot"], capture_output=True).returncode
    if rc != 0:
        _open_window()


def _notifications_ready() -> bool:
    """The desktop can show notifications with buttons. While it is still starting (slow disk),
    notify-send would leave the buttons out."""
    cmd = ["busctl", "--user", "--timeout=20", "call", "org.freedesktop.Notifications", "/org/freedesktop/Notifications",
           "org.freedesktop.Notifications", "GetCapabilities"]
    try:
        return '"actions"' in subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False


def _notify(title: str, body: str, actions: dict[str, str] | None = None, shown=lambda: None) -> str:
    """A notification; with actions it stays until it is answered (returns the chosen action).
    Right after the login the desktop may not be ready yet, for example with a slow disk: then it
    is tried again. shown() is called as soon as the notification really is on the screen."""
    cmd = ["notify-send", "-a", _("Nova Updates"), "-i", "nova-updates", "-p"]
    if actions:
        cmd += ["-u", "critical", "-w"] + [part for key, text in actions.items() for part in ("-A", f"{key}={text}")]
    for pause in (0, 15, 30, 60, 120):
        time.sleep(pause)
        if not _notifications_ready():
            continue
        try:
            proc = subprocess.Popen([*cmd, title, body], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        except OSError:
            return ""
        with proc:
            limit = threading.Timer(3600, proc.kill)   # reminded again later
            limit.start()
            number = proc.stdout.readline().strip()
            if number:
                shown()
            answer = proc.stdout.read().strip()
            limit.cancel()
        if number:
            return answer
    return ""


def _window_open() -> bool:
    """Nova Updates is open for this user."""
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{pid}").st_uid != os.getuid():
                continue
            with open(f"/proc/{pid}/cmdline", "rb") as fh:
                args = fh.read().split(b"\0")
        except OSError:
            continue          # has just ended
        if not {b"--notify", b"--apps"} & set(args) and any(os.path.basename(a) == b"nova-updates" for a in args[:2]):
            return True
    return False


def _offer_edition(settings) -> None:
    new = None if is_live_session() else editions.available()
    if not new or settings.value("edition_offered", 0, type=int) >= new.number:
        return

    def shown() -> None:
        settings.setValue("edition_offered", new.number)
        settings.sync()

    if _window_open():
        shown()           # with the card of the new version at the top
        return
    if _notify(_("{name} is here").format(name=new.name),
               _("The new version of NovaOS is ready for you – free, and your files and apps stay."),
               {"open": _("Take a look")}, shown) == "open":
        _open_window()


def notifier() -> int:
    """Run in every user session (systemd user timer + path unit).

    * updates downloaded by the 14-day check → "Update available, please
      restart" (repeated at login and every 4 hours until the restart)
    * after the restart → one-time "Updates installed" (or an error)
    * a new NovaOS generation in the update channel → once "NovaOS 3 is here"
    """
    from PyQt6.QtCore import QSettings

    settings = QSettings("NovaOS", "nova-updates")
    if not settings.value("notify", True, type=bool):
        return 0
    result = scheduled.last_result()
    if result and result.get("time", 0) > settings.value("last_result_seen", 0.0, type=float):
        def seen() -> None:
            settings.setValue("last_result_seen", float(result["time"]))
            settings.sync()

        if time.time() - result["time"] > 3 * 86400:
            seen()
        elif result.get("ok") and result.get("title"):
            _notify(_("{title} is installed").format(title=result["title"]),
                    _("Everything went well. Your files and apps are all there."), shown=seen)
        elif result.get("ok"):
            _notify(_("Updates installed"), amount(
                result.get("count", 0), "NovaOS was updated at the last restart (1 update).",
                "NovaOS was updated at the last restart ({n} updates)."), shown=seen)
        else:
            _notify(_("Updates could not be installed"), _("Details are shown in Nova Updates."), shown=seen)
    prepared = scheduled.pending()
    if not prepared:
        _offer_edition(settings)
        return 0
    if _window_open():
        return 0          # it shows the same; reminded again in 4 hours
    if prepared.get("title"):
        title = _("{title} is ready").format(title=prepared["title"])
        body = _("{title} has been downloaded and will be installed when you restart the computer.").format(
            title=prepared["title"])
    else:
        title, n = _("Update available"), prepared.get("count", 0)
        body = amount(n, "An update is ready", "{n} updates are ready") + " " + _(
            "and will be installed when you restart. Please restart your PC so that NovaOS stays up to date.")
    action = _notify(title, body, {"restart": _("Restart now"), "open": _("Details")})
    if action == "restart":
        _restart_prompt()
    elif action == "open":
        _open_window()
    return 0


def main() -> int:
    if "--notify" in sys.argv:
        return notifier()
    if importlib.util.find_spec("novaos.updater"):   # NovaOS 4 has a window of its own (package novaos-4)
        from novaos.updater.main import main as window

        return window()
    app = create_app("org.novaos.Updates", _("Nova Updates"), "nova-updates")
    if already_open("org.novaos.Updates"):
        return 0
    win = UpdatesWindow()
    only_window("org.novaos.Updates", win)
    win.show()
    return run(app)


if __name__ == "__main__":
    sys.exit(main())
