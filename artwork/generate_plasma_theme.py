#!/usr/bin/env python3
"""NovaOS Plasma desktop themes "novaos" (NovaOS 1 and 2) and "novaos3" (NovaOS 3).

"novaos": a round, glassy dock.

Only two images differ from Breeze (everything else falls back to Breeze, the theme
"default"):

* widgets/panel-background - the taskbar: large rounded corners (a pill for the
  floating dock), glass fill, a fine light edge, a soft shadow and a blur mask of the
  same shape; solid/widgets/panel-background is the opaque variant
* widgets/tasks - behind the app icons: rounded "pills" with a gap to the edge
  instead of Breeze's square blocks (active app: accent colour, running: faint,
  hover: lighter)

Element names and their roles follow libplasma 6.3 (Breeze panel-background.svg,
tasks.svg), plasma-desktop 6.3 (Panel.qml, taskmanager Task.qml/tools.js) and
plasma-workspace 6.3 (panelshadows.cpp: the padding of the shadow is the size of
shadow-hint-*-margin, each tile is an element shadow-*).

"novaos3" adds round, glassy popups (start menu, control center, calendar, notifications),
desktop widgets, tooltips, input fields and list highlights:

* dialogs/background - popups; translucent/ is used while KWin blurs what is behind,
  solid/ for the opaque variant, opaque/ (square) without a compositor
* widgets/background - widgets on the desktop, menus of widgets; "blurred" is the glass
  variant, "blurred-mask" the shape of the blurred wallpaper behind it
* widgets/plasmoidheading - only a fine line instead of the grey bars in popups
* widgets/tooltip, widgets/viewitem, widgets/lineedit, widgets/button

Colours come from the colour scheme (classes ColorScheme-*), so light and dark
mode work like Breeze. Run: python3 artwork/generate_plasma_theme.py
"""

from __future__ import annotations

import json
import math
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
THEMES = os.path.join("root", "usr", "share", "plasma", "desktoptheme")
OUT = os.path.join(ROOT, "packages", "novaos-desktop", THEMES, "novaos")
OUT3 = os.path.join(ROOT, "packages", "novaos-3", THEMES, "novaos3")

STYLE = """<style type="text/css" id="current-color-scheme">
  .ColorScheme-Text { color:#232629; stop-color:#232629; }
  .ColorScheme-Background { color:#eff0f1; stop-color:#eff0f1; }
  .ColorScheme-Highlight { color:#3daee9; stop-color:#3daee9; }
  .ColorScheme-NeutralText { color:#f67400; stop-color:#f67400; }
</style>"""

PIN = 'fill="#000000" fill-opacity="0.004" opacity="0.004"'   # invisible, fixes the element's bounds


def fmt(v: float) -> str:
    return f"{v:.3f}".rstrip("0").rstrip(".")


class Sheet:
    """Places frame elements next to each other on one SVG canvas."""

    def __init__(self) -> None:
        self.parts: list[str] = []
        self.defs: list[str] = []
        self.x = 0.0
        self.y = 0.0
        self.row_h = 0.0
        self.width = 0.0

    def place(self, w: float, h: float) -> tuple[float, float]:
        if self.x + w > 600:
            self.x = 0.0
            self.y += self.row_h + 4
            self.row_h = 0.0
        pos = (self.x, self.y)
        self.x += w + 4
        self.row_h = max(self.row_h, h)
        self.width = max(self.width, self.x)
        return pos

    def group(self, eid: str, w: float, h: float, body: str) -> None:
        x, y = self.place(w, h)
        self.parts.append(f'<g id="{eid}" transform="translate({fmt(x)},{fmt(y)})">'
                          f'<rect width="{fmt(w)}" height="{fmt(h)}" {PIN}/>{body}</g>')

    def rect(self, eid: str, w: float, h: float, style: str = 'fill="#ff00ff"') -> None:
        x, y = self.place(max(w, 1), max(h, 1))
        self.parts.append(f'<rect id="{eid}" x="{fmt(x)}" y="{fmt(y)}" width="{w}" height="{h}" {style}/>')

    def svg(self) -> str:
        h = self.y + self.row_h
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'version="1.1" width="{fmt(self.width)}" height="{fmt(h)}" viewBox="0 0 {fmt(self.width)} {fmt(h)}">\n'
                f'<defs>{STYLE}{"".join(self.defs)}</defs>\n' + "\n".join(self.parts) + "\n</svg>\n")


