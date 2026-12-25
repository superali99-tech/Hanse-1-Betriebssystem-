"""The user, date and time, language."""

from __future__ import annotations

import os
import pwd
import re
import tempfile

from PyQt6.QtCore import QLocale, pyqtSlot

from novaos.common.i18n import LANG, _
from novaos.kit import Part, cover, output
from novaos.settings import kde

ACCOUNTS = "org.freedesktop.Accounts"
CONTINENTS = {"Africa": _("Africa"), "America": _("America"), "Antarctica": _("Antarctica"), "Asia": _("Asia"), "Atlantic": _("Atlantic"),
              "Australia": _("Australia"), "Europe": _("Europe"), "Indian": _("Indian Ocean"), "Pacific": _("Pacific"), "Arctic": _("Arctic")}


class Account(Part):
    def empty(self) -> dict:
        me = pwd.getpwuid(os.getuid())
        return {"ready": False, "name": me.pw_gecos.split(",")[0] or me.pw_name, "login": me.pw_name, "picture": "", "admin": False,
                "mail": "", "mailOk": False, "path": ""}

    def read(self) -> dict:
        from novaos.account import verify

        out = {**self.empty(), "ready": True}
        path = kde.call(ACCOUNTS, "/org/freedesktop/Accounts", ACCOUNTS + ".FindUserById", "x", os.getuid(), user=False)
        if isinstance(path, str):
            v = kde.values(ACCOUNTS, path, ACCOUNTS + ".User", user=False)
            out.update(path=path, name=v.get("RealName") or out["name"], admin=v.get("AccountType") == 1)
            if v.get("IconFile") and os.access(v["IconFile"], os.R_OK):
                out["picture"] = v["IconFile"]
        if not out["picture"] and os.access(os.path.expanduser("~/.face"), os.R_OK):
            out["picture"] = os.path.expanduser("~/.face")
        mail = verify.load()
        out.update(mail=mail.get("email", ""), mailOk=bool(mail.get("verified")))
        return out

    @pyqtSlot(str)
    def setName(self, name: str) -> None:  # noqa: N802
        path, name = self._data["path"], " ".join(name.split())
        if path and name:
            self.do("name", lambda: kde.call(ACCOUNTS, path, ACCOUNTS + ".User.SetRealName", "s", name, user=False, check=True, timeout=120))

    @pyqtSlot(str)
    def setPicture(self, file: str) -> None:  # noqa: N802
        """Cut to a square of a sensible size: the login screen shows it, too."""
        path = self._data["path"]

        def job() -> None:
            from PyQt6.QtCore import QSize

            small = os.path.join(tempfile.mkdtemp(prefix="nova-"), "picture.png")
            cover(file.removeprefix("file://"), QSize(256, 256), 0).save(small)
            os.chmod(os.path.dirname(small), 0o755)
            try:
                kde.call(ACCOUNTS, path, ACCOUNTS + ".User.SetIconFile", "s", small, user=False, check=True, timeout=120)
            finally:
                os.unlink(small)
                os.rmdir(os.path.dirname(small))
        if path:
            self.do("picture", job)


# ------------------------------------------------------------------ time and language
def zones(text: str) -> list[dict]:
    """``timedatectl list-timezones`` -> "Berlin (Europa)", sorted by place."""
    out = []
    for z in text.split():
        area, _sep, place = z.partition("/")
        if place and area in CONTINENTS:
            out.append({"value": z, "text": f"{place.replace('_', ' ').replace('/', ' – ')} ({CONTINENTS[area]})"})
    return sorted(out, key=lambda z: z["text"]) + [{"value": "UTC", "text": "UTC"}]


