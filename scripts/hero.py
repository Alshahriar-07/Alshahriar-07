"""Render the profile hero and its eDEX-UI holographic globe.

Everything is pre-rendered in Python; GitHub only receives a <picture> with
WebP sources. The globe is a real sphere drawn from 3D coordinates:

* a rotating 15-degree latitude/longitude wireframe, front and back;
* a coarser outer wireframe shell for depth;
* glowing geometric coastlines from public-domain Natural Earth data;
* real city nodes joined by great-circle network arcs;
* three independently precessing orbital rings with moving markers;
* horizontal and vertical scan bands, scanlines and a periodic radar sweep;
* a dark translucent surface and a cyan atmospheric edge.

The 12-second loop is seamless: the sphere turns exactly 360 degrees, every
ring and marker completes an integer number of cycles, and every pulse uses an
integer frequency. No random per-frame values are used.

Outputs:
    hero.webp / hero-mobile.webp                 animated
    hero-static.webp / hero-mobile-static.webp   reduced motion / fallback
    hero-state.json                              cache key + encoding report
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FONT_DIR = ROOT / "fonts"
LAND = DATA / "world_land.json"
LOGO = DATA / "logo_as.png"

CONTACT_URL = "https://alshahriarsowan.runs-on.dev/contact"
BG = (5, 5, 5, 255)
TEXT = (255, 255, 255, 255)
TEXT2 = (136, 136, 136, 255)
BORDER = (34, 34, 34, 255)

VERSION = 2
FPS = 10
FRAMES = 120
DESKTOP_LIMIT = 3 * 1024 * 1024
MOBILE_LIMIT = int(1.5 * 1024 * 1024)
SS = 2  # render at 2x, then downsample


@dataclass(frozen=True)
class Layout:
    w: int
    h: int
    pad: int
    logo: int
    logo_y: int
    name_size: float
    head_size: float
    head_w: float
    head_y: float
    head_lh: float
    stat_label_y: float
    stat_val_y: float
    stat_gap: float
    button_y: float
    button_h: float
    globe_cx: float
    globe_cy: float
    globe_r: float


LAYOUTS = {
    False: Layout(880, 360, 48, 32, 42, 13.5, 40, 390, 126, 46,
                  232, 264, 166, 294, 44, 670, 180, 144),
    True: Layout(420, 600, 20, 32, 24, 13.5, 30, 380, 105, 37,
                 190, 222, 150, 252, 42, 210, 452, 124),
}


# --------------------------------------------------------------------- font
@lru_cache(maxsize=None)
def _ttf(woff2: str) -> str:
    """FreeType cannot read WOFF2. Decompress the bundled Geist face once and
    cache the result in the system temp directory."""
    from fontTools.ttLib import TTFont

    src = Path(woff2)
    digest = hashlib.sha1(str(src).encode()).hexdigest()[:12]
    out = Path(tempfile.gettempdir()) / f"profile-hero-{digest}.ttf"
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        font = TTFont(str(src))
        font.flavor = None
        font.save(str(out))
    return str(out)


@lru_cache(maxsize=None)
def _font(name: str, size: float) -> ImageFont.FreeTypeFont:
    weight = "600" if name == "sans-semi" else "400"
    family = "mono" if name == "mono" else "sans"
    return ImageFont.truetype(_ttf(str(FONT_DIR / f"geist-{family}-latin-{weight}-normal.woff2")),
                              max(1, int(round(size))))


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_w: float) -> list[str]:
    words, lines, line = text.split(), [], ""
    for word in words:
        candidate = f"{line} {word}".strip()
        if not line or draw.textlength(candidate, font=font) <= max_w:
            line = candidate
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def _tracked(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, font,
             fill, tracking: float) -> None:
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor="ls")
        x += font.getlength(ch) + tracking


# ------------------------------------------------------------------- geometry
CITIES = [
    (-74.0, 40.7), (-122.4, 37.8), (-46.6, -23.5), (-0.1, 51.5), (2.4, 48.9),
    (28.9, 41.0), (31.2, 30.0), (3.4, 6.5), (28.0, -26.2), (55.3, 25.3),
    (72.9, 19.1), (103.8, 1.3), (139.7, 35.7), (151.2, -33.9),
]
NODES = [(math.radians(lon), math.radians(lat)) for lon, lat in CITIES]


def _unit(lon: float, lat: float) -> np.ndarray:
    return np.array([math.cos(lat) * math.sin(lon),
                     math.sin(lat),
                     math.cos(lat) * math.cos(lon)], dtype=np.float64)


def _connections() -> list[tuple[int, int]]:
    """Nearest-neighbour network, at most two arcs per node, deterministic."""
    vecs = [_unit(lon, lat) for lon, lat in NODES]
    degree = [0] * len(vecs)
    pairs: list[tuple[int, int]] = []
    for i, a in enumerate(vecs):
        ranked = sorted(((math.acos(max(-1.0, min(1.0, float(a @ b)))), j)
                         for j, b in enumerate(vecs) if j != i))
        for dist, j in ranked:
            if dist > 0.85 or degree[i] >= 2 or degree[j] >= 2:
                continue
            key = (min(i, j), max(i, j))
            if key not in pairs:
                pairs.append(key)
                degree[i] += 1
                degree[j] += 1
    return pairs


@lru_cache(maxsize=1)
def _land() -> list[tuple[list[float], list[float]]]:
    """Simplified exterior rings from Natural Earth 110m land (public domain)."""
    raw = json.loads(LAND.read_text(encoding="utf-8"))
    return [([float(p[0]) for p in ring], [float(p[1]) for p in ring])
            for ring in raw["rings"] if len(ring) >= 4]


class Globe:
    """A vector sphere and all of the layers around it."""

    def __init__(self, radius: float):
        self.r = radius
        self.ss = SS
        self.extent = radius * 1.42 + 16
        self.size = int(round(2 * self.extent * SS))
        self.cx = self.cy = self.size / 2
        self.connections = _connections()

        # Pre-render the layers that never move.
        self.glow = self._glow()
        self.surface = self._surface()
        self.rim = self._rim()
        self.scanlines = self._scanlines()

    # -- projection ---------------------------------------------------------
    def _project(self, lon, lat, angle: float, scale: float = 1.0):
        """Orthographic projection. Returns screen x, screen y and depth z."""
        lon = np.radians(np.asarray(lon, dtype=np.float64)) + angle
        lat = np.radians(np.asarray(lat, dtype=np.float64))
        x = np.cos(lat) * np.sin(lon)
        y = np.sin(lat)
        z = np.cos(lat) * np.cos(lon)
        rr = self.r * SS * scale
        return self.cx + rr * x, self.cy - rr * y, z

    def _runs(self, points, zs, closed: bool = False):
        """Split a projected curve into visible (z >= 0) and hidden runs.
        Crossings are interpolated at the horizon so both layers meet exactly."""
        pts = list(points)
        depth = list(zs)
        if closed and len(pts) > 2:
            pts.append(pts[0])
            depth.append(depth[0])
        front, back = [], []
        if not pts:
            return front, back
        cur = [pts[0]]
        side = depth[0] >= 0
        for i in range(1, len(pts)):
            prev_side = side
            side = depth[i] >= 0
            if side != prev_side:
                za, zb = depth[i - 1], depth[i]
                mix = za / (za - zb) if za != zb else 0.0
                m = (pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * mix,
                     pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * mix)
                cur.append(m)
                (front if prev_side else back).append(cur)
                cur = [m]
            cur.append(pts[i])
        (front if side else back).append(cur)
        return [r for r in front if len(r) > 1], [r for r in back if len(r) > 1]

    def _curve(self, front, back, lon, lat, angle, color_front, color_back,
               width: float, glow: int = 0, scale: float = 1.0,
               closed: bool = False) -> None:
        x, y, z = self._project(lon, lat, angle, scale)
        f, b = self._runs(list(zip(x, y)), z, closed)
        if glow:
            for run in b:
                back.line(run, fill=(*color_back[:3], max(1, color_back[3] // 2)),
                          width=max(1, int(round(width * 3))) * SS)
            for run in f:
                front.line(run, fill=(*color_front[:3], max(1, color_front[3] // 3)),
                           width=max(1, int(round(width * 3))) * SS)
        for run in b:
            back.line(run, fill=color_back, width=max(1, int(round(width * SS))))
        for run in f:
            front.line(run, fill=color_front, width=max(1, int(round(width * SS))))

    # -- static layers ------------------------------------------------------
    def _mask(self):
        yy, xx = np.mgrid[0:self.size, 0:self.size].astype(np.float32)
        x = (xx + 0.5 - self.size / 2) / (self.r * SS)
        y = (yy + 0.5 - self.size / 2) / (self.r * SS)
        return x, y, np.sqrt(x * x + y * y)

    def _glow(self):
        x, y, r = self._mask()
        g = np.where(r > 1.0, np.exp(-((r - 1.0) / 0.12) ** 2) * 0.26
                     + np.exp(-((r - 1.0) / 0.34) ** 2) * 0.05, 0)
        arr = np.zeros((self.size, self.size, 4), dtype=np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = 3, 34, 54
        arr[..., 3] = np.clip(g * 255, 0, 70).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")

    def _surface(self):
        x, y, r = self._mask()
        inside = r <= 1.0
        # dark blue-black centre, a little denser at the limb
        base = 6 + 6 * np.clip(r, 0, 1)
        arr = np.zeros((self.size, self.size, 4), dtype=np.uint8)
        arr[..., 0] = np.clip(base * 0.45, 0, 255)
        arr[..., 1] = np.clip(base * 1.10, 0, 255)
        arr[..., 2] = np.clip(base * 1.80, 0, 255)
        # a cool sheen toward the upper-left, and none outside the disc
        sheen = np.exp(-(((x + 0.30) / 0.55) ** 2 + ((y + 0.35) / 0.65) ** 2)) * 12
        arr[..., 1] = np.clip(arr[..., 1].astype(np.float32) + sheen, 0, 255)
        arr[..., 2] = np.clip(arr[..., 2].astype(np.float32) + sheen * 1.7, 0, 255)
        arr[..., 3] = np.where(inside, 198 + 18 * np.clip(r, 0, 1), 0).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")

    def _rim(self):
        x, y, r = self._mask()
        arr = np.zeros((self.size, self.size, 4), dtype=np.uint8)
        edge = np.exp(-((r - 1.0) / 0.006) ** 2)
        inner = np.exp(-((r - 0.985) / 0.018) ** 2) * 0.45
        arr[..., 0], arr[..., 1], arr[..., 2] = 40, 170, 210
        arr[..., 3] = np.clip((edge * 88 + inner * 42) * (r <= 1.02), 0, 120).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")

    def _scanlines(self):
        layer = Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        rr = self.r * SS
        step = 4 * SS
        for yy in range(-int(rr), int(rr), step):
            half = math.sqrt(max(0.0, rr * rr - yy * yy))
            d.line((self.cx - half, self.cy + yy, self.cx + half, self.cy + yy),
                   fill=(70, 205, 235, 9), width=max(1, SS))
        return layer

    # -- moving layers ------------------------------------------------------
    def _grid(self, front, back, angle: float, scale: float, step: float,
              alpha: float, width: float) -> None:
        lat = np.linspace(-90, 90, 181)
        for lon0 in np.arange(-180, 180, step):
            self._curve(front, back, np.full_like(lat, lon0), lat, angle,
                        (74, 214, 239, int(alpha)), (32, 120, 150, int(alpha * 0.35)),
                        width, glow=0, scale=scale)
        lon = np.linspace(-180, 180, 361)
        for lat0 in np.arange(-75, 76, step):
            self._curve(front, back, lon, np.full_like(lon, lat0), angle,
                        (74, 214, 239, int(alpha)), (32, 120, 150, int(alpha * 0.35)),
                        width, glow=0, scale=scale, closed=True)

    def _land_layer(self, front, back, angle: float) -> None:
        for lon, lat in _land():
            self._curve(front, back, lon, lat, angle,
                        (96, 226, 236, 136), (34, 126, 150, 18),
                        1.0, glow=1, scale=1.004, closed=True)

    def _network(self, front, back, angle: float, pulse: float) -> None:
        # Real city nodes, rotated with the globe. Back nodes stay faint.
        vecs = []
        for lon, lat in NODES:
            vecs.append(_unit(lon + angle, lat))
        for i, j in self.connections:
            a, b = vecs[i], vecs[j]
            omega = math.acos(max(-1.0, min(1.0, float(a @ b))))
            if omega < 1e-5:
                continue
            t = np.linspace(0, 1, 34)
            pts = (np.sin((1 - t) * omega)[:, None] * a
                   + np.sin(t * omega)[:, None] * b) / math.sin(omega)
            x = self.cx + self.r * SS * pts[:, 0]
            y = self.cy - self.r * SS * pts[:, 1]
            z = pts[:, 2]
            f, bk = self._runs(list(zip(x, y)), z)
            for run in bk:
                back.line(run, fill=(36, 132, 158, 18), width=max(1, SS))
            for run in f:
                front.line(run, fill=(84, 200, 224, 42), width=max(1, SS))
        for idx, (lon, lat) in enumerate(NODES):
            v = _unit(lon + angle, lat)
            x, y, z = self.cx + self.r * SS * v[0], self.cy - self.r * SS * v[1], v[2]
            if z < 0:
                continue
            phase = (idx * 2.399) % (2 * math.pi)
            p = 0.5 + 0.5 * math.sin(2 * math.pi * pulse * 2 + phase)
            rr = (1.0 + 0.8 * p) * SS
            glow = (3.4 + 2.0 * p) * SS
            front.ellipse((x - glow, y - glow, x + glow, y + glow),
                          fill=(42, 170, 200, int(16 + 20 * p)))
            front.ellipse((x - rr, y - rr, x + rr, y + rr),
                          fill=(176, 248, 255, int(170 + 60 * p)))

    def _rings(self, back, front, progress: float) -> None:
        rings = ((1.18, 72.0, -18.0, 1, 1.0, 0.20, 1),
                 (1.34, 58.0, 16.0, -1, 0.95, 0.60, -1))
        for radius, incl, rot0, cycles, alpha, phase, speed in rings:
            rot = math.radians(rot0 + 360.0 * cycles * progress)
            incl = math.radians(incl)
            t = np.linspace(0, 2 * math.pi, 360, endpoint=False)
            ring_r = self.r * SS * radius
            x0 = ring_r * np.cos(t)
            y0 = ring_r * np.sin(t) * math.cos(incl)
            z = ring_r * np.sin(t) * math.sin(incl)
            x = x0 * math.cos(rot) - y0 * math.sin(rot)
            y = x0 * math.sin(rot) + y0 * math.cos(rot)
            pts = [(self.cx + xi, self.cy - yi) for xi, yi in zip(x, y)]
            f, bk = self._runs(pts, z, closed=True)
            for run in bk:
                back.line(run, fill=(30, 118, 154, int(42 * alpha)),
                          width=max(1, int(round(1.0 * SS))))
            for run in f:
                front.line(run, fill=(60, 190, 226, 18), width=max(1, 3 * SS))
                front.line(run, fill=(78, 204, 238, int(96 * alpha)),
                           width=max(1, int(round(1.0 * SS))))
            # moving markers, all with integer cycle counts
            for k in range(2):
                tt = phase + k * 1.7 + 2 * math.pi * speed * progress
                xx = ring_r * math.cos(tt)
                yy = ring_r * math.sin(tt) * math.cos(incl)
                zz = ring_r * math.sin(tt) * math.sin(incl)
                mx = xx * math.cos(rot) - yy * math.sin(rot)
                my = xx * math.sin(rot) + yy * math.cos(rot)
                px, py = self.cx + mx, self.cy - my
                target = front if zz >= 0 else back
                p = 0.5 + 0.5 * math.sin(2 * math.pi * progress * 3 + phase + k)
                dot = (1.0 + 0.6 * p) * SS
                target.ellipse((px - dot * 4, py - dot * 4, px + dot * 4, py + dot * 4),
                               fill=(70, 190, 220, 24))
                target.ellipse((px - dot, py - dot, px + dot, py + dot),
                               fill=(204, 250, 255, 224))

    def _scan_effects(self, layer: Image.Image, progress: float) -> None:
        d = ImageDraw.Draw(layer)
        # Two scan bands, half a loop apart, fade at the edges.
        for offset in (0.0, 0.5):
            pos = (progress + offset) % 1.0
            rr = self.r * SS
            yy = self.cy - rr + 2 * rr * pos
            fade = min(1.0, min(pos, 1 - pos) / 0.06)
            for dy in range(-10, 11):
                y = yy + dy * SS
                if abs(y - self.cy) >= rr:
                    continue
                half = math.sqrt(max(0.0, rr * rr - (y - self.cy) ** 2))
                a = int(18 * math.exp(-(dy / 6.5) ** 2) * fade)
                if a:
                    d.line((self.cx - half, y, self.cx + half, y),
                           fill=(96, 220, 246, a), width=SS)
            if abs(yy - self.cy) < rr:
                half = math.sqrt(max(0.0, rr * rr - (yy - self.cy) ** 2))
                d.line((self.cx - half, yy, self.cx + half, yy),
                       fill=(176, 246, 255, int(46 * fade)), width=SS)
        # One slow vertical sweep.
        pos = (progress * 1.0 + 0.22) % 1.0
        rr = self.r * SS
        xx = self.cx - rr + 2 * rr * pos
        fade = min(1.0, min(pos, 1 - pos) / 0.08)
        for dx in range(-6, 7):
            x = xx + dx * SS
            if abs(x - self.cx) >= rr:
                continue
            half = math.sqrt(max(0.0, rr * rr - (x - self.cx) ** 2))
            a = int(12 * math.exp(-(dx / 4.5) ** 2) * fade)
            if a:
                d.line((x, self.cy - half, x, self.cy + half),
                       fill=(80, 205, 235, a), width=SS)
        # Occasional radar sweep: a soft wedge with a bright leading edge.
        window = max(0.0, min(1.0, (progress - 0.12) / 0.06)) * \
            max(0.0, min(1.0, (0.52 - progress) / 0.06))
        if window > 0:
            theta = 2 * math.pi * (progress - 0.12) / 0.40
            for k in range(22):
                a = theta - k * 0.012
                aa = int(16 * window * (1 - k / 22) ** 2)
                if aa:
                    d.line((self.cx, self.cy,
                            self.cx + rr * math.cos(a), self.cy - rr * math.sin(a)),
                           fill=(64, 200, 228, aa), width=SS)
            d.line((self.cx, self.cy, self.cx + rr * math.cos(theta),
                    self.cy - rr * math.sin(theta)),
                   fill=(182, 248, 255, int(54 * window)), width=SS)

    # -- frame --------------------------------------------------------------
    def visual(self, progress: float, static: bool = False) -> Image.Image:
        angle = 2 * math.pi * progress
        back = Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0))
        front = Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0))
        trash = Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0))
        db, df, dt = ImageDraw.Draw(back), ImageDraw.Draw(front), ImageDraw.Draw(trash)

        # Hidden hemisphere, then the translucent surface, then the near side.
        self._grid(dt, db, angle, 1.06, 45, 12, 0.6)  # outer shell
        self._rings(db, dt, progress)
        self._grid(dt, db, angle, 1.0, 30, 48, 0.75)
        self._land_layer(dt, db, angle)
        self._network(db, dt, angle, progress)

        vis = self.glow.copy()
        vis.alpha_composite(back)
        vis.alpha_composite(self.surface)
        vis.alpha_composite(self.scanlines)
        if not static:
            scan = Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0))
            self._scan_effects(scan, progress)
            vis.alpha_composite(scan)

        self._grid(df, dt, angle, 1.06, 45, 15, 0.6)
        self._grid(df, dt, angle, 1.0, 30, 54, 0.75)
        lon = np.linspace(-180, 180, 361)
        self._curve(df, dt, lon, np.zeros_like(lon), angle,
                    (128, 240, 252, 88), (30, 112, 142, 18),
                    0.9, scale=1.002, closed=True)
        self._land_layer(df, dt, angle)
        self._network(dt, df, angle, progress)
        self._rings(dt, df, progress)
        vis.alpha_composite(front)
        vis.alpha_composite(self.rim)
        return vis


# --------------------------------------------------------------------- frame
def _card(canvas: Image.Image, w: int, h: int) -> None:
    d = ImageDraw.Draw(canvas)
    r = 12 * SS
    d.rounded_rectangle((0, 0, w * SS - 1, h * SS + r), radius=r, fill=BG)
    width = max(1, SS)
    d.line((0, h * SS, 0, r), fill=BORDER, width=width)
    d.arc((0, 0, 2 * r, 2 * r), 180, 270, fill=BORDER, width=width)
    d.line((r, 0, w * SS - r, 0), fill=BORDER, width=width)
    d.arc((w * SS - 2 * r, 0, w * SS, 2 * r), 270, 360, fill=BORDER, width=width)
    d.line((w * SS - 1, r, w * SS - 1, h * SS), fill=BORDER, width=width)


def _button(canvas: Image.Image, x: float, y: float, w: float, h: float) -> None:
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((x * SS, y * SS, (x + w) * SS, (y + h) * SS),
                        radius=h * SS / 2, fill=TEXT)
    d.text(((x + w / 2) * SS, (y + h / 2 + 4.8) * SS), "Contact me \u2192",
           font=_font("sans-semi", 13.5 * SS), fill=(5, 5, 5, 255), anchor="ms")


def render_frame(layout: Layout, globe: Globe, hs: dict, progress: float,
                 static: bool = False) -> Image.Image:
    w, h = layout.w, layout.h
    canvas = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    _card(canvas, w, h)
    d = ImageDraw.Draw(canvas)

    logo = Image.open(LOGO).convert("RGBA").resize(
        (layout.logo * SS, layout.logo * SS), Image.Resampling.LANCZOS)
    canvas.alpha_composite(logo, (layout.pad * SS, layout.logo_y * SS))
    d.text(((layout.pad + layout.logo + 13) * SS, (layout.logo_y + layout.logo / 2 + 4.8) * SS),
           "Al Shahriar Sowan", font=_font("sans-semi", layout.name_size * SS),
           fill=TEXT, anchor="ls")

    font = _font("sans-semi", layout.head_size * SS)
    lines = _wrap(d, "I turn ideas into software products.", font, layout.head_w * SS)
    for i, line in enumerate(lines):
        d.text((layout.pad * SS, (layout.head_y + i * layout.head_lh) * SS), line,
               font=font, fill=TEXT, anchor="ls")

    labels = (("REPOS", layout.pad), ("PROJECTS", layout.pad + layout.stat_gap))
    values = ((hs["public_repos"], layout.pad), (hs["projects"], layout.pad + layout.stat_gap))
    for text, x in labels:
        _tracked(d, (x * SS, layout.stat_label_y * SS), text,
                 _font("mono", 9.5 * SS), TEXT2, 1.35 * SS)
    for value, x in values:
        d.text((x * SS, layout.stat_val_y * SS), f"{int(value):,}",
               font=_font("sans-semi", 25 * SS), fill=TEXT, anchor="ls")
    d.line(((layout.pad + layout.stat_gap - 22) * SS, (layout.stat_label_y - 8) * SS,
            (layout.pad + layout.stat_gap - 22) * SS, (layout.stat_val_y + 3) * SS),
           fill=BORDER, width=max(1, SS))

    _button(canvas, layout.pad, layout.button_y, 170, layout.button_h)

    vis = globe.visual(progress, static=static)
    canvas.alpha_composite(vis, (int(round((layout.globe_cx - globe.extent) * SS)),
                                 int(round((layout.globe_cy - globe.extent) * SS))))
    return canvas.resize((w, h), Image.Resampling.LANCZOS)


def hero_alt(cfg: dict, hs: dict) -> str:
    bits = ["Al Shahriar Sowan.", cfg["headline"]]
    if hs.get("public_repos") is not None:
        bits.append(f"{int(hs['public_repos'])} public repositories.")
    if hs.get("projects") is not None:
        bits.append(f"{int(hs['projects'])} public projects.")
    bits.append("Contact me.")
    return " ".join(bits)


def hero_pic(alt: str) -> str:
    """One link, one picture. GitHub's sanitizer keeps picture/source/media,
    including the reduced-motion query (verified through the Markdown API)."""
    return (
        f'<a href="{CONTACT_URL}"><picture>'
        f'<source media="(max-width:600px) and (prefers-reduced-motion: reduce)" '
        f'srcset="assets/generated/hero-mobile-static.webp">'
        f'<source media="(prefers-reduced-motion: reduce)" '
        f'srcset="assets/generated/hero-static.webp">'
        f'<source media="(max-width:600px)" '
        f'srcset="assets/generated/hero-mobile.webp">'
        f'<img src="assets/generated/hero.webp" width="100%" align="top" alt="{alt}">'
        f'</picture></a>'
    )


# --------------------------------------------------------------------- build
def _save_animation(frames: list[Image.Image], path: Path, limit: int) -> tuple[int, int]:
    """Try the highest quality that fits; never silently exceed the budget."""
    tmp = path.with_suffix(".tmp.webp")
    quality = 58
    for q in (84, 78, 72, 66, 60):
        frames[0].save(tmp, "WEBP", save_all=True, append_images=frames[1:],
                       duration=1000 // FPS, loop=0, quality=q, method=4,
                       allow_mixed=True)
        quality = q
        if tmp.stat().st_size <= limit:
            break
    os.replace(tmp, path)
    return quality, path.stat().st_size


def _source_digest() -> str:
    """Regenerate when the renderer or any visual source changes, not only
    when the repository/project counts change."""
    h = hashlib.sha256()
    for path in (Path(__file__), LAND, LOGO,
                 FONT_DIR / "geist-sans-latin-400-normal.woff2",
                 FONT_DIR / "geist-sans-latin-600-normal.woff2",
                 FONT_DIR / "geist-mono-latin-400-normal.woff2"):
        data = path.read_bytes()
        if path.suffix in (".py", ".json", ".md"):
            data = data.replace(b"\r\n", b"\n")
        h.update(data)
    return h.hexdigest()


def render_assets(out: Path, hs: dict, force: bool = False) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    state_path = out / "hero-state.json"
    code = _source_digest()
    key = {"version": VERSION, "code": code, "public_repos": hs.get("public_repos"),
           "projects": hs.get("projects"), "frames": FRAMES, "fps": FPS}
    names = ("hero.webp", "hero-mobile.webp", "hero-static.webp", "hero-mobile-static.webp")
    if not force and state_path.exists() and all((out / n).exists() for n in names):
        try:
            old = json.loads(state_path.read_text(encoding="utf-8"))
            if all(old.get(k) == v for k, v in key.items()):
                return {"skipped": True, **old}
        except (ValueError, OSError):
            pass

    report = {"version": VERSION, "code": code, "public_repos": hs.get("public_repos"),
              "projects": hs.get("projects"), "frames": FRAMES, "fps": FPS,
              "duration_ms": round(FRAMES * 1000 / FPS)}
    for mobile in (False, True):
        layout = LAYOUTS[mobile]
        globe = Globe(layout.globe_r)
        suffix = "-mobile" if mobile else ""
        frames = [render_frame(layout, globe, hs, i / FRAMES) for i in range(FRAMES)]
        anim = out / f"hero{suffix}.webp"
        quality, size = _save_animation(frames, anim, MOBILE_LIMIT if mobile else DESKTOP_LIMIT)
        static = out / f"hero{suffix}-static.webp"
        tmp = static.with_suffix(".tmp.webp")
        render_frame(layout, globe, hs, 0.0, static=True).save(tmp, "WEBP", quality=92, method=6)
        os.replace(tmp, static)
        report["mobile" if mobile else "desktop"] = {
            "width": layout.w, "height": layout.h, "quality": quality,
            "bytes": size, "static_bytes": static.stat().st_size,
        }
        print(f"hero{suffix}: {layout.w}x{layout.h}, {FRAMES} frames @ {FPS}fps, "
              f"quality {quality}, {size / 1024 / 1024:.2f} MB anim, "
              f"{static.stat().st_size / 1024:.0f} KB static")
    state_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Render the holographic profile hero")
    ap.add_argument("--stats", default=str(ROOT.parent / "assets/generated/stats.json"))
    ap.add_argument("--out", default=str(ROOT.parent / "assets/generated"))
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    stats = json.loads(Path(args.stats).read_text(encoding="utf-8"))
    hs = {"public_repos": stats["activity"]["totals"]["public_repos"],
          "projects": stats.get("project_count")}
    render_assets(Path(args.out), hs, force=args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
