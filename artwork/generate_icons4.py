#!/usr/bin/env python3
"""NovaOS 4 icons: logo of the start button, app icons and folders, as free shapes with depth.

Everything is drawn here as SVG (grid 128). Icon theme "NovaQuasar"; what is missing comes from Breeze.

    python3 artwork/generate_icons4.py [--sheet OUT.png]
"""
from __future__ import annotations

import math
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARE = os.path.join(ROOT, "packages", "novaos-4", "root", "usr", "share")
THEME = os.path.join(SHARE, "icons", "NovaQuasar")
FIRE = ("#ffb45e", "#ff5d7e", "#a44cf0", "#3f7bff")      # the disk of the quasar


def lin(i: str, *stops, x1=0, y1=0, x2=0, y2=1) -> str:
    """Gradient; a stop is a colour, (colour, opacity) or (place, colour[, opacity])."""
    out = []
    for n, s in enumerate(stops):
        s = (s,) if isinstance(s, str) else s
        at = n / (len(stops) - 1)
        if not isinstance(s[0], str):
            at, s = s[0], s[1:]
        o = f' stop-opacity="{s[1]}"' if len(s) > 1 else ""
        out.append(f'<stop offset="{at:g}" stop-color="{s[0]}"{o}/>')
    return f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{"".join(out)}</linearGradient>'


def rad(i: str, *stops, cx=.5, cy=.5, r=.5) -> str:
    return lin(i, *stops).replace("linearGradient", "radialGradient").replace('x1="0" y1="0" x2="0" y2="1"', f'cx="{cx}" cy="{cy}" r="{r}"')


def svg(defs: str, body: str, box: str = "0 0 128 128") -> str:
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="{box}"><defs>{defs}</defs>{body}</svg>\n'


def star(cx: float, cy: float, r: float, waist: float = 0.10) -> str:
    """The four-pointed star of NovaOS."""
    w = r * waist
    return (f"M{cx} {cy - r:g}C{cx + w:g} {cy - r * .42:g} {cx + r * .42:g} {cy - w:g} {cx + r:g} {cy}"
            f"C{cx + r * .42:g} {cy + w:g} {cx + w:g} {cy + r * .42:g} {cx} {cy + r:g}"
            f"C{cx - w:g} {cy + r * .42:g} {cx - r * .42:g} {cy + w:g} {cx - r:g} {cy}"
            f"C{cx - r * .42:g} {cy - w:g} {cx - w:g} {cy - r * .42:g} {cx} {cy - r:g}Z")


def half_ring(rx: float, ry: float, top: bool) -> str:
    return f"M{-rx} 0A{rx} {ry} 0 0 {1 if top else 0} {rx} 0"


def logo() -> str:
    """Star with the disk of the quasar around it: behind the star at the top, in front at the bottom."""
    defs = (lin("d", FIRE[0], (.38, FIRE[1]), (.68, FIRE[2]), FIRE[3], x2=1, y2=0)
            + lin("s", "#ffffff", (.45, "#dbe7ff"), "#6ea4ff") + rad("g", ("#7aa7ff", .55), ("#7aa7ff", 0)))
    ring = f'fill="none" stroke="url(#d)" stroke-width="9.5" stroke-linecap="round"'
    return svg(defs, f'<circle cx="64" cy="64" r="46" fill="url(#g)"/><g transform="translate(64 64) rotate(-24)"><path d="{half_ring(56, 19, True)}" {ring} opacity=".82"/></g>'
                     f'<path d="{star(64, 64, 46, .17)}" fill="url(#s)"/><g transform="translate(64 64) rotate(-24)"><path d="{half_ring(56, 19, False)}" {ring}/></g>')


def start() -> str:
    """The start button: like the logo, but dark enough for a light taskbar as well."""
    defs = (lin("d", FIRE[0], (.38, FIRE[1]), (.68, FIRE[2]), FIRE[3], x2=1, y2=0) + lin("s", "#8ab6ff", (.5, "#3f7bff"), "#5b3df0", x2=.6))
    ring = 'fill="none" stroke="url(#d)" stroke-width="11.5" stroke-linecap="round"'
    return svg(defs, f'<g transform="translate(64 64) rotate(-24)"><path d="{half_ring(56, 20, True)}" {ring} opacity=".85"/></g>'
                     f'<path d="{star(64, 64, 50, .22)}" fill="url(#s)"/><g transform="translate(64 64) rotate(-24)"><path d="{half_ring(56, 20, False)}" {ring}/></g>')


