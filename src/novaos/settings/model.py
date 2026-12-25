"""The pages of the settings and what can be found with the search field."""

from __future__ import annotations

import unicodedata

from novaos.common.i18n import _

# id, title, sign, colour, the page above it
PAGES = [
    ("system", _("System"), "computer-laptop-symbolic", "#2f7bf6", ""),
    ("network", _("Network and internet"), "network-wireless-signal-excellent-symbolic", "#0f9ca6", ""),
    ("bluetooth", _("Bluetooth and devices"), "network-bluetooth-symbolic", "#3b82f6", ""),
    ("look", _("Personalisation"), "preferences-desktop-theme-global-symbolic", "#b14ae0", ""),
    ("apps", _("Apps"), "view-grid-symbolic", "#ee7b22", ""),
    ("account", _("Account"), "user-symbolic", "#2f9e5b", ""),
    ("time", _("Time and language"), "clock-symbolic", "#64748b", ""),
    ("neo", _("Neo AI"), "nova-neo-symbolic", "#6d5dfc", ""),
    ("access", _("Ease of use"), "preferences-desktop-accessibility-symbolic", "#0f9ca6", ""),
    ("privacy", _("Privacy and security"), "security-high-symbolic", "#475569", ""),
    ("update", _("NovaOS Update"), "system-software-update-symbolic", "#2f7bf6", ""),
    ("display", _("Screen"), "monitor-symbolic", "#2f7bf6", "system"),
    ("sound", _("Sound"), "audio-volume-high-symbolic", "#e5488f", "system"),
    ("notify", _("Messages"), "preferences-desktop-notification-symbolic", "#e5484d", "system"),
    ("power", _("Battery and energy"), "battery-full-symbolic", "#2f9e5b", "system"),
    ("storage", _("Storage"), "drive-harddisk-symbolic", "#0f9ca6", "system"),
    ("about", _("About this PC"), "help-about-symbolic", "#64748b", "system"),
    ("mouse", _("Mouse and touchpad"), "input-mouse-symbolic", "#64748b", "bluetooth"),
    ("installed", _("Installed apps"), "view-list-icons-symbolic", "#ee7b22", "apps"),
    ("defaults", _("Default apps"), "emblem-default-symbolic", "#2f9e5b", "apps"),
    ("autostart", _("Autostart"), "media-playback-start-symbolic", "#2f7bf6", "apps"),
]
IDS = {p[0]: p for p in PAGES}

