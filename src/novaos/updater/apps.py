"""Updates of the apps: apps of the Nova Store (Flatpak) and the apps of NovaOS itself, one by one or all together,
on request by themselves in the background."""

from __future__ import annotations

import os
import subprocess
import threading
import time
from collections import OrderedDict

from PyQt6.QtCore import QSettings, QThreadPool, pyqtProperty, pyqtSignal, pyqtSlot

from novaos.common.i18n import _
from novaos.common.widgets import human_size
from novaos.kit import Part, beside, output
from novaos.updater import history
from novaos.updater.helper import Helper

BLOCKS = "blocks"        # the parts apps are built on (runtimes) in one line
DAY = 86400


def settings() -> QSettings:
    return QSettings("NovaOS", "nova-updates")


def automatic() -> bool:
    return settings().value("auto_apps", True, type=bool)


# ------------------------------------------------------------------ what there is
def backend():
    try:
        from novaos.store.flatpak_backend import FlatpakBackend

        return FlatpakBackend()
    except Exception:  # noqa: BLE001 - flatpak is not installed
        return None


def catalog(folder: str, names: set[str]) -> dict[str, object]:
    """Only these apps from the catalog of the store (it has thousands): what is new in their newest version."""
    import gzip
    import xml.etree.ElementTree as ET

    from novaos.store.appstream import parse_component, preferred_languages

    found: dict[str, object] = {}
    for name in ("appstream.xml", "appstream.xml.gz"):
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            continue
        with (gzip.open if name.endswith(".gz") else open)(path, "rb") as fh:
            for _event, elem in ET.iterparse(fh, events=("end",)):
                if elem.tag != "component":
                    continue
                bundle = elem.findtext("bundle", "").split("/")
                if names & {elem.findtext("id", "").removesuffix(".desktop"), bundle[1] if len(bundle) > 1 else ""}:
                    info = parse_component(elem, preferred_languages(), [os.path.join(folder, "icons")], "flathub")
                    if info:
                        found[info.flatpak_name] = info
                elem.clear()
                if len(found) == len(names):
                    break
        break
    return found


def short(html: str) -> str:
    """What is new in one plain line: the points of the list, without the sentence in front that says nothing."""
    import re
    from html import unescape

    points = re.findall(r"<li>(.*?)</li>", html, re.S) or re.split(r"</p>|<br\s*/?>", html)
    plain = (" ".join(unescape(re.sub(r"<[^>]+>", " ", p)).split()) for p in points)
    return "  ·  ".join(p for p in plain if p)


def picture(name: str, scope: str) -> str:
    """The icon an app brought along. The theme finds it as well, but only since the next sign-in after the first app."""
    import glob

    base = "/var/lib/flatpak" if scope == "system" else os.path.expanduser("~/.local/share/flatpak")
    found = glob.glob(f"{base}/exports/share/icons/hicolor/*/apps/{name}.*")
    size = lambda path: int((path.split("/")[-3].split("x")[0] or "0") if path.split("/")[-3][0].isdigit() else 1024)    # noqa: E731
    return max(found, key=lambda path: (size(path) <= 1024, size(path)), default="")


def rows(updates: list, infos: dict, sizes: dict) -> list[dict]:
    """The updates of the store for the window: one line for every app, one for all building blocks together."""
    out, blocks = [], []
    for u in updates:
        if not u.ref.startswith("app/"):
            blocks.append(u)
            continue
        info = infos.get(u.name)
        new = getattr(info, "version", "")
        stamp = getattr(info, "release_timestamp", 0)
        out.append({"id": u.name, "title": u.title or u.name, "icon": picture(u.name, u.scope) or getattr(info, "icon_path", None) or "",
                    "theme": u.name, "old": u.version,
                    "new": new if new != u.version else "", "date": history.day(stamp) if stamp else "",
                    "news": getattr(info, "release_notes", ""), "short": short(getattr(info, "release_notes", "")), "size": human_size(sizes[u.ref]) if sizes.get(u.ref) else "",
                    "refs": [u.ref], "scope": u.scope, "packages": [], "nova": False})
    out.sort(key=lambda r: r["title"].lower())
    if blocks:
        out.append({"id": BLOCKS, "title": _("Building blocks for apps"), "icon": "", "theme": "", "old": "", "new": "", "date": "",
                    "news": _("Shared parts that several apps need. They come along with the apps."),
                    "short": "", "size": "", "refs": [b.ref for b in blocks], "scope": "", "scopes": {b.ref: b.scope for b in blocks}, "packages": [],
                    "nova": False})
    return out


