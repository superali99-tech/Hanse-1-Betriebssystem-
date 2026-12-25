#!/usr/bin/env python3
"""NovaOS 4 "Quasar": desktop theme "novaos4", colour schemes, shadow of the windows.

The taskbar goes from edge to edge at the bottom of the screen; open apps have a small line below their
icon. Shapes of generate_plasma_theme.py are used again with other sizes. Colours come from the colour
scheme, so light, dark and the accent colour of the user work everywhere.

    python3 artwork/generate_nova4.py [/usr/share/color-schemes of KDE Breeze]
"""
from __future__ import annotations

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

import generate_plasma_theme as g
from generate_plasma_theme import CORNERS, SIDES, Sheet, fmt, frame, margins, paint

ROOT = g.ROOT
SHARE = os.path.join(ROOT, "packages", "novaos-4", "root", "usr", "share")
THEME = os.path.join(SHARE, "plasma", "desktoptheme", "novaos4")
FRAME = os.path.join(SHARE, "kwin", "decorations", "kwin4_decoration_qml_novaos4", "contents", "ui")

BAR_R = 14        # only when the taskbar floats (Settings > Taskbar); otherwise it has no corners
POPUP_R = 14
TILE_R = 7


# ------------------------------------------------------------------ taskbar
def bar(opaque: bool) -> str:
    sh = Sheet()
    frame(sh, "", BAR_R, 0, paint("Background", 1.0 if opaque else 0.80), paint("Text", 0.12))
    margins(sh, "", 4, 4, 8, 8)
    for side in SIDES:
        horiz = side in ("top", "bottom")
        sh.rect(f"hint-{side}-inset", 4 if horiz else 1e-8, 1e-8 if horiz else 4, 'fill="#00ff00"')
    frame(sh, "mask", BAR_R, 0, 'fill="#000000"', None)
    g.shadow(sh, BAR_R, 14, 0.55)
    sh.group("thick-center", 32, 32, '<rect width="32" height="32" class="ColorScheme-Background" fill="currentColor"/>')
    margins(sh, "thick", 4, 4, 8, 8)
    sh.rect("hint-tile-center", 5, 5, 'fill="#ff6600"')
    return sh.svg()


def corner_box(c: str, w: float, h: float, r: float, gap: float) -> str:
    """The part of a rounded box that lies in a corner tile of w x h."""
    x0, x1 = (gap, w) if "left" in c else (0, w - gap)
    y0, y1 = (gap, h) if "top" in c else (0, h - gap)
    p = {
        "topleft": f"M{fmt(x0)},{fmt(y1)} V{fmt(y0 + r)} A{fmt(r)},{fmt(r)} 0 0 1 {fmt(x0 + r)},{fmt(y0)} H{fmt(x1)} V{fmt(y1)} Z",
        "topright": f"M{fmt(x0)},{fmt(y0)} H{fmt(x1 - r)} A{fmt(r)},{fmt(r)} 0 0 1 {fmt(x1)},{fmt(y0 + r)} V{fmt(y1)} H{fmt(x0)} Z",
        "bottomleft": f"M{fmt(x0)},{fmt(y0)} V{fmt(y1 - r)} A{fmt(r)},{fmt(r)} 0 0 0 {fmt(x0 + r)},{fmt(y1)} H{fmt(x1)} V{fmt(y0)} Z",
        "bottomright": f"M{fmt(x0)},{fmt(y1)} H{fmt(x1 - r)} A{fmt(r)},{fmt(r)} 0 0 0 {fmt(x1)},{fmt(y1 - r)} V{fmt(y0)} H{fmt(x0)} Z",
    }
    return p[c]


def tile(sh: Sheet, prefix: str, corner: float, fill: str | None, line: str | None) -> None:
    """Behind the icon of an app: a rounded tile and a line at the bottom that is as wide as the space
    between the corner pieces (corner: their width)."""
    gap, ch, thick, side = 1.0, 13.0, 3.0, 6.0
    y = ch - thick - gap
    for c in CORNERS:
        body = f'<path d="{corner_box(c, corner, ch, TILE_R, gap)}" {fill}/>' if fill else ""
        if line and c.startswith("bottom"):      # round ends of the line
            x, sweep = (corner, 0) if "left" in c else (0, 1)
            body += f'<path d="M{fmt(x)},{fmt(y)} A{thick / 2},{thick / 2} 0 0 {sweep} {fmt(x)},{fmt(y + thick)} Z" {line}/>'
        sh.group(f"{prefix}-{c}", corner, ch, body)
    for s in SIDES:
        w, h = (side, ch) if s in ("top", "bottom") else (corner, side)
        x0, y0 = (gap if s == "left" else 0), (gap if s == "top" else 0)
        x1, y1 = w - (gap if s == "right" else 0), h - (gap if s == "bottom" else 0)
        body = f'<rect x="{fmt(x0)}" y="{fmt(y0)}" width="{fmt(x1 - x0)}" height="{fmt(y1 - y0)}" {fill}/>' if fill else ""
        if line and s == "bottom":
            body += f'<rect x="0" y="{fmt(y)}" width="{side}" height="{thick}" {line}/>'
        sh.group(f"{prefix}-{s}", w, h, body)
    sh.group(f"{prefix}-center", side, side, f'<rect width="{side}" height="{side}" {fill}/>' if fill else "")


