"""Screens: size, sharpness, scale, position, brightness and warm colours in the evening."""

from __future__ import annotations

import json

from PyQt6.QtCore import pyqtSignal, pyqtSlot

from novaos.common.i18n import _, number
from novaos.kit import Failed, Part, output
from novaos.settings import kde

TURN = {1: "none", 2: "left", 4: "inverted", 8: "right"}
KEEP_SECONDS = 15
BRIGHT, BRIGHT_PATH = "org.kde.ScreenBrightness", "/org/kde/ScreenBrightness"


def title(out: dict) -> str:
    if out["name"].upper().startswith(("EDP", "LVDS", "DSI")):
        return _("Built-in screen")
    return out["name"]


def screens(text: str) -> list[dict]:
    """``kscreen-doctor -j`` -> what the page shows."""
    try:
        data = json.loads(text)
    except ValueError:
        return []
    scalable = bool(data.get("features", 0) & 4)
    found = []
    for out in data.get("outputs", []):
        if not out.get("connected"):
            continue
        modes = [(m["size"]["width"], m["size"]["height"], round(m.get("refreshRate") or 60, 2), m["id"]) for m in out.get("modes", [])]
        now = next((m for m in modes if m[3] == out.get("currentModeId")), None)
        best = out.get("preferredModes") or []
        sizes: dict[tuple[int, int], tuple] = {}
        for m in sorted(modes, key=lambda m: (-m[0] * m[1], -m[2])):
            sizes.setdefault(m[:2], m)
        rates = sorted((m for m in modes if now and m[:2] == now[:2]), key=lambda m: -m[2])
        shown = {}
        for m in rates:
            shown.setdefault(round(m[2]), m)
        found.append({
            "id": str(out["id"]), "name": out["name"], "title": title(out), "on": bool(out.get("enabled")), "first": out.get("priority") == 1,
            "mode": now[3] if now else "", "width": now[0] if now else 0, "height": now[1] if now else 0,
            "sizes": [{"value": m[3], "text": f"{m[0]} × {m[1]}" + (" (" + _("recommended") + ")" if m[3] in best else "")}
                      for m in sizes.values()],
            "size": sizes[now[:2]][3] if now else "",
            "rates": [{"value": m[3], "text": f"{hz} Hz"} for hz, m in shown.items()],
            "rate": shown[round(now[2])][3] if now else "",
            "scale": round(out.get("scale", 1) * 100), "scalable": scalable, "turn": TURN.get(out.get("rotation"), "none"),
            "x": out.get("pos", {}).get("x", 0), "y": out.get("pos", {}).get("y", 0),
        })
    return found


def scales(width: int) -> list[dict]:
    steps = [100, 125, 150, 175, 200] + ([225, 250, 300] if width >= 2560 else [])
    return [{"value": s, "text": f"{s} %"} for s in steps]


def clock(text: str) -> str:
    """"1800" -> "18:00"."""
    text = text.zfill(4)
    return f"{text[:2]}:{text[2:]}"


