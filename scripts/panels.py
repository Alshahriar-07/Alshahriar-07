"""Panels, v3: one continuous dashboard card.

Every slice is a separate SVG so project links stay clickable, and every slice
is cropped to its own content: no fixed heights, no transparent margins.
Slices draw only their own edges (rounded at the very top and bottom, side
borders in between, one 1px separator where two sections meet), so stacking
them in a single <p> reads as one card.

All motion is CSS, off under prefers-reduced-motion, and nothing depends on an
animation to be visible.
"""
from __future__ import annotations

import datetime as dt
import math
from pathlib import Path

from svgkit import C, EASE, LEVELS, Doc, fmt_bytes, fmt_int, png_data_uri, text_width, wrap

ROOT = Path(__file__).resolve().parent
W, MW = 880, 420
CARD_W, CARD_MW = 440, 180   # project card slices, one per grid column
PAD, MPAD = 28, 20
R = 12

FLOAT = "@keyframes flt{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}"
REVEAL = "@keyframes rv{from{opacity:0}to{opacity:1}}"
GROW = "@keyframes gr{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
GROWY = "@keyframes gy{from{transform:scaleY(0)}to{transform:scaleY(1)}}"


# ------------------------------------------------------------------ edges
def _frame(d: Doc, mode: str = "middle", sep: bool = True):
    """mode: top | middle | bottom. Draws the card background and this
    slice's share of the outer border, plus the separator above it."""
    w, h = d.w, d.h
    d.add(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{C["card"]}"/>')
    if mode == "top":
        d.add(f'<path d="M0.5 {h}V{R + 0.5}A{R} {R} 0 0 1 {R + 0.5} 0.5H{w - R - 0.5}'
              f'A{R} {R} 0 0 1 {w - 0.5} {R + 0.5}V{h}" fill="none" stroke="{C["border"]}"/>')
    elif mode == "bottom":
        d.add(f'<path d="M0.5 0V{h - R - 0.5}A{R} {R} 0 0 0 {R + 0.5} {h - 0.5}H{w - R - 0.5}'
              f'A{R} {R} 0 0 0 {w - 0.5} {h - R - 0.5}V0" fill="none" stroke="{C["border"]}"/>')
    else:
        d.add(f'<path d="M0.5 0V{h}M{w - 0.5} 0V{h}" fill="none" stroke="{C["border"]}"/>')
    if sep and mode != "top":
        d.add(f'<line x1="0.5" y1="0.5" x2="{w - 0.5}" y2="0.5" stroke="{C["border"]}"/>')


def _header(d: Doc, index: str, title: str, readout: str = "", pad: int = PAD):
    d.text(pad, 30, index, 10.5, "mono", C["text2"])
    d.text(pad + text_width(index, 10.5, "mono") + 10, 31, title, 14.5, "sans-semi")
    if readout:
        d.text(d.w - pad, 30, readout, 10.5, "mono", C["text2"], anchor="end")
    d.add(f'<line x1="{pad}" y1="43.5" x2="{d.w - pad}" y2="43.5" stroke="{C["border"]}"/>')


def band(index: str, title: str, readout: str, mobile: bool = False) -> str:
    """A slim slice that opens a section (used before the project grid)."""
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    d = Doc(w, 52, title, readout)
    _frame(d, "middle")
    _header(d, index, title, readout, pad)
    return d.render()


def projects_band_alt(cfg: dict) -> str:
    return f"Projects: {len(cfg['projects'])} shipped"


# ------------------------------------------------------------------- hero
# Two tilted elliptical orbits. Nodes are spaced 120 degrees apart on the outer
# orbit and 180 on the inner one, so they stay evenly distributed while the
# whole group drifts a few pixels with depth. Sizes are one base tile scaled by
# depth: front larger, back smaller and dimmer.
HERO_D = dict(
    cx=660.0, cy=260.0, h=520, base=72, label=10.0,
    orbits=((176.0, 140.0, -18.0), (118.0, 84.0, -18.0)),
    nodes=((12, 0, 0.96, "below", "dr0"), (132, 0, 1.06, "below", "dr1"),
           (252, 0, 0.92, "below", "dr2"), (100, 1, 1.05, "above", "dr1"),
           (280, 1, 0.90, "below", "dr0")),
)
HERO_M = dict(
    cx=210.0, cy=390.0, h=570, base=50, label=9.5,
    orbits=((155.0, 100.0, -18.0), (104.0, 74.0, -18.0)),
    nodes=((16, 0, 0.98, "below", "dr0"), (136, 0, 1.06, "below", "dr1"),
           (256, 0, 0.92, "left", "dr2"), (108, 1, 1.05, "above", "dr1"),
           (288, 1, 0.90, "below", "dr0")),
)


def _orbit_point(geo: dict, orbit: int, angle: float):
    rx, ry, tilt = geo["orbits"][orbit]
    a, u = math.radians(tilt), math.radians(angle)
    return (geo["cx"] + rx * math.cos(u) * math.cos(a) - ry * math.sin(u) * math.sin(a),
            geo["cy"] + rx * math.cos(u) * math.sin(a) + ry * math.sin(u) * math.cos(a))


def _tile(d: Doc, cx: float, cy: float, base: float, scale: float, icon: Path,
          label: str, side: str, delay: float, drift: str, label_size: float,
          colum: bool = False):
    size = base * scale
    op = 0.78 + 0.22 * max(0.0, min(1.0, (scale - 0.90) / 0.16))
    x, y, half = cx - size / 2, cy - size / 2, size / 2
    rx = size * 0.22
    d.add(f'<g class="{drift}" opacity="{op:.2f}" style="animation-delay:{delay:.2f}s">')
    d.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{size:.1f}" height="{size:.1f}" rx="{rx:.1f}" '
          f'fill="url(#tg)" stroke="#FFFFFF" stroke-opacity=".13"/>')
    d.add(f'<line x1="{x + rx:.1f}" y1="{y + 0.5:.1f}" x2="{x + size - rx:.1f}" y2="{y + 0.5:.1f}" '
          f'stroke="#FFFFFF" stroke-opacity=".13"/>')
    # COLUM's source art is black on an opaque white square; inset it with extra
    # padding so it reads as a small light plate inside the dark tile. The asset
    # itself is never modified.
    p = size * (0.20 if colum else 0.17)
    clip = ' clip-path="url(#columclip)"' if colum else ""
    d.add(f'<image x="{x + p:.1f}" y="{y + p:.1f}" width="{size - 2 * p:.1f}" '
          f'height="{size - 2 * p:.1f}" preserveAspectRatio="xMidYMid meet"{clip} '
          f'href="{png_data_uri(icon)}"/>')
    if side == "below":
        d.text(cx, cy + half + label_size + 5, label, label_size, "mono", C["text2"], anchor="middle")
    elif side == "above":
        d.text(cx, cy - half - 6, label, label_size, "mono", C["text2"], anchor="middle")
    elif side == "right":
        d.text(cx + half + 5, cy + label_size * 0.34, label, label_size, "mono", C["text2"])
    else:
        d.text(cx - half - 5, cy + label_size * 0.34, label, label_size, "mono", C["text2"], anchor="end")
    d.add("</g>")