# ------------------------------------------------------------------ shapes
def quarter(corner: str, r: float, size: float, ox: float = 0.0, oy: float = 0.0) -> tuple[float, float, str]:
    """Centre of the arc and the sweep for a corner of a size x size tile whose arc has radius r
    and whose outer edges are ox (horizontal) / oy (vertical) away from the tile border."""
    cx = ox + r if "left" in corner else size - ox - r
    cy = oy + r if "top" in corner else size - oy - r
    return cx, cy, corner


def disk_path(cx: float, cy: float, r: float, corner: str) -> str:
    """The filled quarter disk of a rounded corner (inside of the shape)."""
    sx = -1 if "left" in corner else 1
    sy = -1 if "top" in corner else 1
    x1, y1 = cx + sx * r, cy          # on the horizontal radius
    x2, y2 = cx, cy + sy * r          # on the vertical radius
    sweep = 1 if (sx * sy) > 0 else 0
    return f"M{fmt(cx)},{fmt(cy)} L{fmt(x1)},{fmt(y1)} A{fmt(r)},{fmt(r)} 0 0 {sweep} {fmt(x2)},{fmt(y2)} Z"


def ring_path(cx: float, cy: float, r_out: float, r_in: float, corner: str) -> str:
    """A quarter ring (the edge line of a rounded corner)."""
    sx = -1 if "left" in corner else 1
    sy = -1 if "top" in corner else 1
    sweep = 1 if (sx * sy) > 0 else 0
    a = (cx + sx * r_out, cy)
    b = (cx, cy + sy * r_out)
    c = (cx, cy + sy * r_in)
    d = (cx + sx * r_in, cy)
    return (f"M{fmt(a[0])},{fmt(a[1])} A{fmt(r_out)},{fmt(r_out)} 0 0 {sweep} {fmt(b[0])},{fmt(b[1])} "
            f"L{fmt(c[0])},{fmt(c[1])} A{fmt(r_in)},{fmt(r_in)} 0 0 {1 - sweep} {fmt(d[0])},{fmt(d[1])} Z")


CORNERS = ("topleft", "topright", "bottomleft", "bottomright")
SIDES = ("top", "bottom", "left", "right")


def frame(sheet: Sheet, prefix: str, r: float, gap: float, fill: str, edge: str | None, edge_w: float = 1.0,
          side_len: float = 24.0) -> None:
    """A rounded frame: corner tiles of (gap + r), side tiles of the same thickness, a centre.
    fill / edge: SVG attributes (class + opacity) for the area and the 1 px edge line."""
    p = prefix + "-" if prefix else ""
    t = gap + r
    for c in CORNERS:
        cx, cy, _ = quarter(c, r, t, gap, gap)
        body = f'<path d="{disk_path(cx, cy, r, c)}" {fill}/>'
        if edge:
            body += f'<path d="{ring_path(cx, cy, r, r - edge_w, c)}" {edge}/>'
        sheet.group(p + c, t, t, body)
    for s in SIDES:
        horiz = s in ("top", "bottom")
        w, h = (side_len, t) if horiz else (t, side_len)
        if s == "top":
            area, line = (0, gap, w, r), (0, gap, w, edge_w)
        elif s == "bottom":
            area, line = (0, 0, w, r), (0, r - edge_w, w, edge_w)
        elif s == "left":
            area, line = (gap, 0, r, h), (gap, 0, edge_w, h)
        else:
            area, line = (0, 0, r, h), (r - edge_w, 0, edge_w, h)
        body = (f'<rect x="{fmt(area[0])}" y="{fmt(area[1])}" width="{fmt(area[2])}" height="{fmt(area[3])}" '
                f'{fill}/>')
        if edge:
            body += (f'<rect x="{fmt(line[0])}" y="{fmt(line[1])}" width="{fmt(line[2])}" '
                     f'height="{fmt(line[3])}" {edge}/>')
        sheet.group(p + s, w, h, body)
    sheet.group(p + "center", side_len, side_len, f'<rect width="{side_len}" height="{side_len}" {fill}/>')


def margins(sheet: Sheet, prefix: str, top: float, bottom: float, left: float, right: float) -> None:
    p = prefix + "-" if prefix else ""
    sheet.rect(p + "hint-top-margin", 4, top)
    sheet.rect(p + "hint-bottom-margin", 4, bottom)
    sheet.rect(p + "hint-left-margin", left, 4)
    sheet.rect(p + "hint-right-margin", right, 4)


