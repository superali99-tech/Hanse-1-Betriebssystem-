"""Updates of the system: search, load them while you go on working, install them at the restart."""

from __future__ import annotations

import os
import re
import subprocess
import time

from PyQt6.QtCore import pyqtProperty, pyqtSignal, pyqtSlot

from novaos.common.i18n import _
from novaos.common.sysinfo import edition, is_live_session
from novaos.common.widgets import human_size
from novaos.kit import Part, output
from novaos.store.system_apps import parse_fields
from novaos.updater import areas, history
from novaos.updater.helper import Helper, sources
from novaos.updates import apt, editions, scheduled

ARCHIVES = "/var/cache/apt/archives"
POWER = "/usr/libexec/novaos/nova-power"


def waiting() -> list[dict]:
    """What an installation would really bring: held back packages are not in it, new parts are."""
    sim = output("apt-get", "-s", "-q", "--fix-broken", "full-upgrade", timeout=120)
    return scheduled.parse_simulation(sim)


def details(packages: list[dict], archives: str = ARCHIVES) -> int:
    """Adds what a package is and gives the size of the download that is still to come."""
    if not packages:
        return 0
    text = output("apt-cache", "show", "--no-all-versions", *(p["name"] for p in packages), timeout=60)
    known = {}
    for stanza in text.split("\n\n"):
        fields = parse_fields(stanza)
        if fields.get("Package"):
            known.setdefault(fields["Package"], fields)
    size = 0
    for p in packages:
        fields = known.get(p["name"].split(":")[0], {})
        summary = fields.get("Description-en") or fields.get("Description") or ""
        p["about"] = summary.split("\n")[0]
        name = f"{p['name'].split(':')[0]}_{p['new'].replace(':', '%3a')}_{fields.get('Architecture', '')}.deb"
        if not os.path.exists(os.path.join(archives, name)):
            size += int(fields.get("Size") or 0)
    return size


def news(package: str = "novaos-apps") -> list[str]:
    """What the waiting version of NovaOS brings (field Nova-News of the package)."""
    fields = parse_fields(output("apt-cache", "show", "--no-all-versions", package))
    text = (fields.get("Nova-News") if editions.german() else fields.get("Nova-News-En")) or fields.get("Nova-News", "")
    return [line.strip() for line in text.splitlines() if line.strip()]


def edition_card(e: editions.Edition | None) -> dict:
    if not e:
        return {}
    picture = editions.PICTURE.format(n=e.number)
    return {"number": e.number, "name": e.name, "tagline": e.tagline, "points": e.points,
            "picture": picture if os.path.exists(picture) else ""}


def codename() -> tuple[str, str]:
    """"NovaOS 4 Beta", "Quasar"."""
    from novaos.common.sysinfo import os_release

    rel = os_release()
    version = re.sub(r"\s*\(.*\)$", "", rel.get("VERSION", str(edition())))
    return f"{rel.get('NAME', 'NovaOS')} {version}".strip(), rel.get("NOVAOS_CODENAME", "")


