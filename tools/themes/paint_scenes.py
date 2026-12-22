#!/usr/bin/env python3
"""Paints the scenery pictures of the "Hình nền" row: themes/<scene>_day.jpg, <scene>_night.jpg and their
small copies for the menu (<scene>_day_s.jpg, <scene>_night_s.jpg).

The pictures are this app's own paintings, worked out here from numbers (noise, round shapes lit from
one side, thousands of small brush strokes): open country in the manner of hand-painted film
backgrounds. Nobody's artwork, characters, places or props are copied or shown. Same numbers, same
pictures: run it again after changing a colour or a shape.

    python3 tools/themes/paint_scenes.py [scene ...] [--out DIR] [--size 2048] [--only day|night]

A picture is square and shown "cover", anchored bottom centre (css/themes.css): an upright iPad shows
the middle three quarters of its width, a sideways one its lower three quarters. The model stands in
the middle, so what matters most is at the sides and along the bottom.
Needs numpy and Pillow.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

D = 2048.0  # every length below is on a 2048 x 2048 board


# ---- small tools ---------------------------------------------------------------------------------------
def hexc(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255.0


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ramp(t, stops):
    """t (H x W, 0..1) to colours: stops = [(at, '#rrggbb'), ...] in rising order"""
    at = np.array([s[0] for s in stops], np.float32)
    cols = np.stack([hexc(s[1]) for s in stops])
    t = np.clip(t, at[0], at[-1])
    out = np.empty(t.shape + (3,), np.float32)
    for k in range(3):
        out[..., k] = np.interp(t, at, cols[:, k])
    return out


def over(dst, src, alpha):
    """paints src (colour or picture) onto dst through alpha (H x W)"""
    a = alpha[..., None]
    dst *= (1.0 - a)
    dst += np.asarray(src, np.float32) * a
    return dst


def box(a, r, axis):
    """a box blur of half-width r along one axis (edges repeated)"""
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def blur(a, r):
    """a soft blur (three box blurs each way)"""
    r = int(round(r))
    for _ in range(3):
        a = box(box(a, r, 0), r, 1)
    return a


class Board:
    """the picture being painted: S x S, colours 0..1"""

    def __init__(self, size, seed):
        self.S = size
        self.k = size / D
        self.seed = seed
        self.img = np.zeros((size, size, 3), np.float32)
        self.yy, self.xx = np.mgrid[0:size, 0:size].astype(np.float32)
        self.xx /= self.k  # board units
        self.yy /= self.k
        self._noise = {}

    def rng(self, n):
        return np.random.default_rng(self.seed * 1000 + n)

    def noise(self, n, base=4, octaves=6, gain=0.5):
        """smooth noise 0..1 over the board (the same n gives the same noise in the day and the night picture)"""
        key = (n, base, octaves, gain)
        if key not in self._noise:
            r = np.random.default_rng(7000 + n)
            out = np.zeros((self.S, self.S), np.float32)
            amp, total = 1.0, 0.0
            for o in range(octaves):
                cells = base * 2 ** o
                if cells > self.S // 2:
                    break
                g = Image.fromarray(r.random((cells + 3, cells + 3)).astype(np.float32), 'F')
                big = np.asarray(g.resize((self.S * (cells + 3) // cells, self.S * (cells + 3) // cells), Image.BICUBIC), np.float32)
                o0 = self.S // cells
                out += amp * big[o0:o0 + self.S, o0:o0 + self.S]
                total += amp
                amp *= gain
            out /= total
            lo, hi = np.percentile(out, [1, 99])
            self._noise[key] = np.clip((out - lo) / (hi - lo), 0, 1)
        return self._noise[key]


def kuwahara(img, r):
    """the look of flat dabs of paint: each point takes the mean of its calmest neighbouring square"""
    H, W, _ = img.shape
    lum = img @ np.array([0.299, 0.587, 0.114], np.float32)
    n = r + 1
    pad = np.pad(img, ((r, r), (r, r), (0, 0)), mode='edge').astype(np.float64)
    lp = np.pad(lum, r, mode='edge').astype(np.float64)

    def integral(a):
        c = np.cumsum(np.cumsum(a, axis=0), axis=1)
        return np.pad(c, ((1, 0), (1, 0)) + ((0, 0),) * (a.ndim - 2))

    I, L, L2 = integral(pad), integral(lp), integral(lp * lp)

    def window(c, oy, ox):
        y0, x0 = oy + r, ox + r  # top left corner of the square, in the padded picture
        return c[y0 + n:y0 + n + H, x0 + n:x0 + n + W] - c[y0:y0 + H, x0 + n:x0 + n + W] - c[y0 + n:y0 + n + H, x0:x0 + W] + c[y0:y0 + H, x0:x0 + W]

    best, out = None, None
    for oy, ox in ((-r, -r), (-r, 0), (0, -r), (0, 0)):
        m = window(L, oy, ox) / (n * n)
        var = window(L2, oy, ox) / (n * n) - m * m
        mean = (window(I, oy, ox) / (n * n)).astype(np.float32)
        if best is None:
            best, out = var, mean
        else:
            pick = var < best
            best = np.where(pick, var, best)
            out[pick] = mean[pick]
    return out


# ---- round shapes lit from one side: clouds and the crowns of trees ----------------------------------
def heap(b, circles):
    """circles (x, y, radius, lift) in board units -> how high the heap stands at each point and how far
    inside its outline each point is (both in pixels)"""
    S, k = b.S, b.k
    h = np.zeros((S, S), np.float32)
    inside = np.full((S, S), -1e3, np.float32)
    for cx, cy, r, lift in circles:
        cx, cy, r, lift = cx * k, cy * k, r * k, lift * k
        x0, x1 = max(int(cx - r) - 2, 0), min(int(cx + r) + 3, S)
        y0, y1 = max(int(cy - r) - 2, 0), min(int(cy + r) + 3, S)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.ogrid[y0:y1, x0:x1]
        d2 = (xx - cx) ** 2 + (yy - cy) ** 2
        v = r * r - d2
        hh = np.where(v > 0, np.sqrt(np.maximum(v, 0)) + lift, 0).astype(np.float32)
        np.maximum(h[y0:y1, x0:x1], hh, out=h[y0:y1, x0:x1])
        np.maximum(inside[y0:y1, x0:x1], (r - np.sqrt(d2)).astype(np.float32), out=inside[y0:y1, x0:x1])
    return h, inside


def lit(b, h, sun, soft=2.0):
    """how much light each point of a heap gets from the sun (x, y, z; y down, z towards us): 0..1"""
    gy, gx = np.gradient(blur(h, soft * b.k))
    n = np.sqrt(gx * gx + gy * gy + 1.0)
    s = np.array(sun, np.float32)
    s /= np.linalg.norm(s)
    return np.clip(0.5 + 0.5 * (-gx * s[0] - gy * s[1] + s[2]) / n, 0, 1)


def cumulus(r, cx, base, width, height, lean=0.0, levels=6):
    """the circles of a towering cloud: a few large rounded masses heaped up, wide at the base, and
    smaller lumps (and smaller ones again on those) only along its outline"""
    bigs = []
    for lvl in range(levels):
        t = lvl / (levels - 1)
        w = width * (1.0 - 0.72 * t) ** 1.1
        y = base - height * (t ** 0.9) * 0.8
        for _ in range(int(3 + 4 * (1 - t))):
            x = cx + (r.random() - 0.5) * w + lean * t
            rad = (0.2 + 0.13 * r.random()) * width * (1.0 - 0.52 * t)
            bigs.append((x, y - r.random() * height * 0.1, rad, r.random() * rad * 0.3))
    cs = list(bigs)

    def outside(x, y):
        return all((x - bx) ** 2 + (y - by) ** 2 > (br * 0.93) ** 2 for bx, by, br, _ in bigs)

    for bx, by, br, bz in bigs:
        for _ in range(9):
            a = math.pi * (0.9 + 1.2 * r.random())  # round its top and its sides
            pr = br * (0.24 + 0.26 * r.random())
            x, y = bx + math.cos(a) * br * 0.97, by + math.sin(a) * br * 0.97
            if not outside(x, y):
                continue
            cs.append((x, y, pr, bz + r.random() * pr * 0.4))
            for _ in range(3):
                a2 = a + (r.random() - 0.5) * 2.0
                qr = pr * (0.3 + 0.3 * r.random())
                x2, y2 = x + math.cos(a2) * pr * 0.9, y + math.sin(a2) * pr * 0.9
                if outside(x2, y2):
                    cs.append((x2, y2, qr, bz + r.random() * qr * 0.4))
    return cs


def bands(t, levels, soft):
    """a tone in a few steps with soft edges between them, the way shadows are laid on in paint"""
    q = np.clip(t, 0, 0.9999) * levels
    f = np.floor(q)
    return (f + smoothstep(0.5 - soft, 0.5 + soft, q - f)) / levels


def paint_cloud(b, circles, base, height, P, sun, n, strength=1.0, rough=16.0):
    """one cloud: P['cloud'] = its colours from deepest shade to brightest light"""
    h, inside = heap(b, circles)
    h = h + (b.noise(n + 3, 20, 5) - 0.5) * 34 * b.k * (h > 0)  # its surface billows
    form = lit(b, h, sun, 34.0)   # the light on its large masses
    lumps = lit(b, h, sun, 7.0)   # ... and on its smaller lumps
    up = np.clip((base - b.yy) / height, 0, 1) ** 0.6  # higher is brighter: its foot is in its own shadow
    # P['rise'] = how much brighter it is higher up (in the evening the light comes from below: less than 0)
    tone = np.clip(0.42 * form + 0.34 * lumps + P.get('rise', 0.3) * up + (b.noise(n + 1, 10, 4) - 0.5) * 0.1 - 0.03 + P.get('lift', 0.0), 0, 1)
    tone = bands(smoothstep(0.22, 0.86, tone), 4, 0.42)
    edge = inside + (b.noise(n, 48, 4) - 0.5) * rough * b.k
    alpha = smoothstep(0.0, 2.5 * b.k, edge) * strength
    alpha *= smoothstep(base + 30, base - 60, b.yy)  # its foot melts into the haze
    over(b.img, ramp(tone, P['cloud']), alpha)


def ridge(b, n, y, swing, base=3, octaves=4, tilt=0.0):
    """the line of a hill's top: y at every x (board units)"""
    r = np.random.default_rng(9000 + n)
    S = b.S
    out = np.zeros(S, np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        cells = base * 2 ** o
        pts = r.random(cells + 3).astype(np.float32)
        x = np.linspace(1, cells + 1, S)
        i = np.floor(x).astype(int)
        f = x - i
        f = f * f * (3 - 2 * f)
        out += amp * (pts[i] * (1 - f) + pts[i + 1] * f)
        total += amp
        amp *= 0.5
    out = out / total - 0.5
    return y + out * swing * 2 + tilt * (np.arange(S) / S - 0.5)


def strokes(b, count, where, colour_at, length, width, lean=0.25, n=0, jitter=0.08, tint=None, grow=None, blade=False, leaf=False, glint=True):
    """count short brush strokes: where(r, count) -> x, y (board units); colour_at = the picture they take
    their colour from; tint = (colour, most) leans some of them towards that colour; grow = (y far, y near,
    size far, size near) makes them larger towards us; blade = pointed, like grass; leaf = pointed at both
    ends. Drawn at twice the size and brought down, so their edges are soft. glint = the soft edge of a
    stroke lays on all of its colour, a thin light line round it (grass catching the light); without it
    the strokes are flat paint"""
    r = b.rng(500 + n)
    S, k = b.S, b.k
    big = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(big)
    x, y = where(r, count)
    size = np.ones(count, np.float32) if grow is None else lerp(grow[2], grow[3], np.clip((y - grow[0]) / (grow[1] - grow[0]), 0, 1))
    ln = (length[0] + (length[1] - length[0]) * r.random(count)) * k * size
    ang = (r.random(count) - 0.5) * 2 * lean
    wd = (width[0] + (width[1] - width[0]) * r.random(count)) * k * 2 * size
    px = np.clip((x * k).astype(int), 0, S - 1)
    py = np.clip((y * k).astype(int), 0, S - 1)
    cols = colour_at[py, px] * (1 + (r.random((count, 1)) - 0.5) * 2 * jitter)
    if tint is not None:
        cols = lerp(cols, hexc(tint[0])[None, :], (r.random((count, 1)) ** 2 * tint[1]).astype(np.float32))
    cols = (np.clip(cols, 0, 1) * 255).astype(int)
    order = np.argsort(y)
    for i in order:
        x0, y0 = x[i] * k * 2, y[i] * k * 2
        x1, y1 = x0 + math.sin(ang[i]) * ln[i] * 2, y0 - math.cos(ang[i]) * ln[i] * 2
        c = (int(cols[i, 0]), int(cols[i, 1]), int(cols[i, 2]), 255)
        if blade:  # a pointed leaf, bent a little halfway up
            w, bend = wd[i] / 2, math.sin(ang[i] * 1.7) * ln[i] * 0.5
            xm, ym = (x0 + x1) / 2 + bend * 0.35, (y0 + y1) / 2
            draw.polygon(((x0 - w, y0), (xm - w * 0.7, ym), (x1 + bend, y1), (xm + w * 0.7, ym), (x0 + w, y0)), fill=c)
        elif leaf:
            xm, ym, half = (x0 + x1) / 2, (y0 + y1) / 2, wd[i] / 2
            ox, oy = math.cos(ang[i]) * half, math.sin(ang[i]) * half
            draw.polygon(((x0, y0), (xm + ox, ym + oy), (x1, y1), (xm - ox, ym - oy)), fill=c)
        else:
            draw.line((x0, y0, x1, y1), fill=c, width=max(1, int(round(wd[i]))))
    small = np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255.0  # (resize gives each point its true colour back)
    over(b.img, small[..., :3] / np.maximum(small[..., 3:4], 1e-3) if glint else small[..., :3], small[..., 3])


def flecks(b, items, shine=False):
    """flat dabs of paint: items = [(x, y, half width, half height, colour, alpha)] in board units (colour =
    '#rrggbb' or three numbers 0..1), drawn soft-edged. shine = a see-through one still lays on all of its
    colour, so it lights up what is under it (stars, glints on water)"""
    S, k = b.S, b.k
    big = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(big)
    for x, y, rx, ry, col, a in items:
        v = hexc(col) if isinstance(col, str) else col
        m = 255.0 if shine else 255.0 * a
        draw.ellipse(((x - rx) * k * 2, (y - ry) * k * 2, (x + rx) * k * 2, (y + ry) * k * 2), fill=(int(v[0] * m), int(v[1] * m), int(v[2] * m), int(a * 255)))
    small = np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255.0
    b.img *= 1.0 - small[..., 3:4]
    b.img += small[..., :3]


def dabs(b, items):
    """round dabs of paint: items = [(x, y, radius, '#colour', alpha)] in board units"""
    flecks(b, [(x, y, rad, rad, col, a) for x, y, rad, col, a in items], shine=True)


def shapes(b, x, y, s, polys):
    """flat shapes with straight sides: polys = [(points, '#colour')], the points measured from (x, y) and
    scaled by s; drawn soft-edged"""
    S, k = b.S, b.k
    big = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(big)
    for pts, col in polys:
        draw.polygon([((x + px * s) * k * 2, (y + py * s) * k * 2) for px, py in pts], fill=tuple(int(v * 255) for v in hexc(col)) + (255,))
    small = np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255.0
    over(b.img, small[..., :3] / np.maximum(small[..., 3:4], 1e-3), small[..., 3])


def band(b, xs, ys, halves):
    """a path or stream as a mask: the line through (xs, ys), half as wide as halves at each point (board units)"""
    S, k = b.S, b.k
    big = Image.new('L', (S * 2, S * 2), 0)
    ImageDraw.Draw(big).polygon([(float(u) * k * 2, float(v) * k * 2) for u, v in zip(xs - halves, ys)] + [(float(u) * k * 2, float(v) * k * 2) for u, v in zip((xs + halves)[::-1], ys[::-1])], fill=255)
    return np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255.0


def curve(b, pts, soft=30.0):
    """a smooth line through pts [(x, y), ...] (board units, x rising): its y at every x of the board"""
    xs = np.arange(b.S, dtype=np.float32) / b.k
    y = np.interp(xs, [q[0] for q in pts], [q[1] for q in pts]).astype(np.float32)
    for _ in range(3):
        y = box(y, int(soft * b.k), 0)
    return y


def glow(b, x, y, radius, colour, strength, tall=1.0):
    """adds a soft light round (x, y); tall = how many times taller than wide it is"""
    k, S = b.k, b.S
    x0, x1 = max(int((x - radius * 3.6) * k), 0), min(int((x + radius * 3.6) * k) + 2, S)
    y0, y1 = max(int((y - radius * tall * 3.6) * k), 0), min(int((y + radius * tall * 3.6) * k) + 2, S)
    if x0 >= x1 or y0 >= y1:
        return
    d2 = (b.xx[y0:y1, x0:x1] - x) ** 2 + ((b.yy[y0:y1, x0:x1] - y) / tall) ** 2
    b.img[y0:y1, x0:x1] += (np.exp(-d2 / (radius * radius)) * strength)[..., None] * hexc(colour)


# ---- what the scenes share: the night sky, the moon, low clouds far away, the grass in front ---------
def stars(b, n, horizon, band=760.0, slope=0.45):
    """the night sky: a band of faint light across it (along x = band + slope * y), and the stars"""
    r = b.rng(n)
    light = np.exp(-(((b.xx - slope * b.yy) - band) / 300.0) ** 2) * smoothstep(horizon - 12, horizon - 762, b.yy)
    b.img += (light * (0.35 + 0.65 * b.noise(2, 12, 5)) * 0.2)[..., None] * hexc('#9FB6E8')
    items = []
    for _ in range(1500):
        x, y = r.random() * D, r.random() ** 1.5 * horizon
        m = r.random() ** 6
        items.append((x, y, 1.0 + 1.9 * m, '#FFFFFF' if r.random() < 0.7 else ('#CFE0FF' if r.random() < 0.6 else '#FFE9C4'), 0.4 + 0.6 * m))
    for _ in range(700):  # more of them in the band
        y = r.random() * (horizon - 112)
        x = band + slope * y + r.normal() * 210
        items.append((x, y, 0.9 + 1.2 * r.random() ** 3, '#FFFFFF', 0.3 + 0.4 * r.random()))
    dabs(b, items)


def moon_glow(b, x, y):
    glow(b, x, y, 300, '#9DB8E8', 0.2)
    glow(b, x, y, 110, '#DCE8FF', 0.34)


def moon_disc(b, x, y):
    dabs(b, [(x, y, 66, '#F4F7FF', 1.0)])
    dabs(b, [(x - 22, y - 16, 15, '#D9E2F2', 0.5), (x + 22, y + 20, 11, '#D9E2F2', 0.45), (x + 8, y - 32, 8, '#D9E2F2', 0.4), (x - 30, y + 24, 9, '#D9E2F2', 0.35)])


def far_clouds(b, r, P, horizon, items, n=30):
    """low clouds far away, along the horizon: items = [(x, width, height)]"""
    k = b.k
    for i, (cx, w, hgt) in enumerate(items):
        cs = cumulus(r, cx, horizon + 10, w, hgt, levels=3)
        h, inside = heap(b, cs)
        up = np.clip((horizon - b.yy) / hgt, 0, 1)
        tone = np.clip(0.6 * lit(b, h, P['sun'], 3.0) + 0.4 * (up if P.get('rise', 0.3) > 0 else 1.0 - up), 0, 1)
        over(b.img, ramp(tone, P['far_cloud']), smoothstep(0, 3 * k, inside + (b.noise(n + i, 48, 4) - 0.5) * 10 * k) * 0.85 * smoothstep(horizon + 20, horizon - 40, b.yy))


def brushwork(b, P, front, base, night, area=1.0, grow=(1840.0, 2048.0, 0.35, 1.5), drifts=70, fireflies=110):
    """the grass in front, blade by blade (front = the line of its top, base = the picture the blades take
    their colours from), flowers in drifts, larger towards us, and at night fireflies over it"""
    k, S = b.k, b.S
    dark, bright = P['meadow'][2][1], P['meadow'][0][1]

    def on_meadow(lo, hi, power=1.0):
        def where(r, count):
            x = r.random(count) * D
            y0 = front[np.clip((x * k).astype(int), 0, S - 1)]
            return x, y0 + (lo + (hi - lo) * r.random(count) ** power) * (D + 20 - y0)
        return where

    strokes(b, int(15000 * area), on_meadow(-0.04, 1.0, 0.6), base, (22, 60), (3.0, 6.0), lean=0.3, n=2, jitter=0.05, tint=(dark, 0.5), grow=grow, blade=True)
    strokes(b, int(9000 * area), on_meadow(-0.04, 1.0, 0.6), base, (22, 64), (2.6, 5.0), lean=0.4, n=3, jitter=0.05, tint=(bright, 0.55), grow=grow, blade=True)
    r = b.rng(7)
    fl = []
    for _ in range(drifts):
        gx, gy = r.random() * D, r.random() ** 0.6
        petal, heart = P['flowers'][int(r.random() ** 1.3 * len(P['flowers']))]
        for _ in range(int(8 + r.random() * 16)):
            x = gx + r.normal() * 90
            y0 = float(front[int(np.clip(x * k, 0, S - 1))])
            t = np.clip(gy + r.normal() * 0.1, 0.02, 1.0)
            y = y0 + 14 + t * (D - 6 - y0)
            sz = lerp(6.0, 26.0, t) * (0.75 + 0.5 * r.random())
            for a in range(5):
                ang = a * 2 * math.pi / 5 + r.random()
                fl.append((y, x + math.cos(ang) * sz * 0.62, y + math.sin(ang) * sz * 0.55, sz * 0.56, petal))
            fl.append((y + 0.01, x, y, sz * 0.42, heart))
    fl.sort()
    dabs(b, [(x, y, rad, col, 1.0) for _, x, y, rad, col in fl])
    strokes(b, int(5000 * area), on_meadow(0.25, 1.0), base, (26, 70), (2.6, 5.0), lean=0.45, n=4, jitter=0.06, tint=(bright, 0.45), grow=grow, blade=True)
    strokes(b, int(900 * area), on_meadow(0.8, 1.06), base, (70, 130), (5.0, 9.0), lean=0.5, n=5, jitter=0.05, tint=(dark, 0.7), blade=True)
    if night and fireflies:
        r = b.rng(8)
        for _ in range(fireflies):
            x, y = r.random() * D, 1500 + r.random() ** 0.7 * 520
            sz = 0.6 + r.random() * 0.8
            glow(b, x, y, 26 * sz, '#C8E86A', 0.16)
            glow(b, x, y, 7 * sz, '#F4FFB0', 0.75)


# ---- the scenes ----------------------------------------------------------------------------------------
HILLS = {
    'day': dict(
        sky=[(0.0, '#2F7BD0'), (0.3, '#4F9BE2'), (0.55, '#86C2EE'), (0.62, '#B9E0F3'), (1.0, '#B9E0F3')],
        cloud=[(0.0, '#6C88C0'), (0.25, '#8FA8D5'), (0.5, '#BCCDE9'), (0.75, '#ECF1F9'), (1.0, '#FFFFFA')],
        far_cloud=[(0.0, '#A9C3E2'), (0.5, '#D9E7F4'), (1.0, '#F7FAFC')],
        sun=(-0.6, -0.74, 0.36), haze='#DDF0F7',
        mountain=[(0.0, '#7FA9D2'), (1.0, '#B4D3E8')],
        hill1=[(0.0, '#9CCB9A'), (0.35, '#84BC8F'), (1.0, '#8FC3A4')],
        hill2=[(0.0, '#A6D768'), (0.25, '#74B950'), (1.0, '#4E9A4C')],
        hill3=[(0.0, '#BFE25E'), (0.22, '#7CBD45'), (1.0, '#4B9941')],
        meadow=[(0.0, '#A9D955'), (0.3, '#63AE3D'), (1.0, '#2F7A39')],
        shade='#2C6B57', shade_amount=0.42,
        tree=[(0.0, '#1D5638'), (0.35, '#2E7A3E'), (0.62, '#51A345'), (0.85, '#8CC953'), (1.0, '#C8E672')],
        trunk='#6A4A30', path=['#F0E2B6', '#CDB98A'],
        wall=['#FBF3DF', '#CFC1A6'], roof=['#D4603C', '#A44A31'], window='#3B4A5E',
        flowers=[('#FFFFFF', '#F5C542'), ('#FBE25A', '#E99A2B'), ('#F8A9C9', '#F6D35A'), ('#EE5A44', '#4A2A22'), ('#8FB2F3', '#F7E38A')],
        blade=0.0,
    ),
    'night': dict(
        sky=[(0.0, '#0B1230'), (0.3, '#14204A'), (0.55, '#223A6B'), (0.62, '#35557F'), (1.0, '#35557F')],
        cloud=[(0.0, '#182241'), (0.3, '#27355C'), (0.55, '#3E527E'), (0.78, '#6A80A8'), (1.0, '#A9BCD9')],
        far_cloud=[(0.0, '#22345B'), (0.5, '#354B77'), (1.0, '#6880A8')],
        sun=(0.6, -0.74, 0.36), haze='#3F6088',
        mountain=[(0.0, '#1E3560'), (1.0, '#2F4E78')],
        hill1=[(0.0, '#2E5568'), (0.35, '#264A5E'), (1.0, '#2A5063')],
        hill2=[(0.0, '#2F6657'), (0.25, '#235148'), (1.0, '#1B4040')],
        hill3=[(0.0, '#377059'), (0.22, '#255447'), (1.0, '#1A3F3C')],
        meadow=[(0.0, '#3A735A'), (0.3, '#214F43'), (1.0, '#112F30')],
        shade='#0E2430', shade_amount=0.35,
        tree=[(0.0, '#0B2026'), (0.35, '#123334'), (0.62, '#1D4A44'), (0.85, '#356B5C'), (1.0, '#6E9E8A')],
        trunk='#1D1A1E', path=['#6F7E8E', '#4A5869'],
        wall=['#8E9BB0', '#566178'], roof=['#5A3A44', '#3A2833'], window='#FFD98A',
        flowers=[('#C9D6EA', '#C9B46A'), ('#B9B878', '#9A8440'), ('#A98BB0', '#B9A86A'), ('#8A4A58', '#2A1A22'), ('#6E86C2', '#A9A57A')],
        blade=0.0,
    ),
}


def hills(size, when):
    """Open hills in summer: tall clouds on both sides, a path over the near hill to a small house,
    flowers in the grass. At night: stars, the moon, the house's window lit, fireflies over the meadow."""
    P = HILLS[when]
    night = when == 'night'
    b = Board(size, 11)
    k, S = b.k, b.S
    HORIZON = 1262.0
    # -- the sky
    t = b.yy / D + (b.noise(1, 3, 4) - 0.5) * 0.05
    b.img[:] = ramp(t, P['sky'])
    if night:
        stars(b, 1, HORIZON)
        moon_glow(b, 1500, 372)
    else:
        glow(b, 140, 120, 1200, '#FFF6D8', 0.2)  # the sun is up to the left, out of the picture
    # -- clouds: low ones far away, then the tall ones on both sides
    r = b.rng(2)
    far_clouds(b, r, P, HORIZON, ((1030, 520, 150), (640, 380, 110), (1420, 420, 120), (260, 300, 90), (1820, 320, 100)))
    if night:
        moon_disc(b, 1500, 372)
    paint_cloud(b, cumulus(r, 430, HORIZON + 30, 760, 900, lean=-60, levels=7), HORIZON + 30, 900, P, P['sun'], 40)
    paint_cloud(b, cumulus(r, 1690, HORIZON + 30, 640, 700, lean=70, levels=6), HORIZON + 30, 700, P, P['sun'], 50)
    paint_cloud(b, cumulus(r, 1090, HORIZON + 20, 420, 300, lean=20, levels=4), HORIZON + 20, 300, P, P['sun'], 60, strength=0.95)
    # -- haze along the horizon, two lines of far mountains
    over(b.img, hexc(P['haze']), smoothstep(HORIZON - 260, HORIZON + 10, b.yy) * 0.55)
    for i, (y0, swing, fade) in enumerate(((HORIZON - 96, 70, 0.55), (HORIZON - 52, 46, 1.0))):
        line = ridge(b, 1 + 10 * i, y0, swing, base=5, octaves=5)
        d = b.yy - line[None, :]
        col = lerp(hexc(P['haze']), ramp(np.clip(d / 150.0, 0, 1), P['mountain']), fade)
        over(b.img, col, smoothstep(0, 2.5, d * k))
    # -- the hills, far to near: lighter along their tops and where the sun falls between the clouds
    cloud_shade = smoothstep(0.42, 0.62, b.noise(5, 3, 3))
    sunlit = smoothstep(0.5, 0.75, b.noise(6, 5, 4))
    layers = [('hill1', ridge(b, 2, HORIZON + 10, 46, base=3, tilt=-50), 240.0, 0.3),
              ('hill2', ridge(b, 3, HORIZON + 130, 96, base=2, tilt=90), 330.0, 0.75),
              ('hill3', ridge(b, 4, HORIZON + 350, 130, base=2, tilt=-150), 420.0, 1.0)]
    lines = {}
    for name, line, depth, shade in layers:
        lines[name] = line
        d = (b.yy - line[None, :])
        tone = np.clip(d / depth + (b.noise(10 + len(lines), 8, 4) - 0.5) * 0.45 - sunlit * 0.22 * shade, 0, 1)
        col = ramp(tone, P[name])
        col = lerp(col, hexc(P['shade']), (cloud_shade * P['shade_amount'] * shade)[..., None])
        over(b.img, col, smoothstep(0, 2.5, d * k))
        if name == 'hill2':
            woods(b, P, line, 21, count=30, lo=0, hi=160, size=(34, 80))
            house(b, P, 1508, float(line[int(1508 * k)]) + 54, 1.0, night)
    woods(b, P, lines['hill3'], 22, count=10, lo=-6, hi=40, size=(64, 128), sides=True)
    # -- the path: from the bottom of the picture over the near hill and on to the house
    ribbon = lambda xs, ys, halves: band(b, xs, ys, halves)
    tt = np.linspace(0, 1, 300)
    top = float(lines['hill3'][int(1392 * k)])
    pm = ribbon(lerp(1220.0, 1392.0, tt) - np.sin(tt * math.pi * 1.5) * 130 * (1 - tt * 0.6), lerp(2070.0, top + 6, tt ** 0.72), lerp(118.0, 13.0, tt ** 0.6))
    foot = float(lines['hill2'][int(1470 * k)]) + 58
    pm2 = ribbon(lerp(1380.0, 1470.0, tt) + np.sin(tt * math.pi) * 34, lerp(top - 4, foot, tt), lerp(9.0, 4.0, tt)) * smoothstep(0, 2.5, (lines['hill3'][None, :] - b.yy) * k)
    pcol = lerp(hexc(P['path'][0]), hexc(P['path'][1]), (b.noise(7, 20, 4) * 0.8)[..., None])
    pcol = lerp(pcol, hexc(P['shade']), (cloud_shade * P['shade_amount'] * 0.8)[..., None])
    over(b.img, pcol, pm2 * 0.9)
    over(b.img, pcol, pm)
    # -- the meadow in front
    front = ridge(b, 5, 1836, 26, base=3, tilt=50)
    d = (b.yy - front[None, :])
    tone = np.clip(d / 240.0 + (b.noise(15, 10, 4) - 0.5) * 0.5 - sunlit * 0.15, 0, 1)
    col = lerp(ramp(tone, P['meadow']), hexc(P['shade']), (cloud_shade * P['shade_amount'] * 0.45)[..., None])
    over(b.img, col, smoothstep(0, 3, d * k))
    # -- the whole picture in flat dabs of paint, then the brushwork on top
    b.img[:] = kuwahara(np.clip(b.img, 0, 1), max(1, int(round(2.5 * k))))
    brushwork(b, P, front, b.img.copy(), night)
    # -- the grain of the paper
    b.img += (b.rng(9).random((S, S, 1)).astype(np.float32) - 0.5) * 0.02
    return np.clip(b.img, 0, 1)


def woods(b, P, line, n, count, lo, hi, size, sides=False, span=(0.0, D)):
    """round trees standing on a hill (between span's two x): their crowns lit from the sun's side, a
    shadow at their feet"""
    r = b.rng(100 + n)
    k, S = b.k, b.S
    cs, feet = [], []
    for _ in range(count):
        x = span[0] + r.random() * (span[1] - span[0])
        if sides and 620 < x < 1440:  # the middle is kept clear for the model
            x = (x - 620) * 0.5 + (0 if r.random() < 0.5 else 1440)
        y = float(line[min(int(x * k), S - 1)]) + lo + r.random() * (hi - lo)
        w = size[0] + r.random() * (size[1] - size[0])
        feet.append((x, y, w))
        for _ in range(7):
            cs.append((x + (r.random() - 0.5) * w * 1.1, y - w * (0.55 + r.random() * 0.75), w * (0.34 + r.random() * 0.26), r.random() * w * 0.2))
    for x, y, w in feet:  # the shadow under each tree, and its trunk
        d = ((b.xx - x - w * 0.25) / (w * 0.95)) ** 2 + ((b.yy - y) / (w * 0.2)) ** 2
        over(b.img, hexc(P['shade']), np.exp(-d * 1.6) * 0.5)
    trunks = Image.new('L', (S, S), 0)
    td = ImageDraw.Draw(trunks)
    for x, y, w in feet:
        td.line((x * k, y * k, x * k, (y - w * 0.7) * k), fill=255, width=max(1, int(w * 0.13 * k)))
    over(b.img, hexc(P['trunk']), np.asarray(trunks, np.float32) / 255.0)
    h, inside = heap(b, cs)
    tone = np.clip(lit(b, h, P['sun'], 9.0) * 0.5 + lit(b, h, P['sun'], 2.5) * 0.4 + (b.noise(n, 64, 4) - 0.5) * 0.4, 0, 1)
    over(b.img, ramp(smoothstep(0.12, 0.9, tone), P['tree']), smoothstep(0, 2.5 * k, inside + (b.noise(n + 1, 96, 3) - 0.5) * 9 * k))


def house(b, P, x, y, s, night):
    """a small house with a pitched roof, its door to the left of us: (x, y) = the middle of its foot"""
    k, S = b.k, b.S
    big = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    q = lambda pts: [((x + px * s) * k * 2, (y + py * s) * k * 2) for px, py in pts]
    c = lambda col: tuple(int(v * 255) for v in hexc(col)) + (255,)
    d.polygon(q([(-52, 0), (-52, -44), (20, -44), (20, 0)]), fill=c(P['wall'][0]))           # the long wall, in the light
    d.polygon(q([(20, 0), (20, -44), (40, -64), (60, -44), (60, 0)]), fill=c(P['wall'][1]))  # the gable, in shade
    d.polygon(q([(-60, -42), (-40, -70), (40, -70), (22, -42)]), fill=c(P['roof'][0]))       # the roof
    d.polygon(q([(40, -70), (22, -42), (26, -42), (40, -62), (62, -40), (66, -42)]), fill=c(P['roof'][1]))
    d.polygon(q([(-22, -68), (-22, -86), (-10, -86), (-10, -68)]), fill=c(P['wall'][1]))     # the chimney
    d.polygon(q([(-40, 0), (-40, -26), (-26, -26), (-26, 0)]), fill=c(P['roof'][1]))         # the door
    for wx in (-12, 4):
        d.polygon(q([(wx, -14), (wx, -30), (wx + 10, -30), (wx + 10, -14)]), fill=c(P['window']))
    d.polygon(q([(34, -20), (34, -36), (46, -36), (46, -20)]), fill=c(P['window']))
    small = np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255.0
    over(b.img, small[..., :3] / np.maximum(small[..., 3:4], 1e-3), small[..., 3])
    if night:
        glow(b, x - 2 * s, y - 22 * s, 60 * s, '#FFC870', 0.5)


LANTERNS = {
    'day': dict(
        sky=[(0.0, '#2E78CE'), (0.3, '#539EE3'), (0.52, '#8CC8EE'), (0.6035, '#C6E8F2'), (1.0, '#C6E8F2')],
        cloud=HILLS['day']['cloud'], far_cloud=HILLS['day']['far_cloud'],
        sun=(-0.6, -0.74, 0.36), haze='#DDF1F6', haze_amount=0.55, far='#9DC0D8',
        isle=[(0.0, '#9BCB7C'), (0.5, '#63A869'), (1.0, '#4A8F6C')], isle_haze=0.3, rim='#F3EBCD',
        tree=HILLS['day']['tree'], trunk='#6A4A30', shade='#2C6B57',
        wall=['#FBF3DF', '#CFC1A6'], roof=['#D4603C', '#A44A31'], window='#3B4A5E',
        water=[(0.0, '#BFE2EF'), (0.3, '#62A3D6'), (1.0, '#3E8DB2')], tint=(0.14, 0.36), dim=0.97, mirror=0.66,
        ripple=('#FFFFFF', '#2B69A4'),
        wood=['#D8B07C', '#AD8052', '#7A5638', '#553B29'],
        lantern=['#F6906E', '#E4543A', '#B43A2C'], cap='#3B2A22', tassel='#E0AC48', rope='#5A4634',
        pad=['#7CC363', '#58A853', '#34834A'], petal=['#FCDCE7', '#F5A8C4', '#E0729E'],
    ),
    'night': dict(
        sky=[(0.0, '#0A1130'), (0.3, '#172253'), (0.47, '#313578'), (0.555, '#6B528E'), (0.59, '#BA8090'), (0.6035, '#E6AC8C'), (1.0, '#E6AC8C')],
        cloud=[(0.0, '#151B40'), (0.3, '#252B5A'), (0.55, '#443E74'), (0.78, '#8E6088'), (1.0, '#EDA28C')],
        far_cloud=[(0.0, '#34306A'), (0.5, '#765483'), (1.0, '#DE9A8A')],
        sun=(-0.5, 0.62, 0.3), rise=-0.25, lift=0.2, haze='#D8A090', haze_amount=0.22, far='#3D3A70',
        isle=[(0.0, '#2B3562'), (0.5, '#232B55'), (1.0, '#1C2448')], isle_haze=0.08, rim='#6A5F8C',
        tree=[(0.0, '#10173A'), (0.35, '#182048'), (0.62, '#232C58'), (0.85, '#34386A'), (1.0, '#5A4E7E')], trunk='#141230', shade='#0E1230',
        wall=['#3E4470', '#2A2F58'], roof=['#2A2548', '#1E1A3A'], window='#FFD98A',
        water=[(0.0, '#C39292'), (0.22, '#3A3E7A'), (1.0, '#0F1942')], tint=(0.16, 0.42), dim=0.9, mirror=0.84,
        ripple=('#F0BE9E', '#0A1030'),
        wood=['#4D4056', '#372C44', '#261E34', '#19142B'],
        lantern=['#FFE9B0', '#FFB44C', '#F07C30'], cap='#2A1E22', tassel='#E2AA4A', rope='#1E1828',
        pad=['#30506A', '#264460', '#1B3654'], petal=['#D2BEDD', '#AE92C6', '#8470AC'],
    ),
}


def island(b, P, cx, half, height, n, horizon):
    """a low island standing on the horizon: the line of its top (y at each x; the horizon where it is not)"""
    xs = np.arange(b.S, dtype=np.float32) / b.k
    env = height * np.clip(1 - ((xs - cx) / half) ** 2, 0, 1) ** 0.55 * (0.75 + 0.5 * ridge(b, n, 0.5, 0.5, base=14, octaves=3))
    top = horizon - env
    d = b.yy - top[None, :]
    col = lerp(ramp(np.clip(d / height, 0, 1), P['isle']), hexc(P['haze']), P['isle_haze'])
    here = smoothstep(0, 2.0, (horizon - b.yy) * b.k) * (env[None, :] > 0.8)
    over(b.img, col, smoothstep(0, 2.5, d * b.k) * here)
    over(b.img, hexc(P['rim']), smoothstep(6.0, 2.0, horizon - b.yy) * here * (env[None, :] > 5) * 0.85)  # the pale line of its shore
    return top


def lanterns(size, when):
    """Still, shallow water that mirrors the sky. A wooden walkway on stilts crosses it, a paper lantern on
    every post; low islands with trees and a house far off; water lilies in front. The night picture is
    the evening: the last light along the horizon, the lanterns lit, their light lying on the water,
    small lights afloat."""
    P = LANTERNS[when]
    night = when == 'night'
    b = Board(size, 31)
    k, S = b.k, b.S
    HORIZON = 1236.0
    at = lambda line, x: float(line[int(np.clip(x * k, 0, S - 1))])
    # -- the sky and its clouds
    t = b.yy / D + (b.noise(1, 3, 4) - 0.5) * (0.016 if night else 0.05)
    b.img[:] = ramp(t, P['sky'])
    if night:
        stars(b, 1, HORIZON - 170, band=1240.0, slope=-0.35)
    else:
        glow(b, 140, 120, 1200, '#FFF6D8', 0.2)  # the sun is up to the left, out of the picture
    r = b.rng(2)
    far_clouds(b, r, P, HORIZON, ((960, 500, 140), (1380, 360, 110), (600, 380, 110), (230, 300, 90), (1830, 320, 100)))
    paint_cloud(b, cumulus(r, 1650, HORIZON + 30, 700, 860, lean=60, levels=7), HORIZON + 30, 860, P, P['sun'], 40)
    paint_cloud(b, cumulus(r, 350, HORIZON + 30, 600, 540, lean=-50, levels=5), HORIZON + 30, 540, P, P['sun'], 50)
    paint_cloud(b, cumulus(r, 1010, HORIZON + 20, 400, 250, lean=10, levels=4), HORIZON + 20, 250, P, P['sun'], 60, strength=0.95)
    over(b.img, hexc(P['haze']), smoothstep(HORIZON - 260, HORIZON + 10, b.yy) * P['haze_amount'])
    # -- a far shore all along the horizon, and the islands
    over(b.img, hexc(P['far']), smoothstep(HORIZON - 9, HORIZON - 4, b.yy) * 0.75)
    tops = [island(b, P, cx, half, hgt, n, HORIZON) for cx, half, hgt, n in ((330, 250, 50, 41), (1730, 300, 66, 42), (880, 90, 16, 43), (1270, 70, 12, 44))]
    woods(b, P, tops[0], 45, count=8, lo=2, hi=10, size=(24, 50), span=(150, 500))
    woods(b, P, tops[1], 46, count=11, lo=2, hi=14, size=(28, 62), span=(1500, 1960))
    house(b, P, 395, at(tops[0], 395) + 12, 0.55, night)
    house(b, P, 1668, at(tops[1], 1668) + 16, 0.7, night)
    # -- the water: the sky upside down, each line of it pushed a little sideways by the ripples (more
    #    towards us), and deeper in colour
    H = int(round(HORIZON * k))
    n = S - H
    depth = (np.arange(n) / max(n - 1, 1)).astype(np.float32)  # 0 at the horizon, 1 at the bottom of the picture
    phase = np.cumsum(2 * np.pi / ((6.0 + 60.0 * depth) * k))
    push = ((1.5 + 13.0 * depth) * k * np.sin(phase))[:, None] * (0.4 + 1.2 * b.noise(21, 6, 4)[H:, :])
    cols = np.clip(np.arange(S)[None, :] + push, 0, S - 1).astype(np.int32)
    mirror = b.img[np.clip(H - 1 - np.arange(n), 0, S - 1)[:, None], cols]
    mirror = lerp(mirror, box(mirror, max(1, int(6 * k)), 1), (depth * 0.8)[:, None, None])
    tint = ramp(depth[:, None] * np.ones((1, S), np.float32), P['water'])
    b.img[H:] = lerp(mirror * P['dim'], tint, lerp(P['tint'][0], P['tint'][1], depth)[:, None, None])
    # -- the whole picture in flat dabs of paint, then the ripples: short light and dark strokes, longer towards us
    b.img[:] = kuwahara(np.clip(b.img, 0, 1), max(1, int(round(2.5 * k))))
    base = b.img.copy()
    r = b.rng(4)
    items = []
    for _ in range(2400):
        d = r.random() ** 0.55
        x, y = r.random() * D, HORIZON + 6 + d * (D - HORIZON - 8)
        light = r.random() < 0.45
        col = lerp(base[min(int(y * k), S - 1), min(int(x * k), S - 1)], hexc(P['ripple'][0 if light else 1]), 0.2 if light else 0.16)
        rx = (5 + 50 * d) * (0.4 + 0.9 * r.random())
        items.append((x, y, rx, max(0.9, rx * 0.055), col, 0.3 + 0.35 * d))
    flecks(b, items)
    # -- the walkway: nearer on the left, so everything on it is the size of its place
    yw = lambda x: lerp(1806.0, 1644.0, x / D)                      # where its stilts stand in the water
    sc = lambda x: 1.2 * (yw(x) - HORIZON) / (1806.0 - HORIZON)     # the size of things there
    dk = lambda x: yw(x) - 86.0 * sc(x)                             # the far edge of its deck
    posts, x = [], -36.0
    while x < D + 120:
        posts.append(x)
        x += 300.0 * sc(x)
    big = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0))
    dr = ImageDraw.Draw(big)
    q = lambda px, py: (px * k * 2, py * k * 2)
    c = lambda col: tuple(int(v * 255) for v in hexc(col)) + (255,)
    wide = lambda w, s: max(1, int(round(w * s * k * 2)))
    W, L = P['wood'], P['lantern']
    for x in posts:  # the stilts: one behind, one in front
        s = sc(x)
        dr.rectangle([q(x + 13 * s, dk(x) + 20 * s), q(x + 24 * s, yw(x) - 22 * s)], fill=c(W[3]))
        dr.rectangle([q(x - 8 * s, dk(x) + 30 * s), q(x + 8 * s, yw(x) + 3 * s)], fill=c(W[3]))
        dr.rectangle([q(x - 8 * s, dk(x) + 30 * s), q(x - 1.0 * s, yw(x) + 3 * s)], fill=c(W[2]))
    xa, xb = -90.0, D + 90.0
    for o0, o1, col in ((0, 27, W[0]), (27, 41, W[1]), (41, 47, W[3])):  # the deck: its top, its edge, the shade under it
        dr.polygon([q(xa, dk(xa) + o0 * sc(xa)), q(xb, dk(xb) + o0 * sc(xb)), q(xb, dk(xb) + o1 * sc(xb)), q(xa, dk(xa) + o1 * sc(xa))], fill=c(col))
    x = xa
    while x < xb:  # its planks, across it, and their ends
        dr.line([q(x - 7 * sc(x), dk(x) + 1 * sc(x)), q(x, dk(x) + 27 * sc(x))], fill=c(W[1]), width=wide(1.6, sc(x)))
        dr.line([q(x, dk(x) + 27 * sc(x)), q(x, dk(x) + 41 * sc(x))], fill=c(W[2]), width=wide(2.2, sc(x)))
        x += 30.0 * sc(x)
    lamps = []
    for x in posts:  # a post with an arm, and the lantern hanging from it
        s, y0 = sc(x), dk(x)
        top = y0 - 236 * s
        dr.rectangle([q(x - 5.5 * s, top), q(x + 5.5 * s, y0 + 4 * s)], fill=c(W[3]))
        dr.rectangle([q(x - 5.5 * s, top), q(x - 1.0 * s, y0 + 4 * s)], fill=c(W[2]))
        dr.rectangle([q(x - 9 * s, top - 5 * s), q(x + 9 * s, top + 1 * s)], fill=c(W[3]))
        ay = top + 22 * s
        dr.rectangle([q(x, ay - 3 * s), q(x + 52 * s, ay + 3 * s)], fill=c(W[3]))
        dr.line([q(x + 3 * s, ay + 28 * s), q(x + 30 * s, ay + 2 * s)], fill=c(W[3]), width=wide(4, s))
        lx, ly = x + 46 * s, ay + 17 * s + 34 * s
        dr.line([q(lx, ay + 3 * s), q(lx, ly - 30 * s)], fill=c(P['rope']), width=wide(2, s))
        lamps.append((lx, ly, s))
    for x0, x1 in zip(posts[:-1], posts[1:]):  # a rope from post to post
        pts = []
        for i in range(13):
            u = i / 12
            x = lerp(x0, x1, u)
            pts.append(q(x, dk(x) - 70 * sc(x) + math.sin(u * math.pi) * 13 * sc(x)))
        dr.line(pts, fill=c(P['rope']), width=wide(3, sc(x0)))
    frame = np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255.0  # the walkway without its lanterns: what the water mirrors
    for lx, ly, s in lamps:
        rx, ry = 25 * s, 33 * s
        ell = lambda cx, cy, ax, by, col: dr.ellipse([q(cx - ax, cy - by), q(cx + ax, cy + by)], fill=c(col))
        ell(lx, ly, rx, ry, L[2])
        if night:  # lit from inside
            ell(lx, ly, rx * 0.86, ry * 0.9, L[1])
            ell(lx, ly + 0.05 * ry, rx * 0.5, ry * 0.6, L[0])
        else:  # lit by the sun, from the left
            ell(lx - 0.1 * rx, ly - 0.05 * ry, rx * 0.9, ry * 0.93, L[1])
            ell(lx - 0.26 * rx, ly - 0.14 * ry, rx * 0.46, ry * 0.6, L[0])
        for f in (0.36, 0.72):  # the ribs of the paper
            dr.ellipse([q(lx - rx * f, ly - ry), q(lx + rx * f, ly + ry)], outline=c(L[2]), width=wide(1.6, s))
        dr.rectangle([q(lx - rx * 0.5, ly - ry - 5 * s), q(lx + rx * 0.5, ly - ry + 3 * s)], fill=c(P['cap']))
        dr.rectangle([q(lx - rx * 0.42, ly + ry - 3 * s), q(lx + rx * 0.42, ly + ry + 5 * s)], fill=c(P['cap']))
        dr.line([q(lx, ly + ry + 5 * s), q(lx, ly + ry + 26 * s)], fill=c(P['tassel']), width=wide(3.4, s))
    walk = np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255.0
    # ... its picture in the water under it: upside down from where the stilts stand, a little longer, broken by the ripples
    xs = np.arange(S, dtype=np.float32) / k
    line = (yw(xs) * k)[None, :]
    below = np.arange(S, dtype=np.float32)[:, None] - line
    full = np.zeros((S, S), np.float32)
    full[H:] = push
    seen = frame[np.clip(line - below / 1.06, 0, S - 1).astype(np.int32), np.clip(np.arange(S)[None, :] + full * 0.8, 0, S - 1).astype(np.int32)]
    wave = np.zeros(S, np.float32)
    wave[H:] = 0.5 + 0.5 * np.sin(phase * 2.3)
    fade = (below > 0) * np.clip(P['mirror'] - below / (640 * k), 0, P['mirror']) * (0.62 + 0.38 * wave[:, None])
    deep = hexc(P['ripple'][1])  # what the water shows of it is its dark underside, more than its top
    b.img *= 1.0 - (seen[..., 3] * fade)[..., None]
    b.img += lerp(seen[..., :3], seen[..., 3:4] * deep, 0.42) * fade[..., None]
    b.img *= 1.0 - walk[..., 3:4]
    b.img += walk[..., :3]
    # ... and each lantern's: a path of short strokes of its colour, broken by the ripples
    r = b.rng(5)
    path = []
    for lx, ly, s in lamps:
        mid = yw(lx) + (yw(lx) - ly) * 1.06
        for _ in range(16):
            v = r.normal() * 0.5
            y = mid + v * 70 * s
            if y < yw(lx) + 8 * s:
                continue
            path.append((lx + r.normal() * 7 * s, y, (9 + 16 * r.random()) * s * max(0.3, 1.0 - 0.3 * abs(v)), max(0.9, 2.6 * s),
                         L[1] if r.random() < 0.6 else L[0], (0.85 if night else 0.5) * max(0.2, 1.0 - 0.4 * abs(v))))
    flecks(b, path, shine=night)
    # -- water lilies in front: flat leaves, larger towards us, and a few flowers
    r = b.rng(6)
    pads = []
    for cx, cy, sx, sy, count in ((1700, 1975, 330, 60, 26), (300, 2000, 300, 40, 14), (1050, 2020, 500, 24, 9), (1900, 1830, 150, 36, 8)):
        for _ in range(count):
            x, y = cx + r.normal() * sx, cy + r.normal() * sy
            if y < yw(x) + 60 or y > D + 10:
                continue
            pads.append((y, x, lerp(0.5, 1.3, (y - 1720) / 330) * (0.7 + 0.6 * r.random()), int(r.random() * 3), r.random() * 360, r.random()))
    pads.sort()
    big = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0))
    dr = ImageDraw.Draw(big)
    dark = tuple(int(v * 255) for v in hexc(P['ripple'][1])) + (110,)
    for y, x, s, tone, turn, pick in pads:
        rx, ry = 46 * s, 15 * s
        dr.ellipse([q(x - rx + 3 * s, y - ry + 5 * s), q(x + rx + 3 * s, y + ry + 5 * s)], fill=dark)  # its shadow on the water
        dr.pieslice([q(x - rx, y - ry), q(x + rx, y + ry)], turn + 13, turn + 347, fill=c(P['pad'][tone]))
        dr.arc([q(x - rx, y - ry), q(x + rx, y + ry)], 190, 350, fill=c(P['pad'][max(tone - 1, 0)]), width=wide(2.4, s))
    for y, x, s, tone, turn, pick in pads:
        if pick > 0.26:
            continue
        fy = y - 5 * s  # a flower: pointed petals in a cup, the outer ones lower
        for ang, ln, col in [(a, 30, P['petal'][2]) for a in (-74, 74)] + [(a, 34, P['petal'][1]) for a in (-50, 50, -26, 26)] + [(a, 37, P['petal'][0]) for a in (-12, 12, 0)]:
            a = math.radians(ang)
            tx, ty = x + math.sin(a) * ln * s, fy - math.cos(a) * ln * s * 0.9
            mx, my = (x + tx) / 2, (fy + ty) / 2
            nx, ny = math.cos(a) * 8 * s, math.sin(a) * 8 * s * 0.9
            dr.polygon([q(x, fy), q(mx - nx, my - ny), q(tx, ty), q(mx + nx, my + ny)], fill=c(col))
    lily = np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255.0
    b.img *= 1.0 - lily[..., 3:4]
    b.img += lily[..., :3] / np.maximum(lily[..., 3:4], 1e-3) * lily[..., 3:4]
    # -- in the evening: the lanterns' light, on the deck, lying on the water; small lights afloat
    if night:
        for lx, ly, s in lamps:
            glow(b, lx, ly, 150 * s, '#FF8A30', 0.4)
            glow(b, lx, ly, 46 * s, '#FFD890', 0.65)
            glow(b, lx - 20 * s, dk(lx) + 4 * s, 80 * s, '#FF9A40', 0.22, tall=0.3)
            glow(b, lx, yw(lx) + (yw(lx) - ly) * 1.06, 30 * s, '#FF9A40', 0.5, tall=3.4)
        r = b.rng(8)
        for _ in range(16):
            x = r.random() * D
            y = yw(x) + 40 + r.random() ** 0.8 * (D - 30 - yw(x) - 40)
            s = 0.5 + 0.8 * (y - 1700) / 348
            flecks(b, [(x, y, 13 * s, 6 * s, '#FFC870', 1.0), (x, y - 4 * s, 6 * s, 5 * s, '#FFF2C0', 1.0)])
            glow(b, x, y - 2 * s, 50 * s, '#FF9A40', 0.55)
            glow(b, x, y + 34 * s, 13 * s, '#FFB050', 0.45, tall=2.8)
    # -- the grain of the paper
    b.img += (b.rng(9).random((S, S, 1)).astype(np.float32) - 0.5) * 0.02
    return np.clip(b.img, 0, 1)


