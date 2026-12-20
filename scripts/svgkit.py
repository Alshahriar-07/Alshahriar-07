"""Shared SVG toolkit: design tokens, embedded font subsets, text measuring,
and validated atomic writes. Every panel is built with Doc."""
from __future__ import annotations

import base64
import io
import logging
import os
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent
FONTS = {
    "sans": ROOT / "fonts" / "manrope-latin-400-normal.woff2",
    "sans-semi": ROOT / "fonts" / "manrope-latin-600-normal.woff2",
    "mono": ROOT / "fonts" / "jetbrains-mono-latin-400-normal.woff2",
    "display": ROOT / "fonts" / "fraunces-latin-600-normal.woff2",
    "display-i": ROOT / "fonts" / "fraunces-latin-600-italic.woff2",
}
FAMILY = {  # css family, weight, fallback stack
    "sans": ("MN", 400, "Manrope, Inter, 'Segoe UI', Helvetica, Arial, sans-serif"),
    "sans-semi": ("MN", 600, "Manrope, Inter, 'Segoe UI', Helvetica, Arial, sans-serif"),
    "mono": ("JBM", 400, "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"),
    "display": ("FR", 600, "Fraunces, Georgia, 'Times New Roman', serif"),
    "display-i": ("FRI", 600, "Fraunces, Georgia, 'Times New Roman', serif"),
}

# Four-colour system on a golden-ratio split: paper 60%, ink 27%,
# ember 10%, pine 3%. Hue separation follows the golden angle (~137.5 deg).
# Every other value is a tint or mix of these four colours.
PALETTE = {"paper": "#F7F3EA", "ink": "#17140F", "ember": "#D94A18", "pine": "#1E6B5B"}
C = {
    "base": "#F4F0E6", "card": "#FBF8F3", "raised": "#EBE7DE", "tile": "#FDFBF9",
    "border": "#DAD6CE", "border2": "#C1BDB5",
    "text": "#17140F", "text2": "#56524C", "muted": "#63605A",
    "accent": "#D94A18", "accent-ink": "#B64016", "accent-soft": "#F3DBCD",
    "pine": "#1E6B5B", "pine-ink": "#1D5B4D", "pine-soft": "#D9E0D6",
    "ink": "#17140F", "paper": "#F7F3EA",
}
RADIUS = 18
EASE = "cubic-bezier(.22,.61,.36,1)"
# Contribution intensity: paper tinted with ember.
LEVELS = ["#E8E5DC", "#F0CAB8", "#E9A487", "#E17953", "#D94A18"]

log = logging.getLogger("svg")


@lru_cache(maxsize=None)
def _metrics(key: str):
    f = TTFont(str(FONTS[key]))
    return f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm


def text_width(s: str, size: float, font: str = "sans", spacing: float = 0.0) -> float:
    cmap, hmtx, upm = _metrics(font)
    total = 0
    for ch in s:
        g = cmap.get(ord(ch))
        total += hmtx[g][0] if g in hmtx else upm * 0.55
    return total * size / upm + spacing * max(len(s) - 1, 0)