def _hero_readout(cfg: dict, hs: dict) -> str:
    lines = [f"{len(cfg['projects'])} projects"]
    if hs.get("public_repos") is not None:
        lines.append(f"{hs['public_repos']} public repos")
    if hs.get("last_push"):
        lines.append(f"last push {hs['last_push']}")
    return " \u00b7 ".join(lines)


def hero_alt(cfg: dict, hs: dict) -> str:
    return ("I turn ideas into shipped software. "
            + cfg.get("tagline", "") + ". " + _hero_readout(cfg, hs) + ". "
            + f"{len(cfg['projects'])} project tiles orbit a glowing core labelled SHIP: "
            + ", ".join(p["name"] for p in cfg["projects"]) + ".")


def hero(cfg: dict, hs: dict, mobile: bool = False) -> str:
    projects = cfg["projects"]
    geo = HERO_M if mobile else HERO_D
    w, h, pad = (MW, geo["h"], MPAD) if mobile else (W, geo["h"], PAD)
    cx, cy = geo["cx"], geo["cy"]
    readout = _hero_readout(cfg, hs)
    desc = hero_alt(cfg, hs)
    l1, l2 = cfg["headline"]
    l1_size, l2_size = (30, 30) if mobile else (46, 46)
    l1_sp, l2_sp = (-0.9, -0.9) if mobile else (-1.6, -1.6)
    l1_y, l2_y = (76, 108) if mobile else (112, 160)
    nodes = []
    for p, (angle, orbit, scale, side, drift) in zip(projects, geo["nodes"]):
        x, y = _orbit_point(geo, orbit, angle)
        nodes.append(dict(p=p, x=x, y=y, size=geo["base"] * scale, scale=scale,
                          side=side, drift=drift))

    d = Doc(w, h, "I turn ideas into shipped software.", desc)
    _frame(d, "top")
    colum = next((n for n in nodes if n["p"]["key"] == "colum"), None)
    colum_clip = ""
    if colum:
        cs, cp = colum["size"], colum["size"] * 0.20
        colum_clip = (f'<clipPath id="columclip"><rect x="{colum["x"] - cs / 2 + cp:.1f}" '
                      f'y="{colum["y"] - cs / 2 + cp:.1f}" width="{cs - 2 * cp:.1f}" '
                      f'height="{cs - 2 * cp:.1f}" rx="{cs * 0.11:.1f}"/></clipPath>')
    d.add('<defs><linearGradient id="tg" x1="0" y1="0" x2="0" y2="1">'
          '<stop offset="0" stop-color="#1D1D1D"/><stop offset="1" stop-color="#0A0A0A"/>'
          '</linearGradient>'
          '<radialGradient id="cg"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".22"/>'
          '<stop offset=".45" stop-color="#FFFFFF" stop-opacity=".08"/>'
          '<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></radialGradient>'
          '<pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse">'
          '<circle cx="1" cy="1" r=".75" fill="#FFFFFF" fill-opacity=".045"/></pattern>'
          '<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0">'
          '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
          '<stop offset=".32" stop-color="#FFFFFF" stop-opacity="0"/>'
          '<stop offset=".5" stop-color="#FFFFFF" stop-opacity=".9"/>'
          '<stop offset=".68" stop-color="#FFFFFF" stop-opacity="0"/>'
          '<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
          f'<clipPath id="l2clip">{d.text_markup(pad, l2_y, l2, l2_size, "sans-semi", spacing=l2_sp)}</clipPath>'
          f'{colum_clip}</defs>')
    d.add(f'<rect x="0" y="0" width="{w}" height="{h}" fill="url(#dots)"/>')
    for rx, ry, tilt in geo["orbits"]:
        d.add(f'<g transform="rotate({tilt} {cx} {cy})" fill="none" stroke="#FFFFFF" '
              f'stroke-opacity=".13"><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" '
              f'stroke-dasharray="3 6"/></g>')

    pulse_css = []
    for i, n in enumerate(nodes):
        ux, uy = n["x"] - cx, n["y"] - cy
        dist = math.hypot(ux, uy)
        start, end = 36.0, max(38.0, dist - n["size"] / 2 - 7)
        dx, dy = ux / dist * (end - start), uy / dist * (end - start)
        pulse_css.append(
            f"@keyframes pl{i}{{0%{{transform:translate(0,0);opacity:0}}"
            f"2%{{opacity:.95}}14%{{transform:translate({dx:.1f}px,{dy:.1f}px);opacity:0}}"
            f"100%{{transform:translate({dx:.1f}px,{dy:.1f}px);opacity:0}}}}"
            f".pl{i}{{animation:pl{i} 7s linear {i * 1.1:.1f}s infinite}}")
    d.style(
        "@keyframes hla{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}"
        "@keyframes hlb{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}"
        ".hla{animation:hla .9s cubic-bezier(.22,.61,.36,1) .05s backwards}"
        ".hlb{animation:hlb .9s cubic-bezier(.22,.61,.36,1) .22s backwards}"
        "@keyframes swp{0%,54%{transform:translateX(0)}80%,100%{transform:translateX(1040px)}}"
        ".swp{animation:swp 10s ease-in-out infinite}"
        "@keyframes dr0{0%,100%{transform:translate(0,0)}50%{transform:translate(-2.5px,2px)}}"
        "@keyframes dr1{0%,100%{transform:translate(0,0)}50%{transform:translate(2px,-2px)}}"
        "@keyframes dr2{0%,100%{transform:translate(0,0)}50%{transform:translate(2.5px,2px)}}"
        ".dr0{animation:dr0 9s ease-in-out infinite}"
        ".dr1{animation:dr1 11s ease-in-out infinite}"
        ".dr2{animation:dr2 10s ease-in-out infinite}"
        "@keyframes glow{0%,100%{opacity:.72}50%{opacity:1}}"
        ".glow{animation:glow 7s ease-in-out infinite}" + "".join(pulse_css))

    # soft glow and luminous core
    d.add(f'<circle class="glow" cx="{cx}" cy="{cy}" r="170" fill="url(#cg)"/>')
    d.add(f'<circle cx="{cx}" cy="{cy}" r="34" fill="#FFFFFF" fill-opacity=".05"/>')
    d.add(f'<circle cx="{cx}" cy="{cy}" r="26" fill="#FFFFFF"/>')
    d.add(f'<circle cx="{cx}" cy="{cy}" r="31" fill="none" stroke="#FFFFFF" stroke-opacity=".22"/>')

    for i, n in enumerate(nodes):
        _tile(d, n["x"], n["y"], geo["base"], n["scale"], ROOT / n["p"]["icon"],
              n["p"]["name"], n["side"], (i % 5) * 0.4, n["drift"], geo["label"],
              colum=n["p"]["key"] == "colum")
    for i, n in enumerate(nodes):
        d.add(f'<g class="pl{i}" opacity="0"><circle cx="{cx}" cy="{cy}" r="5.5" '
              f'fill="#FFFFFF" opacity=".16"/><circle cx="{cx}" cy="{cy}" r="2.2" '
              f'fill="#FFFFFF"/></g>')

    d.text(cx, cy + 3.5, "SHIP", 9.5, "mono", "#050505", anchor="middle", spacing=1.5)

    parts = [s.strip() for s in cfg.get("tagline", "").split("\u00b7") if s.strip()]
    # headline: two independent reveals; the second line also carries a slow
    # light sweep, clipped to its glyphs. Both are visible without animation.
    d.text(pad, l1_y, l1, l1_size, "sans-semi", C["text"], spacing=l1_sp, cls="hla")
    d.text(pad, l2_y, l2, l2_size, "sans-semi", "#EDEDED", spacing=l2_sp, cls="hlb")
    d.add(f'<g clip-path="url(#l2clip)"><rect class="swp" x="{pad - 320}" y="{l2_y - 44}" '
          f'width="300" height="64" fill="url(#sheen)"/></g>')

    if mobile:
        tag = [p for part in parts for p in wrap(part, 10.5, w - 2 * pad, "mono")]
        ty = 138
        for t in tag:
            d.text(pad, ty, t, 10.5, "mono", C["text2"]); ty += 16
        d.text(pad, ty + 14, readout, 10, "mono", C["muted"])
    else:
        tag = wrap(" \u00b7 ".join(parts), 10.5, 460, "mono")
        ty = 198
        for t in tag:
            d.text(pad, ty, t, 10.5, "mono", C["text2"]); ty += 16
        d.add(f'<line x1="{pad}" y1="242.5" x2="{pad + 372}" y2="242.5" stroke="{C["border"]}"/>')
        d.text(pad, 266, readout, 10.5, "mono", C["muted"])
    return d.render()


