"""Battery, energy mode and when the computer rests."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSlot

from novaos.common.i18n import _, number
from novaos.kit import Part, output
from novaos.settings import kde

UPOWER, BATTERY = "org.freedesktop.UPower", "org.freedesktop.UPower.Device"
PROFILES = "net.hadess.PowerProfiles"
SCREEN_OFF = {"AC": 600, "Battery": 300}     # powerdevil's own defaults (powerdevilsettingsdefaults.cpp)
SLEEP = {"AC": 900, "Battery": 600}
STATES = {1: "charging", 2: "discharging", 4: "full", 5: "charging", 6: "discharging"}


def duration(seconds: float) -> str:
    minutes = round(seconds / 60)
    if minutes < 60:
        return _("{n} min").format(n=minutes)
    return _("{h} h {m} min").format(h=minutes // 60, m=minutes % 60)


def battery(values: dict, cells: list[dict]) -> dict:
    """UPower's combined battery and the real ones -> what the page shows."""
    if not values.get("IsPresent") or values.get("Type") != 2:
        return {"there": False}
    state = STATES.get(values.get("State"), "")
    left = values.get("TimeToEmpty" if state == "discharging" else "TimeToFull") or 0
    percent = round(values.get("Percentage", 0))
    text = {"full": _("Fully charged"), "charging": _("Charging"), "discharging": _("On battery")}.get(state, _("Connected to power"))
    if left > 60 and state == "discharging":
        text = _("About {time} left").format(time=duration(left))
    elif left > 60 and state == "charging":
        text = _("Full in about {time}").format(time=duration(left))
    health = [c["EnergyFull"] / c["EnergyFullDesign"] for c in cells if c.get("EnergyFullDesign") and c.get("EnergyFull")]
    return {"there": True, "percent": percent, "state": state, "text": text,
            "watts": number(values.get("EnergyRate") or 0, 1) if (values.get("EnergyRate") or 0) > 0.05 else "",
            "health": round(100 * min(1.0, sum(health) / len(health))) if health else 0,
            "cycles": max((c.get("ChargeCycles") or 0 for c in cells), default=0)}


def minutes(sec: float, on: bool) -> int:
    return round(sec / 60) if on else 0


class Power(Part):
    def empty(self) -> dict:
        return {"ready": False, "battery": {"there": False}, "profiles": [], "profile": "", "screenAC": 10, "sleepAC": 15,
                "screenBattery": 5, "sleepBattery": 10, "lid": False, "lidAction": 1, "button": 16, "canSleep": True}

    def read(self) -> dict:
        names = kde.call(UPOWER, "/org/freedesktop/UPower", UPOWER + ".EnumerateDevices", user=False) or []
        cells = [v for v in (kde.values(UPOWER, n, BATTERY, user=False) for n in names)
                 if v.get("Type") == 2 and v.get("PowerSupply", True)]
        modes = kde.values(PROFILES, "/net/hadess/PowerProfiles", PROFILES, user=False)
        conf = kde.Conf("powerdevilrc")
        can = kde.call("org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager.CanSuspend", user=False)
        sleep = can not in ("na", "no")
        out = {
            "battery": battery(kde.values(UPOWER, "/org/freedesktop/UPower/devices/DisplayDevice", BATTERY, user=False), cells),
            "profiles": [p["Profile"] for p in modes.get("Profiles") or [] if "Profile" in p], "profile": modes.get("ActiveProfile", ""),
            "lid": bool(kde.values(UPOWER, "/org/freedesktop/UPower", UPOWER, user=False).get("LidIsPresent")), "canSleep": sleep,
            "lidAction": int(conf.num(("AC", "SuspendAndShutdown"), "LidAction", 1 if sleep else 64)),
            "button": int(conf.num(("AC", "SuspendAndShutdown"), "PowerButtonAction", 16)),
        }
        for kind in ("AC", "Battery"):
            show, rest = (kind, "Display"), (kind, "SuspendAndShutdown")
            out["screen" + kind] = minutes(conf.num(show, "TurnOffDisplayIdleTimeoutSec", SCREEN_OFF[kind]),
                                           conf.yes(show, "TurnOffDisplayWhenIdle", True))
            out["sleep" + kind] = minutes(conf.num(rest, "AutoSuspendIdleTimeoutSec", SLEEP[kind]),
                                          sleep and conf.num(rest, "AutoSuspendAction", 1) != 0)
        return out

    def _store(self, name: str, changes: list[tuple]) -> None:
        def job() -> None:
            for group, key, value in changes:
                kde.write("powerdevilrc", group, key, value)
            for method in ("reparseConfiguration", "refreshStatus"):
                kde.call("org.kde.Solid.PowerManagement", "/org/kde/Solid/PowerManagement", "org.kde.Solid.PowerManagement." + method)
        self.do(name, job)

    @pyqtSlot(str, int)
    def setScreenOff(self, kind: str, minutes_: int) -> None:  # noqa: N802
        changes = [((kind, "Display"), "TurnOffDisplayWhenIdle", minutes_ > 0)]
        if minutes_ > 0:
            changes.append(((kind, "Display"), "TurnOffDisplayIdleTimeoutSec", minutes_ * 60))
        self._store("off" + kind, changes)

    @pyqtSlot(str, int)
    def setSleep(self, kind: str, minutes_: int) -> None:  # noqa: N802
        changes = [((kind, "SuspendAndShutdown"), "AutoSuspendAction", 1 if minutes_ > 0 else 0)]
        if minutes_ > 0:
            changes.append(((kind, "SuspendAndShutdown"), "AutoSuspendIdleTimeoutSec", minutes_ * 60))
        self._store("sleep" + kind, changes)

    @pyqtSlot(int)
    def setLid(self, action: int) -> None:  # noqa: N802
        self._store("lid", [((k, "SuspendAndShutdown"), "LidAction", action) for k in ("AC", "Battery", "LowBattery")])

    @pyqtSlot(int)
    def setButton(self, action: int) -> None:  # noqa: N802
        self._store("button", [((k, "SuspendAndShutdown"), "PowerButtonAction", action) for k in ("AC", "Battery", "LowBattery")])

    @pyqtSlot(str)
    def setProfile(self, name: str) -> None:  # noqa: N802
        self.do("profile", lambda: output("busctl", "--system", "set-property", PROFILES, "/net/hadess/PowerProfiles", PROFILES,
                                          "ActiveProfile", "s", name, check=True))
