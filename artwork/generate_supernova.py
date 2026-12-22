#!/usr/bin/env python3
"""NovaOS 3 boot animation "Supernova": the pictures for the Plymouth theme (novaos.script).

Own design, generated: logo, light dots, sparkling stars, flash, wordmarks (NovaOS, NovaOS 2, NovaOS 3) and the
password field. Everything is drawn twice as large as on a Full HD screen, the theme scales it to the
screen. Needs rsvg-convert (librsvg2-bin) and the Inter font (fonts-inter).
Run from the repository root:  python3 artwork/generate_supernova.py
"""
import os
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO = os.path.join(ROOT, "artwork", "svg", "logo", "novaos-logo.svg")
ONE = os.path.join(ROOT, "packages", "novaos-desktop", "root", "usr", "share", "plymouth", "themes", "novaos")
TWO = os.path.join(ROOT, "packages", "novaos-2", "root", "usr", "share", "plymouth", "themes", "novaos2")
THREE = os.path.join(ROOT, "packages", "novaos-3", "root", "usr", "share", "plymouth", "themes", "novaos3")
INTER = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
VIOLET, LILAC, CYAN = (124, 92, 255), (167, 139, 250), (103, 232, 249)
RING = [(157, 107, 255), (124, 108, 255), (92, 124, 255), (70, 158, 255), (62, 205, 250)]
AA = 4  # supersampling


def save(img: Image.Image, folder: str, name: str) -> None:
    path = os.path.join(folder, name)
    img.save(path, optimize=True)
    print(f"{os.path.relpath(path, ROOT)}: {img.width}x{img.height}, {os.path.getsize(path) / 1024:.1f} KiB")


def soft_light(size: int, core: float, colour, strength: float, white: float = 1.0) -> Image.Image:
    """A light core (white: how white it is) with a coloured halo that fades out before the edge."""
    out = Image.new("RGBA", (size, size))
    px = out.load()
    c = (size - 1) / 2
    for y in range(size):
        for x in range(size):
            d = ((x - c) ** 2 + (y - c) ** 2) ** 0.5 / (size / 2)
            if d >= 1:
                continue
            halo = strength * (1 - d) ** 2.6
            hard = min(1.0, max(0.0, (core - d) * size / 2 + 0.5))
            a = hard + halo * (1 - hard)
            w = white * (hard + (1 - hard) * max(0.0, 1 - d / max(core * 2.2, 0.01)) * 0.6)
            px[x, y] = tuple(int(colour[i] + (255 - colour[i]) * w) for i in range(3)) + (int(255 * a),)
    return out


def sparkle(size: int) -> Image.Image:
    """Four-pointed star like in the NovaOS logo, with a soft halo."""
    s = size * AA
    mask = Image.new("L", (s, s))
    c, r, waist = s / 2, s * 0.44, s * 0.055
    pts = []
    for (dx, dy), (ix, iy) in zip([(0, -1), (1, 0), (0, 1), (-1, 0)], [(1, -1), (1, 1), (-1, 1), (-1, -1)]):
        pts += [(c + dx * r, c + dy * r), (c + ix * waist, c + iy * waist)]
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(s / 90)).resize((size, size), Image.LANCZOS)
    out = soft_light(size, 0.06, LILAC, 0.55)
    out.alpha_composite(Image.merge("RGBA", [Image.new("L", mask.size, 255)] * 3 + [mask]))
    return out