# ---------------------------------------------------------------- contact
CONTACT_URL = "https://alshahriarsowan.runs-on.dev/contact"


def contact_alt() -> str:
    return "Contact me. Opens the contact page."


def contact(mobile: bool = False) -> str:
    """A separate linked slice: links inside an SVG used as an <img> do not
    work, so the README wraps this whole slice in the anchor instead."""
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    h = 64 if mobile else 72
    pill_h = 40 if mobile else 44
    d = Doc(w, h, "Contact me", contact_alt())
    _frame(d, "middle")
    tw = text_width("Contact me", 13.5, "sans-semi")
    pill_w = tw + (18 if mobile else 22) * 2 + 16
    x, y = pad, (h - pill_h) / 2
    d.style("@keyframes swn{0%,52%{transform:translateX(0)}78%,100%{transform:translateX(430px)}}"
            ".swn{animation:swn 9s ease-in-out infinite}")
    d.add('<defs><linearGradient id="pg" x1="0" y1="0" x2="0" y2="1">'
          '<stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#EDEDED"/>'
          '</linearGradient>'
          '<linearGradient id="sg" x1="0" y1="0" x2="1" y2="0">'
          '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
          '<stop offset=".42" stop-color="#FFFFFF" stop-opacity="0"/>'
          '<stop offset=".5" stop-color="#FFFFFF" stop-opacity=".95"/>'
          '<stop offset=".58" stop-color="#FFFFFF" stop-opacity="0"/>'
          '<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
          f'<clipPath id="pill"><rect x="{x}" y="{y}" width="{pill_w:.1f}" height="{pill_h}" '
          f'rx="{pill_h / 2}"/></clipPath></defs>')
    d.add(f'<rect x="{x}" y="{y + 2}" width="{pill_w:.1f}" height="{pill_h}" rx="{pill_h / 2}" '
          f'fill="#FFFFFF" fill-opacity=".06"/>')
    d.add(f'<rect x="{x}" y="{y}" width="{pill_w:.1f}" height="{pill_h}" rx="{pill_h / 2}" '
          f'fill="url(#pg)"/>')
    d.add(f'<g clip-path="url(#pill)"><rect class="swn" x="{x - 150}" y="{y}" width="140" '
          f'height="{pill_h}" fill="url(#sg)"/></g>')
    d.text(x + (18 if mobile else 22), y + pill_h / 2 + 4.8, "Contact me", 13.5,
           "sans-semi", "#050505")
    ax = x + (18 if mobile else 22) + tw + 7
    ay = y + pill_h / 2
    d.add(f'<path d="M{ax:.1f} {ay:.1f}H{ax + 13:.1f}M{ax + 8:.1f} {ay - 4:.1f}'
          f'L{ax + 13:.1f} {ay:.1f}L{ax + 8:.1f} {ay + 4:.1f}" fill="none" '
          f'stroke="#050505" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')
    return d.render()


