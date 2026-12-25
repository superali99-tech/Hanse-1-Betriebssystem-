"""Runs nova-apt-helper as root and says how far it is."""

from __future__ import annotations

import time

from PyQt6.QtCore import QObject, QProcess, pyqtProperty, pyqtSignal

from novaos.common.i18n import _, amount
from novaos.updates import apt

NOW = "/usr/libexec/novaos/nova-update-now"      # the harmless part of it, without the password
WITHOUT_PASSWORD = {"refresh": "search", "prepare": "prepare", "upgrade": "install"}


def left(percent: float, seconds: float) -> str:
    """"about 3 minutes left"; "" as long as nobody can know."""
    if percent < 8 or seconds < 6 or percent >= 100:
        return ""
    minutes = seconds * (100 - percent) / percent / 60
    if minutes < 1:
        return _("less than a minute left")
    if minutes > 90:
        return _("more than an hour left")
    return amount(round(minutes) or 1, "about 1 minute left", "about {n} minutes left")


def sources(lines: list[str]) -> tuple[int, list[str]]:
    """What the update search reached: how many files, and the names of the servers that did not answer."""
    good, bad = 0, []
    for line in lines:
        kind, _sep, rest = line.partition(":")
        if kind in ("Get", "Hit", "Ign") and "http" in rest:
            good += kind != "Ign"
        elif kind == "Err" and "//" in rest:
            server = rest.split("//", 1)[1].split("/")[0].split(" ")[0]
            if server not in bad:
                bad.append(server)
    return good, bad


class Helper(QObject):
    """One job at a time. ``job`` for QML: {} = nothing to do, otherwise kind, percent, text, left."""

    changed = pyqtSignal()
    installing = False      # from the password on it is not cut off any more

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._job: dict = {}
        self._proc: QProcess | None = None
        self._then = None
        self.errors: list[str] = []
        self.log: list[str] = []
        self._since = 0.0
        self._from = 0

    @pyqtProperty("QVariant", notify=changed)
    def job(self):
        return self._job

    @property
    def busy(self) -> bool:
        return self._proc is not None

    def run(self, kind: str, args: list[str], then) -> bool:
        """``then(ok)`` is called at the end; ``errors`` and ``log`` say more. False: something is running already."""
        if self._proc is not None:
            return False
        self.errors, self.log, self._then, self._since = [], [], then, 0.0
        self._show(kind=kind, percent=-1, text="", left="", cancelled=False)
        easy = WITHOUT_PASSWORD.get(args[0])
        self._proc = QProcess(self)
        self._proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._proc.readyReadStandardOutput.connect(self._read)
        self._proc.finished.connect(lambda code, _status: self._end(code))
        self._proc.errorOccurred.connect(lambda what: self._end(127) if what == QProcess.ProcessError.FailedToStart else None)
        self._proc.start(apt.PKEXEC, [NOW, easy] if easy else [apt.HELPER, *args])
        self.installing = False
        return True

    def _show(self, **values) -> None:
        self._job = {**self._job, **values}
        self.changed.emit()

    def _read(self) -> None:
        while self._proc and self._proc.canReadLine():
            self.installing = self._job["kind"] in ("load", "install", "edition", "leave")
            kind, pct, text = apt.parse_helper_line(bytes(self._proc.readLine()).decode(errors="replace"))
            if kind == "progress":
                now = time.monotonic()
                if not self._since or pct < self._job["percent"]:
                    self._since, self._from = now, pct
                share = 100 * (pct - self._from) / max(1, 100 - self._from)
                self._show(percent=pct, text=apt.progress_text(text), left=left(share, now - self._since))
            elif kind == "error":
                self.errors.append(apt.error_text(text))
            elif kind == "log":
                self.log.append(text)

    def _end(self, code: int) -> None:
        if self._proc is None:
            return
        self._read()
        self._proc.deleteLater()
        self._proc = None
        self.installing = False
        cancelled = code in (126, 127)       # pkexec: the password question was closed
        if code != 0 and not cancelled and not self.errors:
            self.errors.append(_("The update helper exited with code {c}.").format(c=code))
        then, self._then = self._then, None
        then(code == 0)
        if self._proc is None:               # nothing follows at once
            self._job = {}
            self.changed.emit()