SEA = {
    'day': dict(
        sky=[(0.0, '#2A72CB'), (0.28, '#4898E0'), (0.5, '#82C4EC'), (0.578, '#BDE5F1'), (1.0, '#BDE5F1')],
        cloud=HILLS['day']['cloud'], far_cloud=HILLS['day']['far_cloud'],
        sun=(-0.6, -0.74, 0.36), haze='#DAF0F5',
        island=[(0.0, '#A5C6E0'), (1.0, '#8DB4D6')],
        sea=[(0.0, '#A2D6EA'), (0.05, '#4F99D7'), (0.3, '#2C79C7'), (0.62, '#2B90C4'), (0.84, '#4BC0C7'), (0.95, '#92DED1'), (1.0, '#C8EFDF')],
        sea_shade='#1F5FA8', foam='#FFFFFF', glint='#FFFFFF',
        sand=[(0.0, '#CDBB90'), (0.07, '#DCCBA0'), (0.16, '#F7EAC4'), (1.0, '#E9D6A4')],
        hill=[(0.0, '#BEE066'), (0.25, '#7ABC49'), (1.0, '#418F45')],
        rock=[(0.0, '#6C6A72'), (0.4, '#A39A8E'), (0.75, '#D8CDB6'), (1.0, '#F4ECD8')],
        meadow=[(0.0, '#B9DE5E'), (0.3, '#6BB043'), (1.0, '#2F7A3B')],
        shade='#2C6B57', shade_amount=0.42,
        tree=HILLS['day']['tree'], trunk='#6A4A30',
        wall=['#FDF8EE', '#C7CEDB'], roof=['#DA563C', '#A7412F'], window='#3B4A5E',
        lamp='#E6F1F6', sail=['#FFFFFF', '#D3DDEA'], hull='#B5493A',
        flowers=HILLS['day']['flowers'],
    ),
    'night': dict(
        sky=[(0.0, '#0A1230'), (0.28, '#13214C'), (0.5, '#223C6C'), (0.578, '#375A83'), (1.0, '#375A83')],
        cloud=HILLS['night']['cloud'], far_cloud=HILLS['night']['far_cloud'],
        sun=(-0.5, -0.78, 0.36), haze='#41648A',
        island=[(0.0, '#2B4A75'), (1.0, '#25426C')],
        sea=[(0.0, '#527DA5'), (0.05, '#244873'), (0.3, '#15305A'), (0.62, '#173D60'), (0.84, '#275A70'), (0.95, '#417E88'), (1.0, '#609C9C')],
        sea_shade='#0E2244', foam='#C6D6EA', glint='#DCE8FF',
        sand=[(0.0, '#3F4F66'), (0.07, '#4C5C72'), (0.16, '#74849A'), (1.0, '#5F6F86')],
        hill=[(0.0, '#377059'), (0.25, '#255447'), (1.0, '#183B3A')],
        rock=[(0.0, '#1B2233'), (0.4, '#333E55'), (0.75, '#56637D'), (1.0, '#8492AC')],
        meadow=HILLS['night']['meadow'],
        shade='#0E2430', shade_amount=0.35,
        tree=HILLS['night']['tree'], trunk='#1D1A1E',
        wall=['#AAB6CA', '#5D6981'], roof=['#6B3B45', '#43293A'], window='#FFD98A',
        lamp='#FFF3C0', sail=['#B6C4DA', '#8090AA'], hull='#4A2F3C',
        flowers=HILLS['night']['flowers'],
    ),
}