# ------------------------------------------------------------------ panel
PANEL_R = 22          # corner radius of the taskbar (nearly a pill at the NovaOS dock height of 58 px)
SHADOW = 16           # how far the soft shadow reaches
SHADOW_STOPS = ((0.0, 0.30), (0.2, 0.19), (0.45, 0.09), (0.7, 0.03), (1.0, 0.0))


def shadow(sheet: Sheet, r: float = PANEL_R, s: float = SHADOW, strength: float = 1.0) -> None:
    t = r + s
    levels = [(o, a * strength) for o, a in SHADOW_STOPS]
    stops = "".join(f'<stop offset="{fmt(o)}" stop-color="#000000" stop-opacity="{fmt(a)}"/>' for o, a in levels)
    # corners: radial gradient from the arc of the panel outwards
    for c in CORNERS:
        cx = t if "left" in c else 0.0
        cy = t if "top" in c else 0.0
        gid = "sg-" + c
        rstops = "".join(f'<stop offset="{fmt((r + o * s) / t)}" stop-color="#000000" stop-opacity="{fmt(a)}"/>'
                         for o, a in levels)
        sheet.defs.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{fmt(cx)}" cy="{fmt(cy)}" '
                          f'r="{fmt(t)}"><stop offset="0" stop-color="#000000" stop-opacity="0"/>'
                          f'<stop offset="{fmt(r / t - 0.0001)}" stop-color="#000000" stop-opacity="0"/>{rstops}'
                          f'</radialGradient>')
        sheet.group("shadow-" + c, t, t, f'<path d="{ring_path(cx, cy, t, r, c)}" fill="url(#{gid})"/>')
    # sides: linear gradient over the outer SHADOW px, transparent where the panel is
    for side in SIDES:
        horiz = side in ("top", "bottom")
        w, h = (24, t) if horiz else (t, 24)
        gid = "sg-" + side
        if side == "top":
            x1, y1, x2, y2, area = 0, s, 0, 0, (0, 0, w, s)
        elif side == "bottom":
            x1, y1, x2, y2, area = 0, r, 0, t, (0, r, w, s)
        elif side == "left":
            x1, y1, x2, y2, area = s, 0, 0, 0, (0, 0, s, h)
        else:
            x1, y1, x2, y2, area = r, 0, t, 0, (r, 0, s, h)
        sheet.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" '
                          f'x2="{x2}" y2="{y2}">{stops}</linearGradient>')
        sheet.group("shadow-" + side, w, h, f'<rect x="{area[0]}" y="{area[1]}" width="{area[2]}" '
                                            f'height="{area[3]}" fill="url(#{gid})"/>')
    sheet.group("shadow-center", 24, 24, "")
    for side in SIDES:
        horiz = side in ("top", "bottom")
        sheet.rect(f"shadow-hint-{side}-margin", 2 if horiz else s, s if horiz else 2)


def panel(opaque: bool, r: float = PANEL_R, strength: float = 1.0) -> str:
    sh = Sheet()
    fill = 'class="ColorScheme-Background" fill="currentColor" ' + ('' if opaque else 'fill-opacity="0.78"')
    edge = 'class="ColorScheme-Text" fill="currentColor" fill-opacity="0.12"'
    frame(sh, "", r, 0, fill, edge)
    margins(sh, "", 4, 4, 12, 12)
    for side in SIDES:   # no inset (like Breeze)
        horiz = side in ("top", "bottom")
        sh.rect(f"hint-{side}-inset", 4 if horiz else 1e-8, 1e-8 if horiz else 4, 'fill="#00ff00"')
    # blur / contrast region: the same rounded shape
    frame(sh, "mask", r, 0, 'fill="#000000"', None)
    shadow(sh, r, strength=strength)
    # thick panels (Panel.qml asks for "thick" margins), as Breeze
    sh.group("thick-center", 32, 32, '<rect width="32" height="32" class="ColorScheme-Background" fill="currentColor"/>')
    margins(sh, "thick", 8, 8, 8, 8)
    sh.rect("hint-tile-center", 5, 5, 'fill="#ff6600"')
    return sh.svg()


# ------------------------------------------------------------------ tasks
TASK_R = 13           # radius of the pill behind an app icon
TASK_GAP = 2          # space between the pill and the edge of the task