# ------------------------------------------------------------------ folders
def folder(mark: str = "", back=("#2f6fe8", "#1c49b8"), front=("#8ccbff", "#3f86f7"), paper: bool = True) -> str:
    defs = lin("b", *back) + lin("f", *front) + lin("p", "#ffffff", "#dfe9fb") + lin("e", ("#ffffff", .75), ("#ffffff", 0))
    body = '<path d="M12 32a10 10 0 0 1 10-10h25a10 10 0 0 1 7.4 3.3L61 32h45a10 10 0 0 1 10 10v52a10 10 0 0 1-10 10H22a10 10 0 0 1-10-10z" fill="url(#b)"/>'
    if paper:
        body += '<rect x="22" y="38" width="84" height="40" rx="5" fill="url(#p)"/>'
    body += ('<path d="M8 58a9 9 0 0 1 9-9h94a9 9 0 0 1 9 9.700l-3.200 39.500a10 10 0 0 1-10 9.200H21.200a10 10 0 0 1-10-9.200z" fill="url(#f)"/>'
             '<path d="M17 49h94a9 9 0 0 1 9 9.700l-.1 1.300a9 9 0 0 0-8.900-8.200H17a9 9 0 0 0-8.900 8.200L8 58a9 9 0 0 1 9-9z" fill="url(#e)"/>')
    return svg(defs, body + mark)


INK = 'fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"'
MARKS = {
    "folder": "",
    "folder-documents": f'<path d="M48 70h32M48 82h32M48 94h20" {INK}/>',
    "folder-download": f'<path d="M64 64v27M52 81l12 12 12-12" {INK}/>',
    "folder-pictures": f'<rect x="43" y="63" width="42" height="32" rx="6" {INK}/><path d="M47 91l13-13 9 8 6-5 8 8" {INK}/><circle cx="73" cy="73" r="3.500" fill="#fff"/>',
    "folder-music": f'<path d="M56 91V67l22-5v24" {INK}/><ellipse cx="50" cy="91" rx="7" ry="5.500" fill="#fff"/><ellipse cx="72" cy="86" rx="7" ry="5.500" fill="#fff"/>',
    "folder-videos": '<path d="M53 65.500a4 4 0 0 1 6-3.500l24 14a4 4 0 0 1 0 7l-24 14a4 4 0 0 1-6-3.500z" fill="#fff"/>',
    "folder-publicshare": f'<circle cx="64" cy="71" r="7" {INK}/><path d="M48 95c2-10 8-13 16-13s14 3 16 13" {INK}/>',
    "folder-templates": f'<rect x="46" y="62" width="36" height="34" rx="5" {INK}/><path d="M46 74h36M59 74v22" {INK}/>',
    "folder-games": f'<path d="M50 69h28a11 11 0 0 1 10 15l-2 6c-2 5-7 5-10 1l-4-5H56l-4 5c-3 4-8 4-10-1l-2-6a11 11 0 0 1 10-15z" {INK}/>',
    "folder-cloud": f'<path d="M50 93a10 10 0 0 1 0-20 15 15 0 0 1 28-3 11.500 11.500 0 0 1 1 23z" {INK}/>',
}


def home() -> str:
    defs = lin("a", "#8ccbff", "#3f7bff") + lin("r", FIRE[0], FIRE[1], FIRE[2], x2=1, y2=0) + lin("d", "#ffffff", "#dbe7ff")
    return svg(defs, '<path d="M24 56v44a10 10 0 0 0 10 10h60a10 10 0 0 0 10-10V56L64 24z" fill="url(#a)"/>'
                     '<path d="M52 110V84a12 12 0 0 1 24 0v26z" fill="url(#d)"/>'
                     '<path d="M14 62L58.500 20.500a8 8 0 0 1 11 0L114 62" fill="none" stroke="url(#r)" stroke-width="12" stroke-linecap="round" stroke-linejoin="round"/>')