def nova_rows() -> list[dict]:
    """The apps of NovaOS (packages) with an update."""
    from novaos.store.system_apps import load
    from novaos.updates.editions import german

    found = []
    for p, text in load(german()):
        found.append({"id": p.app.key, "title": p.app.name, "icon": "", "theme": p.app.icon, "old": "", "new": p.version, "date": "", "news": text,
                      "short": short(text), "size": "", "refs": [], "scope": "", "packages": p.packages, "nova": True})
    return found


class AppUpdates(Part):
    """``data.updates`` are the apps with an update, ``jobs`` says for every id what is going on:
    state "wait", "run", "done" or "failed", percent and text."""

    jobsChanged = pyqtSignal()    # noqa: N815
    finished = pyqtSignal(int, int)          # good, bad
    _moved = pyqtSignal(str, int, str)
    _done = pyqtSignal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._jobs: dict[str, dict] = {}
        self._queue: OrderedDict[str, dict] = OrderedDict()
        self._now = ""
        self._backend = None
        self._good = self._bad = 0
        self._moved.connect(lambda key, pct, text: self._show(key, state="run", percent=pct, text=text))
        self._done.connect(self._ended)
        self.helper = Helper(self)
        self.helper.changed.connect(self._helper_moved)
        self.searching = False

    # ------------------------------------------------------------- reading
    def empty(self) -> dict:
        return {"ready": False, "updates": [], "count": 0, "recent": [], "auto": automatic(), "checked": "", "store": True}

    def read(self) -> dict:
        self._backend = self._backend or backend()
        updates = self._backend.list_updates() if self._backend else []
        names = {u.name for u in updates if u.ref.startswith("app/")}
        infos, sizes = {}, {}
        for scope in {u.scope for u in updates}:
            try:
                infos.update(catalog(self._backend.appstream_dir(scope), names))
            except Exception:  # noqa: BLE001 - without the catalog there is no text, the update works all the same
                continue
        for u in updates:
            if u.ref.startswith("app/"):
                try:
                    sizes[u.ref] = self._backend.remote_details(u.ref, u.scope).download_size
                except Exception:  # noqa: BLE001
                    continue
        found = nova_rows() + rows(updates, infos, sizes)
        settings().setValue("apps_checked", time.time())
        return {"updates": found, "count": sum(r["id"] != BLOCKS for r in found), "auto": automatic(), "store": self._backend is not None,
                "checked": history.moment(time.time()),
                "recent": [{**e, "when": history.day(e["time"])} for e in history.apps()[:12]]}

    @pyqtSlot()
    def search(self) -> None:
        """Ask the servers again, also for the texts."""
        def ask():
            b = self._backend = self._backend or backend()
            for scope in ("system", "user") if b else ():
                try:
                    if b.has_remote(scope):
                        b.update_appstream(scope)
                except Exception:  # noqa: BLE001 - offline: the list says what is known
                    continue

        self.do("search", ask)

    # -------------------------------------------------------------- doing
    @pyqtProperty("QVariant", notify=jobsChanged)
    def jobs(self):
        return self._jobs

    @pyqtProperty(bool, notify=jobsChanged)
    def busy(self) -> bool:
        return bool(self._now or self._queue)

    def _show(self, key: str, **values) -> None:
        self._jobs = {**self._jobs, key: {**self._jobs.get(key, {}), **values}}
        self.jobsChanged.emit()

    @pyqtSlot(str)
    def update(self, key: str) -> None:
        row = next((r for r in self._data["updates"] if r["id"] == key), None)
        if not row or self._jobs.get(key, {}).get("state") in ("wait", "run", "done"):
            return
        self._queue[key] = row
        self._show(key, state="wait", percent=0, text="")
        self._next()

    @pyqtSlot()
    def updateAll(self) -> None:    # noqa: N802
        for row in self._data["updates"]:
            self.update(row["id"])

    @pyqtSlot(str)
    def forget(self, key: str) -> None:
        """Not started yet: leave it out after all."""
        if self._queue.pop(key, None):
            self._jobs = {k: v for k, v in self._jobs.items() if k != key}
            self.jobsChanged.emit()

    def _next(self) -> None:
        if self._now or not self._queue:
            return
        self._now, row = self._queue.popitem(last=False)
        self._show(self._now, state="run", percent=0, text="")
        if row["nova"]:
            self.helper.run("install", ["install", *row["packages"]],
                            lambda ok, key=self._now: self._ended(key, "" if ok else "\n".join(self.helper.errors) or _("Cancelled")))
        else:
            threading.Thread(target=self._flatpak, args=(self._now, row), daemon=True).start()

    def _helper_moved(self) -> None:
        job = self.helper.job
        if self._now and job and job["percent"] >= 0:
            # the names of the packages say nothing to anybody
            self._show(self._now, percent=job["percent"], text=_("Is being loaded") if job["percent"] < 50 else _("Is being installed"))

    def _flatpak(self, key: str, row: dict) -> None:
        """In a thread of its own."""
        problem = ""
        try:
            for scope in ("system", "user"):
                refs = [r for r in row["refs"] if (row["scope"] or row["scopes"][r]) == scope]
                if refs:
                    self._backend.update(refs, scope, progress=lambda pct, text: self._moved.emit(key, pct, text))
        except Exception as exc:  # noqa: BLE001 - its text is for the user
            problem = str(exc) or _("That did not work.")
        try:
            self._done.emit(key, problem)
        except RuntimeError:     # the program has ended
            pass

    def _ended(self, key: str, problem: str) -> None:
        self._now = ""
        row = next((r for r in self._data["updates"] if r["id"] == key), None)
        if problem:
            self._bad += 1
            self._show(key, state="failed", percent=0, text=problem)
        else:
            self._good += 1
            self._show(key, state="done", percent=100, text="")
            if row and key != BLOCKS:
                beside(lambda: history.remember([entry(row)]))
        if self._queue:
            self._next()
            return
        good, bad, self._good, self._bad = self._good, self._bad, 0, 0
        self.jobsChanged.emit()
        self.finished.emit(good, bad)

    @pyqtSlot()
    def tidy(self) -> None:
        """The finished ones leave the list."""
        if not self.busy:
            self._jobs = {k: v for k, v in self._jobs.items() if v["state"] == "failed"}
            self.jobsChanged.emit()
            self.refresh()

    @pyqtSlot(bool)
    def setAuto(self, on: bool) -> None:    # noqa: N802
        self.show(auto=on)
        settings().setValue("auto_apps", on)

    @pyqtSlot(str)
    def open(self, key: str) -> None:
        from novaos.store.system_apps import SYSTEM_APPS

        row = next((r for r in self._data["updates"] if r["id"] == key), None) or {}
        nova = next((a for a in SYSTEM_APPS if a.key == key), None)
        if nova:
            import shutil

            program = next((c for c in nova.open_cmd if shutil.which(c)), "")
            if program:
                subprocess.Popen([program], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif self._backend:
            self._backend.launch(key, row.get("scope") or "system")


def entry(row: dict, by_itself: bool = False) -> dict:
    return {"id": row["id"], "title": row["title"], "version": row["new"], "time": time.time(), "auto": by_itself,
            "theme": row["theme"], "icon": row["icon"], "news": row["news"]}


# ------------------------------------------------------------------ by themselves
def metered() -> bool:
    """The internet of a phone or a connection that costs money: nothing is loaded in the background there."""
    said = output("busctl", "--system", "--timeout=5", "get-property", "org.freedesktop.NetworkManager", "/org/freedesktop/NetworkManager",
                  "org.freedesktop.NetworkManager", "Metered").split()
    return said[-1:] in (["1"], ["3"])       # yes, guessed yes


def background(now: float | None = None) -> list[str]:
    """Once a day, started by the timer of the notifications: the names of the apps that were updated."""
    now, conf = now or time.time(), settings()
    if not automatic() or now - conf.value("auto_apps_ran", 0.0, type=float) < DAY * 0.9 or metered():
        return []
    store = backend()
    if store is None:
        return []
    updates = store.list_updates()
    conf.setValue("auto_apps_ran", now)
    conf.sync()
    if not updates:
        return []
    infos: dict = {}
    for scope in {u.scope for u in updates}:
        try:
            store.update_appstream(scope)
            infos.update(catalog(store.appstream_dir(scope), {u.name for u in updates}))
        except Exception:  # noqa: BLE001 - only the texts
            continue
    done = []
    for row in rows(updates, infos, {}):
        try:
            for scope in ("system", "user"):
                refs = [r for r in row["refs"] if (row["scope"] or row["scopes"][r]) == scope]
                if refs:
                    store.update(refs, scope)
        except Exception as exc:  # noqa: BLE001 - tomorrow again
            print(row["title"], exc, flush=True)
            continue
        if row["id"] != BLOCKS:
            done.append(entry(row, by_itself=True))
    if done:
        history.remember(done)
    return [e["title"] for e in done]