def tasks() -> str:
    sh = Sheet()
    looks = {
        "normal": ("ColorScheme-Text", 0.07, None),
        "hover": ("ColorScheme-Text", 0.15, ("ColorScheme-Text", 0.10)),
        "focus": ("ColorScheme-Highlight", 0.30, ("ColorScheme-Highlight", 0.65)),
        "focus-hover": ("ColorScheme-Highlight", 0.40, ("ColorScheme-Highlight", 0.80)),
        "minimized": ("ColorScheme-Text", 0.04, None),
        "attention": ("ColorScheme-NeutralText", 0.32, ("ColorScheme-NeutralText", 0.70)),
        "progress": ("ColorScheme-Highlight", 0.28, None),
    }
    for name, (cls, alpha, edge) in looks.items():
        fill = f'class="{cls}" fill="currentColor" fill-opacity="{alpha}"'
        e = f'class="{edge[0]}" fill="currentColor" fill-opacity="{edge[1]}"' if edge else None
        frame(sh, name, TASK_R, TASK_GAP, fill, e, side_len=20)
    # icon padding inside a task (the task manager reads it from "normal"): the pill is
    # 4 px larger than the icon on every side
    margins(sh, "normal", 6, 6, 6, 6)
    # badge on grouped tasks: a small accent circle with a plus
    badge = ('<circle cx="5.5" cy="5.5" r="5.5" fill="#000000" fill-opacity="0.25"/>'
             '<circle cx="5.5" cy="5.5" r="4.6" class="ColorScheme-Highlight" fill="currentColor"/>'
             '<path d="M5,3 h1 v2 h2 v1 h-2 v2 h-1 v-2 h-2 v-1 h2 z" fill="#ffffff"/>')
    for side in SIDES:
        sh.group("group-expander-" + side, 11, 11, badge)
    return sh.svg()


# ------------------------------------------------------------------ NovaOS 3: popups, widgets
DOCK3_R = 25          # half of the dock (50 px are visible of 58): a complete pill
POPUP_R = 24
WIDGET_R = 22
WIDGET_GAP = 8        # room for the shadow around a desktop widget (as Breeze: inset 8, margin 14)


def paint(cls: str, alpha: float) -> str:
    return f'class="ColorScheme-{cls}" fill="currentColor" fill-opacity="{fmt(alpha)}"'


def popup(r: float, alpha: float, margin: float, spread: float, strength: float = 1.0) -> str:
    """Popups and tooltips: glass, a fine edge, a soft shadow, the blur mask."""
    sh = Sheet()
    frame(sh, "", r, 0, paint("Background", alpha), paint("Text", 0.13))
    margins(sh, "", margin, margin, margin, margin)
    for side in SIDES:
        horiz = side in ("top", "bottom")
        sh.rect(f"hint-{side}-inset", 4 if horiz else 1e-8, 1e-8 if horiz else 4, 'fill="#00ff00"')
    frame(sh, "mask", r, 0, 'fill="#000000"', None)
    shadow(sh, r, spread, strength)
    sh.rect("hint-tile-center", 5, 5, 'fill="#ff6600"')
    return sh.svg()


def soft_edge(sheet: Sheet, prefix: str, r: float, gap: float, fill: str, edge: str) -> None:
    """A rounded frame with its own soft shadow in the gap around it (desktop widgets)."""
    p = prefix + "-" if prefix else ""
    t = gap + r
    levels = [(o, a * 0.55) for o, a in SHADOW_STOPS]
    for c in CORNERS:
        cx, cy, _ = quarter(c, r, t, gap, gap)
        gid = f"wg-{p}{c}"
        stops = "".join(f'<stop offset="{fmt((r + o * gap) / t)}" stop-color="#000000" stop-opacity="{fmt(a)}"/>'
                        for o, a in levels)
        sheet.defs.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="{fmt(cx)}" cy="{fmt(cy)}" '
                          f'r="{fmt(t)}">{stops}</radialGradient>')
        sheet.group(p + c, t, t, f'<path d="{ring_path(cx, cy, t, r, c)}" fill="url(#{gid})"/>'
                                 f'<path d="{disk_path(cx, cy, r, c)}" {fill}/>'
                                 f'<path d="{ring_path(cx, cy, r, r - 1, c)}" {edge}/>')
    for s in SIDES:
        horiz = s in ("top", "bottom")
        w, h = (24, t) if horiz else (t, 24)
        gid = f"wg-{p}{s}"
        x1, y1, x2, y2, out, area, line = {
            "top": (0, gap, 0, 0, (0, 0, w, gap), (0, gap, w, r), (0, gap, w, 1)),
            "bottom": (0, r, 0, t, (0, r, w, gap), (0, 0, w, r), (0, r - 1, w, 1)),
            "left": (gap, 0, 0, 0, (0, 0, gap, h), (gap, 0, r, h), (gap, 0, 1, h)),
            "right": (r, 0, t, 0, (r, 0, gap, h), (0, 0, r, h), (r - 1, 0, 1, h)),
        }[s]
        stops = "".join(f'<stop offset="{fmt(o)}" stop-color="#000000" stop-opacity="{fmt(a)}"/>' for o, a in levels)
        sheet.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x1}" y1="{y1}" '
                          f'x2="{x2}" y2="{y2}">{stops}</linearGradient>')
        boxes = ((out, f'fill="url(#{gid})"'), (area, fill), (line, edge))
        sheet.group(p + s, w, h, "".join(f'<rect x="{fmt(b[0])}" y="{fmt(b[1])}" width="{fmt(b[2])}" '
                                         f'height="{fmt(b[3])}" {style}/>' for b, style in boxes))
    sheet.group(p + "center", 24, 24, f'<rect width="24" height="24" {fill}/>')


