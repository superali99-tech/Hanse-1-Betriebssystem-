"""Installed apps, default apps and what starts with the desktop."""

from __future__ import annotations

import os
import shutil

from PyQt6.QtCore import pyqtSlot

from novaos.common.i18n import _
from novaos.kit import Failed, Part, beside, output
from novaos.settings import kde

SYSTEM_START = "/etc/xdg/autostart"
KINDS = [
    ("browser", _("Web browser"), "internet-web-browser-symbolic", ["x-scheme-handler/https", "x-scheme-handler/http", "text/html"]),
    ("mail", _("E-mail"), "internet-mail-symbolic", ["x-scheme-handler/mailto"]),
    ("pictures", _("Pictures"), "folder-pictures-symbolic", ["image/jpeg", "image/png", "image/webp", "image/gif", "image/heif", "image/avif"]),
    ("video", _("Videos"), "folder-videos-symbolic", ["video/mp4", "video/x-matroska", "video/webm", "video/quicktime", "video/x-msvideo"]),
    ("music", _("Music"), "folder-music-symbolic", ["audio/mpeg", "audio/flac", "audio/ogg", "audio/mp4", "audio/x-wav"]),
    ("pdf", _("PDF files"), "viewpdf-symbolic", ["application/pdf"]),
    ("text", _("Text files"), "view-list-text-symbolic", ["text/plain"]),
    ("files", _("Folders"), "folder-symbolic", ["inode/directory"]),
]


def gio():
    from gi.repository import Gio

    return Gio


def icon_of(app) -> str:
    icon = app.get_icon()
    return icon.to_string() if icon else "application-x-executable"


def own_start() -> str:
    return os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "autostart")


def entry(path: str) -> dict[str, str]:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return kde.parse(fh.read()).get(("Desktop Entry",), {})
    except OSError:
        return {}


def autostart(own: str, system: str = SYSTEM_START, language: str = "de") -> list[dict]:
    """What starts after signing in and is an app for people (not a part of the desktop). The own folder wins."""
    names = {n for d in (own, system) if os.path.isdir(d) for n in os.listdir(d) if n.endswith(".desktop")}
    found = []
    for n in sorted(names):
        mine, theirs = entry(os.path.join(own, n)), entry(os.path.join(system, n))
        e = {**theirs, **mine}
        if not e.get("Exec") or e.get("NoDisplay", "").lower() == "true" or e.get("X-KDE-autostart-phase", "") in ("0", "1"):
            continue
        only, never = e.get("OnlyShowIn", ""), e.get("NotShowIn", "")
        if (only and "KDE" not in only.split(";")) or "KDE" in never.split(";"):
            continue
        found.append({"id": n, "name": e.get(f"Name[{language}]") or e.get("Name", n), "icon": e.get("Icon", "application-x-executable"),
                      "on": e.get("Hidden", "").lower() != "true", "own": bool(mine) and not theirs})
    return sorted(found, key=lambda a: a["name"].lower())