def desktop() -> str:
    defs = lin("a", "#232a3d", "#0f1320") + lin("d", FIRE[0], (.38, FIRE[1]), (.68, FIRE[2]), FIRE[3], x2=1, y2=0) + lin("s", "#c9d3e6", "#8d9bb6")
    return svg(defs, '<path d="M54 92h20l4 16H50z" fill="url(#s)"/><rect x="38" y="104" width="52" height="8" rx="4" fill="url(#s)"/>'
                     '<rect x="10" y="18" width="108" height="76" rx="11" fill="url(#s)"/><rect x="15" y="23" width="98" height="66" rx="7" fill="url(#a)"/>'
                     f'<g transform="translate(64 55) rotate(-16)"><circle r="13" fill="#05060c"/><ellipse rx="33" ry="8.500" fill="none" stroke="url(#d)" stroke-width="6"/></g>')


def trash(full: bool) -> str:
    defs = lin("a", "#b9c6dc", "#7d8ba6") + lin("l", "#dbe4f3", "#9fadc6") + lin("p", "#ffffff", "#cfdaf0")
    extra = ('<path d="M40 40l10-22 18 6 6 16z" fill="url(#p)"/><path d="M62 40l8-18 20 8-4 10z" fill="#8ccbff"/>' if full else "")
    return svg(defs, extra + '<path d="M28 42h72l-6 63a10 10 0 0 1-10 9H44a10 10 0 0 1-10-9z" fill="url(#a)"/>'
                             '<rect x="20" y="32" width="88" height="13" rx="6.500" fill="url(#l)"/>'
                             + ("" if full else '<path d="M50 32v-6a7 7 0 0 1 7-7h14a7 7 0 0 1 7 7v6" fill="none" stroke="url(#l)" stroke-width="7"/>')
                             + '<path d="M50 60l3 38M78 60l-3 38M64 60v38" stroke="#fff" stroke-opacity=".6" stroke-width="5.500" stroke-linecap="round"/>')


# ------------------------------------------------------------------ apps
def gear_path(cx, cy, r_out, r_in, teeth) -> str:
    pts = []
    for k in range(teeth):
        a = 2 * math.pi * k / teeth - math.pi / 2
        w1, w2 = math.pi / teeth * .62, math.pi / teeth * .92
        for ang, r in ((a - w2, r_in), (a - w1 * .82, r_out), (a + w1 * .82, r_out), (a + w2, r_in)):
            pts.append(f"{cx + r * math.cos(ang):.2f} {cy + r * math.sin(ang):.2f}")
    return "M" + "L".join(pts) + "Z"


def settings() -> str:
    defs = lin("a", "#c3cede", "#6d7c97") + lin("c", "#8ccbff", "#2f6cf0") + lin("i", "#4b5875", "#8c9ab5")
    return svg(defs, f'<path d="{gear_path(64, 64, 55, 42, 9)}" fill="url(#a)" stroke="url(#a)" stroke-width="7" stroke-linejoin="round"/>'
                     '<circle cx="64" cy="64" r="28" fill="url(#i)"/><circle cx="64" cy="64" r="22" fill="url(#c)"/>'
                     f'<path d="{star(64, 64, 15, .16)}" fill="#fff"/>')


def browser() -> str:
    defs = (rad("a", "#9fe4ff", (.45, "#3f8cff"), "#2b2fc8", cx=.34, cy=.28, r=.86)
            + lin("d", FIRE[0], (.38, FIRE[1]), (.68, FIRE[2]), "#7a6bff", x2=1, y2=0) + lin("w", ("#ffffff", .7), ("#ffffff", 0)))
    ring = 'fill="none" stroke="url(#d)" stroke-width="10" stroke-linecap="round"'
    return svg(defs, f'<g transform="translate(64 64) rotate(-22)"><path d="{half_ring(56, 17, True)}" {ring} opacity=".8"/></g>'
                     '<circle cx="64" cy="64" r="39" fill="url(#a)"/>'
                     '<path d="M30 50c10 6 18-2 28 3s4 14 14 16 12-10 26-8" fill="none" stroke="#fff" stroke-opacity=".34" stroke-width="7" stroke-linecap="round"/>'
                     '<ellipse cx="52" cy="42" rx="19" ry="11" transform="rotate(-28 52 42)" fill="url(#w)"/>'
                     f'<g transform="translate(64 64) rotate(-22)"><path d="{half_ring(56, 17, False)}" {ring}/></g>')