# ----------------------------------------------------------- capabilities
def capabilities_alt(cfg: dict) -> str:
    def phrase(lines: list[str]) -> str:
        return " ".join(lines).replace(",,", ",").replace(" ,", ",")
    return ("Capabilities pipeline: " + "; ".join(
        f"{c['title']}: {phrase(c['lines'])}" for c in cfg["capabilities"]) +
        ". Design carries extra weight.")


def capabilities(cfg: dict, index: str, mobile: bool = False) -> str:
    caps = cfg["capabilities"]
    desc = capabilities_alt(cfg)
    period = 6.5
    if mobile:
        return _cap_mobile(caps, desc, period, index)
    pad = PAD
    focus_w = 196
    widths = [focus_w if c.get("focus") else (W - 2 * pad - focus_w) / 4 for c in caps]
    xs = [pad + sum(widths[:i]) for i in range(len(caps))]
    line_y, top, cols = 84, 104, len(caps)
    wrapped = [[p for ln in c["lines"] for p in wrap(ln, 12.5, widths[i] - 34)]
               for i, c in enumerate(caps)]
    rows = max(len(r) for r in wrapped)
    H = top + 38 + 17.5 * (rows - 1) + 26
    d = Doc(W, H, "Capabilities: plan, orchestrate, build, design, ship", desc)
    _frame(d, "middle")
    _header(d, index, "Capabilities", "from idea to shipped release")
    nodes = [xs[i] + 18 for i in range(cols)]
    travel = nodes[-1] - nodes[0]
    d.style(f"@keyframes sig{{0%{{transform:translateX(0);opacity:1}}"
            f"80%{{transform:translateX({travel:.0f}px);opacity:1}}"
            f"92%,100%{{transform:translateX({travel:.0f}px);opacity:0}}}}"
            f".sig{{animation:sig {period}s {EASE} infinite}}"
            "@keyframes lit{0%,100%{fill:#0D0D0D}4%,14%{fill:#FFFFFF}24%{fill:#0D0D0D}}"
            f".lit{{animation:lit {period}s linear infinite}}"
            "@keyframes stg{0%,100%{fill:#A1A1AA}4%,14%{fill:#FFFFFF}24%{fill:#A1A1AA}}"
            f".stg{{animation:stg {period}s linear infinite}}")
    d.add(f'<line x1="{nodes[0]}" y1="{line_y}" x2="{W - pad}" y2="{line_y}" '
          f'stroke="{C["border"]}" stroke-width="1.5"/>')
    for i, c in enumerate(caps):
        f = bool(c.get("focus"))
        x, wd = xs[i], widths[i]
        if f:
            d.add(f'<rect x="{x}" y="{line_y - 18}" width="{wd}" height="{H - 16 - line_y + 18}" '
                  f'fill="{C["raised"]}"/><rect x="{x}" y="{line_y - 18}" width="{wd}" '
                  f'height="2" fill="{C["text"]}"/>')
        if i:
            d.add(f'<line x1="{x}" y1="{top - 8}" x2="{x}" y2="{H - 18}" stroke="{C["border"]}"/>')
        delay = (nodes[i] - nodes[0]) / travel * period * 0.8
        nr = 6 if f else 4.5
        d.add(f'<rect x="{nodes[i] - nr}" y="{line_y - nr}" width="{nr * 2}" height="{nr * 2}" '
              f'fill="{C["text"] if f else C["card"]}" stroke="{C["text"] if f else C["text2"]}" '
              f'transform="rotate(45 {nodes[i]} {line_y})"/>')
        if not f:
            d.add(f'<rect class="lit" style="animation-delay:{delay:.2f}s" '
                  f'x="{nodes[i] - 2}" y="{line_y - 2}" width="4" height="4" '
                  f'fill="{C["card"]}" transform="rotate(45 {nodes[i]} {line_y})"/>')
        tx = x + 18
        d.text(tx + 18, line_y + 4, f"0{i + 1}", 10.5, "mono", C["text"] if f else C["text2"])
        d.text(tx, top + 32, c["title"], 21 if f else 16.5, "sans-semi",
               C["text"] if f else C["text2"], spacing=-0.4,
               cls="" if f else "stg", extra=f'style="animation-delay:{delay:.2f}s"')
        ty = top + 60
        for part in wrapped[i]:
            d.text(tx, ty, part, 12.5, "sans", C["text"] if f else C["text2"])
            ty += 17.5
    d.add(f'<g class="sig"><rect x="{nodes[0] - 4}" y="{line_y - 4}" width="8" height="8" '
          f'fill="{C["text"]}" transform="rotate(45 {nodes[0]} {line_y})"/></g>')
    return d.render()


