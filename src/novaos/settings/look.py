"""Light or dark, colour, wallpaper and taskbar."""

from __future__ import annotations

import glob
import json
import os

from PyQt6.QtCore import pyqtSlot

from novaos.common.i18n import LANG, _
from novaos.kit import Failed, Part, output
from novaos.settings import kde

LOOKS = {True: "org.novaos.quasar.dark", False: "org.novaos.quasar"}
SCHEMES = {True: "QuasarDark", False: "QuasarLight"}
OWN = "novaos-4rc"
WALLPAPERS = ("/usr/share/wallpapers", os.path.expanduser("~/.local/share/wallpapers"))
PICTURES = (".jpg", ".jpeg", ".png", ".webp", ".avif", ".jxl")
BLUE = "#2f7bf6"
ACCENTS = [(BLUE, "Blue"), ("#6d5dfc", "Violet"), ("#b14ae0", "Purple"), ("#e5488f", "Pink"), ("#e5484d", "Red"), ("#ee7b22", "Orange"),
           ("#d9a300", "Yellow"), ("#2f9e5b", "Green"), ("#0f9ca6", "Turquoise"), ("#64748b", "Grey")]
# the names are translated here
NAMES = {"Blue": _("Blue"), "Violet": _("Violet"), "Purple": _("Purple"), "Pink": _("Pink"), "Red": _("Red"), "Orange": _("Orange"),
         "Yellow": _("Yellow"), "Green": _("Green"), "Turquoise": _("Turquoise"), "Grey": _("Grey")}

TASKBAR = """
var bars = panels().filter(p => p.widgets("org.kde.plasma.icontasks").length > 0);
"""


def hexa(text: str) -> str:
    """"47,123,246" or "#2f7bf6" -> "#2f7bf6"."""
    if text.startswith("#"):
        return text.lower()
    try:
        return "#" + "".join(f"{int(n):02x}" for n in text.split(",")[:3])
    except ValueError:
        return ""


def wallpapers(folders=WALLPAPERS, dark: bool = True) -> list[dict]:
    """The wallpapers on this computer, those of NovaOS first."""
    found = []
    for folder in folders:
        for path in sorted(glob.glob(os.path.join(folder, "*"))):
            if path.lower().endswith(PICTURES) and os.path.isfile(path):
                found.append({"path": path, "name": os.path.splitext(os.path.basename(path))[0], "preview": path})
                continue
            images = []
            for sub in (("images_dark", "images") if dark else ("images", "images_dark")):
                images += [f for f in sorted(glob.glob(os.path.join(path, "contents", sub, "*"))) if f.lower().endswith(PICTURES)]
                if images:
                    break
            if not images:
                continue
            try:
                with open(os.path.join(path, "metadata.json"), encoding="utf-8") as fh:
                    plugin = json.load(fh).get("KPlugin", {})
                name = plugin.get(f"Name[{LANG}]") or plugin.get("Name") or os.path.basename(path)
            except (OSError, ValueError):
                name = os.path.basename(path)
            small = next((f for f in images if "1920x1080" in f or "1366x768" in f), images[-1])
            found.append({"path": path, "name": name, "preview": small})
    order = ("NovaQuasar", "NovaSupernova", "NovaNebula", "NovaAurora")
    found.sort(key=lambda w: order.index(os.path.basename(w["path"])) if os.path.basename(w["path"]) in order else len(order))
    return found


def current_wallpaper(conf: kde.Conf) -> str:
    for group, values in conf.groups.items():
        if len(group) == 5 and group[0] == "Containments" and group[2:4] == ("Wallpaper", "org.kde.image") and values.get("Image"):
            if conf.get(group[:2], "plugin").startswith(("org.kde.plasma.folder", "org.kde.desktopcontainment")):
                return values["Image"].removeprefix("file://").rstrip("/")
    return ""


def paint(colour: str) -> None:
    """Set the accent colour. The program of the desktop only shows it - without the entry it would be gone after the
    next change between dark and light."""
    if hexa(colour) == BLUE:   # the colour schemes of NovaOS 4 have it already, with matching inks
        scheme = kde.Conf("kdeglobals").get("General", "ColorScheme", "QuasarDark")
        kde.write("kdeglobals", "General", "AccentColor", None)
        kde.write("kdeglobals", "General", "ColorScheme", "-")   # else: "is already set"
        output("plasma-apply-colorscheme", scheme, check=True)
        return
    rgb = ",".join(str(int(hexa(colour)[i:i + 2], 16)) for i in (1, 3, 5))
    for key in ("AccentColor", "LastUsedCustomAccentColor"):
        kde.write("kdeglobals", "General", key, rgb)
    output("plasma-apply-colorscheme", "--accent-color", colour, check=True)