def boulders(b, P, items, n):
    """rounded rocks lying on the ground: items = [(x, y, size)], (x, y) = the middle of each one's foot"""
    r = b.rng(300 + n)
    k = b.k
    for x, y, w in sorted(items, key=lambda it: it[1]):
        over(b.img, hexc(P['shade']), np.exp(-(((b.xx - x - w * 0.35) / (w * 1.2)) ** 2 + ((b.yy - y) / (w * 0.22)) ** 2) * 1.4) * 0.5)
        cs = [(x, y - w * 0.28, w * 0.62, 0.0)] + [(x + (r.random() - 0.5) * w * 0.9, y - w * (0.2 + 0.3 * r.random()), w * (0.3 + 0.2 * r.random()), r.random() * w * 0.1) for _ in range(3)]
        h, inside = heap(b, cs)
        tone = bands(np.clip(lit(b, h, P['sun'], 2.5) * 1.15 - 0.12 + (b.noise(n, 70, 3) - 0.5) * 0.25, 0, 1), 4, 0.3)
        over(b.img, ramp(tone, P['rock']), smoothstep(0, 2.0 * k, inside) * smoothstep(y + 1.5, y - 1.5, b.yy))


def lighthouse(b, P, x, y, s):
    """a white lighthouse with a red band: (x, y) = the middle of its foot. Returns where its lamp is"""
    shapes(b, x, y, s, [
        ([(-14, 0), (-9.5, -96), (9.5, -96), (14, 0)], P['wall'][0]),             # the tower, in the light
        ([(3, 0), (2, -96), (9.5, -96), (14, 0)], P['wall'][1]),                  # ... its side in shade
        ([(-11.9, -44), (11.9, -44), (10.9, -66), (-10.9, -66)], P['roof'][0]),   # the red band
        ([(2.6, -44), (11.9, -44), (10.9, -66), (2.3, -66)], P['roof'][1]),
        ([(-13, -96), (13, -96), (13, -101), (-13, -101)], P['trunk']),           # the gallery
        ([(-7, -101), (7, -101), (7, -118), (-7, -118)], P['lamp']),              # the lamp room
        ([(-9.5, -118), (0, -134), (9.5, -118)], P['roof'][1]),                   # its cap
        ([(-4, 0), (-4, -14), (3, -14), (3, 0)], P['roof'][1]),                   # the door
    ])
    return x, y - 109.5 * s