def _cap_mobile(caps, desc, period, index):
    pad, lx = MPAD, 32
    blocks, y = [], 62
    for c in caps:
        lines = [p for ln in c["lines"] for p in wrap(ln, 12, MW - 2 * pad - 52)]
        hgt = 40 + 16.5 * len(lines) + (4 if c.get("focus") else 0)
        blocks.append((y, hgt, lines))
        y += hgt + 8
    H = y + 6
    d = Doc(MW, H, "Capabilities: plan, orchestrate, build, design, ship", desc)
    _frame(d, "middle")
    _header(d, index, "Capabilities", "", pad)
    mids = [b[0] + 20 for b in blocks]
    travel = mids[-1] - mids[0]
    d.style(f"@keyframes sig{{0%{{transform:translateY(0);opacity:1}}"
            f"80%{{transform:translateY({travel:.0f}px);opacity:1}}"
            f"92%,100%{{transform:translateY({travel:.0f}px);opacity:0}}}}"
            f".sig{{animation:sig {period}s {EASE} infinite}}"
            "@keyframes stg{0%,100%{fill:#A1A1AA}4%,14%{fill:#FFFFFF}24%{fill:#A1A1AA}}"
            f".stg{{animation:stg {period}s linear infinite}}")
    d.add(f'<line x1="{lx}" y1="{mids[0]}" x2="{lx}" y2="{mids[-1]}" '
          f'stroke="{C["border"]}" stroke-width="1.5"/>')
    for i, (c, (by, bh, lines)) in enumerate(zip(caps, blocks)):
        f = bool(c.get("focus"))
        if f:
            d.add(f'<rect x="{lx + 14}" y="{by}" width="{MW - pad - lx - 14}" height="{bh}" '
                  f'fill="{C["raised"]}"/><rect x="{lx + 14}" y="{by}" width="2" height="{bh}" '
                  f'fill="{C["text"]}"/>')
        nr = 6 if f else 4.5
        d.add(f'<rect x="{lx - nr}" y="{mids[i] - nr}" width="{nr * 2}" height="{nr * 2}" '
              f'fill="{C["text"] if f else C["card"]}" stroke="{C["text"] if f else C["text2"]}" '
              f'transform="rotate(45 {lx} {mids[i]})"/>')
        tx = lx + 24
        delay = ((mids[i] - mids[0]) / travel * period * 0.8) if travel else 0.0
        d.text(tx, by + 24, c["title"], 18 if f else 15.5, "sans-semi",
               C["text"] if f else C["text2"], cls="" if f else "stg",
               extra=f'style="animation-delay:{delay:.2f}s"')
        d.text(MW - pad - 10, by + 23, f"0{i + 1}", 10.5, "mono",
               C["text"] if f else C["text2"], anchor="end")
        ty = by + 44
        for part in lines:
            d.text(tx, ty, part, 12, "sans", C["text"] if f else C["text2"])
            ty += 16.5
    d.add(f'<g class="sig"><rect x="{lx - 4}" y="{mids[0] - 4}" width="8" height="8" '
          f'fill="{C["text"]}" transform="rotate(45 {lx} {mids[0]})"/></g>')
    return d.render()