def store() -> str:
    defs = lin("a", FIRE[1], FIRE[2], "#5a5cff", x2=.7) + lin("h", "#ffd0a0", FIRE[1]) + lin("e", ("#ffffff", .5), ("#ffffff", 0))
    return svg(defs, '<path d="M42 46V38a22 22 0 0 1 44 0v8" fill="none" stroke="url(#h)" stroke-width="9" stroke-linecap="round"/>'
                     '<path d="M24 42h80a8 8 0 0 1 8 7.200l5 54a10 10 0 0 1-10 11H21a10 10 0 0 1-10-11l5-54a8 8 0 0 1 8-7.200z" fill="url(#a)"/>'
                     '<path d="M24 42h80a8 8 0 0 1 8 7.200l.2 2.400a8 8 0 0 0-8-6.600H24a8 8 0 0 0-8 6.600l.2-2.400A8 8 0 0 1 24 42z" fill="url(#e)"/>'
                     f'<path d="{star(64, 79, 25, .17)}" fill="#fff"/>')


def terminal() -> str:
    defs = lin("a", "#343c4f", "#12151e") + lin("t", "#59657f", "#3b455b") + lin("g", "#5cf0c0", "#3fb8ff", x2=1, y2=0)
    return svg(defs, '<rect x="9" y="18" width="110" height="92" rx="15" fill="url(#a)"/><path d="M24 18h80a15 15 0 0 1 15 15v5H9v-5a15 15 0 0 1 15-15z" fill="url(#t)"/>'
                     '<circle cx="24" cy="28" r="3.600" fill="#ff7a7a"/><circle cx="36" cy="28" r="3.600" fill="#ffc861"/><circle cx="48" cy="28" r="3.600" fill="#64e0a0"/>'
                     '<path d="M30 57l16 14-16 14" fill="none" stroke="url(#g)" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/><path d="M60 88h30" stroke="#fff" stroke-width="8.500" stroke-linecap="round"/>')


def notes() -> str:
    defs = lin("a", "#ffe594", "#ffc64a") + lin("t", "#ffa24a", "#ff7a3d") + lin("f", "#fff3c9", "#ffd672") + lin("p", "#5b8cff", "#3b4fe0")
    return svg(defs, '<path d="M20 26a12 12 0 0 1 12-12h64a12 12 0 0 1 12 12v58L82 114H32a12 12 0 0 1-12-12z" fill="url(#a)"/>'
                     '<path d="M20 26a12 12 0 0 1 12-12h64a12 12 0 0 1 12 12v8H20z" fill="url(#t)"/><path d="M108 84H92a10 10 0 0 0-10 10v20z" fill="url(#f)"/>'
                     '<path d="M36 52h56M36 67h56M36 82h34" stroke="#b9701a" stroke-opacity=".62" stroke-width="6.500" stroke-linecap="round"/>')


def calendar() -> str:
    defs = lin("a", "#ffffff", "#dde6f6") + lin("t", FIRE[1], "#e0365f") + lin("d", "#64a6ff", "#2f6cf0")
    dots = "".join(f'<rect x="{29 + 19 * c}" y="{58 + 17 * r}" width="12" height="10" rx="3.500" fill="{"url(#d)" if (r, c) == (1, 2) else "#a9b6cd"}"/>' for r in range(3) for c in range(4) if (r, c) != (2, 3))
    return svg(defs, '<rect x="13" y="19" width="102" height="96" rx="16" fill="url(#a)"/><path d="M29 19h70a16 16 0 0 1 16 16v12H13V35a16 16 0 0 1 16-16z" fill="url(#t)"/>'
                     '<rect x="35" y="10" width="9" height="20" rx="4.500" fill="#fff"/><rect x="84" y="10" width="9" height="20" rx="4.500" fill="#fff"/>' + dots)


def calculator() -> str:
    defs = lin("a", "#4c5874", "#232a3b") + lin("s", "#c6f0e0", "#7fdcc0") + lin("k", "#ffffff", "#cdd7ea") + lin("o", "#ffb45e", "#ff7a3d")
    keys = "".join(f'<rect x="{31 + 24 * c}" y="{58 + 18 * r}" width="18" height="13" rx="4.500" fill="{"url(#o)" if c == 2 else "url(#k)"}"/>' for r in range(3) for c in range(3))
    return svg(defs, '<rect x="18" y="9" width="92" height="110" rx="17" fill="url(#a)"/><rect x="30" y="21" width="68" height="27" rx="7" fill="url(#s)"/>'
                     '<path d="M74 34h14M81 27v14" stroke="#1d6b55" stroke-width="4.500" stroke-linecap="round"/>' + keys)