class Look(Part):
    def empty(self) -> dict:
        return {"ready": False, "dark": True, "accent": BLUE, "accents": [{"value": c, "text": NAMES[n]} for c, n in ACCENTS],
                "wallpaper": "", "wallpapers": [], "centered": True, "hiding": False, "seeThrough": True, "blur": True, "fromPicture": False}

    def read(self) -> dict:
        colours = kde.Conf("kdeglobals")
        dark = "dark" in colours.get("General", "ColorScheme", "QuasarDark").lower()
        accent = hexa(colours.get("General", "AccentColor", "")) or BLUE
        layout, rc, kwin = kde.Conf("plasma-org.kde.plasma.desktop-appletsrc"), kde.Conf(OWN), kde.Conf("kwinrc")
        now = current_wallpaper(layout)
        shown = wallpapers(dark=dark)
        if now and os.path.isfile(now) and not any(w["path"] == now for w in shown):
            shown.insert(0, {"path": now, "name": _("Your picture"), "preview": now})
        return {"dark": dark, "accent": accent, "accents": self._data["accents"], "wallpaper": now, "wallpapers": shown,
                "centered": rc.yes("Taskbar", "centered", True), "hiding": rc.yes("Taskbar", "hiding", False),
                "seeThrough": rc.yes("Taskbar", "translucent", True), "blur": kwin.yes("Plugins", "blurEnabled", True),
                "fromPicture": colours.yes("General", "accentColorFromWallpaper", False)}

    @pyqtSlot(bool)
    def setDark(self, on: bool) -> None:  # noqa: N802
        """The whole look: colours, icons, window frames. The wallpaper and the own accent stay."""
        self.show(dark=on)

        def job() -> None:
            own = hexa(kde.Conf("kdeglobals").get("General", "AccentColor", ""))
            output("plasma-apply-lookandfeel", "-a", LOOKS[on], check=True)
            if own:
                paint(own)
        self.do("dark", job)

    @pyqtSlot(str)
    def setAccent(self, colour: str) -> None:  # noqa: N802
        self.show(accent=colour, fromPicture=False)

        def job() -> None:
            kde.write("kdeglobals", "General", "accentColorFromWallpaper", False)
            paint(colour)
        self.do("accent", job)

    @pyqtSlot(str)
    def setWallpaper(self, path: str) -> None:  # noqa: N802
        path = path.removeprefix("file://")
        self.show(wallpaper=path)

        def job() -> None:
            if not os.path.exists(path):
                raise Failed(_("This picture is not there any more."))
            output("plasma-apply-wallpaperimage", path, check=True)
            for key in ("Image", "PreviewImage"):   # the lock screen shows the same picture
                kde.write("kscreenlockerrc", ("Greeter", "Wallpaper", "org.kde.image", "General"), key, "file://" + path)
        self.do("wallpaper", job)

    # ------------------------------------------------------------ taskbar
    @pyqtSlot(bool)
    def setCentered(self, on: bool) -> None:  # noqa: N802
        """A stretchable gap in front of the start button moves everything to the middle."""
        self.show(centered=on)

        def job() -> None:
            kde.write(OWN, "Taskbar", "centered", on)
            kde.plasma(TASKBAR + ("""
bars.forEach(function (p) {
    if (p.widgets()[0].type !== "org.kde.plasma.panelspacer") p.addWidget("org.kde.plasma.panelspacer", 0, 0, 1, 1);   // a place, not only a name: else it comes to the end
});""" if on else """
bars.forEach(function (p) { if (p.widgets()[0].type === "org.kde.plasma.panelspacer") p.widgets()[0].remove(); });"""))
        self.do("centered", job)

    @pyqtSlot(bool)
    def setHiding(self, on: bool) -> None:  # noqa: N802
        self.show(hiding=on)

        def job() -> None:
            kde.write(OWN, "Taskbar", "hiding", on)
            kde.plasma(TASKBAR + f'bars.forEach(p => p.hiding = "{"dodgewindows" if on else "none"}");')
        self.do("hiding", job)

    @pyqtSlot(bool)
    def setSeeThrough(self, on: bool) -> None:  # noqa: N802
        self.show(seeThrough=on)

        def job() -> None:
            kde.write(OWN, "Taskbar", "translucent", on)
            kde.plasma(TASKBAR + f'bars.forEach(p => p.opacity = "{"translucent" if on else "opaque"}");')
        self.do("opacity", job)

    @pyqtSlot(bool)
    def setBlur(self, on: bool) -> None:  # noqa: N802
        self.show(blur=on)

        def job() -> None:
            kde.write("kwinrc", "Plugins", "blurEnabled", on)
            kde.call("org.kde.KWin", "/Effects", "org.kde.kwin.Effects." + ("loadEffect" if on else "unloadEffect"), "s", "blur")
        self.do("blur", job)

    @pyqtSlot()
    def repairTaskbar(self) -> None:  # noqa: N802
        """Away with it and a new one: for the case that something is missing or has been moved."""
        self.do("repair", lambda: kde.plasma('panels().forEach(p => p.remove()); loadTemplate("org.novaos.desktop.taskbar");'))