# ------------------------------------------------------------------ stack
def _lum(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _chip(d: Doc, x, y, name, icons, delay: float = 0.0):
    ic = icons.get(name)
    tw = text_width(name, 12.5)
    w = (36 if ic else 15) + tw + 14
    d.add(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="32" rx="{R}" fill="{C["base"]}" '
          f'stroke="{C["border"]}"/>')
    if ic:
        fill = "#FFFFFF" if _lum(ic["hex"]) < 0.18 else f'#{ic["hex"]}'
        d.add(f'<g class="fl" style="animation-delay:{delay:.2f}s">'
              f'<svg x="{x + 11}" y="{y + 7}" width="17" height="17" viewBox="0 0 24 24">'
              f'<path fill="{fill}" d="{ic["path"]}"/></svg></g>')
        d.text(x + 36, y + 20.5, name, 12.5, "sans", C["text"])
    else:  # no official icon: plain text chip, no invented glyph
        d.text(x + 15, y + 20.5, name, 12.5, "sans", C["text"])
    return w


def stack_alt(cfg: dict) -> str:
    return "Tech stack. " + " ".join(
        f"{g['group']}: {', '.join(g['items'])}." for g in cfg["stack"])


def stack(cfg: dict, icons: dict, index: str, mobile: bool = False) -> str:
    groups = cfg["stack"]
    desc = stack_alt(cfg)
    w = MW if mobile else W
    pad = MPAD if mobile else PAD
    label_w = 0 if mobile else 150
    max_x = w - pad
    rows, y = [], 62
    for g in groups:
        if mobile:
            y += 20
        x, line_y, items = pad + label_w, y, []
        for name in g["items"]:
            cw = (36 if icons.get(name) else 15) + text_width(name, 12.5) + 14
            if x + cw > max_x:
                x, line_y = pad + label_w, line_y + 40
            items.append((x, line_y, name))
            x += cw + 8
        rows.append((g, y, items))
        y = line_y + 40 + (12 if not mobile else 8)
    H = y + 2
    d = Doc(w, H, "Tech stack", desc)
    _frame(d, "middle")
    _header(d, index, "Tech stack", "" if mobile else f"{sum(len(g['items']) for g in groups)} tools, 4 groups", pad)
    d.style("@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}"
            ".fl{animation:fl 6s ease-in-out infinite}")
    for gi, (g, gy, items) in enumerate(rows):
        if mobile:
            d.text(pad, gy - 8, g["group"].lower(), 10.5, "mono", C["text2"])
        else:
            d.text(pad, gy + 20, g["group"].lower(), 11.5, "mono", C["text2"])
            if gi:
                d.add(f'<line x1="{pad}" y1="{gy - 7.5}" x2="{w - pad}" y2="{gy - 7.5}" '
                      f'stroke="{C["border"]}" stroke-dasharray="2 4"/>')
        for ii, (x, iy, name) in enumerate(items):
            _chip(d, x, iy, name, icons, (gi * 4 + ii) * 0.22)
    return d.render()


# --------------------------------------------------------------- projects
def _card_frame(d: Doc, col: int, phase: float = 0.0):
    """col 0 = left column (left edge only), col 1 = right column (left edge is
    the divider, plus the card's right edge)."""
    w, h = d.w, d.h
    d.add(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{C["card"]}"/>')
    path = f"M0.5 0V{h}"
    if col:
        path += f"M{w - 0.5} 0V{h}"
    d.add(f'<path d="{path}" fill="none" stroke="{C["border"]}"/>')
    d.add(f'<line x1="0" y1="0.5" x2="{w}" y2="0.5" stroke="{C["border"]}"/>')
    # one short light travels around the card, then fades before it restarts
    r = 8.0
    per = 2 * ((w - 2) + (h - 2)) - 8 * r + 2 * math.pi * r
    d.style(f"@keyframes edg{{0%{{stroke-dashoffset:0;opacity:0}}3%{{opacity:.55}}"
            f"88%{{opacity:.45}}96%,100%{{stroke-dashoffset:-{per + 50:.0f}px;opacity:0}}}}"
            f".edge{{opacity:0;animation:edg 15s linear infinite;animation-delay:-{phase:.1f}s}}")
    d.add(f'<rect class="edge" x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}" '
          f'fill="none" stroke="#FFFFFF" stroke-opacity=".6" stroke-width="1.2" '
          f'stroke-dasharray="50 {per:.0f}" stroke-linecap="round"/>')


def _fit(s: str, size: float, width: float, font: str = "mono") -> str:
    """Trim one line to `width`, with an ellipsis. Never overflows the card."""
    if text_width(s, size, font) <= width:
        return s
    while s and text_width(s + "\u2026", size, font) > width:
        s = s[:-1]
    return s.rstrip(" /-") + "\u2026"


def _clamp(text: str, size: float, width: float, max_lines: int, font: str = "sans"):
    lines = wrap(text, size, width, font)
    if len(lines) <= max_lines:
        return lines
    lines = lines[:max_lines]
    lines[-1] = lines[-1].rstrip(" ,.;:") + "\u2026"
    return lines


def _card_meta(meta: dict):
    bits = []
    if meta.get("stars") is not None:
        bits.append(f"{fmt_int(meta['stars'])} star" + ("s" if meta["stars"] != 1 else ""))
    if meta.get("language"):
        bits.append(meta["language"])
    if meta.get("pushed"):
        bits.append(f"pushed {meta['pushed']}")
    return " \u00b7 ".join(bits) or meta.get("full_name", "")


def project_alt(p: dict, meta: dict) -> str:
    return f"{p['name']}: {p['description']} {_card_meta(meta)}."


def project_card(p: dict, meta: dict, mobile: bool, col: int, height: int) -> str:
    pad = 12 if mobile else 20
    w = CARD_MW if mobile else CARD_W
    icon = 30 if mobile else 52
    d = Doc(w, height, p["name"], project_alt(p, meta))
    phase = (sum(ord(c) for c in p["key"]) % 9) * 1.4
    _card_frame(d, col, phase)
    d.add(f'<rect x="{pad}" y="{pad}" width="{icon}" height="{icon}" rx="{9 if mobile else 13}" '
          f'fill="{C["base"]}" stroke="{C["border"]}"/>')
    ip = max(3, icon // 10)
    d.add(f'<image x="{pad + ip}" y="{pad + ip}" width="{icon - 2 * ip}" height="{icon - 2 * ip}" '
          f'preserveAspectRatio="xMidYMid meet" href="{png_data_uri(ROOT / p["icon"])}"/>')
    tx = pad + icon + (10 if mobile else 16)
    name_size = 13.5 if mobile else 16.5
    d.text(tx, pad + (14 if mobile else 17), p["name"], name_size, "sans-semi", spacing=-0.3)
    if mobile:
        # compact card: icon + name + two readable description lines, no meta
        y = 56
        for ln in _clamp(p["description"], 11, w - 2 * pad, 2):
            d.text(pad, y, ln, 11, "sans", C["text2"])
            y += 14.5
    else:
        host = (p.get("live") or f"github.com/{meta['full_name']}").split("//")[-1].rstrip("/")
        host = _fit(host, 9.5, w - tx - pad)
        d.text(tx, pad + 36, host, 9.5, "mono", C["text2"])
        y = 92
        for ln in _clamp(p["description"], 12.5, w - 2 * pad, 3):
            d.text(pad, y, ln, 12.5, "sans", C["text2"])
            y += 17
        meta_txt = _fit(_card_meta(meta), 9.5, w - 2 * pad)
        d.text(pad, height - 14, meta_txt, 9.5, "mono", C["muted"])
    return d.render()


def project_filler(text: str, mobile: bool, col: int, height: int) -> str:
    w = CARD_MW if mobile else CARD_W
    d = Doc(w, height, "More on GitHub", text)
    _card_frame(d, col, 1.7)
    pad = 12 if mobile else 20
    lines = wrap(text, 10 if mobile else 11, w - 2 * pad, "mono")
    ty = height / 2 - (len(lines) - 1) * 7
    for ln in lines:
        d.text(pad, ty, ln, 10 if mobile else 11, "mono", C["muted"])
        ty += 14
    return d.render()


def build_row(b: dict, mobile: bool = False) -> str:
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    desc_txt = b.get("description") or "No description on GitHub."
    d = Doc(w, 58, b["name"], f"{b['name']}: {desc_txt} {b.get('language') or ''}".strip())
    _frame(d, "middle")
    d.text(pad, 26, b["name"], 13.5, "sans-semi", spacing=-0.2)
    if b.get("language"):
        d.text(w - pad, 25, b["language"], 9.5, "mono", C["text2"], anchor="end")
    d.text(pad, 45, _clamp(desc_txt, 10.5, w - 2 * pad, 1)[0], 10.5, "sans", C["text2"])
    return d.render()


# ---------------------------------------------------------- contributions
def contributions_alt(stats: dict) -> str:
    total, cur, lng = stats.get("total"), stats.get("current_streak"), stats.get("longest_streak")
    return (f"Contributions, last 12 months: {fmt_int(total)}; current streak {fmt_int(cur)} days; "
            f"longest streak {fmt_int(lng)} days. May include private contributions.")


def contributions(cal: dict | None, stats: dict, index: str, mobile: bool = False) -> str:
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    total, cur, lng = stats.get("total"), stats.get("current_streak"), stats.get("longest_streak")
    desc = contributions_alt(stats)
    step, cell, gx = (7.1, 5.8, pad) if mobile else (14.6, 11.6, 62)
    spark_y, spark_h = (62, 26) if mobile else (66, 30)
    gy = spark_y + spark_h + 22
    sy = gy + 7 * step + (30 if mobile else 34)
    H = sy + (22 if mobile else 24)
    d = Doc(w, H, "Contributions, last 12 months", desc)
    _frame(d, "middle")
    _header(d, index, "Contributions", "last 12 months", pad)
    d.style(REVEAL + ".wk{animation:rv .35s ease backwards}" + GROWY +
            ".sp{transform-box:fill-box;transform-origin:center bottom;animation:gy .6s ease backwards}")
    weeks = cal["weeks"] if cal else []
    wk_tot = [sum(x["contributionCount"] for x in wk["contributionDays"]) for wk in weeks]
    peak = max(wk_tot) if wk_tot else 1
    d.text(gx, spark_y - 8, f"weekly volume, peak {peak}", 9.5, "mono", C["text2"])
    base = spark_y + spark_h
    for i, t in enumerate(wk_tot):
        bh = max(1, t / peak * spark_h)
        d.add(f'<rect class="sp" style="animation-delay:{i * .015:.3f}s" x="{gx + i * step:.1f}" '
              f'y="{base - bh:.1f}" width="{cell}" height="{bh:.1f}" '
              f'fill="{"#FFFFFF" if t == peak else "#3F3F46"}"/>')
    d.add(f'<line x1="{gx}" y1="{base + .5}" x2="{gx + len(weeks) * step - (step - cell):.1f}" '
          f'y2="{base + .5}" stroke="{C["border"]}"/>')
    last_x, seen = -99, None
    for i, wk in enumerate(weeks):
        m = dt.date.fromisoformat(wk["contributionDays"][0]["date"]).strftime("%b").lower()
        if m != seen:
            x = gx + i * step
            if x - last_x > (26 if mobile else 30):
                d.text(x, gy - 8, m, 9 if mobile else 10, "mono", C["text2"])
                last_x = x
            seen = m
    if not mobile:
        for row, lab in ((1, "mon"), (3, "wed"), (5, "fri")):
            d.text(pad, gy + row * step + cell - 2, lab, 9.5, "mono", C["text2"])
    lvl = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    for i, wk in enumerate(weeks):
        d.add(f'<g class="wk" style="animation-delay:{i * 0.02:.3f}s">')
        for day in wk["contributionDays"]:
            row = dt.date.fromisoformat(day["date"]).isoweekday() % 7
            d.add(f'<rect x="{gx + i * step:.1f}" y="{gy + row * step:.1f}" width="{cell}" '
                  f'height="{cell}" rx="1.5" fill="{LEVELS[lvl.get(day["contributionLevel"], 0)]}">'
                  f'<title>{day["date"]}: {day["contributionCount"]}</title></rect>')
        d.add("</g>")
    items = [(fmt_int(total), "contributions"), (fmt_int(cur), "current streak, days"),
             (fmt_int(lng), "longest streak, days")]
    d.add(f'<line x1="{pad}" y1="{sy - 22}" x2="{w - pad}" y2="{sy - 22}" stroke="{C["border"]}"/>')
    if mobile:
        cw = (w - 2 * pad) / 3
        for j, (v, lab) in enumerate(items):
            d.text(pad + j * cw, sy, v, 17, "sans-semi")
            d.text(pad + j * cw, sy + 17, lab.replace(", days", ""), 9, "mono", C["text2"])
    else:
        x = pad
        for v, lab in items:
            d.text(x, sy, v, 19, "sans-semi")
            vw = text_width(v, 19, "sans-semi")
            d.text(x + vw + 8, sy - 1, lab, 10.5, "mono", C["text2"])
            x += vw + 8 + text_width(lab, 10.5, "mono") + 34
        lx = w - pad - 5 * 15 - 30
        d.text(lx - 8, sy - 1, "less", 10, "mono", C["text2"], anchor="end")
        for k, col in enumerate(LEVELS):
            d.add(f'<rect x="{lx + k * 15}" y="{sy - 11}" width="11" height="11" rx="1.5" fill="{col}"/>')
        d.text(lx + 79, sy - 1, "more", 10, "mono", C["text2"])
    return d.render()


# --------------------------------------------------------------- languages
SHADES = ["#FFFFFF", "#D4D4D8", "#A1A1AA", "#71717A", "#52525B", "#3F3F46"]


def languages_alt(langs) -> str:
    total = sum(b for _, b in langs) if langs else 0
    if not total:
        return "Languages by bytes."
    shown = list(langs[:12])
    if len(langs) > 12:
        shown.append((f"Other ({len(langs) - 12})", sum(b for _, b in langs[12:])))
    return ("Languages by bytes across public non-fork repositories: " + "; ".join(
        f"{n} {b / total * 100:.1f}% ({fmt_bytes(b)})" for n, b in shown) + ".")


def languages(langs, note: str, index: str, mobile: bool = False) -> str:
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    total = sum(b for _, b in langs) if langs else 0
    shown = list(langs[:12]) if langs else []
    if langs and len(langs) > 12:
        shown.append((f"Other ({len(langs) - 12})", sum(b for _, b in langs[12:])))
    desc = languages_alt(langs)
    row = 24
    note_lines = wrap(note, 10, w - 2 * pad, "mono")
    ty = 100
    H = ty + row * max(len(shown), 1) + 10 + 15 * len(note_lines) + 6
    d = Doc(w, H, "Languages by bytes", desc)
    _frame(d, "middle")
    _header(d, index, "Languages", f"{fmt_bytes(total)} of code" if total else "", pad)
    d.style(GROW + f".bar{{transform-box:fill-box;transform-origin:left center;"
            f"animation:gr 1s {EASE} backwards}}")
    bx, bw, by = pad, w - 2 * pad, 62
    x = bx
    for i, (n, b) in enumerate(shown):
        sw = bw * b / total
        d.add(f'<rect class="bar" style="animation-delay:{i * .06:.2f}s" x="{x:.1f}" y="{by}" '
              f'width="{max(sw - 1.5, .8):.1f}" height="12" fill="{SHADES[min(i, len(SHADES) - 1)]}"/>')
        x += sw
    c_pct = w - pad - (74 if mobile else 116)
    for i, (n, b) in enumerate(shown):
        y = ty + i * row
        sh = SHADES[min(i, len(SHADES) - 1)]
        d.add(f'<rect x="{pad}" y="{y - 8}" width="8" height="8" fill="{sh}"/>')
        d.text(pad + 18, y, n, 12, "sans", C["text"])
        if not mobile:
            lead_x1 = pad + 18 + text_width(n, 12) + 8
            d.add(f'<line x1="{lead_x1:.0f}" y1="{y - 4}" x2="{c_pct - 60}" y2="{y - 4}" '
                  f'stroke="{C["border"]}" stroke-dasharray="1 4"/>')
        d.text(c_pct, y, f"{b / total * 100:.1f}%", 11.5, "mono", C["text"], anchor="end")
        d.text(w - pad, y, fmt_bytes(b), 11.5 if not mobile else 10.5, "mono", C["text2"], anchor="end")
    ny = ty + len(shown) * row + 10
    d.add(f'<line x1="{pad}" y1="{ny - 12}" x2="{w - pad}" y2="{ny - 12}" stroke="{C["border"]}"/>')
    for j, ln in enumerate(note_lines):
        d.text(pad, ny + 3 + j * 15, ln, 10, "mono", C["text2"])
    return d.render()


# ---------------------------------------------------------------- activity
def _activity_tiles(a: dict) -> list:
    return [
        ("public repos", a.get("public_repos"), "public"),
        ("stars received", a.get("stars"), "non-fork repos"),
        ("forks received", a.get("forks"), "non-fork repos"),
        ("commits", a.get("commits"), "public, search index"),
        ("pull requests", a.get("prs"), "public"),
        ("issues", a.get("issues"), "public"),
        ("contributions, all time", a.get("contrib_all"),
         "may include private" + (", partial" if a.get("contrib_all_partial") else "")),
        ("contributions, 12 months", a.get("contrib_year"), "may include private"),
    ]


def activity_alt(a: dict, rows: list[dict]) -> str:
    tiles = _activity_tiles(a)

    def stars(n):
        return f"{fmt_int(n)} star" + ("" if n == 1 else "s")

    return ("Activity. " + "; ".join(f"{t}: {fmt_int(v)} ({n})" for t, v, n in tiles) + ". Projects: "
            + "; ".join(f"{r['name']} {fmt_int(r['commits'])} commits by me, {stars(r['stars'])}, "
                        f"last push {r['pushed'] or 'N/A'}" for r in rows) + ".")


def activity(a: dict, rows: list[dict], index: str, mobile: bool = False) -> str:
    tiles = _activity_tiles(a)
    desc = activity_alt(a, rows)
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    cols = 2 if mobile else 4
    cw = (w - 2 * pad) / cols
    ch = 68
    nrows = (len(tiles) + cols - 1) // cols
    t0 = 62
    table_y = t0 + nrows * ch + 20
    H = table_y + 26 + 30 * len(rows) + 34
    d = Doc(w, H, "Activity", desc)
    _frame(d, "bottom")
    _header(d, index, "Activity", "" if mobile else "public GitHub data", pad)
    d.style("@keyframes act{from{opacity:0;transform:translateY(7px)}"
            "to{opacity:1;transform:translateY(0)}}"
            ".act{animation:act .55s cubic-bezier(.22,.61,.36,1) backwards}")
    for i, (label, val, note) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = pad + c * cw, t0 + r * ch
        if c:
            d.add(f'<line x1="{x:.1f}" y1="{y + 6}" x2="{x:.1f}" y2="{y + ch - 8}" '
                  f'stroke="{C["border"]}"/>')
        if r:
            d.add(f'<line x1="{x + (0 if c == 0 else 12):.1f}" y1="{y}" x2="{x + cw - 12:.1f}" '
                  f'y2="{y}" stroke="{C["border"]}" stroke-dasharray="2 4"/>')
        ix = x + (0 if c == 0 else 16)
        d.text(ix, y + 20, label, 10, "mono", C["text2"])
        d.text(ix, y + 48, fmt_int(val), 23, "sans-semi",
               C["text"] if val is not None else C["text2"], spacing=-0.5,
               cls="act", extra=f'style="animation-delay:{i * .06:.2f}s"')
        d.text(ix, y + 63, note, 9, "mono", C["muted"])
    colx = [pad, 200, 280, w - pad] if mobile else [pad, 400, 556, w - pad]
    d.add(f'<rect x="{pad}" y="{table_y - 4}" width="{w - 2 * pad}" height="26" fill="{C["raised"]}"/>')
    for j, hd in enumerate(["project", "my commits", "stars", "last push"]):
        d.text(colx[j] + (10 if j == 0 else 0) - (10 if j == 3 else 0), table_y + 13, hd, 10,
               "mono", C["text2"], anchor="end" if j == 3 else "start")
    for i, r in enumerate(rows):
        y = table_y + 46 + i * 30
        d.text(colx[0] + 10, y, r["name"], 12.5, "sans-semi")
        d.text(colx[1], y, fmt_int(r["commits"]), 12, "mono",
               C["text"] if r["commits"] is not None else C["text2"],
               cls="act", extra=f'style="animation-delay:{.4 + i * .08:.2f}s"')
        d.text(colx[2], y, fmt_int(r["stars"]), 12, "mono",
               C["text"] if r["stars"] is not None else C["text2"],
               cls="act", extra=f'style="animation-delay:{.48 + i * .08:.2f}s"')
        d.text(colx[3] - 10, y, r["pushed"] or "N/A", 12, "mono", C["text2"], anchor="end")
        d.add(f'<line x1="{pad}" y1="{y + 12}" x2="{w - pad}" y2="{y + 12}" '
              f'stroke="{C["border"]}" stroke-opacity=".6"/>')
    note = "my commits: default-branch commits linked to this account. N/A: the API did not return the figure."
    nl = wrap(note, 10, w - 2 * pad, "mono")
    for j, ln in enumerate(nl):
        d.text(pad, H - 16 - (len(nl) - 1 - j) * 14, ln, 10, "mono", C["muted"])
    return d.render()
