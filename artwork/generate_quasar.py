#!/usr/bin/env python3
"""NovaOS 4 artwork "Quasar": wallpaper for night and day, login background, card for Nova Updates.

Own picture, computed with numpy: a black hole bends the light of the glowing disk around it. For every
pixel a light ray is followed backwards from the camera (Schwarzschild geometry, black hole radius 1),
so the disk is seen above and below the shadow at the same time. Run from the repository root:

    python3 artwork/generate_quasar.py [--preview OUT.png | --card | --login | --wall]
"""
from __future__ import annotations

import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "packages", "novaos-4", "root", "usr", "share")
W, H = 3840, 2160
R_IN, R_OUT = 2.6, 13.5      # the glowing disk, in radii of the black hole


def fbm_ring(seed: int, h: int, w: int, ch: int, cw: int, octaves: int) -> np.ndarray:
    """Noise over (radius, angle), continuous around the ring."""
    rng = np.random.default_rng(seed)
    out, amp, total = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        ny, nx = ch * 2 ** o, cw * 2 ** o
        grid = rng.random((ny + 3, nx), dtype=np.float32)
        grid = np.concatenate([grid[:, -2:], grid, grid[:, :2]], axis=1)
        full = np.asarray(Image.fromarray(grid).resize((int(round(w * (nx + 4) / nx)), h), Image.BICUBIC))
        start = int(round(w * 2 / nx))
        out += amp * full[:, start:start + w]
        total += amp
        amp *= 0.58
    return out / total


def look_up(field: np.ndarray, v: np.ndarray, th: np.ndarray) -> np.ndarray:
    """field(v 0-1, angle) with soft interpolation."""
    h, w = field.shape
    y = np.clip(v, 0, 1) * (h - 1.001)
    x = (th / (2 * np.pi) % 1) * w
    y0, x0 = y.astype(np.int32), x.astype(np.int32) % w
    fy, fx = y - y0, x - np.floor(x)
    x1 = (x0 + 1) % w
    return ((field[y0, x0] * (1 - fx) + field[y0, x1] * fx) * (1 - fy)
            + (field[y0 + 1, x0] * (1 - fx) + field[y0 + 1, x1] * fx) * fy)