def sailboat(b, P, x, y, s):
    """a small boat under sail, and what the water shows of it: (x, y) = where it sits on the water"""
    flecks(b, [(x + 2 * s, y + (9 + 7 * i) * s, (20 - 3 * i) * s, 1.8 * s, P['sail'][0], 0.5 - 0.09 * i) for i in range(5)])
    shapes(b, x, y, s, [
        ([(-26, -6), (26, -6), (19, 5), (-21, 5)], P['hull']),
        ([(-26, -6), (26, -6), (25, -3), (-25, -3)], P['sail'][0]),       # the pale line along its side
        ([(-1.2, -6), (1.2, -6), (1.2, -76), (-1.2, -76)], P['trunk']),   # the mast
        ([(3, -10), (3, -72), (31, -10)], P['sail'][0]),                  # the mainsail, in the light
        ([(-3, -12), (-3, -60), (-25, -12)], P['sail'][1]),               # the jib, in shade
    ])


def sea(size, when):
    """A bay in summer, seen from the grass above its beach: a towering cloud over the open sea, an island
    far out, a boat under sail, a headland with a lighthouse and its keeper's house, the beach curving
    away to it, flowers in the grass. At night: the moon and its path on the water, the lighthouse's beam."""
    P = SEA[when]
    night = when == 'night'
    b = Board(size, 23)
    k, S = b.k, b.S
    xs = np.arange(S, dtype=np.float32) / k
    HORIZON, MOON = 1180.0, (640.0, 330.0)
    at = lambda line, x: float(line[int(np.clip(x * k, 0, S - 1))])
    # -- the sky and its clouds
    t = b.yy / D + (b.noise(1, 3, 4) - 0.5) * 0.05
    b.img[:] = ramp(t, P['sky'])
    if night:
        stars(b, 1, HORIZON, band=1420.0, slope=-0.3)
        moon_glow(b, *MOON)
    else:
        glow(b, 140, 120, 1200, '#FFF6D8', 0.2)  # the sun is up to the left, out of the picture
    r = b.rng(2)
    far_clouds(b, r, P, HORIZON, ((900, 460, 130), (1340, 320, 100), (560, 340, 100), (150, 300, 90), (1900, 320, 100)))
    if night:
        moon_disc(b, *MOON)
    paint_cloud(b, cumulus(r, 360, HORIZON + 30, 760, 760, lean=-60, levels=7), HORIZON + 30, 760, P, P['sun'], 40)
    paint_cloud(b, cumulus(r, 1660, HORIZON + 30, 580, 440, lean=40, levels=5), HORIZON + 30, 440, P, P['sun'], 50)
    paint_cloud(b, cumulus(r, 1010, HORIZON + 20, 380, 230, lean=10, levels=4), HORIZON + 20, 230, P, P['sun'], 60, strength=0.95)
    over(b.img, hexc(P['haze']), smoothstep(HORIZON - 260, HORIZON + 10, b.yy) * 0.55)
    # -- an island far out
    env = 40 * np.exp(-((xs - 250) / 150) ** 2) + 22 * np.exp(-((xs - 440) / 70) ** 2)
    isle = HORIZON - env * (0.75 + 0.5 * ridge(b, 31, 0.5, 0.5, base=16, octaves=3))
    d = b.yy - isle[None, :]
    over(b.img, ramp(np.clip(d / 44.0, 0, 1), P['island']), smoothstep(0, 2.5, d * k) * (env[None, :] > 1.5))
    # -- the sea: pale at the horizon, deep blue, then green and clear towards the beach
    shore = curve(b, [(0, 1650), (100, 1620), (500, 1494), (900, 1388), (1250, 1324), (1560, 1298), (2048, 1304)], 30)  # the water's edge
    reach = np.maximum(shore - HORIZON, 60.0)  # how far down the picture the water comes
    scale = reach / 470.0                      # ... and so the size of things at the water's edge
    depth = (b.yy - HORIZON) / reach[None, :]
    cloud_shade = smoothstep(0.42, 0.62, b.noise(5, 3, 3))
    sunlit = smoothstep(0.5, 0.75, b.noise(6, 5, 4))
    col = ramp(np.clip(depth + (b.noise(16, 12, 4) - 0.5) * 0.08 * smoothstep(0.1, 0.4, depth), 0, 1), P['sea'])
    col = lerp(col, hexc(P['sea_shade']), (cloud_shade * 0.3 * smoothstep(0.95, 0.5, depth) * smoothstep(0.02, 0.12, depth))[..., None])
    over(b.img, col, smoothstep(0, 2.0, (b.yy - HORIZON) * k))
    if night:  # the moon's light lying on the water
        lying = np.exp(-((b.xx - MOON[0]) / (40 + 200 * np.clip(depth, 0, 1))) ** 2) * smoothstep(0, 0.05, depth) * smoothstep(1.02, 0.9, depth)
        b.img += (lying * 0.2)[..., None] * hexc('#9DB8E8')
    # -- the headland on the right: grass and trees, pale rocks at the water, the lighthouse and its house
    top = curve(b, [(1150, 1244), (1190, 1228), (1260, 1178), (1340, 1120), (1440, 1068), (1560, 1024), (1700, 988), (1850, 958), (1960, 964), (2048, 986)], 14) + ridge(b, 32, 0.0, 4.0, base=24, octaves=3)
    foot = curve(b, [(1150, 1224), (1190, 1227), (1400, 1262), (1560, 1300), (2048, 1310)], 14)
    foot = foot + smoothstep(1540, 1640, xs) * ridge(b, 37, 0.0, 15.0, base=12, octaves=4)  # where it meets the sand its edge wanders
    d = b.yy - top[None, :]
    land = smoothstep(0, 2.5, d * k) * smoothstep(0, 2.5, (foot[None, :] - b.yy) * k)
    tone = np.clip(d / 300.0 + (b.noise(11, 8, 4) - 0.5) * 0.45 - sunlit * 0.2, 0, 1)
    col = lerp(ramp(tone, P['hill']), hexc(P['shade']), (cloud_shade * P['shade_amount'] * 0.8)[..., None])
    col = lerp(col, hexc(P['haze']), (smoothstep(1560, 1200, b.xx) * 0.3)[..., None])  # its far end is hazier
    over(b.img, col, land)
    woods(b, P, top, 33, count=9, lo=14, hi=110, size=(34, 72), span=(1420, 1640))
    woods(b, P, top, 34, count=8, lo=20, hi=190, size=(40, 88), span=(1850, 2048))
    rough = ridge(b, 35, 0.5, 0.5, base=40, octaves=3)
    high = (10 + 40 * rough) * smoothstep(1185, 1290, xs) * smoothstep(1650, 1560, xs)  # how high the rocks stand at the water
    tt = np.linspace(0, 1, 200)  # a path from the house down to the beach
    px = np.interp(tt, [0, 0.3, 0.62, 1], [1790, 1690, 1745, 1640]) + np.sin(tt * 9) * 8
    py = np.interp(tt, [0, 1], [at(top, 1790) + 34, 1300])
    over(b.img, lerp(hexc(P['sand'][2][1]), hexc(P['shade']), (cloud_shade * P['shade_amount'] * 0.6)[..., None]), band(b, px, py, lerp(4.0, 12.0, tt)) * 0.9)
    woods(b, P, foot - high, 36, count=14, lo=-10, hi=4, size=(18, 36), span=(1250, 1570))
    lamp = lighthouse(b, P, 1716, at(top, 1716) + 8, 1.3)
    house(b, P, 1806, at(top, 1806) + 18, 0.62, night)
    dr = b.yy - (foot - high)[None, :]
    rock = smoothstep(0, 2.0, dr * k) * smoothstep(0, 2.5, (foot[None, :] - b.yy) * k) * (high[None, :] > 1)
    tone = np.clip(0.92 - 0.75 * dr / np.maximum(high[None, :], 1) + (b.noise(12, 40, 3) - 0.5) * 0.7, 0, 1)
    over(b.img, ramp(bands(tone, 4, 0.3), P['rock']), rock)
    over(b.img, hexc(P['foam']), smoothstep(5.0, 1.0, np.abs(b.yy - foot[None, :] - 1.5)) * smoothstep(1175, 1200, b.xx) * smoothstep(1575, 1545, b.xx) * (0.55 + 0.45 * smoothstep(0.35, 0.6, b.noise(13, 60, 3))))
    # -- the beach: wet at the water's edge, then pale and dry
    front = ridge(b, 5, 1660, 26, base=3, tilt=-300)  # the top of the grass we stand in: higher on the right
    edge = np.where(xs < 1560, shore, foot - 4)
    d = b.yy - edge[None, :]
    tone = np.clip(d / np.maximum(front - edge, 40.0)[None, :], 0, 1)
    tone = np.maximum(tone, 0.16 * smoothstep(1540, 1600, b.xx))  # no wet edge where the land, not the sea, is behind it
    col = ramp(tone, P['sand']) * (1 + (b.noise(14, 90, 3)[..., None] - 0.5) * 0.06)
    wind = smoothstep(0.55, 0.9, np.sin(tone * 46 + b.noise(24, 7, 4) * 9)) * smoothstep(0.2, 0.4, tone)  # the lines the wind leaves in dry sand
    col *= 1.0 - (wind * 0.07)[..., None]
    col = lerp(col, hexc(P['shade']), (cloud_shade * P['shade_amount'] * 0.3)[..., None])
    over(b.img, col, smoothstep(0, 2.0, d * k))
    # ... the waves running up it: foam at the water's edge, two broken lines of it farther out
    dd = (b.yy - shore[None, :]) / scale[None, :] + (b.noise(17, 36, 4) - 0.5) * 16
    here = smoothstep(1580, 1540, b.xx)
    foam = smoothstep(-12, -4, dd) * smoothstep(9, 2, dd)
    lines = (smoothstep(-52, -47, dd) * smoothstep(-40, -45, dd) * smoothstep(0.4, 0.58, b.noise(18, 26, 3)) * 0.85
             + smoothstep(-104, -99, dd) * smoothstep(-90, -95, dd) * smoothstep(0.48, 0.64, b.noise(19, 26, 3)) * 0.6)
    over(b.img, hexc(P['sea'][-1][1]), smoothstep(-4, 2, dd) * smoothstep(30, 6, dd) * 0.35 * here)
    over(b.img, hexc(P['foam']), np.clip(foam + lines, 0, 1) * here)
    boulders(b, P, [(1846, 1420, 44), (1898, 1432, 30), (1700, 1380, 22), (1320, 1352, 14), (1345, 1356, 9), (236, 1742, 30), (286, 1752, 18)], 20)
    # -- the grass in front
    d = b.yy - front[None, :]
    tone = np.clip(d / 260.0 + (b.noise(15, 10, 4) - 0.5) * 0.5 - sunlit * 0.15, 0, 1)
    col = lerp(ramp(tone, P['meadow']), hexc(P['shade']), (cloud_shade * P['shade_amount'] * 0.45)[..., None])
    over(b.img, col, smoothstep(0, 3, d * k))
    # -- the whole picture in flat dabs of paint, then the brushwork on top
    b.img[:] = kuwahara(np.clip(b.img, 0, 1), max(1, int(round(2.5 * k))))
    base = b.img.copy()
    # ... on the water: short dark and light strokes, longer towards us, and the glitter of the light
    r = b.rng(4)
    on_land = lambda x, y: x > 1170 and y < at(foot, x) + 5
    items = []
    for _ in range(5200):
        x, tt = r.random() * D, r.random() ** 0.75
        y = HORIZON + 4 + tt * (at(shore, x) - HORIZON - 18 * at(scale, x))
        if on_land(x, y):
            continue
        c0 = base[min(int(y * k), S - 1), min(int(x * k), S - 1)]
        rx = (5 + 46 * tt) * (0.4 + 0.9 * r.random())
        items.append((x, y, rx, max(1.0, rx * 0.075), c0 * 0.86 if r.random() < 0.6 else lerp(c0, np.float32(1.0), 0.22), 0.7))
    flecks(b, items)
    items = []
    for _ in range(2300 if night else 1100):
        tt = r.random() ** 1.25
        x = MOON[0] + r.normal() * (16 + 120 * tt) if night else 600 + r.normal() * 360
        if not 0 <= x < D:
            continue
        y = HORIZON + 3 + tt * (at(shore, x) - HORIZON - 30 * at(scale, x))
        if on_land(x, y):
            continue
        rx = (1.4 + 7.5 * tt) * (0.5 + r.random())
        items.append((x, y, rx, max(0.9, rx * 0.2), P['glint'], (0.95 - 0.45 * tt) * (0.6 + 0.4 * r.random())))
    flecks(b, items, shine=True)
    sailboat(b, P, 372, 1298, 1.25)
    # ... on the sand: pebbles and shells, tufts of grass below the bluff
    items = []
    for _ in range(420):
        x = r.random() * D
        y0, y1 = at(edge, x) + 16 * at(scale, x), at(front, x) - 4
        if y1 - y0 < 20:
            continue
        v = r.random()
        y, sz = y0 + v * (y1 - y0), (1.6 + 3.6 * v) * (0.6 + 0.8 * r.random())
        items.append((x, y + sz * 0.5, sz * 1.25, sz * 0.5, P['sand'][0][1], 0.55))  # its shadow
        items.append((x, y, sz, sz * 0.62, P['rock'][int(r.random() * 3) + 1][1] if r.random() < 0.6 else P['foam'], 1.0))
    flecks(b, items)
    tufts = [(x, at(front, x) - 8 - r.random() ** 1.6 * 150) for x in r.random(40) * D]
    tufts = [(x, y) for x, y in tufts if y > at(edge, x) + 40] + [(x, at(foot, x) + 4 + r.random() * 10) for x in 1585 + r.random(11) * 460]  # ... and along the foot of the headland

    def on_tufts(rr, count):
        i = rr.integers(0, len(tufts), count)
        centre = np.array(tufts, np.float32)[i]
        return centre[:, 0] + rr.normal(size=count) * 13, centre[:, 1] + rr.normal(size=count) * 3

    grass = np.broadcast_to(hexc(P['meadow'][1][1]), (S, S, 3))
    strokes(b, 26 * len(tufts), on_tufts, grass, (22, 52), (2.4, 4.4), lean=0.55, n=6, jitter=0.12, tint=(P['meadow'][0][1], 0.7), blade=True)
    # ... and the grass, blade by blade, with its flowers
    brushwork(b, P, front, base, night, area=1.5, grow=(1600.0, 2048.0, 0.35, 1.5), drifts=90, fireflies=0)
    if night:  # the lighthouse's lamp and its beam, out over the bay; a lantern on the boat
        dx, dy = b.xx - lamp[0], b.yy - lamp[1]
        ca, sa = math.cos(math.radians(188)), math.sin(math.radians(188))
        along, across = dx * ca + dy * sa, -dx * sa + dy * ca
        beam = smoothstep(0, 30, along) * np.exp(-(across / (5 + along * 0.06)) ** 2) * np.exp(-along / 900.0) * 0.34
        b.img += beam[..., None] * hexc('#FFEDB8')
        glow(b, lamp[0], lamp[1], 70, '#FFE9A8', 0.55)
        glow(b, lamp[0], lamp[1], 16, '#FFFBE0', 0.9)
        glow(b, 372 - 14, 1298 - 16, 26, '#FFC870', 0.6)
    # -- the grain of the paper
    b.img += (b.rng(9).random((S, S, 1)).astype(np.float32) - 0.5) * 0.02
    return np.clip(b.img, 0, 1)