def wordmark(accent: str) -> Image.Image:
    font = ImageFont.truetype(INTER, 72 * AA)
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    text = "NovaOS"
    space = 0.42 * 72 * AA if accent else 0
    w1, w2 = probe.textlength(text, font=font), probe.textlength(accent, font=font) if accent else 0
    w, h = int(w1 + space + w2 + 8 * AA), 96 * AA
    img = Image.new("RGBA", (w, h))
    base = Image.new("L", (w, h))
    ImageDraw.Draw(base).text((4 * AA, h / 2), text, font=font, fill=255, anchor="lm")
    img.paste((255, 255, 255, 255), (0, 0), base)
    if accent:
        m = Image.new("L", (w, h))
        ImageDraw.Draw(m).text((4 * AA + w1 + space, h / 2), accent, font=font, fill=255, anchor="lm")
        grad = Image.new("RGBA", (1, h))
        for y in range(h):
            t = min(1, max(0, (y / h - 0.22) / 0.56))
            grad.putpixel((0, y), tuple(int(LILAC[i] * (1 - t) + CYAN[i] * t) for i in range(3)) + (255,))
        img.paste(grad.resize((w, h)), (0, 0), m)
    return img.resize((w // AA, h // AA), Image.LANCZOS)


def gas(size: int) -> Image.Image:
    """The glow of NovaOS 3: violet in the middle, pink and blue at the sides."""
    out = Image.new("RGBA", (size, size))
    for colour, dx, dy, r, strength in (((70, 120, 255), .14, .10, .62, .42), ((236, 72, 180), -.13, -.08, .60, .40),
                                        ((139, 92, 246), 0, 0, .74, .62)):
        n = int(size * r)
        out.alpha_composite(soft_light(n, 0.0, colour, strength, white=0.0),
                            (int(size * (.5 + dx) - n / 2), int(size * (.5 + dy) - n / 2)))
    return out


def entry(w: int, h: int) -> Image.Image:
    """The password field: a glass pill."""
    m = Image.new("L", (w * AA, h * AA))
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((0, 0, w * AA - 1, h * AA - 1), radius=h * AA // 2, fill=96)
    b = 3 * AA
    d.rounded_rectangle((b, b, w * AA - 1 - b, h * AA - 1 - b), radius=h * AA // 2 - b, fill=34)
    m = m.resize((w, h), Image.LANCZOS)
    return Image.merge("RGBA", [Image.new("L", (w, h), 255)] * 3 + [m])


def lock(size: int) -> Image.Image:
    s = size * AA
    m = Image.new("L", (s, s))
    d = ImageDraw.Draw(m)
    d.rounded_rectangle((s * .18, s * .44, s * .82, s * .92), radius=s * .12, fill=255)
    d.arc((s * .29, s * .10, s * .71, s * .62), 180, 360, fill=255, width=int(s * .095))
    d.rectangle((s * .29, s * .35, s * .385, s * .5), fill=255)
    d.rectangle((s * .615, s * .35, s * .71, s * .5), fill=255)
    d.ellipse((s * .43, s * .58, s * .57, s * .72), fill=0)
    m = m.resize((size, size), Image.LANCZOS)
    return Image.merge("RGBA", [Image.new("L", (size, size), 255)] * 3 + [m])


def caps(size: int) -> Image.Image:
    """Arrow of the Caps Lock key (understandable in every language)."""
    s = size * AA
    m = Image.new("L", (s, s))
    d = ImageDraw.Draw(m)
    d.polygon([(s * .5, s * .08), (s * .92, s * .5), (s * .68, s * .5), (s * .68, s * .68), (s * .32, s * .68),
               (s * .32, s * .5), (s * .08, s * .5)], fill=255)
    d.rounded_rectangle((s * .32, s * .78, s * .68, s * .9), radius=s * .03, fill=255)
    m = m.resize((size, size), Image.LANCZOS)
    return Image.merge("RGBA", [Image.new("L", (size, size), c) for c in (253, 224, 71)] + [m])


def main() -> None:
    logo = os.path.join(ONE, "logo.png")
    subprocess.run(["rsvg-convert", "-w", "288", "-h", "288", "-o", logo, LOGO], check=True)
    save(Image.open(logo).convert("RGBA"), ONE, "logo.png")
    save(soft_light(36, 0.30, LILAC, 0.75), ONE, "light.png")
    for i, colour in enumerate(RING):      # the ring of lights: violet - blue - cyan and back
        save(soft_light(48, 0.27, colour, 0.95, white=0.45), ONE, f"ring{i}.png")
    save(sparkle(56), ONE, "star.png")
    save(soft_light(420, 0.0, (214, 204, 255), 1.0), ONE, "flash.png")
    save(entry(720, 96), ONE, "entry.png")
    save(lock(40), ONE, "lock.png")
    save(caps(40), ONE, "caps.png")
    save(wordmark(""), ONE, "wordmark.png")
    save(wordmark("2"), TWO, "wordmark.png")
    os.makedirs(THREE, exist_ok=True)
    save(wordmark("3"), THREE, "wordmark.png")
    save(gas(460), THREE, "glow.png")


if __name__ == "__main__":
    main()
