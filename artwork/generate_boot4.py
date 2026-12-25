#!/usr/bin/env python3
"""Pictures of the boot screen of NovaOS 4 "Quasar" (packages/novaos-4/boot/novaos4.script).

    python3 artwork/generate_boot4.py       needs Pillow, rsvg-convert and the font Inter
"""
from __future__ import annotations

import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

import generate_supernova as nova
from generate_supernova import AA, INTER, save, soft_light

ROOT = nova.ROOT
OUT = os.path.join(ROOT, "packages", "novaos-4", "root", "usr", "share", "plymouth", "themes", "novaos4")
STAR = os.path.join(ROOT, "packages", "novaos-4", "look", "star.svg")
WAY = [(255, 180, 94), (255, 93, 126), (164, 76, 240), (64, 122, 255)]      # amber - pink - violet - blue


def colour(t: float) -> tuple[int, int, int]:
    t = min(max(t, 0), 0.9999) * (len(WAY) - 1)
    a, b, k = WAY[int(t)], WAY[int(t) + 1], t % 1
    return tuple(int(a[i] * (1 - k) + b[i] * k) for i in range(3))


def slope(w: int, h: int) -> Image.Image:
    line = Image.new("RGB", (w, 1))
    for x in range(w):
        line.putpixel((x, 0), colour(x / max(1, w - 1)))
    return line.resize((w, h))


def wordmark() -> Image.Image:
    """NovaOS 4, the 4 in the colours of the orbit."""
    font = ImageFont.truetype(INTER, 74 * AA)
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    w1, w2, space = probe.textlength("NovaOS", font=font), probe.textlength("4", font=font), 0.36 * 74 * AA
    w, h = int(w1 + space + w2 + 8 * AA), 100 * AA
    img, base, four = Image.new("RGBA", (w, h)), Image.new("L", (w, h)), Image.new("L", (w, h))
    ImageDraw.Draw(base).text((4 * AA, h / 2), "NovaOS", font=font, fill=255, anchor="lm")
    left = 4 * AA + w1 + space
    ImageDraw.Draw(four).text((left, h / 2), "4", font=font, fill=255, anchor="lm")
    img.paste((255, 255, 255, 255), (0, 0), base)
    paint = Image.new("RGB", (w, h))
    paint.paste(slope(int(w2) + 1, h), (int(left), 0))
    img.paste(paint.convert("RGBA"), (0, 0), four)
    return img.resize((w // AA, h // AA), Image.LANCZOS)


def glow(size: int) -> Image.Image:
    out = Image.new("RGBA", (size, size))
    for c, dx, dy, r, strength in ((WAY[0], -.17, .09, .55, .34), (WAY[1], -.07, .05, .60, .36), (WAY[3], .17, -.09, .62, .46), (WAY[2], .02, 0, .74, .50)):
        n = int(size * r)
        out.alpha_composite(soft_light(n, 0.0, c, strength, white=0.0), (int(size * (.5 + dx) - n / 2), int(size * (.5 + dy) - n / 2)))
    return out


def line(w: int, h: int, full: bool) -> Image.Image:
    mask = Image.new("L", (w * AA, h * AA))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * AA - 1, h * AA - 1), radius=h * AA // 2, fill=255 if full else 40)
    mask = mask.resize((w, h), Image.LANCZOS)
    out = slope(w, h).convert("RGBA") if full else Image.new("RGBA", (w, h), (255, 255, 255, 255))
    out.putalpha(mask)
    return out


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    star = os.path.join(OUT, "star.png")
    subprocess.run(["rsvg-convert", "-w", "384", "-h", "384", "-o", star, STAR], check=True)
    save(Image.open(star).convert("RGBA"), OUT, "star.png")
    for i in range(8):
        save(soft_light(64, 0.26, colour(i / 7), 0.85, white=0.38), OUT, f"dot{i}.png")
    save(glow(560), OUT, "glow.png")
    save(wordmark(), OUT, "wordmark.png")
    save(line(840, 12, False), OUT, "line.png")
    save(line(840, 12, True), OUT, "linefull.png")


if __name__ == "__main__":
    main()