FOREST = {
    'day': dict(
        air=[(0.0, '#F6FAD2'), (0.28, '#CDE89A'), (0.55, '#86C46A'), (0.8, '#4A9450'), (1.0, '#2B6E42')],
        far_leaf=[(0.0, '#5FA85C'), (1.0, '#A7D97C')],
        bark=[(0.0, '#1B1A16'), (0.35, '#33291F'), (0.65, '#55432F'), (0.85, '#7E6A48'), (1.0, '#DDD08C')],
        moss='#4F8A38', haze='#CBE6A0', shaft='#FFF7C8', shaft_amount=0.3,
        floor=[(0.0, '#E4F29A'), (0.18, '#A4D468'), (0.5, '#4E9A44'), (1.0, '#1F5A30')],
        spot='#F1F7A6', spot_amount=0.5, path=['#E9DDA6', '#B9A870'],
        leaf=[(0.0, '#143D26'), (0.3, '#1F5A30'), (0.55, '#3B8A3C'), (0.78, '#7CC14A'), (1.0, '#D6EE7A')],
        tree=[(0.0, '#143D26'), (0.35, '#236236'), (0.62, '#3F9140'), (0.85, '#84C74E'), (1.0, '#D0EA78')], trunk='#3A2A1E',
        meadow=[(0.0, '#93C650'), (0.3, '#3F8A3C'), (1.0, '#184A2C')], shade='#12382A', sun=(-0.25, -0.8, 0.5),
        flowers=[('#FFFFFF', '#F5C542'), ('#CFE0FF', '#F7E38A'), ('#FBE25A', '#E99A2B'), ('#F8B4D0', '#F6D35A')],
        mote='#FFFBD8',
    ),
    'night': dict(
        air=[(0.0, '#86AAC6'), (0.28, '#507E9E'), (0.55, '#2A5672'), (0.8, '#15384E'), (1.0, '#0B2231')],
        far_leaf=[(0.0, '#1E455C'), (1.0, '#3D6C88')],
        bark=[(0.0, '#070C14'), (0.35, '#101A26'), (0.65, '#1D2C3C'), (0.85, '#324A5E'), (1.0, '#5F86A2')],
        moss='#1F4A44', haze='#5A86A6', shaft='#CFE4FF', shaft_amount=0.2,
        floor=[(0.0, '#6C9AB4'), (0.18, '#366580'), (0.5, '#19424E'), (1.0, '#0A2428')],
        spot='#8FB8D2', spot_amount=0.3, path=['#5F7C94', '#3A5064'],
        leaf=[(0.0, '#06141C'), (0.3, '#0C2430'), (0.55, '#163C48'), (0.78, '#2A5866'), (1.0, '#5E94A6')],
        tree=[(0.0, '#06141C'), (0.35, '#0E2A34'), (0.62, '#1A4450'), (0.85, '#2C5E66'), (1.0, '#5C929A')], trunk='#0A1018',
        meadow=[(0.0, '#3F7A78'), (0.3, '#1C4A4C'), (1.0, '#0A2428')], shade='#061018', sun=(-0.25, -0.8, 0.5),
        flowers=[('#C9D6EA', '#C9B46A'), ('#8FA6D2', '#A9A57A'), ('#B9B878', '#9A8440'), ('#A98BB0', '#B9A86A')],
        mote='#E0F0FF',
    ),
}