def widget(alpha: float, glass: float | None) -> str:
    """Widgets on the desktop and the menus of widgets."""
    sh = Sheet()
    edge = paint("Text", 0.12)
    kinds = [("", alpha)] + ([("blurred", glass)] if glass is not None else [])
    for prefix, a in kinds:
        p = prefix + "-" if prefix else ""
        soft_edge(sh, prefix, WIDGET_R, WIDGET_GAP, paint("Background", a), edge)
        margins(sh, prefix, 16, 16, 16, 16)
        for side in SIDES:
            horiz = side in ("top", "bottom")
            sh.rect(f"{p}hint-{side}-inset", 4 if horiz else WIDGET_GAP, WIDGET_GAP if horiz else 4)
    if glass is not None:
        frame(sh, "blurred-mask", WIDGET_R, WIDGET_GAP, 'fill="#ffffff"', None)
    return sh.svg()


def heading() -> str:
    """Header and footer of popups: see-through, only a fine line to the content."""
    sh = Sheet()
    line = paint("Text", 0.10)
    for kind in ("header", "footer"):
        for c in CORNERS + SIDES + ("center",):
            w = 6 if "left" in c or "right" in c else 32
            h = 6 if "top" in c or "bottom" in c else 32
            body = ""
            if c == ("bottom" if kind == "header" else "top"):
                body = f'<rect y="{5 if kind == "header" else 0}" width="32" height="1" {line}/>'
            sh.group(f"{kind}-{c}", w, h, body)
    margins(sh, "", 6, 6, 6, 6)
    sh.rect("hint-stretch-borders", 5, 5)
    return sh.svg()


def highlights() -> str:
    """Behind list entries (start menu, calendar, status icons)."""
    sh = Sheet()
    looks = {"normal": ("Text", 0.004, None), "hover": ("Highlight", 0.20, None),
             "selected": ("Highlight", 0.30, None), "selected+hover": ("Highlight", 0.38, None)}
    for name, (cls, alpha, _) in looks.items():
        frame(sh, name, 11, 0, paint(cls, alpha), None, side_len=20)
        margins(sh, name, 5, 5, 5, 5)
    sh.rect("hint-tile-center", 5, 5)
    return sh.svg()


FIELD_R = 11           # text fields and buttons
RING = 1e-8            # rings lie exactly on the edge: Plasma draws them larger by their margins


def fields() -> str:
    """Text fields, for example the search in the start menu and the password on the login screen."""
    sh = Sheet()
    looks = {"base": ("Text", 0.06, ("Text", 0.14)), "hover": ("Text", 0.0, ("Highlight", 0.55)),
             "focus": ("Text", 0.0, ("Highlight", 0.95)), "focusframe": ("Highlight", 0.0, ("Highlight", 0.95))}
    for name, (cls, alpha, edge) in looks.items():
        frame(sh, name, FIELD_R, 0, paint(cls, alpha), paint(*edge), 1.0 if name == "base" else 1.5, side_len=20)
        margins(sh, name, *((6, 6, 8, 8) if name == "base" else (RING,) * 4))
    sh.rect("hint-tile-center", 5, 5)
    sh.rect("hint-focus-over-base", 5, 5)
    return sh.svg()


