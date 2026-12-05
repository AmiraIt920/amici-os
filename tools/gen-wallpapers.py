#!/usr/bin/env python3
"""Рисует обои Amici «Облака» (лёгкие, воздушные). Нужны numpy, scipy, pillow.
Запуск: python3 tools/gen-wallpapers.py [папка]   (по умолчанию config/includes.chroot/usr/share/backgrounds/amici)"""
import os, sys
import numpy as np
from scipy.ndimage import zoom, gaussian_filter, shift
from PIL import Image

W, H = 1920, 1080
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "config/includes.chroot/usr/share/backgrounds/amici")


def fbm(seed, base=260, octaves=5, pers=0.5, stretch=1.7, warp=0.0):
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gh = max(3, int(H / (base / 2 ** o) ) + 3)
        gw = max(3, int(W / (base * stretch / 2 ** o)) + 3)
        g = rng.random((gh, gw)).astype(np.float32)
        z = zoom(g, (H / (gh - 1.0) * 1.0, W / (gw - 1.0) * 1.0), order=3)[:H, :W]
        if z.shape != (H, W):
            z = np.pad(z, ((0, H - z.shape[0]), (0, W - z.shape[1])), mode="edge")
        out += amp * z
        tot += amp
        amp *= pers
    out /= tot
    return out


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(c0, c1, t):
    t = t[..., None]
    return c0 * (1 - t) + c1 * t


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def layer(seed, cover, soft, base, light=(0.55, -0.8), warpk=0.35):
    """Возвращает (плотность, освещённость)."""
    f = fbm(seed, base=base)
    w1 = fbm(seed + 11, base=base * 1.3, octaves=3)
    w2 = fbm(seed + 23, base=base * 1.3, octaves=3)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (w1 - 0.5) * base * warpk * 2.2
    dy = (w2 - 0.5) * base * warpk * 1.2
    from scipy.ndimage import map_coordinates
    f = map_coordinates(f, [np.clip(yy + dy, 0, H - 1), np.clip(xx + dx, 0, W - 1)], order=1)
    # кучевые облака плотнее внизу кадра
    vert = (yy / H)
    d = smooth(f + (vert - 0.45) * 0.30, cover, cover + soft)
    d = gaussian_filter(d, 2.2)
    db = gaussian_filter(d, 9)
    sh = shift(db, (light[1] * 34, light[0] * 34), order=1, mode="nearest")
    lit = np.clip(0.74 + (db - sh) * 1.9 - (db - 0.5) * 0.10, 0, 1)
    lit = gaussian_filter(lit, 7)
    return d, lit


def render(name, sky_top, sky_hor, sun_col, sun_pos, cloud_lit, cloud_shadow, rim, seed, cover=0.52, haze=None):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = yy / H
    img = mix(hexc(sky_top), hexc(sky_hor), smooth(v, 0.0, 1.0) ** 0.9)
    sx, sy = sun_pos[0] * W, sun_pos[1] * H
    r = np.sqrt(((xx - sx) / W) ** 2 + ((yy - sy) / H) ** 2)
    glow = np.exp(-(r / 0.28) ** 2) * 0.55 + np.exp(-(r / 0.07) ** 2) * 0.35
    g = np.clip(glow * 0.9, 0, 1)[..., None]
    img = 1 - (1 - img) * (1 - hexc(sun_col) * g * 0.75)
    light = (np.clip((sx / W - 0.5) * 2, -1, 1) * 0.8 + 0.1, -0.7)
    for i, (cv, sf, bs, fade) in enumerate([(cover + 0.03, 0.28, 560, 0.6), (cover - 0.04, 0.32, 420, 0.85), (cover - 0.10, 0.36, 300, 1.0)]):
        d, lit = layer(seed + i * 101, cv, sf, bs, light)
        col = mix(hexc(cloud_shadow), hexc(cloud_lit), lit)
        col = col + hexc(rim)[None, None, :] * (np.clip(lit - 0.78, 0, 1) * 1.6)[..., None] * 0.35
        # дымка: дальние слои растворяются в небе
        a = (d * fade * (0.55 + 0.45 * smooth(v, 0.0, 0.7)))[..., None]
        img = img * (1 - a) + col * a
    if haze:
        hz = smooth(v, 0.6, 1.0)[..., None] * 0.22
        img = img * (1 - hz) + hexc(haze) * hz
    # мягкое свечение и лёгкая «плёнка» против полос
    glowb = gaussian_filter(img, (6, 6, 0))
    img = img * 0.82 + glowb * 0.18
    rng = np.random.default_rng(seed)
    img += (rng.random((H, W, 1), dtype=np.float32) - 0.5) * (1.6 / 255.0)
    img = np.clip(img, 0, 1)
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + ".png"), optimize=True)
    print("ok", name)


P = [
    ("cloud",  "#2f8fe8", "#cfe9ff", "#fff6d8", (0.72, 0.18), "#ffffff", "#aecdee", "#fff3d0", 7, 0.50, "#eaf5ff"),
    ("sky",    "#5db7f0", "#e6f6ff", "#ffffff", (0.30, 0.20), "#ffffff", "#bcd8ef", "#ffffff", 21, 0.54, "#f2fbff"),
    ("peach",  "#f7a9a0", "#ffe3c9", "#fff0b8", (0.20, 0.62), "#fffaf4", "#e9b7b5", "#ffd9a0", 33, 0.52, "#ffeede"),
    ("lilac",  "#9a8cf0", "#f2dcff", "#ffe6fa", (0.78, 0.30), "#fffaff", "#c3b4ea", "#ffe0f6", 45, 0.52, "#f6e8ff"),
    ("mint",   "#4cc9b8", "#dffaf0", "#f4ffd8", (0.55, 0.15), "#ffffff", "#a8dccf", "#f3ffe0", 57, 0.53, "#ecfff8"),
    ("dusk",   "#6a6bd8", "#ffc9b0", "#ffd48a", (0.50, 0.78), "#ffeee4", "#b79ad0", "#ffc27a", 69, 0.50, "#ffd7c2"),
    ("pearl",  "#c9dcf2", "#fbfdff", "#ffffff", (0.40, 0.25), "#ffffff", "#d7e3f2", "#ffffff", 81, 0.56, "#ffffff"),
    ("night",  "#0e1840", "#3b4a8c", "#cfe0ff", (0.78, 0.22), "#c4d2ff", "#27336b", "#e6efff", 93, 0.52, "#32407f"),
]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[2:] 
    for p in P:
        if only and p[0] not in only:
            continue
        render(*p[:10], haze=p[10])