def within(b, mask, top=0.0, bottom=D):
    """for strokes(): points where the mask is set, between two heights of the board"""
    def where(rr, count):
        x, y = rr.random(count * 10) * D, top + rr.random(count * 10) * (bottom - top)
        keep = mask[np.clip((y * b.k).astype(int), 0, b.S - 1), np.clip((x * b.k).astype(int), 0, b.S - 1)] > 0.9
        x, y = x[keep], y[keep]
        pick = rr.integers(0, len(x), count)
        return x[pick], y[pick]
    return where


def trunk(b, x0, y0, w, lean, r):
    """one tree trunk standing at (x0, y0), w wide, leaning by `lean` (x for each y): the rows and columns of
    the board it lies in, its mask there, how far across it each point is (-1..1), how high above its foot"""
    S, k = b.S, b.k
    reach = abs(lean) * (y0 + 100) + w * 1.3
    rows = slice(0, min(S, int((y0 + w * 0.3) * k) + 2))
    cols = slice(max(0, int((x0 - reach) * k)), min(S, int((x0 + reach) * k) + 2))
    yy, xx = b.yy[rows, cols], b.xx[rows, cols]
    h = y0 - yy
    centre = x0 + lean * h + np.sin(h / (7.0 * w) + r.random() * 6.0) * w * 0.08
    half = 0.5 * w * (1.0 + 0.9 * np.exp(-np.maximum(h, 0) / (0.7 * w))) * (1.0 - 0.14 * np.clip(h / 1500.0, 0, 1))  # spreading at the foot, thinner higher up
    uu = (xx - centre) / half
    m = smoothstep(1.0, 1.0 - 2.5 / (half * k), np.abs(uu)) * smoothstep(1.5, -1.5, (yy - (y0 + 0.2 * w * (1 - np.clip(uu, -1, 1) ** 2))) * k)
    return rows, cols, m, uu, h