def tasks() -> str:
    sh = Sheet()
    looks = {   # name: width of the corners, tile, line
        "normal": (18, None, paint("Text", 0.42)),
        "minimized": (18, None, paint("Text", 0.42)),
        "hover": (18, paint("Text", 0.10), paint("Text", 0.50)),
        "focus": (13, paint("Text", 0.12), paint("Highlight", 1.0)),
        "focus-hover": (13, paint("Text", 0.17), paint("Highlight", 1.0)),
        "attention": (13, paint("NeutralText", 0.30), paint("NeutralText", 1.0)),
        "progress": (13, paint("Highlight", 0.26), None),
    }
    for name, (corner, fill, line) in looks.items():
        tile(sh, name, corner, fill, line)
    margins(sh, "normal", 7, 7, 7, 7)
    for side in SIDES:                                      # several windows: no extra badge, the line is enough
        sh.group("group-expander-" + side, 11, 11, "")
    return sh.svg()


def opened() -> str:
    """The mark of an open popup in the taskbar (calendar, status icons): a tile instead of a line."""
    sh = Sheet()
    for side in ("north", "south", "east", "west"):
        frame(sh, f"{side}-active-tab", TILE_R, 0, paint("Text", 0.10), None, side_len=8)
    frame(sh, "active-tab", TILE_R, 0, paint("Text", 0.10), None, side_len=8)
    return sh.svg()


# ------------------------------------------------------------------ popups, lists, fields
def lists() -> str:
    sh = Sheet()
    looks = {"normal": ("Text", 0.004), "hover": ("Text", 0.09), "selected": ("Highlight", 0.30), "selected+hover": ("Highlight", 0.38)}
    for name, (cls, alpha) in looks.items():
        frame(sh, name, TILE_R, 0, paint(cls, alpha), None, side_len=20)
        margins(sh, name, 5, 5, 5, 5)
    sh.rect("hint-tile-center", 5, 5)
    return sh.svg()


def with_radius(make, r: float):
    """fields() and buttons() of the older theme with another radius."""
    old, g.FIELD_R = g.FIELD_R, r
    try:
        return make()
    finally:
        g.FIELD_R = old


def widgets(alpha: float, glass: float | None) -> str:
    old, g.WIDGET_R = g.WIDGET_R, 16
    try:
        return g.widget(alpha, glass)
    finally:
        g.WIDGET_R = old


def theme() -> None:
    plugin = dict(g.METADATA["KPlugin"], Id="novaos4", Name="NovaOS 4", Version="4.0")
    plugin["Description"] = "Taskbar from edge to edge and clear glass for NovaOS 4 (based on Breeze)"
    plugin["Description[de]"] = "Taskleiste über die ganze Breite und klares Glas für NovaOS 4 (auf Basis von Breeze)"
    files = {
        "metadata.json": json.dumps(dict(g.METADATA, KPlugin=plugin), indent=4, ensure_ascii=False) + "\n",
        "plasmarc": g.PLASMARC,
        "widgets/panel-background.svg": bar(False),
        "solid/widgets/panel-background.svg": bar(True),
        "widgets/tasks.svg": tasks(),
        "widgets/tabbar.svg": opened(),
        "dialogs/background.svg": g.popup(POPUP_R, 0.98, 8, 26, 0.75),
        "translucent/dialogs/background.svg": g.popup(POPUP_R, 0.84, 8, 26, 0.75),
        "solid/dialogs/background.svg": g.popup(POPUP_R, 1.0, 8, 26, 0.75),
        "opaque/dialogs/background.svg": g.popup(1.5, 1.0, 8, 2, 0.0),
        "widgets/tooltip.svg": g.popup(9, 0.98, 6, 12, 0.6),
        "translucent/widgets/tooltip.svg": g.popup(9, 0.92, 6, 12, 0.6),
        "solid/widgets/tooltip.svg": g.popup(9, 1.0, 6, 12, 0.6),
        "opaque/widgets/tooltip.svg": g.popup(1.5, 1.0, 6, 2, 0.0),
        "widgets/background.svg": widgets(0.94, None),
        "translucent/widgets/background.svg": widgets(0.94, 0.66),
        "solid/widgets/background.svg": widgets(1.0, None),
        "widgets/plasmoidheading.svg": g.heading(),
        "widgets/viewitem.svg": lists(),
        "widgets/lineedit.svg": with_radius(g.fields, 8),
        "widgets/button.svg": with_radius(g.buttons, 8),
    }
    for rel, text in files.items():
        g.write(rel, text, THEME)