def languages(text: str) -> list[dict]:
    """``locale -a`` -> the languages that are installed, under their own names."""
    out = {}
    for line in text.split():
        m = re.fullmatch(r"([a-z]{2,3}_[A-Z]{2})\.utf-?8", line, re.I)
        if m:
            loc = QLocale(m[1])
            name = loc.nativeLanguageName()
            out[f"{m[1]}.UTF-8"] = f"{name[:1].upper()}{name[1:]} ({loc.nativeTerritoryName()})"
    return [{"value": k, "text": v} for k, v in sorted(out.items(), key=lambda x: x[1])]


KEYBOARDS = [("de", _("German")), ("at", _("German (Austria)")), ("ch", _("Swiss")), ("us", _("English (US)")), ("gb", _("English (UK)")),
             ("fr", _("French")), ("es", _("Spanish")), ("it", _("Italian")), ("tr", _("Turkish")), ("pl", _("Polish")),
             ("ru", _("Russian")), ("ua", _("Ukrainian")), ("ara", _("Arabic")), ("ro", _("Romanian")), ("hr", _("Croatian")),
             ("rs", _("Serbian")), ("gr", _("Greek")), ("pt", _("Portuguese")), ("nl", _("Dutch")), ("cz", _("Czech"))]


class Region(Part):
    def empty(self) -> dict:
        return {"ready": False, "zone": "", "zones": [], "auto": True, "synced": False, "language": "", "languages": [], "changed": False,
                "keyboard": "de", "keyboards": [{"value": k, "text": t} for k, t in KEYBOARDS], "numlock": 0}

    def read(self) -> dict:
        now = dict(line.partition("=")[::2] for line in output("timedatectl", "show").splitlines())
        conf, keys = kde.Conf("plasma-localerc"), kde.Conf("kxkbrc")
        language = conf.get("Formats", "LANG") or os.environ.get("LANG", "")
        layout = keys.get("Layout", "LayoutList") if keys.yes("Layout", "Use", False) else ""
        if not layout:
            m = re.search(r"X11 Layout: (\S+)", output("localectl", "status"))
            layout = m[1] if m else "de"
        shown = list(self.empty()["keyboards"])
        first = layout.split(",")[0]
        if not any(k["value"] == first for k in shown):
            shown.append({"value": first, "text": first})
        return {"zone": now.get("Timezone") or os.path.realpath("/etc/localtime").partition("/zoneinfo/")[2], "zones": self._data["zones"] or zones(output("timedatectl", "list-timezones")),
                "auto": now.get("NTP") == "yes", "synced": now.get("NTPSynchronized") == "yes",
                "language": language, "languages": self._data["languages"] or languages(output("locale", "-a")),
                "changed": bool(language) and not language.startswith(LANG), "keyboard": first, "keyboards": shown,
                "numlock": int(kde.Conf("kcminputrc").num("Keyboard", "NumLock", 0))}

    @pyqtSlot(str)
    def setZone(self, zone: str) -> None:  # noqa: N802
        self.do("zone", lambda: output("timedatectl", "set-timezone", zone, check=True, timeout=120))

    @pyqtSlot(bool)
    def setAuto(self, on: bool) -> None:  # noqa: N802
        self.do("ntp", lambda: output("timedatectl", "set-ntp", str(on).lower(), check=True, timeout=120))

    @pyqtSlot(str)
    def setLanguage(self, value: str) -> None:  # noqa: N802
        def job() -> None:
            short = value.split(".")[0]
            kde.write("plasma-localerc", "Formats", "LANG", value)
            kde.write("plasma-localerc", "Translations", "LANGUAGE", ":".join(dict.fromkeys((short, short.split("_")[0], "en_US"))))
        self.do("language", job)

    @pyqtSlot(str)
    def setKeyboard(self, layout: str) -> None:  # noqa: N802
        def job() -> None:
            kde.write("kxkbrc", "Layout", "LayoutList", layout)
            kde.write("kxkbrc", "Layout", "VariantList", "")
            kde.write("kxkbrc", "Layout", "Use", True)
            output("busctl", "--user", "emit", "/Layouts", "org.kde.keyboard", "reloadConfig")
        self.do("keyboard", job)