def bark(b, P, where, w, side, n, fade, moss=0.0):
    """paints a trunk (where = what trunk() gave): side = +1 if the light is to its right, -1 to its left;
    fade = how far it is lost in the air; moss = how green its foot is"""
    S, k = b.S, b.k
    rows, cols, m, uu, h = where
    iy = ((np.arange(rows.stop) * 0.13).astype(np.int64) % S)[:, None]
    ix = ((uu * 0.5 + 0.5) * w * k * 1.4 + n * 37).astype(np.int64) % S
    tone = np.clip(0.32 + 0.2 * (uu * side) + (b.noise(60, 96, 3)[iy, ix] - 0.5) * 0.4 + 0.5 * smoothstep(0.7, 0.98, uu * side), 0, 1)  # the light catches its edge
    col = ramp(tone, P['bark'])
    if moss:
        green = smoothstep(0.4, 0.75, b.noise(61, 60, 4)[rows, cols]) * smoothstep(3.2 * w, 0.0, h) * moss
        col = lerp(col, hexc(P['moss']) * (0.5 + 0.7 * tone)[..., None], green[..., None])
    col = lerp(col, hexc(P['haze']), fade)
    region = b.img[rows, cols]
    region *= 1.0 - m[..., None]
    region += col * m[..., None]


def bush(b, P, x, y, w, n):
    """a round bush: (x, y) = the middle of its foot, w wide. Gives back where it stands (a mask)"""
    r = b.rng(400 + n)
    k = b.k
    over(b.img, hexc(P['shade']), np.exp(-(((b.xx - x) / (w * 0.7)) ** 2 + ((b.yy - y) / (w * 0.16)) ** 2) * 1.4) * 0.5)
    cs = [(x + (r.random() - 0.5) * w, y - w * (0.18 + r.random() * 0.42), w * (0.2 + r.random() * 0.16), r.random() * w * 0.1) for _ in range(11)]
    h, inside = heap(b, cs)
    tone = np.clip(lit(b, h, P['sun'], 8.0) * 0.5 + lit(b, h, P['sun'], 2.5) * 0.45 + (b.noise(n, 64, 4) - 0.5) * 0.35, 0, 1)
    m = smoothstep(0, 2.5 * k, inside + (b.noise(n + 1, 96, 3) - 0.5) * 9 * k) * smoothstep(y + 2, y - 2, b.yy)
    over(b.img, ramp(smoothstep(0.2, 1.05, tone) * 0.9, P['tree']), m)
    return m


