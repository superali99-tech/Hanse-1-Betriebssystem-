"""WLAN, cable and flight mode (NetworkManager, through nmcli)."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal, pyqtSlot

from novaos.common import wifi
from novaos.common.i18n import _
from novaos.kit import Failed, Part, beside, output


def nmcli(*args: str, timeout: float = 20, check: bool = False) -> str:
    return output("nmcli", *args, timeout=timeout, check=check)


def rows(text: str) -> list[list[str]]:
    return [wifi.split_terse(line) for line in text.splitlines() if line.strip()]


def profiles(text: str) -> list[dict]:
    """``nmcli -t -f NAME,UUID,TYPE,AUTOCONNECT connection show`` -> the networks that are known."""
    return [{"name": r[0], "uuid": r[1], "auto": r[3] == "yes"} for r in rows(text) if len(r) >= 4 and r[2] == "802-11-wireless"]


def links(text: str) -> list[dict]:
    """``nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device``."""
    return [{"device": r[0], "type": r[1], "state": r[2].split(" ")[0], "name": r[3]} for r in rows(text) if len(r) >= 4]


def details(text: str) -> list[dict]:
    """``nmcli -t device show DEVICE`` -> the lines people are asked for."""
    found: dict[str, str] = {}
    for r in rows(text):
        if len(r) >= 2:
            key = r[0].split("[")[0]
            found[key] = found[key] + ", " + ":".join(r[1:]) if key in found else ":".join(r[1:])
    names = (("IP4.ADDRESS", _("IPv4 address")), ("IP4.GATEWAY", _("Router")), ("IP4.DNS", _("DNS server")),
             ("IP6.ADDRESS", _("IPv6 address")), ("GENERAL.HWADDR", _("Hardware address (MAC)")), ("CAPABILITIES.SPEED", _("Speed")))
    return [{"title": title, "text": found[key].split("/")[0] if key == "IP4.ADDRESS" else found[key]}
            for key, title in names if found.get(key) and found[key] not in ("--", "unknown")]


class Network(Part):
    asked = pyqtSignal(str, bool)      # a password is needed for this network; True: the last one was wrong
    connected = pyqtSignal(str)

    def empty(self) -> dict:
        return {"ready": False, "there": True, "wifi": False, "on": False, "networks": [], "known": [], "cable": "", "online": "unknown",
                "name": "", "details": [], "busy": "", "scanning": False}

    def read(self) -> dict:
        devices = links(nmcli("-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device"))
        has = [d for d in devices if d["type"] == "wifi" and d["state"] != "unmanaged"]
        on = nmcli("-t", "radio", "wifi").strip() == "enabled"
        known = profiles(nmcli("-t", "-f", "NAME,UUID,TYPE,AUTOCONNECT", "connection", "show"))
        names = {k["name"] for k in known}
        near = wifi.parse_networks(nmcli("-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list", "--rescan", "no")) \
            if has and on else []
        up = next((d for d in devices if d["state"] == "connected" and d["type"] in ("ethernet", "wifi")), None)
        cable = next((d["name"] for d in devices if d["type"] == "ethernet" and d["state"] == "connected"), "")
        return {"there": wifi.available(), "wifi": bool(has), "on": on, "known": known, "cable": cable,
                "networks": [{"name": n.ssid, "bars": n.bars, "secured": n.secured, "on": n.in_use, "known": n.ssid in names,
                              "company": "802.1X" in n.security} for n in near],
                "online": wifi.connectivity(), "name": next((n.ssid for n in near if n.in_use), ""),
                "details": details(nmcli("-t", "device", "show", up["device"])) if up else [],
                "busy": self._data["busy"], "scanning": self._data["scanning"]}

    @pyqtSlot()
    def scan(self) -> None:
        if self._data["scanning"] or not self._data["on"]:
            return
        self.show(scanning=True)

        def done(_found) -> None:
            self.show(scanning=False)
            self.refresh()
        beside(lambda: nmcli("-t", "-f", "SSID", "device", "wifi", "list", "--rescan", "yes", timeout=30), done)

    @pyqtSlot(bool)
    def setOn(self, on: bool) -> None:  # noqa: N802
        self.show(on=on)
        self.do("radio", lambda: nmcli("radio", "wifi", "on" if on else "off", check=True))

    @pyqtSlot(bool)
    def setFlight(self, on: bool) -> None:  # noqa: N802
        self.show(on=not on)
        self.do("radio", lambda: nmcli("radio", "all", "off" if on else "on", check=True))

    @pyqtSlot(str)
    @pyqtSlot(str, str)
    def connectTo(self, name: str, password: str = "") -> None:  # noqa: N802
        """A known network just connects. Is a password needed, ``asked`` says so."""
        net = next((n for n in self._data["networks"] if n["name"] == name), None)
        if net is None or self._data["busy"]:
            return
        known = next((k["uuid"] for k in self._data["known"] if k["name"] == name), "")
        if net["secured"] and not password and not known:
            self.asked.emit(name, False)
            return
        self.show(busy=name)

        def job() -> str:
            before = {k["uuid"] for k in self._data["known"]}
            if known:
                if password:   # stored for the whole computer: it is there before anybody has signed in
                    nmcli("connection", "modify", "uuid", known, "802-11-wireless-security.psk", password,
                          "802-11-wireless-security.psk-flags", "0")
                try:
                    nmcli("connection", "up", "uuid", known, timeout=90, check=True)
                    return ""
                except Failed as exc:
                    return "password" if net["secured"] and wifi.error_message(str(exc)) == "password" else str(exc)
            ok, reason = wifi.connect(name, password or None)
            if ok:
                return ""
            for new in profiles(nmcli("-t", "-f", "NAME,UUID,TYPE,AUTOCONNECT", "connection", "show")):
                if new["name"] == name and new["uuid"] not in before:   # do not try the wrong password again and again
                    nmcli("connection", "delete", "uuid", new["uuid"])
            return reason

        def done(reason: str | None) -> None:
            self.show(busy="")
            if reason == "password":
                self.asked.emit(name, bool(password))
            elif reason:
                self.failed.emit(_("“{name}” could not be connected.").format(name=name) if reason in ("timeout", "not_found") else
                                 _("“{name}” could not be connected: {reason}").format(name=name, reason=reason))
            elif reason == "":
                self.connected.emit(name)
            self.refresh()
        beside(job, done)

    @pyqtSlot()
    def disconnect_(self) -> None:
        def job() -> None:
            for d in links(nmcli("-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device")):
                if d["type"] == "wifi" and d["state"] == "connected":
                    nmcli("device", "disconnect", d["device"], check=True)
        self.do("disconnect", job)

    @pyqtSlot(str)
    def forget(self, uuid: str) -> None:
        self.do("forget" + uuid, lambda: nmcli("connection", "delete", "uuid", uuid, check=True))

    @pyqtSlot(str, bool)
    def setAuto(self, uuid: str, on: bool) -> None:  # noqa: N802
        self.do("auto" + uuid, lambda: nmcli("connection", "modify", "uuid", uuid, "connection.autoconnect", "yes" if on else "no",
                                             check=True))