def media() -> str:
    defs = lin("a", FIRE[0], FIRE[1], FIRE[2], x2=.8) + rad("w", ("#ffffff", .5), ("#ffffff", 0), cx=.32, cy=.2, r=.6)
    return svg(defs, '<circle cx="64" cy="64" r="54" fill="url(#a)"/><circle cx="64" cy="64" r="54" fill="url(#w)"/>'
                     '<path d="M50 42.500a6 6 0 0 1 9.200-5l32 21.500a6 6 0 0 1 0 10l-32 21.500a6 6 0 0 1-9.200-5z" fill="#fff"/>')


def photos() -> str:
    defs = lin("s", "#5cc6ff", "#b9ecff") + lin("m", "#2fbf8f", "#0f7f74") + lin("n", "#59d99c", "#22a37c") + rad("o", "#fff3b8", "#ffc13d") + lin("f", "#ffffff", "#d8e2f4")
    return svg(defs + '<clipPath id="c"><rect x="16" y="24" width="96" height="80" rx="11"/></clipPath>',
               '<rect x="7" y="15" width="114" height="98" rx="18" fill="url(#f)"/><g clip-path="url(#c)"><rect x="16" y="24" width="96" height="80" fill="url(#s)"/>'
               '<circle cx="88" cy="47" r="11" fill="url(#o)"/><path d="M10 108l34-46a7 7 0 0 1 11 0l36 46z" fill="url(#m)"/><path d="M56 108l25-31a7 7 0 0 1 11 0l26 31z" fill="url(#n)"/></g>')


def taskmanager() -> str:
    defs = lin("a", "#2c3650", "#111522") + lin("g", "#54f0b0", "#36b4ff", x2=1, y2=0) + lin("u", ("#36d4c8", .5), ("#36b4ff", 0))
    line = "M20 78l17-3 12-26 15 44 15-54 11 30 18-5"
    return svg(defs, f'<rect x="8" y="14" width="112" height="100" rx="19" fill="url(#a)"/><path d="M20 44h88M20 64h88M20 84h88" stroke="#fff" stroke-opacity=".08" stroke-width="3"/>'
                     f'<path d="{line}V102H20z" fill="url(#u)"/><path d="{line}" fill="none" stroke="url(#g)" stroke-width="7.500" stroke-linecap="round" stroke-linejoin="round"/>')


def updates() -> str:
    defs = lin("a", "#57e6b4", "#22a7e8", "#3f6cff", x2=.8)
    def arc(a0, a1, r=43):
        p = [(64 + r * math.cos(math.radians(a)), 64 + r * math.sin(math.radians(a))) for a in (a0, a1)]
        return f"M{p[0][0]:.1f} {p[0][1]:.1f}A{r} {r} 0 0 1 {p[1][0]:.1f} {p[1][1]:.1f}"
    ink = 'fill="none" stroke="url(#a)" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"'
    return svg(defs.replace('id="a"', 'id="a" gradientUnits="userSpaceOnUse"').replace('x1="0" y1="0" x2="0.8" y2="1"', 'x1="20" y1="14" x2="104" y2="116"'),
               f'<path d="{arc(190, 318)}" {ink}/><path d="{arc(10, 138)}" {ink}/><path d="M97 15v23H74" {ink}/><path d="M31 113V90h23" {ink}/>'
               f'<path d="{star(64, 64, 22, .17)}" fill="url(#a)"/>')


def help_() -> str:
    defs = lin("a", "#7cc4ff", "#3f7bff", "#5b3df0", x2=.6)
    return svg(defs, '<path d="M64 12c31 0 54 20 54 47s-23 47-54 47c-5 0-10-.6-14.600-1.600L27 116c-3 1.500-6-1-5.200-4.200L25 95C15 86.500 10 73.500 10 59c0-27 23-47 54-47z" fill="url(#a)"/>'
                     '<path d="M50 47c1-9 7-14 15-14s15 5 15 13c0 11-14 11-14 22" fill="none" stroke="#fff" stroke-width="9" stroke-linecap="round"/><circle cx="66" cy="84" r="5.800" fill="#fff"/>')