# what people look for: words -> page; the first word is the title in the list
FIND = [
    ("display", _("Resolution"), _("sharp screen size pixels")),
    ("display", _("Scale"), _("larger smaller everything too small too big zoom")),
    ("display", _("Brightness"), _("dark bright screen light")),
    ("display", _("Night light"), _("blue light warm colours eyes evening")),
    ("display", _("Second screen"), _("monitor hdmi tv projector rotate")),
    ("display", _("Refresh rate"), _("hertz hz smooth 120 144")),
    ("sound", _("Volume"), _("loud quiet speaker headphones music")),
    ("sound", _("Microphone"), _("record speak mute")),
    ("notify", _("Do not disturb"), _("quiet silent notifications pop-ups")),
    ("power", _("Energy mode"), _("save power performance fast battery")),
    ("power", _("Sleep mode"), _("standby screen off lid close")),
    ("power", _("Power button"), _("switch off button")),
    ("storage", _("Free space"), _("disk full memory clean delete")),
    ("storage", _("Empty the trash"), _("bin deleted files")),
    ("about", _("Name of this PC"), _("computer name rename host")),
    ("about", _("Processor and memory"), _("cpu ram graphics specification")),
    ("network", _("WLAN"), _("wifi wireless internet password router")),
    ("network", _("Flight mode"), _("airplane")),
    ("network", _("IP address"), _("dns gateway mac")),
    ("network", _("VPN"), _("tunnel")),
    ("bluetooth", _("Pair a device"), _("bluetooth headphones speaker phone connect")),
    ("bluetooth", _("Printer"), _("print scanner")),
    ("mouse", _("Mouse speed"), _("pointer fast slow")),
    ("mouse", _("Scroll direction"), _("natural touchpad reversed")),
    ("mouse", _("Pointer gets large when shaken"), _("cursor big find")),
    ("look", _("Dark or light"), _("night mode black white design theme")),
    ("look", _("Accent colour"), _("colour blue pink")),
    ("look", _("Wallpaper"), _("background picture desktop lock screen")),
    ("look", _("Taskbar"), _("bar bottom centre left hide start menu")),
    ("installed", _("Remove an app"), _("uninstall delete program")),
    ("defaults", _("Default browser"), _("internet links open with mail")),
    ("autostart", _("Start with the desktop"), _("sign in startup programs")),
    ("account", _("Picture and name"), _("avatar photo profile")),
    ("account", _("Password"), _("change sign in login")),
    ("account", _("E-mail address"), _("mail confirm")),
    ("time", _("Time zone"), _("clock date hour")),
    ("time", _("Language"), _("german english translation")),
    ("time", _("Keyboard layout"), _("keys umlauts")),
    ("neo", _("Choose the model of Neo AI"), _("ai assistant chat download")),
    ("access", _("Larger text"), _("font letters read")),
    ("access", _("Larger mouse pointer"), _("cursor big")),
    ("access", _("Fewer animations"), _("movement motion slow computer")),
    ("access", _("Magnifier"), _("zoom enlarge")),
    ("privacy", _("Lock the screen"), _("lock password minutes")),
    ("privacy", _("Firewall"), _("protection network attack")),
    ("privacy", _("Recently used files"), _("history traces delete")),
    ("privacy", _("File search"), _("index baloo")),
    ("update", _("Search for updates"), _("new version install patch security")),
    ("update", _("Update apps"), _("store flatpak")),
    ("update", _("Back to NovaOS 3"), _("leave beta undo")),
]


def pages() -> list[dict]:
    return [{"id": i, "title": t, "icon": icon, "color": colour, "above": above} for i, t, icon, colour, above in PAGES]


def simple(text: str) -> str:
    """Small letters without accents: "Größe" is found with "groesse" and "grosse", too."""
    text = text.lower().replace("ß", "ss")
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


def score(words: list[str], title: str, more: str) -> int:
    """How well a line fits; 0 = not at all. Every word has to be the beginning of a word (in the title better)."""
    parts, extra, total = simple(title).replace("-", " ").split(), simple(more).split(), 0
    for w in words:
        if any(p.startswith(w) for p in parts):
            total += 6
        elif any(w in p for p in parts):
            total += 4
        elif any(p.startswith(w) for p in extra):
            total += 3
        elif len(w) > 3 and any(w in p for p in extra):
            total += 1
        else:
            return 0
    return total + (4 if simple(title).startswith(" ".join(words)) else 0)


def search(text: str, limit: int = 12) -> list[dict]:
    words = simple(text).replace("-", " ").split()
    if not words:
        return []
    found: dict[tuple[str, str], int] = {}
    for ident, title, _icon, _colour, above in PAGES:
        points = score(words, title, "")
        if points:
            found[(ident, title)] = points + 3 + (0 if above else 1)
    for ident, title, more in FIND:
        points = score(words, title, more + " " + IDS[ident][1])
        if points:
            found[(ident, title)] = max(points, found.get((ident, title), 0))
    out = []
    for (ident, title), _points in sorted(found.items(), key=lambda x: -x[1])[:limit]:
        page = IDS[ident]
        way = " › ".join(([IDS[page[4]][1]] if page[4] else []) + ([page[1]] if title != page[1] else []))
        out.append({"id": ident, "title": title, "way": way, "icon": page[2], "color": page[3]})
    return out