class Updates(Part):
    """``data`` is what there is, ``job`` what is going on just now."""

    jobChanged = pyqtSignal()    # noqa: N815 - for QML
    finished = pyqtSignal(str, bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.helper = Helper(self)
        self.helper.changed.connect(self.jobChanged)
        self._problem = ""

    # ------------------------------------------------------------- reading
    def empty(self) -> dict:
        return {"ready": False, "state": "", "count": 0, "security": 0, "size": 0, "sizeText": "", "packages": [], "areas": [], "news": [],
                "restart": True, "name": "NovaOS", "code": "", "build": "", "checked": "", "problem": "", "card": {}, "here": [],
                "edition": 0, "days": 14, "daily": False, "next": "", "title": "", "failed": "", "live": False}

    def read(self) -> dict:
        from novaos.updates.main import novaos_build, whatsnew

        cfg, prepared, last = scheduled.read_config(), scheduled.pending(), scheduled.last_result() or {}
        packages = waiting()
        if prepared and not (packages or prepared.get("install") or prepared.get("apps")):
            prepared = None         # installed in another way in the meantime
        size = details(packages)
        names = [p["name"] for p in packages]
        name, code = codename()
        checked = max(filter(None, (scheduled.last_check(), self._lists())), default=None)
        days = scheduled.interval_days(cfg) if scheduled.is_yes(cfg["ENABLED"]) else 0
        coming = scheduled.next_check() if days else None
        return {
            "state": state(packages, prepared, apt.reboot_required()),
            "count": prepared.get("count", 0) if prepared else len(packages),
            "security": prepared.get("security", 0) if prepared else sum(p["security"] for p in packages),
            "size": size, "sizeText": human_size(size) if size else "",
            "packages": packages, "areas": areas.summary(names),
            "news": news()[:7] if "novaos-apps" in names else [],
            "restart": areas.needs_restart(names),
            "name": name, "code": code, "build": novaos_build(), "edition": edition(),
            "checked": history.moment(checked), "next": history.day(coming) if coming and coming > time.time() else "",
            "problem": self._problem, "card": edition_card(None if prepared and prepared.get("title") else editions.available()),
            "here": whatsnew()[:6], "days": days, "daily": apt.auto_updates_enabled(),
            "title": (prepared or {}).get("title") or "",
            "failed": "" if last.get("ok", True) or prepared else "; ".join(last.get("errors", [])),
            "live": is_live_session(),
        }

    @staticmethod
    def _lists() -> float | None:
        age = apt.lists_age_seconds()
        return None if age is None else time.time() - age

    # -------------------------------------------------------------- doing
    @pyqtProperty("QVariant", notify=jobChanged)
    def job(self):
        return self.helper.job

    @property
    def installing(self) -> bool:
        return self.helper.installing

    def _run(self, kind: str, *args: str) -> None:
        self._problem = ""
        self.helper.run(kind, list(args), lambda ok: self._ended(kind, ok))

    def _ended(self, kind: str, ok: bool) -> None:
        good, bad = sources(self.helper.log)
        if self.helper.errors:
            self._problem = "\n".join(self.helper.errors[:3])
        elif ok and kind in ("search", "load") and bad and not good:
            self._problem = _("There is no connection to the internet or to the update server. Please try again later.")
        elif ok and kind == "search" and bad:
            self._problem = _("Not reached: {names}. Everything else was searched.").format(names=", ".join(bad))
        self.finished.emit(kind, ok and not self._problem)
        self.refresh()

    @pyqtSlot()
    def search(self) -> None:
        self._run("search", "refresh")

    @pyqtSlot()
    def load(self) -> None:
        """The one button: loads what needs a restart, installs everything else at once."""
        if self._data["restart"]:
            self._run("load", "prepare")
        else:
            self._run("install", "upgrade")

    @pyqtSlot()
    def getEdition(self) -> None:    # noqa: N802
        self._run("edition", "edition", str(self._data["card"]["number"]))

    @pyqtSlot()
    def leave(self) -> None:
        self._run("leave", "leave", str(edition()))

    @pyqtSlot(int)
    def setDays(self, days: int) -> None:    # noqa: N802
        self._run("set", "search", str(days))

    @pyqtSlot(bool)
    def setDaily(self, on: bool) -> None:    # noqa: N802
        self._run("set", "auto-updates", "on" if on else "off")

    @pyqtSlot(bool)
    def restart(self, off: bool = False) -> None:
        """Restart now; ``off``: install and switch off."""
        subprocess.Popen([POWER, "update-off" if off else "update-restart"], start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @pyqtSlot()
    def more(self) -> None:
        """Everything about this update on the NovaOS website, which is built into Nova Browser."""
        from novaos.updates.main import open_in_browser, update_details_url

        open_in_browser(update_details_url())


def state(packages: list[dict], prepared: dict | None, reboot: bool) -> str:
    if prepared:
        return "ready"
    if packages:
        return "found"
    return "restart" if reboot else "fresh"