class Apps(Part):
    def __init__(self):
        super().__init__()
        self._names: dict[str, object] = {}

    def empty(self) -> dict:
        return {"ready": False, "installed": [], "defaults": [], "start": [], "all": [], "removing": ""}

    def read(self) -> dict:
        Gio = gio()
        from novaos.common.i18n import LANG

        sizes = self._flatpaks()
        shown = []
        self._names = {}
        for a in Gio.AppInfo.get_all():
            ident = a.get_id() or ""
            self._names[ident] = a
            if not a.should_show() or not ident:
                continue
            flat = sizes.get(ident.removesuffix(".desktop"))
            path = a.get_filename() or ""
            shown.append({"id": ident, "name": a.get_name(), "icon": icon_of(a), "size": flat[0] if flat else "",
                          "kind": _("App from the store") if flat else _("Web app") if "/.local/" in path else _("Part of NovaOS or Debian"),
                          "removable": bool(flat) or ("/.local/" in path and os.access(path, os.W_OK)), "scope": flat[1] if flat else ""})
        shown.sort(key=lambda e: e["name"].lower())
        defaults = []
        for key, title, icon, types in KINDS:
            now = Gio.AppInfo.get_default_for_type(types[0], False)
            able = {a.get_id(): a for a in Gio.AppInfo.get_all_for_type(types[0]) if a.should_show()}
            if now is not None:
                able.setdefault(now.get_id(), now)
            choices = [{"value": i, "text": a.get_name()} for i, a in sorted(able.items(), key=lambda x: x[1].get_name().lower())]
            defaults.append({"key": key, "title": title, "icon": icon, "at": now.get_id() if now else "", "choices": choices})
        start = autostart(own_start(), language=LANG)
        have = {s["id"] for s in start}
        return {"installed": shown, "defaults": defaults, "start": start, "removing": self._data["removing"],
                "all": [{"value": s["id"], "text": s["name"], "icon": s["icon"]} for s in shown if s["id"] not in have]}

    @staticmethod
    def _flatpaks() -> dict[str, tuple[str, str]]:
        text = output("flatpak", "list", "--app", "--columns=application,size,installation", timeout=20)
        out = {}
        for line in text.splitlines():
            parts = [p.strip() for p in line.split("\t")]
            if len(parts) >= 3 and "." in parts[0]:
                out[parts[0]] = (parts[1].replace("\xa0", " ").replace(".", ","), parts[2])
        return out

    @pyqtSlot(str)
    def open(self, ident: str) -> None:
        app = self._names.get(ident)
        if app is not None:
            beside(lambda: app.launch([], None))

    @pyqtSlot(str)
    def remove(self, ident: str) -> None:
        app = next((a for a in self._data["installed"] if a["id"] == ident), None)
        if app is None or self._data["removing"]:
            return
        self.show(removing=ident)

        def job() -> str:
            if app["scope"]:
                res = output("flatpak", "uninstall", "--" + app["scope"], "--noninteractive", "-y", ident.removesuffix(".desktop"),
                             timeout=600, check=True)
                return res or "ok"
            path = self._names[ident].get_filename()
            os.unlink(path)
            return "ok"

        def done(result) -> None:
            self.show(removing="")
            if result is None:
                self.failed.emit(_("“{name}” could not be removed.").format(name=app["name"]))
            self.refresh()
        beside(job, done)

    @pyqtSlot(str, str)
    def setDefault(self, key: str, ident: str) -> None:  # noqa: N802
        def job() -> None:
            app = self._names.get(ident) or next((a for a in gio().AppInfo.get_all() if a.get_id() == ident), None)
            if app is None:
                raise Failed(_("That did not work."))
            for kind in next(k[3] for k in KINDS if k[0] == key):
                app.set_as_default_for_type(kind)
            if shutil.which("kbuildsycoca6"):
                output("kbuildsycoca6", timeout=60)
        self.do("default" + key, job)

    # ---------------------------------------------------------- autostart
    @pyqtSlot(str, bool)
    def setStart(self, ident: str, on: bool) -> None:  # noqa: N802
        def job() -> None:
            os.makedirs(own_start(), exist_ok=True)
            path = os.path.join(own_start(), ident)
            if not os.path.exists(path):
                shutil.copyfile(os.path.join(SYSTEM_START, ident), path)
            output("kwriteconfig6", "--file", path, "--group", "Desktop Entry", "--key", "Hidden", "--type", "bool",
                   "false" if on else "true", check=True)
        self.do("start" + ident, job)

    @pyqtSlot(str)
    def addStart(self, ident: str) -> None:  # noqa: N802
        def job() -> None:
            app = self._names.get(ident)
            if app is None:
                raise Failed(_("That did not work."))
            os.makedirs(own_start(), exist_ok=True)
            shutil.copyfile(app.get_filename(), os.path.join(own_start(), ident))
        self.do("start" + ident, job)

    @pyqtSlot(str)
    def dropStart(self, ident: str) -> None:  # noqa: N802
        self.do("start" + ident, lambda: os.unlink(os.path.join(own_start(), ident)))
