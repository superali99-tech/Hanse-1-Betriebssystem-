"""This computer: what is in it, its disks, its mouse, how it is locked."""

from __future__ import annotations

import os
import re
import shutil
import socket
import time

from PyQt6.QtCore import pyqtSlot

from novaos.common import sysinfo
from novaos.common.i18n import _
from novaos.common.widgets import human_size
from novaos.kit import Failed, Part, output, quiet
from novaos.settings import kde

DMI = "/sys/class/dmi/id/"


def first_line(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.readline().strip()
    except OSError:
        return ""


def model(folder: str = DMI) -> str:
    """The name of the computer as it is sold. Lenovo writes it into the version, others into the name."""
    maker = re.sub(r",? (Inc\.?|Ltd\.?|Corporation|COMPUTER INC\.?|GmbH|Co\..*)$", "", first_line(folder + "sys_vendor"), flags=re.I).title()
    name, version = first_line(folder + "product_name"), first_line(folder + "product_version")
    if maker.lower() == "lenovo" and re.search("[a-z]{3}", version, re.I):
        name = version
    if not name or re.search(r"to be filled|default string|system product|not specified", name, re.I):
        return maker if maker and "filled" not in maker.lower() else ""
    return name if name.lower().startswith(maker.lower()) else f"{maker} {name}".strip()


def uptime() -> float:
    try:
        return float(first_line("/proc/uptime").split()[0])
    except (ValueError, IndexError):
        return 0


class Device(Part):
    """"About this PC"."""

    def empty(self) -> dict:
        return {"ready": False, "host": socket.gethostname(), "model": "", "edition": "", "build": "", "facts": [], "text": ""}

    def read(self) -> dict:
        from novaos.common.i18n import number
        from novaos.updates.main import novaos_build

        s, rel, build = sysinfo.summary(), sysinfo.os_release(), novaos_build()
        minutes = int(uptime() / 60)
        boot = sysinfo.boot_time().get("total", 0)
        facts = [(_("Processor"), s["cpu"]), (_("Memory"), s["memory"]), (_("Graphics"), s["gpu"]), (_("Disk"), _("{free} free of {total}").format(
                     free=s["disk"].split(" / ")[0], total=s["disk"].split(" / ")[1])),
                 (_("Kernel"), s["kernel"]), (_("Desktop"), f"{s['desktop']} ({s['session']})"),
                 (_("Last start"), _("{s} seconds").format(s=number(boot, 0)) if boot else "–"),
                 (_("On since"), _("{h} h {m} min").format(h=minutes // 60, m=minutes % 60))]
        host = output("hostnamectl", "hostname").strip() or s["hostname"]
        name = rel.get("PRETTY_NAME", "NovaOS")
        text = "\n".join([f"{name}, {build}", model(), *(f"{a}: {b}" for a, b in facts)])
        return {"host": output("hostnamectl", "--pretty", "hostname").strip() or host, "model": model(), "edition": name, "build": build,
                "facts": [{"title": a, "text": b} for a, b in facts], "text": text}

    @pyqtSlot(str)
    def setHost(self, name: str) -> None:  # noqa: N802
        """Any name; for the network it gets letters, digits and hyphens."""
        name = " ".join(name.split())[:60]
        if name:
            self.do("host", lambda: output("hostnamectl", "hostname", name, check=True, timeout=120))


# ------------------------------------------------------------------ disks
KINDS = [("DOWNLOAD", _("Downloads"), "#2f7bf6"), ("PICTURES", _("Pictures"), "#e5488f"), ("VIDEOS", _("Videos"), "#8b5cf6"),
         ("MUSIC", _("Music"), "#ee7b22"), ("DOCUMENTS", _("Documents"), "#0f9ca6")]


def user_folder(kind: str, home: str | None = None) -> str:
    home = home or os.path.expanduser("~")
    try:
        with open(os.path.join(home, ".config/user-dirs.dirs"), encoding="utf-8") as fh:
            m = re.search(rf'^XDG_{kind}_DIR="(.*)"', fh.read(), re.M)
            if m:
                return m[1].replace("$HOME", home)
    except OSError:
        pass
    return ""


def weigh(path: str, seconds: float = 20) -> int:
    """The size of a folder; for very large ones what was counted in that time."""
    total, end = 0, time.monotonic() + seconds
    for folder, dirs, files in os.walk(path, onerror=lambda e: None):
        for f in files:
            try:
                total += os.lstat(os.path.join(folder, f)).st_blocks * 512
            except OSError:
                pass
        if time.monotonic() > end:
            break
    return total


def empty_folder(path: str) -> None:
    """Remove what is inside, not the folder."""
    if not os.path.isdir(path) or os.path.islink(path):
        return
    for name in os.listdir(path):
        full = os.path.join(path, name)
        if os.path.isdir(full) and not os.path.islink(full):
            shutil.rmtree(full, ignore_errors=True)
        else:
            try:
                os.unlink(full)
            except OSError:
                pass


class Storage(Part):
    def empty(self) -> dict:
        return {"ready": False, "disks": [], "kinds": [], "weighed": False, "trash": "", "trashSize": 0, "thumbs": "", "thumbsSize": 0}

    @staticmethod
    def _data_home() -> str:
        return os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")

    def read(self) -> dict:
        import psutil

        disks, seen = [], set()
        for p in psutil.disk_partitions():
            if p.device in seen or not p.mountpoint.startswith(("/media", "/run/media", "/mnt", "/home")) and p.mountpoint != "/":
                continue
            seen.add(p.device)
            try:
                u = shutil.disk_usage(p.mountpoint)
            except OSError:
                continue
            disks.append({"name": _("NovaOS disk") if p.mountpoint == "/" else os.path.basename(p.mountpoint) or p.mountpoint,
                          "path": p.mountpoint, "share": (u.total - u.free) / u.total if u.total else 0,
                          "text": _("{free} free of {total}").format(free=human_size(u.free), total=human_size(u.total)),
                          "used": u.total - u.free, "total": u.total, "full": u.free < u.total * 0.08})
        if not any(d["path"] == "/" for d in disks):   # e.g. on btrfs or in a live system
            total, free = sysinfo.disk_root()
            disks.insert(0, {"name": _("NovaOS disk"), "path": "/", "share": (total - free) / total if total else 0, "used": total - free,
                             "text": _("{free} free of {total}").format(free=human_size(free), total=human_size(total)), "total": total,
                             "full": free < total * 0.08})
        if not self._data["weighed"]:
            self._came.emit({**self._data, "disks": disks})   # the rest takes a moment
        kinds, home = [], os.path.expanduser("~")
        for key, title, colour in KINDS:
            folder = user_folder(key)
            size = weigh(folder, 6) if folder and folder.rstrip("/") != home and os.path.isdir(folder) else 0
            kinds.append({"title": title, "color": colour, "size": size, "text": human_size(size), "path": folder})
        flat = weigh("/var/lib/flatpak", 6) + weigh(os.path.join(self._data_home(), "flatpak"), 4)
        kinds.insert(0, {"title": _("Apps from the store"), "color": "#2fbf71", "size": flat, "text": human_size(flat), "path": ""})
        used = next((d["used"] for d in disks if d["path"] == "/"), 0)
        rest = max(0, used - sum(k["size"] for k in kinds))
        kinds.append({"title": _("System and other files"), "color": "#64748b", "size": rest, "text": human_size(rest), "path": ""})
        trash, thumbs = weigh(os.path.join(self._data_home(), "Trash/files"), 5), weigh(os.path.expanduser("~/.cache/thumbnails"), 5)
        return {"disks": disks, "kinds": kinds, "weighed": True, "trash": human_size(trash), "trashSize": trash,
                "thumbs": human_size(thumbs), "thumbsSize": thumbs}

    @pyqtSlot()
    def emptyTrash(self) -> None:  # noqa: N802
        def job() -> None:
            for part in ("files", "info", "expunged"):
                empty_folder(os.path.join(self._data_home(), "Trash", part))
        self.do("trash", job)

    @pyqtSlot()
    def clearThumbs(self) -> None:  # noqa: N802
        self.do("thumbs", lambda: empty_folder(os.path.expanduser("~/.cache/thumbnails")))


# ------------------------------------------------------------------ lock, traces
class Privacy(Part):
    HISTORY = ("kactivitymanagerd-pluginsrc", "Plugin-org.kde.ActivityManager.Resources.Scoring")

    def empty(self) -> dict:
        return {"ready": False, "lock": 10, "lockWake": True, "grace": 10, "firewall": "", "history": True, "index": True, "location": False}

    def read(self) -> dict:
        lock = kde.Conf("kscreenlockerrc")
        fire = kde.parse("\n".join(["[a]", *self._lines("/etc/ufw/ufw.conf")])).get(("a",), {}).get("ENABLED", "")
        return {"lock": int(lock.num("Daemon", "Timeout", 5)) if lock.yes("Daemon", "Autolock", True) else 0,
                "lockWake": lock.yes("Daemon", "LockOnResume", True), "grace": int(lock.num("Daemon", "LockGrace", 5)),
                "firewall": fire, "history": kde.Conf(self.HISTORY[0]).get(self.HISTORY[1], "what-to-remember", "0") != "2",
                "index": kde.Conf("baloofilerc").yes("Basic Settings", "Indexing-Enabled", True)}

    @staticmethod
    def _lines(path: str) -> list[str]:
        try:
            with open(path, encoding="utf-8") as fh:
                return fh.read().splitlines()
        except OSError:
            return []

    def _change(self, name: str, **values) -> None:
        def job() -> None:
            for key, value in values.items():
                kde.write("kscreenlockerrc", "Daemon", key, value)
            kde.call("org.freedesktop.ScreenSaver", "/ScreenSaver", "org.kde.screensaver.configure")
        self.do(name, job)

    @pyqtSlot(int)
    def setLock(self, minutes: int) -> None:  # noqa: N802
        self._change("lock", **({"Autolock": True, "Timeout": minutes} if minutes else {"Autolock": False}))

    @pyqtSlot(bool)
    def setLockWake(self, on: bool) -> None:  # noqa: N802
        self._change("wake", LockOnResume=on)

    @pyqtSlot(bool)
    def setHistory(self, on: bool) -> None:  # noqa: N802
        self.do("history", lambda: kde.write(*self.HISTORY, "what-to-remember", 0 if on else 2))

    @pyqtSlot()
    def clearHistory(self) -> None:  # noqa: N802
        def job() -> None:
            kde.call("org.kde.ActivityManager", "/ActivityManager/Resources/Scoring",
                     "org.kde.ActivityManager.ResourcesScoring.DeleteRecentStats", "sis", ":any", 0, "")
            base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
            empty_folder(os.path.join(base, "RecentDocuments"))
            try:
                os.unlink(os.path.join(base, "recently-used.xbel"))
            except OSError:
                pass
        self.do("clear", job)

    @pyqtSlot(bool)
    def setIndex(self, on: bool) -> None:  # noqa: N802
        self.do("index", lambda: quiet("balooctl6", "enable" if on else "disable"))


# ------------------------------------------------------------------ mouse, touchpad, help with using it
POINTERS = "org.kde.KWin.InputDevice"


def pointer(values: dict) -> dict | None:
    """One device of KWin -> what can be set; None: not a mouse or touchpad people use."""
    if not (values.get("pointer") or values.get("touchpad")) or not values.get("enabled", True):
        return None
    pad = bool(values.get("touchpad"))
    return {"id": values.get("sysName", ""), "name": values.get("name", ""), "touchpad": pad,
            "speed": round((values.get("pointerAcceleration", 0) + 1) * 50), "natural": bool(values.get("naturalScroll")),
            "canNatural": bool(values.get("supportsNaturalScroll")), "left": bool(values.get("leftHanded")),
            "canLeft": bool(values.get("supportsLeftHanded")), "tap": bool(values.get("tapToClick")),
            "canTap": pad and (values.get("tapFingerCount") or 0) > 0, "even": bool(values.get("pointerAccelerationProfileFlat"))}


class Pointer(Part):
    def empty(self) -> dict:
        return {"ready": False, "devices": [], "shake": True, "size": 24, "double": 400, "wayland": True}

    def read(self) -> dict:
        names = kde.values("org.kde.KWin", "/org/kde/KWin/InputDevice", POINTERS + "Manager").get("devicesSysNames") or []
        found = [pointer({"sysName": n, **kde.values("org.kde.KWin", f"/org/kde/KWin/InputDevice/{n}", POINTERS)}) for n in names]
        mouse = kde.Conf("kcminputrc")
        return {"devices": [d for d in found if d], "shake": kde.Conf("kwinrc").yes("Plugins", "shakecursorEnabled", True),
                "size": int(mouse.num("Mouse", "cursorSize", 24)), "wayland": os.environ.get("XDG_SESSION_TYPE") == "wayland",
                "double": int(kde.Conf("kdeglobals").num("KDE", "DoubleClickInterval", 400))}

    @pyqtSlot(str, str, "QVariant")
    def set(self, ident: str, what: str, value) -> None:
        name, kind = {"speed": ("pointerAcceleration", "d"), "natural": ("naturalScroll", "b"), "left": ("leftHanded", "b"),
                      "tap": ("tapToClick", "b")}[what]
        value = f"{value / 50 - 1:.2f}" if what == "speed" else bool(value)
        self.do(ident + what, lambda: kde.put("org.kde.KWin", f"/org/kde/KWin/InputDevice/{ident}", POINTERS, name, kind, value))

    @pyqtSlot(bool)
    def setShake(self, on: bool) -> None:  # noqa: N802
        def job() -> None:
            kde.write("kwinrc", "Plugins", "shakecursorEnabled", on)
            kde.call("org.kde.KWin", "/Effects", "org.kde.kwin.Effects." + ("loadEffect" if on else "unloadEffect"), "s", "shakecursor")
        self.do("shake", job)

    @pyqtSlot(int)
    def setSize(self, size: int) -> None:  # noqa: N802
        def job() -> None:
            kde.write("kcminputrc", "Mouse", "cursorSize", size)
            kde.tell(kde.CURSOR)
        self.do("size", job)


class Access(Part):
    """Larger letters, less movement."""

    FONTS = {"font": 10, "menuFont": 10, "toolBarFont": 10, "smallestReadableFont": 8, "fixed": 10}
    STEPS = (100, 110, 125, 150)

    def empty(self) -> dict:
        return {"ready": False, "text": 100, "calm": False, "sticky": False}

    def read(self) -> dict:
        conf = kde.Conf("kdeglobals")
        size = conf.get("General", "font", "Inter,10").split(",")
        try:
            percent = round(float(size[1]) * 10)
        except (IndexError, ValueError):
            percent = 100
        return {"text": min(self.STEPS, key=lambda s: abs(s - percent)), "calm": conf.num("KDE", "AnimationDurationFactor", 1) == 0,
                "sticky": kde.Conf("kaccessrc").yes("Keyboard", "StickyKeys", False)}

    @pyqtSlot(int)
    def setText(self, percent: int) -> None:  # noqa: N802
        def job() -> None:
            conf = kde.Conf("kdeglobals")
            for key, normal in self.FONTS.items():
                old = conf.get("General", key, ("Hack" if key == "fixed" else "Inter") + f",{normal},-1,5,400,0,0,0,0,0,0,0,0,0,0,1").split(",")
                kde.write("kdeglobals", "General", key, ",".join([old[0], f"{normal * percent / 100:g}", *old[2:]]))
            kde.tell(kde.FONT)
        self.do("text", job)

    @pyqtSlot(bool)
    def setCalm(self, on: bool) -> None:  # noqa: N802
        self.do("calm", lambda: kde.write("kdeglobals", "KDE", "AnimationDurationFactor", 0 if on else None))


# ------------------------------------------------------------------ messages
class Messages(Part):
    PLACES = ("BottomRight", "TopRight", "BottomCenter", "TopCenter", "BottomLeft", "TopLeft")

    def empty(self) -> dict:
        return {"ready": False, "quiet": False, "seconds": 5, "place": "BottomRight", "previews": True}

    def read(self) -> dict:
        conf = kde.Conf("plasmanotifyrc")
        until = [int(n) for n in re.findall(r"\d+", conf.get("DoNotDisturb", "Until"))[:6]]
        return {"quiet": len(until) >= 3 and tuple(until) > tuple(time.localtime()[:6]), "seconds": round(conf.num("Notifications", "PopupTimeout", 5000) / 1000),
                "place": conf.get("Notifications", "PopupPosition", "BottomRight")}

    @pyqtSlot(bool)
    def setQuiet(self, on: bool) -> None:  # noqa: N802
        self.do("quiet", lambda: kde.write("plasmanotifyrc", "DoNotDisturb", "Until", f"{time.localtime().tm_year + 1},1,1,0,0,0" if on else None))

    @pyqtSlot(int)
    def setSeconds(self, seconds: int) -> None:  # noqa: N802
        self.do("seconds", lambda: kde.write("plasmanotifyrc", "Notifications", "PopupTimeout", seconds * 1000))

    @pyqtSlot(str)
    def setPlace(self, place: str) -> None:  # noqa: N802
        if place not in self.PLACES:
            raise Failed(place)
        self.do("place", lambda: kde.write("plasmanotifyrc", "Notifications", "PopupPosition", place))
