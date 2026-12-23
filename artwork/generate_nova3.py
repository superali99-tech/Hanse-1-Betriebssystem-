#!/usr/bin/env python3
"""NovaOS 3 artwork "Supernova": wallpaper for night and day and the login background.

Own design, generated with numpy: the four-pointed star of the NovaOS logo explodes, around it
a shell of glowing threads in violet, blue, cyan and pink. Run from the repository root:

    python3 artwork/generate_nova3.py [--preview OUT.png]
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "packages", "novaos-3", "root", "usr", "share")
W, H = 3840, 2160
STAR = (0.5, 0.44)   # place of the star on the login screen and in the login splash
rng = np.random.default_rng(3)


def smooth_noise(h: int, w: int, ch: int, cw: int, wrap: bool = False) -> np.ndarray:
    """Soft random field (0-1) with ch x cw cells; wrap: continuous from left to right."""
    grid = rng.random((ch + 3, cw + (0 if wrap else 3)), dtype=np.float32)
    if wrap:
        grid = np.concatenate([grid[:, -2:], grid, grid[:, :2]], axis=1)
        full = np.asarray(Image.fromarray(grid).resize((int(w * (cw + 4) / cw), h), Image.BICUBIC))
        start = int(w * 2 / cw)
        return np.clip(full[:, start:start + w], 0, 1)
    return np.clip(np.asarray(Image.fromarray(grid).resize((w, h), Image.BICUBIC)), 0, 1)


def fbm(h: int, w: int, ch: int, cw: int, octaves: int, wrap: bool = False, ridged: bool = False) -> np.ndarray:
    out, amp, total = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        n = smooth_noise(h, w, ch * 2 ** o, cw * 2 ** o, wrap)
        out += amp * ((1 - np.abs(2 * n - 1)) if ridged else n)
        total += amp
        amp *= 0.55
    return out / total


def polar(field: np.ndarray, theta: np.ndarray, r: np.ndarray, rmax: float) -> np.ndarray:
    """Reads a field given as (radius, angle) at every pixel."""
    h, w = field.shape
    y = np.clip(r / rmax * (h - 1), 0, h - 1.001)
    x = (theta / (2 * np.pi) % 1) * w
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = (y - y0).astype(np.float32), (x - x0).astype(np.float32)
    x1 = (x0 + 1) % w
    x0 = x0 % w
    a = field[y0, x0] * (1 - fx) + field[y0, x1] * fx
    b = field[y0 + 1, x0] * (1 - fx) + field[y0 + 1, x1] * fx
    return a * (1 - fy) + b * fy


def smoothstep(a: float, b: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rgb(*c) -> np.ndarray:
    return np.array(c, np.float32) / 255


def supernova(w: int, h: int, cx: float, cy: float, size: float = 1.0, dark: bool = True) -> Image.Image:
    """cx, cy: place of the star (0-1); size: 1 = the shell is about 60 % of the height."""
    global rng
    rng = np.random.default_rng(3)
    k = 2 if w > 2000 else 1                    # clouds in half resolution, stars sharp
    pw, ph = w // k, h // k
    yy, xx = np.mgrid[0:ph, 0:pw].astype(np.float32)
    x, y = (xx - cx * pw) / ph / size, (yy - cy * ph) / ph / size
    r = np.sqrt(x * x + y * y) + 1e-6
    th = np.arctan2(y, x)

    # threads that run outwards, a shell with a rough edge
    fine = polar(fbm(384, 2048, 5, 26, 5, wrap=True, ridged=True), th + r * 0.5, r, 1.6)
    coarse = polar(fbm(256, 1024, 3, 9, 4, wrap=True), th - r * 0.3, r, 1.6)
    edge = polar(fbm(2, 2048, 1, 7, 6, wrap=True), th, np.zeros_like(r), 1.0)
    radius = 0.30 * (0.78 + 0.5 * edge)
    d = (r - radius) / 0.085
    shell = np.exp(-d * d) * (0.25 + 1.5 * smoothstep(0.50, 0.86, fine) + 0.35 * coarse)
    inside = smoothstep(0.03, 0.16, r) * (1 - smoothstep(0.6, 1.25, r / radius)) * smoothstep(0.52, 0.9, fine)
    veil = np.exp(-np.clip(r - radius, 0, None) / 0.20) * smoothstep(0.35, 0.75, coarse) * smoothstep(0.25, 0.95, r / radius)
    rays = smoothstep(0.62, 0.95, polar(fbm(2, 4096, 1, 40, 4, wrap=True), th, np.zeros_like(r), 1.0)) * np.exp(-r / 0.24)
    clouds = [smoothstep(0.42, 0.85, fbm(ph, pw, 2, 3, 5)) for _ in range(3)]
    star = np.exp(-((np.sqrt(np.abs(x)) + np.sqrt(np.abs(y))) ** 2 / 0.125) ** 1.7)   # the four-pointed logo star
    core = 0.8 * np.exp(-(r / 0.040) ** 1.5)
    heart = np.exp(-(r / 0.20) ** 2)                                              # glowing gas around it

    side = 0.5 + 0.5 * np.tanh(d * 1.3)                                          # inner / outer edge
    turn = 0.5 + 0.5 * np.sin(th * 1.0 + 0.8 + 1.5 * coarse)                     # colours change around the star
    inner = rgb(255, 92, 190) * turn[..., None] + rgb(156, 88, 255) * (1 - turn)[..., None]
    outer = rgb(40, 196, 255) * (1 - turn)[..., None] + rgb(84, 96, 255) * turn[..., None]
    tint = inner * (1 - side)[..., None] + outer * side[..., None]
    v = (yy / ph)[..., None]

    if dark:
        img = rgb(7, 8, 28) * (1 - v) + rgb(25, 12, 58) * v
        for c, col, s in zip(clouds, (rgb(80, 60, 210), rgb(30, 90, 200), rgb(150, 40, 140)), (0.20, 0.16, 0.13)):
            img = img + c[..., None] * col * s
        light = (tint * (shell * 0.95 + veil * 0.22)[..., None] + rgb(190, 150, 255) * (inside * 0.55)[..., None]
                 + rgb(200, 190, 255) * (rays * 0.5)[..., None]
                 + rgb(150, 92, 255) * (0.75 * heart * (0.6 + 0.8 * coarse) + 0.45 * np.exp(-r / 0.09) + 0.22 * np.exp(-r / 0.32))[..., None])
        img = 1 - (1 - np.clip(img, 0, 1)) * np.exp(-light * 1.15)
        img = 1 - (1 - img) * np.exp(-(star * 3.0 + core * 2.0))[..., None]
    else:
        img = rgb(196, 214, 255) * (1 - v) + rgb(255, 226, 240) * v
        for c, col, s in zip(clouds, (rgb(176, 150, 255), rgb(140, 196, 255), rgb(255, 176, 214)), (0.45, 0.45, 0.40)):
            img = img * (1 - c[..., None] * s) + col * c[..., None] * s
        a = np.clip(shell * 0.62 + veil * 0.16, 0, 0.85)[..., None]
        img = img * (1 - a) + (tint * 0.92 + 0.02) * a
        a = np.clip(inside * 0.45 + heart * 0.42 * (0.5 + coarse), 0, 0.7)[..., None]
        img = img * (1 - a) + rgb(150, 104, 255) * a
        glow = np.clip(0.75 * np.exp(-r / 0.07) + rays * 0.4, 0, 1)[..., None]
        img = img * (1 - glow) + glow
        img = 1 - (1 - np.clip(img, 0, 1)) * np.exp(-(star * 3.0 + core * 2.0))[..., None]

    img = Image.fromarray((np.clip(img, 0, 1) * 255 + rng.random(img.shape, dtype=np.float32)).clip(0, 255).astype(np.uint8))
    img = img.resize((w, h), Image.LANCZOS) if k > 1 else img

    # stars in full resolution, small ones and some with a halo
    a = np.asarray(img).astype(np.float32)
    n = int((2400 if dark else 500) * (w * h) / (W * H)) + 40
    unit = max(1.0, h / 1080)
    for i in range(n):
        sx, sy, b = rng.random() * w, rng.random() * h, rng.random() ** 4
        rad = unit * (0.5 + 1.3 * b)
        q = int(rad * 3) + 2
        x0, y0 = int(sx) - q, int(sy) - q
        if x0 < 0 or y0 < 0 or x0 + 2 * q >= w or y0 + 2 * q >= h:
            continue
        gy, gx = np.mgrid[y0:y0 + 2 * q, x0:x0 + 2 * q]
        dd = np.sqrt((gx - sx) ** 2 + (gy - sy) ** 2)
        m = (np.exp(-(dd / rad) ** 2) * (0.35 + 0.65 * b) * (0.95 if dark else 0.75))[..., None]
        a[y0:y0 + 2 * q, x0:x0 + 2 * q] = a[y0:y0 + 2 * q, x0:x0 + 2 * q] * (1 - m) + 255 * m
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def login() -> None:
    """Login screen and login splash: the star stands exactly behind the user picture and the logo
    (Splash.qml knows the place, STAR). A little noise against steps in the soft gradients."""
    img = supernova(1920, 1080, *STAR, size=1.15).filter(ImageFilter.GaussianBlur(9))
    a = np.asarray(img).astype(np.float32)
    white = a.min(axis=2, keepdims=True) / 255       # both screens darken the picture: a white star would
    a *= 1 - white * np.array([0.14, 0.42, 0.0])      # turn grey, so its light is violet
    a += np.random.default_rng(3).normal(0, 1.6, (1080, 1920, 1))
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    path = os.path.join(OUT, "novaos", "artwork", "login-background-3.jpg")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, quality=93, subsampling=0, optimize=True, progressive=True)
    print(path, os.path.getsize(path) // 1024, "KiB")


def card() -> None:
    """The picture on "NovaOS 3 holen" in Nova Updates: it is on the computer before NovaOS 3 is."""
    out = os.path.join(ROOT, "src", "data", "artwork", "edition-3.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    supernova(3200, 1280, 0.76, 0.42, size=0.95).resize((1600, 640), Image.LANCZOS).save(
        out, quality=86, optimize=True, progressive=True)
    print(out, os.path.getsize(out) // 1024, "KiB")


def main() -> None:
    for name, make in (("--card", card), ("--login", login)):
        if name in sys.argv:
            make()
            return
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
        sheet = Image.new("RGB", (1920, 540))
        sheet.paste(supernova(1920, 1080, 0.60, 0.44).resize((960, 540), Image.LANCZOS), (0, 0))
        sheet.paste(supernova(1920, 1080, 0.60, 0.44, dark=False).resize((960, 540), Image.LANCZOS), (960, 0))
        sheet.save(out)
        return
    wall = os.path.join(OUT, "wallpapers", "NovaSupernova", "contents")
    for dark, sub in ((False, "images"), (True, "images_dark")):
        os.makedirs(os.path.join(wall, sub), exist_ok=True)
        img = supernova(W, H, 0.60, 0.44, dark=dark)
        p = os.path.join(wall, sub, "3840x2160.jpg")
        img.save(p, quality=88, optimize=True, progressive=True)
        print(p, os.path.getsize(p) // 1024, "KiB")
        if dark:
            img.resize((960, 540), Image.LANCZOS).save(os.path.join(wall, "screenshot.jpg"), quality=85)
    login()
    card()


if __name__ == "__main__":
    main()