def buttons() -> str:
    """Buttons in popups, on the login and lock screen: round glass like the text fields."""
    sh = Sheet()
    looks = {"shadow": ("Text", 0.0, None), "normal": ("Text", 0.08, ("Text", 0.14)),
             "hover": ("Text", 0.0, ("Highlight", 0.55)), "focus": ("Text", 0.0, ("Highlight", 0.95)),
             "pressed": ("Highlight", 0.32, ("Highlight", 0.95)),
             "toolbutton-hover": ("Highlight", 0.18, None), "toolbutton-focus": ("Text", 0.0, ("Highlight", 0.95)),
             "toolbutton-pressed": ("Highlight", 0.32, None)}
    for name, (cls, alpha, edge) in looks.items():
        solid = name in ("normal", "pressed", "toolbutton-hover", "toolbutton-pressed")
        frame(sh, name, FIELD_R, 0, paint(cls, alpha), paint(*edge) if edge else None,
              1.0 if name == "normal" else 1.5, side_len=20)
        margins(sh, name, *((RING if not solid else 4 if "tool" in name else 6,) * 4))   # as Breeze
    frame(sh, "mask-normal", FIELD_R, 0, 'fill="#000000"', None, side_len=20)
    sh.rect("hint-tile-center", 5, 5)
    return sh.svg()


# ------------------------------------------------------------------ files
METADATA = {
    "KPlugin": {
        "Authors": [{"Name": "NovaOS Project"}],
        "Category": "",
        "Description": "Round glass dock for NovaOS (based on Breeze)",
        "Description[de]": "Runde Glas-Taskleiste für NovaOS (auf Basis von Breeze)",
        "EnabledByDefault": True,
        "Id": "novaos",
        "License": "LGPL",
        "Name": "NovaOS",
        "Version": "2.0",
        "Website": "https://github.com/superali99-tech/Hanse-1-Betriebssystem-",
    },
    "X-Plasma-API": "5.0",
}

PLASMARC = """[Settings]
FallbackTheme=default
FallbackImageSet=default

[ContrastEffect]
enabled=true
contrast=0.2
saturation=10

[AdaptiveTransparency]
enabled=true
"""


def write(rel: str, text: str, out: str = OUT) -> None:
    path = os.path.join(out, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("wrote", os.path.relpath(path, ROOT))


def main() -> None:
    write("metadata.json", json.dumps(METADATA, indent=4, ensure_ascii=False) + "\n")
    write("plasmarc", PLASMARC)
    write("widgets/panel-background.svg", panel(opaque=False))
    write("solid/widgets/panel-background.svg", panel(opaque=True))
    write("widgets/tasks.svg", tasks())

    plugin = dict(METADATA["KPlugin"], Id="novaos3", Name="NovaOS 3", Version="3.0")
    plugin["Description"] = "Round glass design for NovaOS 3 (based on Breeze)"
    plugin["Description[de]"] = "Rundes Glas-Design für NovaOS 3 (auf Basis von Breeze)"
    files = {
        "metadata.json": json.dumps(dict(METADATA, KPlugin=plugin), indent=4, ensure_ascii=False) + "\n",
        "plasmarc": PLASMARC,
        "widgets/panel-background.svg": panel(opaque=False, r=DOCK3_R, strength=0.7),
        "solid/widgets/panel-background.svg": panel(opaque=True, r=DOCK3_R, strength=0.7),
        "widgets/tasks.svg": tasks(),
        "dialogs/background.svg": popup(POPUP_R, 0.97, 8, 28, 0.6),
        "translucent/dialogs/background.svg": popup(POPUP_R, 0.80, 8, 28, 0.6),
        "solid/dialogs/background.svg": popup(POPUP_R, 1.0, 8, 28, 0.6),
        "opaque/dialogs/background.svg": popup(1.5, 1.0, 8, 2, 0.0),
        "widgets/tooltip.svg": popup(12, 0.97, 6, 14, 0.55),
        "translucent/widgets/tooltip.svg": popup(12, 0.86, 6, 14, 0.55),
        "solid/widgets/tooltip.svg": popup(12, 1.0, 6, 14, 0.55),
        "opaque/widgets/tooltip.svg": popup(1.5, 1.0, 6, 2, 0.0),
        "widgets/background.svg": widget(0.92, None),
        "translucent/widgets/background.svg": widget(0.92, 0.62),
        "solid/widgets/background.svg": widget(1.0, None),
        "widgets/plasmoidheading.svg": heading(),
        "widgets/viewitem.svg": highlights(),
        "widgets/lineedit.svg": fields(),
        "widgets/button.svg": buttons(),
    }
    for rel, text in files.items():
        write(rel, text, OUT3)


if __name__ == "__main__":
    main()