def forest(size, when):
    """A clearing in old woods: light falling through the leaves in shafts, a path leading in between the
    trunks, two great trees at the sides, bushes, grass and flowers in front. At night: moonlight in
    the mist, fireflies."""
    P = FOREST[when]
    night = when == 'night'
    b = Board(size, 47)
    k, S = b.k, b.S
    LIGHT = (860.0, 520.0)  # where the light comes through, far in
    side = lambda x: 1.0 if x < LIGHT[0] else -1.0
    # -- the air between the trees: brightest where the light comes through; leaves far off, half lost in it
    dist = np.sqrt(((b.xx - LIGHT[0]) / 1.15) ** 2 + (b.yy - LIGHT[1]) ** 2) / 1500.0
    b.img[:] = ramp(np.clip(dist + (b.noise(1, 4, 4) - 0.5) * 0.16, 0, 1), P['air'])
    over(b.img, ramp(b.noise(3, 20, 3), P['far_leaf']), smoothstep(0.46, 0.6, b.noise(2, 10, 5)) * smoothstep(1250, 500, b.yy) * 0.45)
    r = b.rng(1)
    for i in range(26):  # thin trunks far in
        x0, y0, w = r.random() * D, 1425 + r.random() * 25, 12 + r.random() * 18
        bark(b, P, trunk(b, x0, y0, w, (r.random() - 0.5) * 0.05, r), w, side(x0), i, 0.62)
    # -- the light, in shafts through the leaves
    sx, sy = 700.0, -260.0
    shafts = np.zeros((S, S), np.float32)
    for i in range(9):
        th = math.atan2(380 + i * 160 + r.normal() * 30 - sx, 1500.0 - sy)
        along = (b.xx - sx) * math.sin(th) + (b.yy - sy) * math.cos(th)
        across = (b.xx - sx) * math.cos(th) - (b.yy - sy) * math.sin(th)
        shafts += np.exp(-(across / (14 + r.random() * 34 + along * 0.02)) ** 2) * smoothstep(350, 800, along) * smoothstep(1950, 1500, along) * (0.25 + 0.75 * r.random())
    shafts = np.clip(shafts, 0, 1.2)
    b.img += (shafts * P['shaft_amount'])[..., None] * hexc(P['shaft'])
    # -- the floor of the wood: bright far in, where the light falls, darker towards us; the path
    ground = ridge(b, 2, 1420, 16, base=4)
    d = b.yy - ground[None, :]
    v = np.clip(d / (D - 1420.0), 0, 1)
    over(b.img, ramp(np.clip(v ** 0.8 + (b.noise(10, 8, 4) - 0.5) * 0.25, 0, 1), P['floor']), smoothstep(0, 6, d * k))
    tt = np.linspace(0, 1, 300)
    wx, wy, wh = lerp(930.0, 1010.0, tt) + np.sin(tt * math.pi * 1.7) * 120 * (1 - tt), lerp(2080.0, 1428.0, tt ** 0.6), lerp(170.0, 9.0, tt ** 0.55)
    way = band(b, wx, wy, wh)
    over(b.img, lerp(hexc(P['path'][0]), hexc(P['path'][1]), (b.noise(7, 20, 4) * 0.9)[..., None]), way * 0.92)
    b.img += (shafts * P['shaft_amount'] * 0.4 * smoothstep(0, 6, d * k))[..., None] * hexc(P['shaft'])
    # ... the shadows of the nearer trunks, coming towards us, and the light that falls between the leaves
    mids = sorted([(250, 1470, 60, 0.02), (430, 1530, 84, -0.015), (610, 1455, 46, 0.03), (1330, 1462, 50, -0.02), (1490, 1540, 90, 0.012),
                   (1660, 1476, 58, -0.03), (1800, 1500, 70, 0.02), (90, 1500, 70, -0.01)], key=lambda it: it[1])
    big = Image.new('L', (S * 2, S * 2), 0)
    draw = ImageDraw.Draw(big)
    for x0, y0, w, lean in mids:
        xb = x0 + (x0 - LIGHT[0]) * (2060.0 - y0) / (y0 - 900.0)
        draw.polygon([((x0 - w * 0.6) * k * 2, y0 * k * 2), ((x0 + w * 0.6) * k * 2, y0 * k * 2), ((xb + w * 2.2) * k * 2, 2060 * k * 2), ((xb - w * 2.2) * k * 2, 2060 * k * 2)], fill=255)
    over(b.img, hexc(P['shade']), blur(np.asarray(big.resize((S, S), Image.BOX), np.float32) / 255.0, 5 * k) * 0.36)
    z = 1.0 / (0.1 + v)  # how far away each point of the floor is
    dapple = b.noise(11, 14, 3)[(z * 150 * k).astype(np.int64) % S, ((b.xx - 1024.0) * z * 0.22 * k + S / 2).astype(np.int64) % S]
    over(b.img, hexc(P['spot']), smoothstep(0.56, 0.7, dapple) * smoothstep(0, 10, d * k) * smoothstep(1.0, 0.2, v) * P['spot_amount'])
    # -- the nearer trunks, mossy at the foot; bushes; the two great trees at the sides
    def stand(items, n, fade, moss, length, width, count):
        wood = np.zeros((S, S), np.float32)
        for i, (x0, y0, w, lean) in enumerate(items):
            at = trunk(b, x0, y0, w, lean, r)
            bark(b, P, at, w, side(x0), n + i, fade(y0), moss=moss)
            np.maximum(wood[at[0], at[1]], at[2], out=wood[at[0], at[1]])
        now = b.img.copy()  # the furrows of the bark: long dark strokes, a few light ones, kept on the wood
        strokes(b, count, within(b, wood), now, length, width, lean=0.05, n=n, jitter=0.06, tint=(P['bark'][0][1], 0.75), glint=False)
        strokes(b, count // 3, within(b, wood), now, length, width, lean=0.05, n=n + 1, jitter=0.06, tint=(P['bark'][3][1], 0.5), glint=False)
        b.img[:] = now + (b.img - now) * wood[..., None]
        return wood

    upright = stand(mids, 30, lambda y0: 0.3 - 0.25 * (y0 - 1455) / 90.0, 0.35, (40, 120), (3.0, 6.0), 2400)  # what stands on the floor of the wood
    for i, (x, y, w) in enumerate(((330, 1640, 150), (560, 1600, 110), (1560, 1610, 120), (1740, 1660, 170), (1420, 1575, 80))):
        upright = np.maximum(upright, bush(b, P, x, y, w, 70 + 2 * i))
    upright = np.maximum(upright, stand(((120, 1930, 330, 0.03), (1950, 1985, 380, -0.035)), 50, lambda y0: 0.0, 0.5, (90, 300), (5.0, 11.0), 2600))
    for i, (x, y, w) in enumerate(((330, 1880, 230), (1700, 1930, 260), (30, 1990, 200))):
        upright = np.maximum(upright, bush(b, P, x, y, w, 90 + 2 * i))
    # -- the leaves overhead: thickest at the sides, bright where the light comes through them
    cs = [(150, 250, 250, 0), (1900, 230, 270, 0), (420, 120, 190, 20), (1640, 110, 200, 20)]
    for _ in range(170):
        x = r.random() * D
        out = abs(x - 1024) / 1024
        cs.append((x, -60 + r.random() ** 1.3 * (230 + 380 * out ** 1.5), 44 + r.random() * 84, r.random() * 40))
    h, inside = heap(b, cs)
    tone = np.clip(lit(b, h, P['sun'], 9.0) * 0.5 + lit(b, h, P['sun'], 2.5) * 0.4 + (b.noise(4, 64, 4) - 0.5) * 0.4, 0, 1)
    crown = smoothstep(0, 2.5 * k, inside + (b.noise(5, 96, 3) - 0.5) * 9 * k)
    rim = crown * smoothstep(0.95, 0.7, blur(crown, 30 * k))  # along the outline of the whole mass of leaves
    deep = smoothstep(18 * k, 0, inside) * (1 - rim)  # between two heaps of leaves
    tone = tone * (0.6 + 0.55 * smoothstep(1.0, 0.15, dist)) + 0.3 * rim * smoothstep(0.9, 0.3, dist) - 0.2 * deep  # in shade at the corners; its edge lets the light through
    over(b.img, ramp(smoothstep(0.1, 0.95, tone), P['leaf']), crown)
    # -- the grass in front (it parts for the path)
    front = ridge(b, 5, 1850, 44, base=3) + 170 * np.exp(-((np.arange(S, dtype=np.float32) / k - 945) / 250) ** 2)
    d = b.yy - front[None, :]
    over(b.img, ramp(np.clip(d / 220.0 + (b.noise(15, 10, 4) - 0.5) * 0.5, 0, 1), P['meadow']), smoothstep(0, 3, d * k))
    # -- the whole picture in flat dabs of paint, then the brushwork on top: leaves, grass, flowers
    b.img[:] = kuwahara(np.clip(b.img, 0, 1), max(1, int(round(2.5 * k))))
    base = b.img.copy()

    strokes(b, 3200, within(b, crown, 0, 760), base, (14, 26), (8.0, 13.0), lean=math.pi, n=11, jitter=0.1, tint=(P['leaf'][1][1], 0.5), leaf=True, glint=False)
    strokes(b, 2200, within(b, rim, 0, 760), base, (14, 28), (8.0, 13.0), lean=math.pi, n=12, jitter=0.1, tint=(P['leaf'][3][1], 0.7), leaf=True, glint=False)  # one by one along its edge
    floor = smoothstep(8, 30, b.yy - ground[None, :]) * (1 - way) * (1 - upright) * smoothstep(0, -12, b.yy - front[None, :])  # tufts in the floor of the wood, larger towards us
    strokes(b, 7000, within(b, floor, 1420, 2048), base, (10, 26), (2.2, 4.4), lean=0.4, n=13, jitter=0.06, tint=(P['floor'][3][1], 0.45), grow=(1430.0, 1900.0, 0.4, 1.5), blade=True, glint=False)
    strokes(b, 3000, within(b, floor, 1420, 2048), base, (10, 26), (2.2, 4.4), lean=0.4, n=14, jitter=0.06, tint=(P['floor'][1][1], 0.5), grow=(1430.0, 1900.0, 0.4, 1.5), blade=True, glint=False)

    def beside(rr, count):  # just off the path, along both its edges: the grass leans over it
        i = rr.integers(0, len(tt), count * 6)
        x = wx[i] + np.where(rr.random(count * 6) < 0.5, -1.0, 1.0) * (wh[i] + rr.random(count * 6) * 14)
        y = wy[i]
        col, row = np.clip((x * k).astype(int), 0, S - 1), np.clip((y * k).astype(int), 0, S - 1)
        keep = (way[row, col] < 0.15) & (y < front[col] - 6) & (y > ground[col] + 10)
        x, y = x[keep], y[keep]
        pick = rr.integers(0, len(x), count)
        return x[pick], y[pick]

    strokes(b, 1800, beside, base, (12, 30), (2.4, 4.6), lean=0.8, n=15, jitter=0.06, tint=(P['floor'][3][1], 0.4), grow=(1430.0, 1900.0, 0.4, 1.5), blade=True, glint=False)
    brushwork(b, P, front, base, night, area=1.1, grow=(1840.0, 2048.0, 0.4, 1.5), drifts=80, fireflies=0)
    r = b.rng(8)
    if night:  # fireflies between the trees
        for _ in range(150):
            x, y = r.random() * D, 760 + r.random() ** 0.8 * 1250
            sz = (0.45 + r.random() * 0.8) * (0.5 + 0.6 * (y - 760) / 1250)
            glow(b, x, y, 26 * sz, '#C8E86A', 0.16)
            glow(b, x, y, 7 * sz, '#F4FFB0', 0.75)
    else:  # dust in the shafts of light
        for _ in range(260):
            x, y = r.random() * D, 420 + r.random() * 1150
            if shafts[min(int(y * k), S - 1), min(int(x * k), S - 1)] > 0.25:
                glow(b, x, y, 3 + r.random() * 4, P['mote'], 0.5)
    # -- the grain of the paper
    b.img += (b.rng(9).random((S, S, 1)).astype(np.float32) - 0.5) * 0.02
    return np.clip(b.img, 0, 1)


SCENES = {'hills': hills, 'lanterns': lanterns, 'sea': sea, 'forest': forest}


def main():
    args = sys.argv[1:]

    def opt(name, default):
        if name in args:
            i = args.index(name)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default

    out = os.path.abspath(opt('--out', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'themes')))
    size = int(opt('--size', '2048'))
    only = opt('--only', None)
    os.makedirs(out, exist_ok=True)
    for name in (args or list(SCENES)):
        for when in ('day', 'night'):
            if only and only != when:
                continue
            img = Image.fromarray((SCENES[name](size, when) * 255 + 0.5).astype(np.uint8), 'RGB')
            for quality in (84, 82, 80, 78, 76):  # a busy picture is packed a little harder: none is over 620 KB
                img.save(os.path.join(out, f'{name}_{when}.jpg'), quality=quality, optimize=True, progressive=True)
                if os.path.getsize(os.path.join(out, f'{name}_{when}.jpg')) <= 620 * 1024:
                    break
            img.resize((240, 240), Image.LANCZOS).save(os.path.join(out, f'{name}_{when}_s.jpg'), quality=82, optimize=True)
            print(f'{name}_{when}.jpg', os.path.getsize(os.path.join(out, f'{name}_{when}.jpg')), 'bytes')


if __name__ == '__main__':
    main()
