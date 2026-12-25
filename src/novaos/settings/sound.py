"""Loudspeakers, microphones and the volume of each app (PipeWire, through pactl)."""

from __future__ import annotations

import json
import os

from PyQt6.QtCore import pyqtSlot

from novaos.common.i18n import _
from novaos.kit import Part, output

LEVEL = "@DEFAULT_SINK@"
MIC = "@DEFAULT_SOURCE@"
TEST = [f"/usr/share/sounds/freedesktop/stereo/audio-channel-front-{side}.oga" for side in ("left", "right")]


def percent(entry: dict) -> int:
    found = [int(v.get("value_percent", "0%").rstrip("%")) for v in (entry.get("volume") or {}).values()]
    return max(found, default=0)


def sign(entry: dict) -> str:
    props = entry.get("properties") or {}
    text = " ".join(str(props.get(k, "")) for k in ("device.form_factor", "device.icon_name", "node.name")).lower()
    port = next((p for p in entry.get("ports") or [] if p.get("name") == entry.get("active_port")), {})
    text += " " + str(port.get("type", "")).lower() + " " + entry.get("description", "").lower()
    for words, icon in ((("headset", "bluez"), "audio-headset-symbolic"), (("headphone", "kopfh"), "audio-headphones-symbolic"),
                        (("hdmi", "displayport", "monitor", "tv"), "monitor-symbolic")):
        if any(w in text for w in words):
            return icon
    return "audio-speakers-symbolic"


def name(entry: dict) -> str:
    port = next((p for p in entry.get("ports") or [] if p.get("name") == entry.get("active_port")), None)
    text = entry.get("description") or entry.get("name", "")
    return f"{port['description']} – {text}" if port and port.get("description") and len(entry["ports"]) > 1 else text


def devices(entries: list[dict], default: str, icon: str | None = None) -> list[dict]:
    return [{"value": e["name"], "text": name(e), "icon": icon or sign(e), "volume": percent(e), "mute": bool(e.get("mute")),
             "on": e["name"] == default} for e in entries
            if (e.get("properties") or {}).get("device.class") != "monitor" and not e["name"].endswith(".monitor")]


def apps(inputs: list[dict]) -> list[dict]:
    out = []
    for e in inputs:
        props = e.get("properties") or {}
        title = props.get("application.name") or props.get("node.name") or props.get("media.name") or "?"
        if props.get("media.role") == "event" or e.get("corked") and not props.get("application.name"):
            continue
        out.append({"id": e["index"], "name": title, "volume": percent(e), "mute": bool(e.get("mute")),
                    "icon": props.get("application.icon_name") or props.get("application.process.binary") or "audio-card"})
    return out


def _json(*args: str):
    try:
        return json.loads(output("pactl", "-f", "json", *args, timeout=6) or "[]")
    except ValueError:
        return []


class Sound(Part):
    def empty(self) -> dict:
        return {"ready": False, "works": False, "outputs": [], "inputs": [], "apps": [], "volume": 0, "mute": False, "micVolume": 0,
                "micMute": False, "output": "", "input": ""}

    def read(self) -> dict:
        info = _json("info") or {}
        out = devices(_json("list", "sinks"), info.get("default_sink_name", ""))
        mics = devices(_json("list", "sources"), info.get("default_source_name", ""), "audio-input-microphone-symbolic")
        now, mic = next((d for d in out if d["on"]), None), next((d for d in mics if d["on"]), None)
        return {"works": bool(info), "outputs": out, "inputs": mics, "apps": apps(_json("list", "sink-inputs")),
                "output": now["value"] if now else "", "volume": now["volume"] if now else 0, "mute": bool(now and now["mute"]),
                "input": mic["value"] if mic else "", "micVolume": mic["volume"] if mic else 0,
                "micMute": bool(mic and mic["mute"])}

    def _set(self, key: str, *args: str) -> None:
        self.do(key, lambda: output("pactl", *args, check=True))

    @pyqtSlot(str)
    def setOutput(self, value: str) -> None:  # noqa: N802
        self._set("output", "set-default-sink", value)

    @pyqtSlot(str)
    def setInput(self, value: str) -> None:  # noqa: N802
        self._set("input", "set-default-source", value)

    @pyqtSlot(int)
    def setVolume(self, value: int) -> None:  # noqa: N802
        self._set("volume", "set-sink-volume", LEVEL, f"{max(0, min(100, value))}%")

    @pyqtSlot(bool)
    def setMute(self, on: bool) -> None:  # noqa: N802
        self._set("mute", "set-sink-mute", LEVEL, str(int(on)))

    @pyqtSlot(int)
    def setMicVolume(self, value: int) -> None:  # noqa: N802
        self._set("mic", "set-source-volume", MIC, f"{max(0, min(100, value))}%")

    @pyqtSlot(bool)
    def setMicMute(self, on: bool) -> None:  # noqa: N802
        self._set("micmute", "set-source-mute", MIC, str(int(on)))

    @pyqtSlot(int, int)
    def setAppVolume(self, index: int, value: int) -> None:  # noqa: N802
        self._set(f"app{index}", "set-sink-input-volume", str(index), f"{max(0, min(100, value))}%")

    @pyqtSlot(int, bool)
    def setAppMute(self, index: int, on: bool) -> None:  # noqa: N802
        self._set(f"appmute{index}", "set-sink-input-mute", str(index), str(int(on)))

    @pyqtSlot()
    def test(self) -> None:
        def play() -> None:
            files = [f for f in TEST if os.path.exists(f)]
            if not files:
                self.failed.emit(_("There is no test sound on this computer."))
            for f in files:
                output("paplay", f, timeout=10)
        self.do("test", play)
