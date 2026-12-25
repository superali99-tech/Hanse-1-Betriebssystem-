"""Bluetooth devices (BlueZ). The questions for a code come from the desktop, as always."""

from __future__ import annotations

import subprocess

from PyQt6.QtCore import QTimer, pyqtSlot

from novaos.common.i18n import _
from novaos.kit import Part, beside
from novaos.settings import kde

BLUEZ = "org.bluez"
ICONS = (("headset", "audio-headset-symbolic"), ("headphones", "audio-headphones-symbolic"), ("audio", "audio-speakers-symbolic"),
         ("mouse", "input-mouse-symbolic"), ("keyboard", "input-keyboard-symbolic"), ("gaming", "applications-games-symbolic"),
         ("phone", "smartphone-symbolic"), ("computer", "computer-symbolic"), ("camera", "camera-photo-symbolic"),
         ("printer", "printer-symbolic"))


def sign(icon: str) -> str:
    return next((name for word, name in ICONS if word in icon), "network-bluetooth-symbolic")


def parse(objects: dict) -> dict:
    """BlueZ's objects -> adapter and devices; the connected ones first."""
    adapter = next(((path, v["org.bluez.Adapter1"]) for path, v in sorted(objects.items()) if "org.bluez.Adapter1" in v), None)
    if adapter is None:
        return {"there": False, "on": False, "adapter": "", "name": "", "mine": [], "near": []}
    path, values = adapter
    mine, near = [], []
    for where, faces in objects.items():
        d = faces.get("org.bluez.Device1")
        if not d or d.get("Adapter", path) != path:
            continue
        entry = {"id": where, "name": d.get("Alias") or d.get("Name") or d.get("Address", ""), "icon": sign(d.get("Icon", "")),
                 "on": bool(d.get("Connected")), "battery": (faces.get("org.bluez.Battery1") or {}).get("Percentage", -1)}
        if d.get("Paired") or d.get("Trusted"):
            mine.append(entry)
        elif d.get("Name") and d.get("RSSI") is not None:   # without a name nobody knows what it is
            near.append({**entry, "strength": d["RSSI"]})
    mine.sort(key=lambda e: (not e["on"], e["name"].lower()))
    near.sort(key=lambda e: -e["strength"])
    return {"there": True, "on": bool(values.get("Powered")), "adapter": path, "name": values.get("Alias", ""), "mine": mine, "near": near}


class Bluetooth(Part):
    def __init__(self):
        super().__init__()
        self._search: subprocess.Popen | None = None
        self._beat = QTimer(self)
        self._beat.setInterval(2000)
        self._beat.timeout.connect(self._look)

    def empty(self) -> dict:
        return {"ready": False, "there": True, "on": False, "adapter": "", "name": "", "mine": [], "near": [], "busy": "", "searching": False}

    def read(self) -> dict:
        found = kde.call(BLUEZ, "/", "org.freedesktop.DBus.ObjectManager.GetManagedObjects", user=False)
        return {**parse(found if isinstance(found, dict) else {}), "busy": self._data["busy"], "searching": self._data["searching"]}

    @pyqtSlot(bool)
    def setOn(self, on: bool) -> None:  # noqa: N802
        path = self._data["adapter"]
        if path:
            self.show(on=on)
            self.do("power", lambda: kde.put(BLUEZ, path, "org.bluez.Adapter1", "Powered", "b", on, user=False))

    # -------------------------------------------------- look for devices
    @pyqtSlot(bool)
    def search(self, on: bool) -> None:
        if on and self._search is None and self._data["on"]:
            try:   # the search lasts as long as the program that asked for it
                self._search = subprocess.Popen(["bluetoothctl", "--timeout", "60", "scan", "on"], stdin=subprocess.DEVNULL,
                                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError:
                return
            self.show(searching=True)
            self._beat.start()
        elif not on and self._search is not None:
            self._search.terminate()
            self._ended()

    def _look(self) -> None:
        if self._search is not None and self._search.poll() is not None:
            self._ended()
        self.refresh()

    def _ended(self) -> None:
        self._search = None
        self._beat.stop()
        self.show(searching=False)

    # ----------------------------------------------------------- a device
    def _device(self, ident: str, words: str, *methods: str) -> None:
        name = next((d["name"] for d in self._data["mine"] + self._data["near"] if d["id"] == ident), "")
        if self._data["busy"]:
            return
        self.show(busy=ident)

        def job() -> str:
            for method in methods:
                if method == "Trust":
                    kde.put(BLUEZ, ident, "org.bluez.Device1", "Trusted", "b", True, user=False)
                else:
                    kde.call(BLUEZ, ident, "org.bluez.Device1." + method, user=False, check=True, timeout=60)
            return "ok"

        def done(result) -> None:
            self.show(busy="")
            if result is None:
                self.failed.emit(words.format(name=name))
            self.refresh()
        beside(job, done)

    @pyqtSlot(str)
    def connectTo(self, ident: str) -> None:  # noqa: N802
        self._device(ident, _("“{name}” does not answer. Is it switched on and near?"), "Connect")

    @pyqtSlot(str)
    def leave(self, ident: str) -> None:
        self._device(ident, _("“{name}” could not be disconnected."), "Disconnect")

    @pyqtSlot(str)
    def pair(self, ident: str) -> None:
        self._device(ident, _("“{name}” could not be paired. Put it into pairing mode and try again."), "Pair", "Trust", "Connect")

    @pyqtSlot(str)
    def forget(self, ident: str) -> None:
        path = self._data["adapter"]
        self.do("forget" + ident, lambda: kde.call(BLUEZ, path, "org.bluez.Adapter1.RemoveDevice", "o", ident, user=False, check=True))