# ------------------------------------------------------------------ colours
ACCENT = "47,123,246"
COMMON = {
    "61,174,233": ACCENT,              # accent, focus, hover
    "163,212,250": "168,203,255",
    "41,128,185": "24,98,222",         # links (light)
    "29,153,243": "106,167,255",       # links (dark)
    "26,83,113": "28,62,122",
    "155,89,182": "176,96,226",        # visited links
}
LIGHT = {
    "239,240,241": "243,245,249",      # window
    "227,229,231": "236,239,245",
    "222,224,226": "236,239,245",      # header
    "247,247,247": "249,250,252",
    "35,38,41": "27,30,37",            # text
    "112,125,138": "100,108,122",
}
DARK = {
    "32,35,38": "28,30,36",            # window
    "41,44,48": "22,24,29",            # header
    "20,22,24": "19,20,25",            # view
    "29,31,34": "24,26,31",
    "49,54,59": "43,46,54",            # button
    "252,252,252": "243,244,248",      # text
    "161,169,177": "154,160,173",
}
# marked lines: a little darker than the accent, so that every text on it is easy to read
SELECTION = {
    "BackgroundNormal": "33,104,226", "BackgroundAlternate": "28,88,196", "ForegroundInactive": "214,226,250",
    "ForegroundLink": "255,221,150", "ForegroundNegative": "255,205,210", "ForegroundNeutral": "255,224,178",
    "ForegroundPositive": "200,245,215", "ForegroundVisited": "232,214,255",
}


def scheme(source: str, ident: str, name: str, mapping: dict[str, str]) -> None:
    with open(source, encoding="utf-8") as fh:
        text = fh.read()
    out, group = [], ""
    for line in text.splitlines():
        if line.startswith("Name[") or line.startswith("# SPDX-FileCopyrightText"):
            continue
        if line.startswith(("ColorScheme=", "Name=")):
            continue
        group = line.strip() if line.startswith("[") else group
        if line.strip() == "[General]":
            line = f"[General]\nColorScheme={ident}\nName={name}"
        elif "=" in line:
            key, val = line.split("=", 1)
            line = f"{key}={ {**COMMON, **mapping}.get(val, val)}"
            if group == "[Colors:Selection]":
                line = f"{key}={SELECTION.get(key, line.split('=', 1)[1])}"
        out.append(line)
    text = "\n".join(out).lstrip("\n") + "\n"
    head = mapping["222,224,226"] if ident.endswith("Light") else mapping["41,44,48"]
    text = text[:text.index("[WM]")] + "[WM]\n" + "".join(
        f"{k}={v}\n" for k, v in (("activeBackground", head), ("activeBlend", head), ("inactiveBackground", head), ("inactiveBlend", head),
                                  ("activeForeground", "27,30,37" if ident.endswith("Light") else "243,244,248"),
                                  ("inactiveForeground", "118,126,140")))
    path = os.path.join(SHARE, "color-schemes", ident + ".colors")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# NovaOS 4 colour scheme, derived from KDE Breeze (LGPL-2.0-or-later).\n"
                 "# Generated by artwork/generate_nova4.py\n" + text)
    print("wrote", os.path.relpath(path, ROOT))


# ------------------------------------------------------------------ shadow of the windows
def window_shadow(name: str, spread: int, strength: float, down: int) -> None:
    """A picture in nine parts for BorderImage: the soft shadow around a window with round corners."""
    r, mid = 10, 24
    size = 2 * (spread + r) + mid
    k = 4
    m = Image.new("L", (size * k, size * k))
    ImageDraw.Draw(m).rounded_rectangle((spread * k, (spread + down) * k, (size - spread) * k, (size - spread + down) * k), r * k, fill=255)
    near = m.filter(ImageFilter.GaussianBlur(spread * k * 0.14))
    far = m.filter(ImageFilter.GaussianBlur(spread * k * 0.36))
    a = Image.blend(near, far, 0.68).resize((size, size), Image.LANCZOS).point(lambda v: int(v * strength))
    # no step at the outer edge
    out = Image.new("RGBA", (size, size))
    px, src = out.load(), a.load()
    for y in range(size):
        for x in range(size):
            edge = min(x, y, size - 1 - x, size - 1 - y)
            px[x, y] = (0, 0, 0, int(src[x, y] * min(1.0, edge / 6)))
    os.makedirs(FRAME, exist_ok=True)
    out.save(os.path.join(FRAME, name), optimize=True)
    print("wrote", name, out.size)


def main() -> None:
    theme()
    window_shadow("shadow-active.png", 34, 0.62, 8)
    window_shadow("shadow-inactive.png", 34, 0.36, 5)
    if len(sys.argv) > 1:
        scheme(os.path.join(sys.argv[1], "BreezeLight.colors"), "QuasarLight", "Quasar Light", LIGHT)
        scheme(os.path.join(sys.argv[1], "BreezeDark.colors"), "QuasarDark", "Quasar Dark", DARK)


if __name__ == "__main__":
    main()