def smoothstep(a: float, b: float, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(t: np.ndarray, stops) -> np.ndarray:
    pos = [s[0] for s in stops]
    return np.stack([np.interp(t, pos, [s[1][i] / 255 for s in stops]) for i in range(3)], axis=-1).astype(np.float32)


NIGHT = [(0.00, (255, 246, 232)), (0.10, (255, 214, 150)), (0.24, (255, 140, 74)), (0.40, (255, 72, 118)),
         (0.58, (196, 62, 214)), (0.78, (84, 92, 255)), (1.00, (24, 176, 255))]
DAY = [(0.00, (255, 238, 214)), (0.12, (255, 186, 120)), (0.28, (255, 120, 92)), (0.45, (250, 74, 142)),
       (0.62, (172, 84, 246)), (0.80, (70, 112, 255)), (1.00, (0, 178, 255))]


def rows(job) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Follows the light of some rows. Returns the light of the disk, how much of the sky it hides and
    where the ray ends (x, y of its direction; NaN: in the black hole)."""
    y0, y1, w, h, cx, cy, size, tilt, roll, palette = job
    streaks = fbm_ring(4, 512, 4096, 14, 3, 6)
    clumps = fbm_ring(9, 256, 2048, 3, 5, 5)
    yy, xx = np.mgrid[y0:y1, 0:w].astype(np.float32)
    # camera: far away, a little above the disk
    sx = (xx + 0.5 - cx * w) / h * size
    sy = -(yy + 0.5 - cy * h) / h * size
    c, s = np.cos(roll), np.sin(roll)
    sx, sy = c * sx - s * sy, s * sx + c * sy
    dist = 34.0
    ct, st = np.cos(tilt), np.sin(tilt)
    pos = np.empty(sx.shape + (3,), np.float32)
    pos[...] = (0.0, dist * st, -dist * ct)
    fov = 0.86
    d = np.stack([sx * fov, sy * fov * ct - st, sy * fov * st + ct], axis=-1).astype(np.float32)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    hh = np.sum(np.cross(pos, d) ** 2, axis=-1)

    light = np.zeros(sx.shape + (3,), np.float32)
    clear = np.ones(sx.shape, np.float32)
    alive = np.ones(sx.shape, bool)
    pos, d, hh = pos.reshape(-1, 3), d.reshape(-1, 3), hh.reshape(-1)
    light, clear, alive = light.reshape(-1, 3), clear.reshape(-1), alive.reshape(-1)
    end = np.full((len(hh), 2), np.nan, np.float32)
    idx = np.arange(len(hh))
    p, v, l2 = pos.copy(), d.copy(), hh.copy()
    crossed = np.zeros(len(hh), np.int8)
    near = np.zeros(len(hh), bool)
    # light that went around the hole: a fine line where rays just escape (distance 3/2 * sqrt 3)
    miss = np.sqrt(hh) - 2.598
    line = np.exp(-(miss / 0.045) ** 2) * (miss > -0.09) + 0.30 * np.exp(-np.clip(miss, 0, None) / 0.16) * (miss > 0)

    def push(q, k):
        r2 = np.einsum("ij,ij->i", q, q)
        return -1.5 * k[:, None] * q / (r2 ** 2.5)[:, None]

    for _ in range(1200):
        r = np.sqrt(np.einsum("ij,ij->i", p, p))
        step = np.clip(0.085 * r, 0.03, 2.2)[:, None]
        a0 = push(p, l2)
        half = v + a0 * step / 2
        q = p + half * step
        v = half + push(q, l2) * step / 2
        # through the plane of the disk?
        hit = (p[:, 1] * q[:, 1]) < 0
        if hit.any():
            t = p[hit, 1] / (p[hit, 1] - q[hit, 1])
            m = p[hit] + (q[hit] - p[hit]) * t[:, None]
            rr = np.sqrt(m[:, 0] ** 2 + m[:, 2] ** 2)
            on = (rr > R_IN) & (rr < R_OUT) & (crossed[idx[np.flatnonzero(hit)]] < 2)      # further images are thinner than a pixel
            if on.any():
                who = idx[np.flatnonzero(hit)[on]]
                m, rr, dirs = m[on], rr[on], v[hit][on]
                th = np.arctan2(m[:, 2], m[:, 0])
                u = (rr - R_IN) / (R_OUT - R_IN)
                spin = th + 5.2 / np.sqrt(rr) * 1.4          # the inside turns faster: spiral streaks
                f = look_up(streaks, u, spin)
                g = look_up(clumps, u, spin * 1.0 + 1.0)
                dens = smoothstep(0.0, 0.05, u) * (1 - smoothstep(0.45, 1.0, u)) ** 1.35
                dens *= 0.20 + 1.45 * smoothstep(0.30, 0.78, f) * (0.35 + 1.0 * smoothstep(0.25, 0.75, g))
                # moving towards us: brighter and bluer
                speed = np.sqrt(0.5 / np.clip(rr - 1, 0.6, None))
                along = (-m[:, 2] * dirs[:, 0] + m[:, 0] * dirs[:, 2]) / rr / np.linalg.norm(dirs, axis=1)
                doppler = 1 / (1 - np.clip(speed * along * 0.62, -0.72, 0.72))
                bright = (1.9 * np.exp(-u * 3.0) + 0.42) * doppler ** 2.1
                col = ramp(np.clip(u ** 0.80 - 0.10 * (doppler - 1), 0, 1), palette)
                alpha = np.clip(dens * 1.05, 0, 0.94)
                light[who] += clear[who, None] * (col * (bright * dens)[:, None])
                clear[who] *= 1 - alpha
                crossed[who] += 1
        turned = ~near[idx] & (np.einsum("ij,ij->i", q, v) > 0)
        if turned.any():
            who = idx[turned]
            near[who] = True
            light[who] += (clear[who] * line[who])[:, None] * np.array([1.0, 0.80, 0.62], np.float32) * 0.9
        p = q
        r = np.sqrt(np.einsum("ij,ij->i", p, p))
        inside, away = r < 1.02, (r > 40) & (np.einsum("ij,ij->i", p, v) > 0)
        if inside.any():
            clear[idx[inside]] = 0
        if away.any():
            n = v[away] / np.linalg.norm(v[away], axis=1, keepdims=True)
            end[idx[away]] = np.stack([np.arctan2(n[:, 0], n[:, 2]), np.arcsin(np.clip(n[:, 1], -1, 1))], axis=1)
        go = ~(inside | away)
        if not go.any():
            break
        idx, p, v, l2 = idx[go], p[go], v[go], l2[go]
    n = y1 - y0
    return light.reshape(n, w, 3), clear.reshape(n, w), end.reshape(n, w, 2)


def trace(w: int, h: int, cx: float, cy: float, size: float, tilt: float, roll: float, palette):
    n = 48
    cuts = [round(i * h / n) for i in range(n + 1)]
    jobs = [(a, b, w, h, cx, cy, size, tilt, roll, palette) for a, b in zip(cuts, cuts[1:]) if b > a]
    with Pool(os.cpu_count()) as pool:
        parts = pool.map(rows, jobs, chunksize=1)
    return tuple(np.concatenate([p[i] for p in parts]) for i in range(3))


def blur(img: np.ndarray, radius: float) -> np.ndarray:
    """Soft light around bright places (at a small size: fast)."""
    h, w = img.shape[:2]
    k = max(1, int(radius / 6))
    small = [Image.fromarray(img[..., i]).resize((w // k, h // k), Image.BOX) for i in range(3)]
    out = []
    for s in small:
        a = np.asarray(s, np.float32)
        top = max(float(a.max()), 1e-6)
        # Pillow blurs whole numbers only: two layers keep the fine steps
        hi = np.floor(a / top * 255)
        lo = (a / top * 255 - hi) * 255
        parts = [np.asarray(Image.fromarray(x.astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius / k)), np.float32)
                 for x in (hi, lo)]
        out.append(np.asarray(Image.fromarray((parts[0] + parts[1] / 255) / 255 * top).resize((w, h), Image.BICUBIC)))
    return np.stack(out, axis=-1)


def space(seed: int, n: np.ndarray, cells: float, octaves: int) -> np.ndarray:
    """Soft clouds at a direction in space (n: unit vectors)."""
    rng = np.random.default_rng(seed)
    out, amp, total = np.zeros(n.shape[:-1], np.float32), 1.0, 0.0
    for o in range(octaves):
        size = 33
        grid = rng.random((size, size, size), dtype=np.float32)
        q = (n * 0.5 + 0.5) * cells * 2 ** o + rng.random(3, dtype=np.float32) * 7
        i = np.floor(q).astype(np.int32)
        f = q - i
        f = f * f * (3 - 2 * f)
        a, b = i % size, (i + 1) % size
        c = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                    c = c + w * grid[(b if dx else a)[..., 0], (b if dy else a)[..., 1], (b if dz else a)[..., 2]]
        out += amp * c
        total += amp
        amp *= 0.55
    return out / total


def sky(end: np.ndarray, dark: bool) -> np.ndarray:
    """What is behind the black hole: gas clouds, bent like the light."""
    a, b = np.nan_to_num(end[..., 0]), np.nan_to_num(end[..., 1])
    n = np.stack([np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)], axis=-1).astype(np.float32)
    c1 = smoothstep(0.36, 0.70, space(21, n, 3.2, 6))[..., None]
    c2 = smoothstep(0.40, 0.72, space(35, n, 2.6, 6))[..., None]
    c3 = smoothstep(0.46, 0.78, space(52, n, 4.0, 5))[..., None]
    up = np.clip(b + 0.5, 0, 1)[..., None]
    if dark:
        base = np.array([0.008, 0.011, 0.028], np.float32) * (1 - up) + np.array([0.016, 0.024, 0.060], np.float32) * up
        return (base + c1 * np.array([0.040, 0.080, 0.215], np.float32) + c2 * np.array([0.150, 0.036, 0.170], np.float32)
                + c3 * np.array([0.000, 0.060, 0.085], np.float32))
    base = np.array([0.94, 0.95, 0.99], np.float32) * (1 - up) + np.array([0.80, 0.88, 0.98], np.float32) * up
    for c, col, s in ((c1, (0.70, 0.80, 1.0), 0.55), (c2, (1.0, 0.82, 0.89), 0.50), (c3, (0.76, 0.93, 0.98), 0.45)):
        base = base * (1 - s * c) + np.array(col, np.float32) * s * c
    return base


def quasar(w: int, h: int, cx: float = 0.60, cy: float = 0.45, size: float = 1.12, dark: bool = True,
           tilt: float = 0.135, roll: float = -0.30, stars: bool = True) -> Image.Image:
    k = 1
    light, clear, end = trace(w // k, h // k, cx, cy, 1.0 / size, tilt, roll, NIGHT if dark else DAY)
    if k > 1:
        up = lambda a: np.asarray(Image.fromarray(a).resize((w, h), Image.BICUBIC))       # noqa: E731
        light = np.stack([up(light[..., i]) for i in range(3)], axis=-1).clip(0)
        clear = up(clear).clip(0, 1)
        end = np.stack([up(np.nan_to_num(end[..., i])) for i in range(2)], axis=-1)
    unit = h / 1080
    rng = np.random.default_rng(4)
    if dark:
        back = sky(end, True) * clear[..., None]
        glow = 0.50 * blur(light, 7 * unit) + 0.34 * blur(light, 34 * unit) + 0.30 * blur(light, 120 * unit)
        img = back + light * 1.12 + glow * 0.62
        img = 1 - np.exp(-1.25 * img)                                     # like film: bright places stay coloured
        img = img ** (1 / 1.10)
    else:
        back = sky(end, False)
        hole = (1 - clear)[..., None]
        shade = np.array([0.10, 0.09, 0.20], np.float32)
        img = back * (1 - hole) + shade * hole
        glow = 0.55 * blur(light, 9 * unit) + 0.42 * blur(light, 60 * unit)
        cover = 1 - np.exp(-1.6 * light.max(axis=2, keepdims=True))
        tone = light / np.maximum(light.max(axis=2, keepdims=True), 1e-4)
        img = img * (1 - cover) + tone * cover
        img = 1 - (1 - img) * np.exp(-glow * 0.42)
    a = (np.clip(img, 0, 1) * 255).astype(np.float32)
    if stars:
        for _ in range(int((1500 if dark else 0) * (w * h) / (W * H)) + (60 if dark else 0)):
            sx, sy, b = rng.random() * w, rng.random() * h, rng.random() ** 5
            rad = unit * (0.45 + 1.15 * b)
            q = int(rad * 3) + 2
            x0, y0 = int(sx) - q, int(sy) - q
            if x0 < 0 or y0 < 0 or x0 + 2 * q >= w or y0 + 2 * q >= h or clear[int(sy), int(sx)] < 0.97:
                continue
            gy, gx = np.mgrid[y0:y0 + 2 * q, x0:x0 + 2 * q]
            m = (np.exp(-((gx - sx) ** 2 + (gy - sy) ** 2) / rad ** 2) * (0.30 + 0.70 * b) * 0.9)[..., None]
            tint = np.array([255, 236, 220], np.float32) if rng.random() < 0.4 else np.array([214, 230, 255], np.float32)
            a[y0:y0 + 2 * q, x0:x0 + 2 * q] = a[y0:y0 + 2 * q, x0:x0 + 2 * q] * (1 - m) + tint * m
    a += rng.normal(0, 1.1, a.shape[:2] + (1,))                           # no steps in the soft gradients
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def save(img: Image.Image, path: str, quality: int = 90) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, quality=quality, optimize=True, progressive=True)
    print(os.path.relpath(path, ROOT), img.size, os.path.getsize(path) // 1024, "KiB")


def wall() -> None:
    folder = os.path.join(OUT, "wallpapers", "NovaQuasar", "contents")
    for dark, sub in ((True, "images_dark"), (False, "images")):
        img = quasar(W, H, dark=dark)
        save(img, os.path.join(folder, sub, "3840x2160.jpg"), 89)
        if dark:
            save(img.resize((960, 540), Image.LANCZOS), os.path.join(folder, "screenshot.jpg"), 85)


def login() -> None:
    """Login screen, lock screen and start screen: the black hole stands above the middle, calm and dark."""
    save(quasar(2560, 1440, 0.5, 0.40, size=1.12, roll=-0.20), os.path.join(OUT, "novaos", "artwork", "login-background-4.jpg"), 90)


def card() -> None:
    """The picture on "NovaOS 4 holen" in Nova Updates: it is on the computer before NovaOS 4 is."""
    save(quasar(1920, 768, 0.74, 0.46, size=1.25), os.path.join(ROOT, "src", "data", "artwork", "edition-4.jpg"), 88)


def main() -> None:
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
        sheet = Image.new("RGB", (1600, 450))
        for i, dark in enumerate((True, False)):
            sheet.paste(quasar(800, 450, dark=dark), (800 * i, 0))
        sheet.save(out)
        return
    for name, make in (("--wall", wall), ("--login", login), ("--card", card)):
        if name in sys.argv or len(sys.argv) == 1:
            make()


if __name__ == "__main__":
    main()