def wrap(s: str, size: float, max_w: float, font: str = "sans") -> list[str]:
    words, lines, cur = s.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if text_width(trial, size, font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fmt_int(n) -> str:
    return "\u2014" if n is None else f"{n:,}"


def fmt_bytes(n: int) -> str:
    for unit, div in (("MB", 1_000_000), ("KB", 1_000)):
        if n >= div:
            return f"{n / div:.1f} {unit}"
    return f"{n} B"


class Doc:
    """Collects SVG markup and the characters each font needs, then emits one
    self-contained SVG with subset fonts as data URIs."""

    def __init__(self, w: int, h: int, title: str, desc: str = ""):
        self.w, self.h, self.title, self.desc = w, h, title, desc
        self.parts: list[str] = []
        self.css: list[str] = []
        self.chars: dict[str, set[str]] = {}

    def add(self, markup: str):
        self.parts.append(markup)

    def style(self, css: str):
        self.css.append(css)

    def text_markup(self, x, y, s, size=13, font="sans", fill=C["text"], anchor="start",
                    spacing=0.0, extra="", cls=""):
        """Return the text element so callers can also place it in a clipPath."""
        self.chars.setdefault(font, set()).update(s)
        fam, weight, stack = FAMILY[font]
        attrs = (f'x="{x:.1f}" y="{y:.1f}" font-family="{fam}, {escape(stack)}" '
                 f'font-weight="{weight}" font-size="{size}" fill="{fill}"')
        if anchor != "start":
            attrs += f' text-anchor="{anchor}"'
        if spacing:
            attrs += f' letter-spacing="{spacing}"'
        if cls:
            attrs += f' class="{cls}"'
        return f"<text {attrs} {extra}>{escape(s)}</text>"

    def text(self, x, y, s, size=13, font="sans", fill=C["text"], anchor="start",
             spacing=0.0, extra="", cls=""):
        self.add(self.text_markup(x, y, s, size, font, fill, anchor, spacing, extra, cls))

    def rich(self, x, y, segments, size=13, font="sans", anchor="start",
             spacing=0.0, extra="", cls=""):
        """One text run with inline colour changes (keeps kerning intact).
        `segments` is a list of (text, fill)."""
        plain = "".join(t for t, _ in segments)
        self.chars.setdefault(font, set()).update(plain)
        fam, weight, stack = FAMILY[font]
        attrs = (f'x="{x:.1f}" y="{y:.1f}" font-family="{fam}, {escape(stack)}" '
                 f'font-weight="{weight}" font-size="{size}"')
        if anchor != "start":
            attrs += f' text-anchor="{anchor}"'
        if spacing:
            attrs += f' letter-spacing="{spacing}"'
        if cls:
            attrs += f' class="{cls}"'
        inner = "".join(f'<tspan fill="{fill}">{escape(t)}</tspan>' for t, fill in segments)
        self.add(f"<text {attrs} {extra}>{inner}</text>")

    def panel(self, x=0.5, y=0.5, w=None, h=None, r=RADIUS, fill=C["card"], stroke=C["border"]):
        w = (self.w - 1) if w is None else w
        h = (self.h - 1) if h is None else h
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
                 f'fill="{fill}" stroke="{stroke}"/>')

    def _font_faces(self) -> str:
        faces = []
        for key, chars in self.chars.items():
            chars = "".join(sorted(chars | {" "}))
            font = TTFont(str(FONTS[key]), recalcTimestamp=False)
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.layout_features = ["kern", "liga"]
            opts.name_IDs = []
            opts.notdef_outline = False
            sub = subset.Subsetter(opts)
            sub.populate(text=chars)
            sub.subset(font)
            buf = io.BytesIO()
            font.flavor = "woff2"
            font.save(buf)
            fam, weight, _ = FAMILY[key]
            b64 = base64.b64encode(buf.getvalue()).decode()
            faces.append(f"@font-face{{font-family:{fam};font-weight:{weight};"
                         f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}")
        return "".join(faces)

    def render(self) -> str:
        motion_off = ("@media (prefers-reduced-motion: reduce){*{animation:none!important;"
                      "transition:none!important}}")
        css = self._font_faces() + "".join(self.css) + motion_off
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-labelledby="t d">'
                f'<title id="t">{escape(self.title)}</title><desc id="d">{escape(self.desc)}</desc>'
                f"<style>{css}</style>{''.join(self.parts)}</svg>")


MAX_BYTES = 400_000


def write_svg(path: Path, svg: str) -> bool:
    """Validate, then atomically replace. On any problem keep the last good file."""
    try:
        ET.fromstring(svg.encode("utf-8"))
    except ET.ParseError as e:
        log.error("INVALID XML for %s: %s; keeping previous file", path.name, e)
        return False
    if len(svg.encode()) > MAX_BYTES:
        log.error("%s is %d bytes (limit %d); keeping previous file", path.name, len(svg), MAX_BYTES)
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".svg.tmp")
    tmp.write_text(svg, encoding="utf-8")
    os.replace(tmp, path)
    log.info("wrote %s (%.1f KB)", path.name, len(svg.encode()) / 1000)
    return True


def png_data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()