def about() -> str:
    defs = lin("a", "#8ccbff", "#2f6cf0")
    return svg(defs, '<circle cx="64" cy="64" r="54" fill="url(#a)"/><circle cx="64" cy="39" r="7" fill="#fff"/><path d="M64 58v33" stroke="#fff" stroke-width="12" stroke-linecap="round"/>')


def disk() -> str:
    defs = lin("a", "#d3ddec", "#8494b2") + lin("b", "#51607e", "#2b3448") + lin("l", "#ffffff", "#b9d8ff") + lin("r", FIRE[1], FIRE[2])
    return svg(defs, '<path d="M26 24h64a10 10 0 0 1 9.600 7.200L112 74H8l8.400-42.800A10 10 0 0 1 26 24z" fill="url(#a)"/><rect x="6" y="66" width="108" height="38" rx="12" fill="url(#b)"/>'
                     '<circle cx="26" cy="85" r="5" fill="#5cf0c0"/><rect x="38" y="81.500" width="30" height="7" rx="3.500" fill="#fff" fill-opacity=".35"/>'
                     '<path d="M99 99l15 15" stroke="url(#r)" stroke-width="12" stroke-linecap="round"/><circle cx="86" cy="84" r="20" fill="url(#l)" fill-opacity=".94" stroke="url(#r)" stroke-width="8"/>')


def wifi() -> str:
    defs = lin("a", "#57e6e0", "#3f7bff", "#7a4df5").replace("<linearGradient", '<linearGradient gradientUnits="userSpaceOnUse"').replace('y2="1"', 'y2="116"')
    ink = 'fill="none" stroke="url(#a)" stroke-width="13" stroke-linecap="round"'
    return svg(defs, f'<path d="M12 50a76 76 0 0 1 104 0" {ink}/><path d="M30 71a49 49 0 0 1 68 0" {ink}/><path d="M47 91a25 25 0 0 1 34 0" {ink}/><circle cx="64" cy="106" r="8.500" fill="url(#a)"/>')


def control() -> str:
    defs = lin("a", "#5d8dff", "#6a45f0") + lin("k", "#ffffff", "#dbe4ff")
    rows = "".join(f'<rect x="26" y="{y - 4}" width="76" height="8" rx="4" fill="#fff" fill-opacity=".38"/><circle cx="{x}" cy="{y}" r="11" fill="url(#k)"/>' for x, y in ((46, 40), (82, 64), (58, 88)))
    return svg(defs, '<rect x="9" y="9" width="110" height="110" rx="28" fill="url(#a)"/>' + rows)


def neo() -> str:
    """Neo AI: two stars of NovaOS on top of each other, eight points with a bright heart."""
    defs = (lin("a", "#7df3e1", (.5, "#38b6f5"), "#4a6bff", x1=.1, x2=.9) + lin("b", "#6f8bff", (.55, "#a463ff"), "#ff6fae", x1=.9, x2=.1)
            + rad("g", ("#7fb4ff", .5), ("#7fb4ff", 0)) + rad("c", ("#ffffff", 1), (.35, "#e8fbff", .95), (1, "#a9d8ff", 0)))
    return svg(defs, '<circle cx="64" cy="64" r="50" fill="url(#g)"/>'
                     f'<g transform="rotate(45 64 64)"><path d="{star(64, 64, 47, .2)}" fill="url(#b)"/></g>'
                     f'<path d="{star(64, 64, 60, .19)}" fill="url(#a)"/><circle cx="64" cy="64" r="17" fill="url(#c)"/>')