class Display(Part):
    asked = pyqtSignal(int)   # "keep it?" - seconds until it goes back by itself

    def empty(self) -> dict:
        return {"ready": False, "screens": [], "bright": [], "night": False, "nightMode": "Times", "warm": 4500, "from": "18:00",
                "to": "06:00", "x11": False}

    def read(self) -> dict:
        found = screens(output("kscreen-doctor", "-j", timeout=8))
        for s in found:
            s["scales"] = scales(s["width"])
            if not any(c["value"] == s["scale"] for c in s["scales"]):
                s["scales"].append({"value": s["scale"], "text": f"{s['scale']} %"})
        conf = kde.Conf("kwinrc")
        return {"screens": found, "bright": self._bright(), "night": conf.yes("NightColor", "Active", False),
                "nightMode": conf.get("NightColor", "Mode", "Automatic"), "warm": int(conf.num("NightColor", "NightTemperature", 4500)),
                "from": clock(conf.get("NightColor", "EveningBeginFixed", "1800")),
                "to": clock(conf.get("NightColor", "MorningBeginFixed", "0600"))}

    @staticmethod
    def _bright() -> list[dict]:
        names = kde.values(BRIGHT, BRIGHT_PATH, BRIGHT).get("DisplaysDBusNames") or []
        out = []
        for n in names:
            v = kde.values(BRIGHT, f"{BRIGHT_PATH}/{n}", BRIGHT + ".Display")
            if v.get("MaxBrightness"):
                out.append({"id": n, "name": v.get("Label") or _("Screen"), "value": round(100 * v["Brightness"] / v["MaxBrightness"]),
                            "max": v["MaxBrightness"]})
        return out

    # ---------------------------------------------------------- a screen
    def _change(self, ident: str, *what: str) -> None:
        old = next((s for s in self._data["screens"] if s["id"] == ident), None)
        if old is None:
            return
        self._before = [f"output.{ident}.{w}" for w in (
            f"mode.{old['mode']}", *([f"scale.{old['scale'] / 100:g}"] if old["scalable"] else []), f"rotation.{old['turn']}",
            "enable" if old["on"] else "disable") if not w.endswith(".")]

        def job() -> None:
            said = output("kscreen-doctor", *[f"output.{ident}.{w}" for w in what], timeout=15)
            if "error" in said.lower() or "failed" in said.lower():
                raise Failed(_("The screen did not take this setting."))
        self.do("screen", job)
        self.asked.emit(KEEP_SECONDS)

    @pyqtSlot(str, str)
    def setMode(self, ident: str, mode: str) -> None:  # noqa: N802
        self._change(ident, f"mode.{mode}")

    @pyqtSlot(str, int)
    def setScale(self, ident: str, percent: int) -> None:  # noqa: N802
        self._change(ident, f"scale.{percent / 100:g}")

    @pyqtSlot(str, str)
    def setTurn(self, ident: str, turn: str) -> None:  # noqa: N802
        self._change(ident, f"rotation.{turn}")

    @pyqtSlot(str, bool)
    def setOn(self, ident: str, on: bool) -> None:  # noqa: N802
        if not on and sum(s["on"] for s in self._data["screens"]) < 2:
            self.failed.emit(_("The only screen has to stay on."))
            return
        self._change(ident, "enable" if on else "disable")

    @pyqtSlot(str)
    def setFirst(self, ident: str) -> None:  # noqa: N802
        self._change(ident, "priority.1")

    @pyqtSlot()
    def back(self) -> None:
        before = getattr(self, "_before", [])
        self.do("screen", lambda: output("kscreen-doctor", *before, timeout=15))

    # -------------------------------------------------- brightness, night
    @pyqtSlot(str, int)
    def setBright(self, ident: str, percent: int) -> None:  # noqa: N802
        top = next((b["max"] for b in self._data["bright"] if b["id"] == ident), 0)
        value = max(round(top * 0.01), round(top * percent / 100))
        self.do("bright" + ident, lambda: kde.call(BRIGHT, f"{BRIGHT_PATH}/{ident}", BRIGHT + ".Display.SetBrightness", "iu", value, 1))

    def _night(self, **values) -> None:
        def job() -> None:
            for key, value in values.items():
                kde.write("kwinrc", "NightColor", key, value)
            kde.kwin_reload()
        self.do("night" + "".join(values), job)

    @pyqtSlot(bool)
    def setNight(self, on: bool) -> None:  # noqa: N802
        """Switched on for the first time: from the evening until the morning, by the clock."""
        mode = kde.Conf("kwinrc").get("NightColor", "Mode", "")
        self._night(**({} if mode or not on else {"Mode": "Times"}), Active=on)

    @pyqtSlot(str)
    def setNightMode(self, mode: str) -> None:  # noqa: N802
        self._night(Mode=mode)

    @pyqtSlot(int)
    def setWarm(self, kelvin: int) -> None:  # noqa: N802
        self._night(NightTemperature=kelvin)

    @pyqtSlot(str, str)
    def setNightTimes(self, start: str, end: str) -> None:  # noqa: N802
        self._night(EveningBeginFixed=start.replace(":", ""), MorningBeginFixed=end.replace(":", ""))


__all__ = ["Display", "screens", "scales", "clock", "number"]