def neo_sign() -> str:
    """The same sign in one colour, for lists and buttons."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><g fill="#fcfcfc">'
            f'<path d="{star(64, 64, 62, .2)}"/><g transform="rotate(45 64 64)" opacity=".55"><path d="{star(64, 64, 46, .2)}"/></g></g></svg>\n')


APPS = {
    "nova-files": lambda: folder(f'<path d="{star(64, 79, 21, .17)}" fill="#fff"/>'),
    "nova-browser": browser, "nova-store": store, "nova-settings": settings, "nova-terminal": terminal, "nova-notes": notes,
    "nova-calendar": calendar, "nova-calculator": calculator, "nova-media": media, "nova-photos": photos,
    "nova-taskmanager": taskmanager, "nova-updates": updates, "nova-help": help_, "nova-about": about, "nova-disk": disk,
    "nova-wifi": wifi, "nova-control-center": control, "nova-welcome": start, "novaos": start,
}
PLACES = {name: (lambda mark=mark: folder(mark, paper=name == "folder")) for name, mark in MARKS.items()}
PLACES.update({"user-home": home, "user-desktop": desktop, "user-trash": lambda: trash(False), "user-trash-full": lambda: trash(True)})
ALIASES = {
    "folder-documents": ["folder-document", "folder-text"], "folder-download": ["folder-downloads"], "folder-pictures": ["folder-picture", "folder-image", "folder-images"],
    "folder-music": ["folder-sound"], "folder-videos": ["folder-video"], "folder-publicshare": ["folder-public"], "folder-templates": ["folder-template"],
    "folder": ["inode-directory", "folder-open", "folder-blue", "system-file-manager"], "user-home": ["folder-home"], "user-desktop": ["desktop", "folder-desktop"],
}
INDEX = """[Icon Theme]
Name=Nova Quasar
Name[de]=Nova Quasar
Comment=App icons and folders of NovaOS 4
Comment[de]=App-Symbole und Ordner von NovaOS 4
Inherits=breeze,hicolor
Example=folder
FollowsColorScheme=true
DisplayDepth=32
DesktopDefault=48
DesktopSizes=16,22,32,48,64,128,256
ToolbarDefault=22
ToolbarSizes=16,22,32,48
MainToolbarDefault=22
MainToolbarSizes=16,22,32,48
SmallDefault=16
SmallSizes=16,22,32,48
PanelDefault=48
PanelSizes=16,22,32,48,64,128,256
DialogDefault=32
DialogSizes=16,22,32,48,64,128,256
Directories=apps,places

[apps]
Size=64
Context=Applications
Type=Scalable
MinSize=8
MaxSize=512

[places]
Size=64
Context=Places
Type=Scalable
MinSize=22
MaxSize=512
"""


def write(folder_: str, name: str, text: str) -> None:
    os.makedirs(folder_, exist_ok=True)
    with open(os.path.join(folder_, name), "w", encoding="utf-8") as fh:
        fh.write(text)


def main() -> None:
    write(THEME, "index.theme", INDEX)
    for name, make in {**APPS, "nova-neo": neo}.items():
        write(os.path.join(THEME, "apps"), name + ".svg", make())
    for name, make in PLACES.items():
        write(os.path.join(THEME, "places"), name + ".svg", make())
    for name, others in ALIASES.items():
        for other in others:
            path = os.path.join(THEME, "places", other + ".svg")
            if os.path.lexists(path):
                os.unlink(path)
            os.symlink(name + ".svg", path)
    # the logo is also needed where another icon theme is set
    apps = os.path.join(SHARE, "icons", "hicolor", "scalable", "apps")
    write(apps, "start-here-novaos4.svg", start())
    write(apps, "novaos4.svg", logo())
    write(apps, "nova-neo.svg", neo())
    write(apps, "nova-neo-symbolic.svg", neo_sign())
    print(len(APPS) + 1, "apps,", len(PLACES), "places")
    if "--sheet" in sys.argv:
        sheet(sys.argv[sys.argv.index("--sheet") + 1])


def sheet(out: str) -> None:
    from io import BytesIO

    from PIL import Image
    files = [os.path.join(SHARE, "icons", "hicolor", "scalable", "apps", "start-here-novaos4.svg")]
    files += [os.path.join(THEME, "apps", n + ".svg") for n in (*APPS, "nova-neo")] + [os.path.join(THEME, "places", n + ".svg") for n in PLACES]
    cols, cell = 12, 116
    rows = math.ceil(len(files) / cols)
    img = Image.new("RGB", (cols * cell, rows * cell * 2 + 60), (243, 245, 249))
    img.paste((24, 26, 32), (0, 0, cols * cell, rows * cell + 30))
    for part in (0, 1):
        for i, f in enumerate(files):
            for size, dx in ((72, 8), (28, 84)):
                png = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), f], capture_output=True, check=True).stdout
                p = Image.open(BytesIO(png)).convert("RGBA")
                img.paste(p, (i % cols * cell + dx, i // cols * cell + 14 + part * (rows * cell + 30) + (0 if size > 40 else 44)), p)
    img.save(out)


if __name__ == "__main__":
    main()
