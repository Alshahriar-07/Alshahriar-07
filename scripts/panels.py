"""Panels: one continuous profile card.

Every slice is a separate SVG so project links stay clickable, and every slice
is cropped to its own content: no fixed heights, no transparent margins.
Slices draw only their own edges (rounded at the very top and bottom, side
borders in between, one 1px separator where two sections meet), so stacking
them in a single <p> reads as one card.

Motion is deliberately small: one headline reveal and light sweep, a slow
workflow signal, a slow button shine, and one-time entrance reveals for data.
Nothing depends on an animation to be visible.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

from svgkit import C, EASE, LEVELS, Doc, fmt_bytes, fmt_int, png_data_uri, text_width, wrap

ROOT = Path(__file__).resolve().parent
W, MW = 880, 420
CARD_W, CARD_MW = 440, 180   # project card slices, one per grid column
PAD, MPAD = 28, 20
R = 12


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


def _header(d: Doc, title: str, pad: int = PAD):
    d.text(pad, 30, title, 14.5, "sans-semi")
    d.add(f'<line x1="{pad}" y1="43.5" x2="{d.w - pad}" y2="43.5" stroke="{C["border"]}"/>')


def band(title: str, mobile: bool = False) -> str:
    """A slim slice that opens a section (used before the project grid)."""
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    d = Doc(w, 52, title)
    _frame(d, "middle")
    _header(d, title, pad)
    return d.render()


def band_alt(title: str, cfg: dict) -> str:
    return f"{title}: " + ", ".join(p["name"] for p in cfg["projects"]) + "."


# ------------------------------------------------------------------- hero
def hero_alt(cfg: dict, hs: dict) -> str:
    bits = ["Al Shahriar Sowan.", cfg["headline"]]
    if hs.get("public_repos") is not None:
        bits.append(f"{fmt_int(hs['public_repos'])} public repositories.")
    if hs.get("projects") is not None:
        bits.append(f"{fmt_int(hs['projects'])} public projects.")
    bits.append("Contact me.")
    return " ".join(bits)


def hero(cfg: dict, hs: dict, mobile: bool = False) -> str:
    w = MW if mobile else W
    h = 264 if mobile else 276
    pad = MPAD if mobile else PAD
    top = 20 if mobile else 28
    logo = 40 if mobile else 44
    desc = hero_alt(cfg, hs)

    d = Doc(w, h, cfg["headline"], desc)
    _frame(d, "top")

    # Official AS logo from the website, used exactly as published.
    d.add(f'<image x="{pad}" y="{top}" width="{logo}" height="{logo}" '
          f'preserveAspectRatio="xMidYMid meet" href="{png_data_uri(ROOT / "data" / "logo_as.png")}"/>')
    d.text(pad + logo + 14, top + logo / 2 + 4.8, "Al Shahriar Sowan", 13.5,
           "sans-semi", C["text"], spacing=-0.1)

    if mobile:
        lines = ["I turn ideas into", "software products."]
        ys = (118, 151)
        clip = "".join(d.text_markup(pad, y, t, 31, "sans-semi", spacing=-0.9)
                       for t, y in zip(lines, ys))
        d.add(f'<defs><clipPath id="hlclip">{clip}</clipPath>'
              '<linearGradient id="sh" x1="0" y1="0" x2="1" y2="0">'
              '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
              '<stop offset=".42" stop-color="#FFFFFF" stop-opacity="0"/>'
              '<stop offset=".5" stop-color="#FFFFFF" stop-opacity=".85"/>'
              '<stop offset=".58" stop-color="#FFFFFF" stop-opacity="0"/>'
              '<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient></defs>')
        d.text(pad, ys[0], lines[0], 31, "sans-semi", C["text"], spacing=-0.9, cls="hla")
        d.text(pad, ys[1], lines[1], 31, "sans-semi", C["text"], spacing=-0.9, cls="hlb")
        sheen_y = ys[0] - 40
        sheen_h = 76
        sweep = w + 700
        stat_y, val_y, second_x = 206, 234, pad + 140
        close = "#EDEDED"
    else:
        line = cfg["headline"]
        y = 150
        clip = d.text_markup(pad, y, line, 46, "sans-semi", spacing=-1.6)
        d.add(f'<defs><clipPath id="hlclip">{clip}</clipPath>'
              '<linearGradient id="sh" x1="0" y1="0" x2="1" y2="0">'
              '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
              '<stop offset=".42" stop-color="#FFFFFF" stop-opacity="0"/>'
              '<stop offset=".5" stop-color="#FFFFFF" stop-opacity=".85"/>'
              '<stop offset=".58" stop-color="#FFFFFF" stop-opacity="0"/>'
              '<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient></defs>')
        d.text(pad, y, line, 46, "sans-semi", C["text"], spacing=-1.6, cls="hla")
        sheen_y = y - 50
        sheen_h = 86
        sweep = w + 900
        stat_y, val_y, second_x = 204, 235, pad + 150
        close = "#050505"

    d.style(
        "@keyframes hla{from{opacity:0;transform:translateY(9px)}to{opacity:1;transform:translateY(0)}}"
        "@keyframes hlb{from{opacity:0;transform:translateY(9px)}to{opacity:1;transform:translateY(0)}}"
        ".hla{animation:hla .8s cubic-bezier(.22,.61,.36,1) .05s backwards}"
        ".hlb{animation:hlb .8s cubic-bezier(.22,.61,.36,1) .18s backwards}"
        f"@keyframes swp{{0%{{transform:translateX(0);opacity:0}}10%{{opacity:1}}"
        f"55%{{opacity:1}}100%{{transform:translateX({sweep}px);opacity:0}}}}"
        ".swp{opacity:0;animation:swp 2.4s ease-in-out .85s 1 forwards}")
    d.add(f'<g clip-path="url(#hlclip)"><rect class="swp" x="{pad - 380}" y="{sheen_y}" '
          f'width="300" height="{sheen_h}" fill="url(#sh)"/></g>')

    # Only the two real, fetched figures. No taglines, no repeated counts.
    d.text(pad, stat_y, "REPOS", 9.5, "mono", C["muted"], spacing=1.4)
    d.text(pad, val_y, fmt_int(hs.get("public_repos")), 25, "sans-semi",
           C["text"], spacing=-0.5)
    d.add(f'<line x1="{pad + 122}" y1="{stat_y - 10}" x2="{pad + 122}" y2="{val_y + 3}" '
          f'stroke="{C["border"]}"/>')
    d.text(second_x, stat_y, "PROJECTS", 9.5, "mono", C["muted"], spacing=1.4)
    d.text(second_x, val_y, fmt_int(hs.get("projects")), 25, "sans-semi",
           C["text"], spacing=-0.5)
    return d.render()


# ---------------------------------------------------------------- contact
CONTACT_URL = "https://alshahriarsowan.runs-on.dev/contact"


def contact_alt() -> str:
    return "Contact me. Opens the contact page."


def contact(mobile: bool = False) -> str:
    """A separate linked slice: links inside an SVG used as an <img> do not
    work, so the README wraps this whole slice in the anchor instead."""
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    h = 64 if mobile else 76
    pill_h = 40 if mobile else 44
    d = Doc(w, h, "Contact me", contact_alt())
    _frame(d, "middle")
    tw = text_width("Contact me", 13.5, "sans-semi")
    pill_w = tw + (18 if mobile else 22) * 2 + 16
    x, y = pad, (h - pill_h) / 2
    d.style(f"@keyframes swn{{0%,58%{{transform:translateX(0);opacity:0}}"
            f"62%{{opacity:1}}76%{{opacity:1}}"
            f"82%,100%{{transform:translateX({pill_w + 300:.1f}px);opacity:0}}}}"
            ".swn{opacity:0;animation:swn 15s ease-in-out infinite}")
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


# --------------------------------------------------------------- workflow
def workflow_alt(cfg: dict) -> str:
    steps = "; ".join(f"{i:02d} {s['title']}: {s['description']}"
                      for i, s in enumerate(cfg["workflow"], 1))
    return f"What I do: {steps}."


def workflow(cfg: dict, mobile: bool = False) -> str:
    if mobile:
        return _workflow_mobile(cfg)
    steps = cfg["workflow"]
    cols = len(steps)
    gap = 14.0
    slot = (W - 2 * PAD - gap * (cols - 1)) / cols
    xs = [PAD + i * (slot + gap) for i in range(cols)]
    line_y = 78.0
    title_y = 120.0
    desc_y = 142.0
    wrapped = [wrap(s["description"], 10.5, slot - 4, "sans") for s in steps]
    rows = max(len(w) for w in wrapped)
    H = desc_y + 15.5 * (rows - 1) + 30
    period = 16.0
    travel = xs[-1] - xs[0]
    d = Doc(W, H, "What I Do", workflow_alt(cfg))
    _frame(d, "middle")
    _header(d, "What I Do")

    d.style(
        "@keyframes sn{0%,100%{fill:#0D0D0D;stroke:#3F3F46}3%,10%{fill:#3FB950;stroke:#3FB950}"
        "18%{fill:#0D0D0D;stroke:#3F3F46}}"
        f".sn{{animation:sn {period}s linear infinite}}"
        "@keyframes nm{0%,100%{fill:#71717A}3%,10%{fill:#3FB950}18%{fill:#71717A}}"
        f".nm{{animation:nm {period}s linear infinite}}"
        f"@keyframes sig{{0%{{transform:translateX(0);opacity:0}}1.5%{{opacity:1}}"
        f"94%{{opacity:1}}98%,100%{{transform:translateX({travel:.1f}px);opacity:0}}}}"
        f".sig{{opacity:0;animation:sig {period}s linear infinite}}")

    d.add(f'<line x1="{xs[0]:.1f}" y1="{line_y}" x2="{xs[-1]:.1f}" y2="{line_y}" '
          f'stroke="{C["border"]}" stroke-width="1.5"/>')
    for i, (s, lines) in enumerate(zip(steps, wrapped)):
        delay = i * period / cols
        d.add(f'<rect class="sn" style="animation-delay:{delay:.3f}s" x="{xs[i] - 3.5:.1f}" '
              f'y="{line_y - 3.5}" width="7" height="7" rx="1" fill="{C["card"]}" '
              f'stroke="#3F3F46" transform="rotate(45 {xs[i]:.1f} {line_y})"/>')
        d.text(xs[i] + 14, line_y + 3.5, f"{i + 1:02d}", 10, "mono", C["muted"],
               cls="nm", extra=f'style="animation-delay:{delay:.3f}s"')
        d.text(xs[i], title_y, s["title"], 16, "sans-semi", C["text"], spacing=-0.3)
        ty = desc_y
        for ln in lines:
            d.text(xs[i], ty, ln, 10.5, "sans", C["text2"])
            ty += 15.5
    d.add(f'<g class="sig"><circle cx="{xs[0]:.1f}" cy="{line_y}" r="7" '
          f'fill="{C["accent"]}" fill-opacity=".14"/><circle cx="{xs[0]:.1f}" cy="{line_y}" '
          f'r="2.6" fill="{C["accent"]}"/></g>')
    return d.render()


def _workflow_mobile(cfg: dict) -> str:
    steps = cfg["workflow"]
    pad, rail, tx = MPAD, 32, 50
    avail = MW - tx - pad
    blocks, y = [], 64.0
    for s in steps:
        lines = wrap(s["description"], 11.5, avail, "sans")
        hgt = 42 + 15 * len(lines) + 14
        blocks.append((y, hgt, lines))
        y += hgt
    H = y + 8
    period = 16.0
    mids = [b[0] + 16 for b in blocks]
    travel = mids[-1] - mids[0]
    d = Doc(MW, H, "What I Do", workflow_alt(cfg))
    _frame(d, "middle")
    _header(d, "What I Do", pad)

    d.style(
        "@keyframes sn{0%,100%{fill:#0D0D0D;stroke:#3F3F46}3%,10%{fill:#3FB950;stroke:#3FB950}"
        "18%{fill:#0D0D0D;stroke:#3F3F46}}"
        f".sn{{animation:sn {period}s linear infinite}}"
        "@keyframes nm{0%,100%{fill:#71717A}3%,10%{fill:#3FB950}18%{fill:#71717A}}"
        f".nm{{animation:nm {period}s linear infinite}}"
        f"@keyframes sig{{0%{{transform:translateY(0);opacity:0}}1.5%{{opacity:1}}"
        f"94%{{opacity:1}}98%,100%{{transform:translateY({travel:.1f}px);opacity:0}}}}"
        f".sig{{opacity:0;animation:sig {period}s linear infinite}}")

    d.add(f'<line x1="{rail}" y1="{mids[0]}" x2="{rail}" y2="{mids[-1]}" '
          f'stroke="{C["border"]}" stroke-width="1.5"/>')
    for i, (s, (by, bh, lines)) in enumerate(zip(steps, blocks)):
        delay = i * period / len(steps)
        d.add(f'<rect class="sn" style="animation-delay:{delay:.3f}s" x="{rail - 3.5}" '
              f'y="{mids[i] - 3.5}" width="7" height="7" rx="1" fill="{C["card"]}" '
              f'stroke="#3F3F46" transform="rotate(45 {rail} {mids[i]:.1f})"/>')
        d.text(tx, by + 21, f"{i + 1:02d}", 10.5, "mono", C["muted"],
               cls="nm", extra=f'style="animation-delay:{delay:.3f}s"')
        d.text(tx + 28, by + 21, s["title"], 16.5, "sans-semi", C["text"], spacing=-0.3)
        ty = by + 43
        for ln in lines:
            d.text(tx, ty, ln, 11.5, "sans", C["text2"])
            ty += 15
    d.add(f'<g class="sig"><circle cx="{rail}" cy="{mids[0]}" r="7" '
          f'fill="{C["accent"]}" fill-opacity=".14"/><circle cx="{rail}" cy="{mids[0]}" '
          f'r="2.6" fill="{C["accent"]}"/></g>')
    return d.render()


# ------------------------------------------------------------------ stack
def _lum(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _chip(d: Doc, x, y, name, icons):
    ic = icons.get(name)
    tw = text_width(name, 12.5)
    w = (36 if ic else 15) + tw + 14
    d.add(f'<rect x="{x}" y="{y}" width="{w:.1f}" height="32" rx="{R}" fill="{C["base"]}" '
          f'stroke="{C["border"]}"/>')
    if ic:
        fill = "#FFFFFF" if _lum(ic["hex"]) < 0.18 else f'#{ic["hex"]}'
        d.add(f'<svg x="{x + 11}" y="{y + 7}" width="17" height="17" viewBox="0 0 24 24">'
              f'<path fill="{fill}" d="{ic["path"]}"/></svg>')
        d.text(x + 36, y + 20.5, name, 12.5, "sans", C["text"])
    else:  # no official icon: plain text chip, no invented glyph
        d.text(x + 15, y + 20.5, name, 12.5, "sans", C["text"])
    return w


def stack_alt(cfg: dict) -> str:
    return "Tech stack. " + " ".join(
        f"{g['group']}: {', '.join(g['items'])}." for g in cfg["stack"])


def stack(cfg: dict, icons: dict, mobile: bool = False) -> str:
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
    _header(d, "Tech Stack", pad)
    for gi, (g, gy, items) in enumerate(rows):
        if mobile:
            d.text(pad, gy - 8, g["group"].lower(), 10.5, "mono", C["text2"])
        else:
            d.text(pad, gy + 20, g["group"].lower(), 11.5, "mono", C["text2"])
            if gi:
                d.add(f'<line x1="{pad}" y1="{gy - 7.5}" x2="{w - pad}" y2="{gy - 7.5}" '
                      f'stroke="{C["border"]}" stroke-dasharray="2 4"/>')
        for x, iy, name in items:
            _chip(d, x, iy, name, icons)
    return d.render()


# --------------------------------------------------------------- projects
def _card_frame(d: Doc, col: int):
    """col 0 = left column (left edge only), col 1 = right column (left edge is
    the divider, plus the card's right edge)."""
    w, h = d.w, d.h
    d.add(f'<rect x="0" y="0" width="{w}" height="{h}" fill="{C["card"]}"/>')
    path = f"M0.5 0V{h}"
    if col:
        path += f"M{w - 0.5} 0V{h}"
    d.add(f'<path d="{path}" fill="none" stroke="{C["border"]}"/>')
    d.add(f'<line x1="0" y1="0.5" x2="{w}" y2="0.5" stroke="{C["border"]}"/>')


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


def _card_meta(meta: dict, kind: str = ""):
    bits = []
    if kind:
        bits.append(kind)
    if meta.get("stars") is not None:
        bits.append(f"{fmt_int(meta['stars'])} star" + ("s" if meta["stars"] != 1 else ""))
    if meta.get("language"):
        bits.append(meta["language"])
    if meta.get("pushed"):
        bits.append(f"pushed {meta['pushed']}")
    return " \u00b7 ".join(bits) or meta.get("full_name", "")


def _host(p: dict, meta: dict) -> str:
    return (p.get("live") or f"github.com/{meta['full_name']}").split("//")[-1].rstrip("/")


def project_alt(p: dict, meta: dict) -> str:
    kind = f"{p['kind']}. " if p.get("kind") else ""
    return f"{p['name']}: {kind}{p['description']} {_host(p, meta)}."


def project_card(p: dict, meta: dict, mobile: bool, col: int, height: int) -> str:
    pad = 12 if mobile else 20
    w = CARD_MW if mobile else CARD_W
    icon = 30 if mobile else 52
    d = Doc(w, height, p["name"], project_alt(p, meta))
    _card_frame(d, col)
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
        d.text(tx, pad + 36, _fit(_host(p, meta), 9.5, w - tx - pad), 9.5, "mono", C["text2"])
        y = 92
        for ln in _clamp(p["description"], 12.5, w - 2 * pad, 3):
            d.text(pad, y, ln, 12.5, "sans", C["text2"])
            y += 17
        meta_txt = _fit(_card_meta(meta, p.get("kind", "")), 9.5, w - 2 * pad)
        d.text(pad, height - 14, meta_txt, 9.5, "mono", C["muted"])
    return d.render()


# ---------------------------------------------------------- contributions
def contributions_alt(stats: dict) -> str:
    total, cur, lng = stats.get("total"), stats.get("current_streak"), stats.get("longest_streak")
    return (f"Contributions, last 12 months: {fmt_int(total)}; current streak {fmt_int(cur)} days; "
            f"longest streak {fmt_int(lng)} days. May include private contributions.")


def contributions(cal: dict | None, stats: dict, mobile: bool = False) -> str:
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    total, cur, lng = stats.get("total"), stats.get("current_streak"), stats.get("longest_streak")
    desc = contributions_alt(stats)
    step, cell, gx = (7.1, 5.8, pad) if mobile else (14.6, 11.6, 62)
    spark_y, spark_h = (60, 26) if mobile else (64, 30)
    gy = spark_y + spark_h + 22
    sy = gy + 7 * step + (30 if mobile else 34)
    H = sy + (22 if mobile else 24)
    d = Doc(w, H, "Contributions, last 12 months", desc)
    _frame(d, "middle")
    _header(d, "Contributions", pad)
    d.style("@keyframes rv{from{opacity:0}to{opacity:1}}"
            ".wk{animation:rv .35s ease backwards}"
            "@keyframes gy{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
            ".sp{transform-box:fill-box;transform-origin:center bottom;"
            "animation:gy .6s ease backwards}")
    weeks = cal["weeks"] if cal else []
    wk_tot = [sum(x["contributionCount"] for x in wk["contributionDays"]) for wk in weeks]
    peak = max(wk_tot) if wk_tot else 1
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
    lvl = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
           "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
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


def languages(langs, mobile: bool = False) -> str:
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    total = sum(b for _, b in langs) if langs else 0
    shown = list(langs[:12]) if langs else []
    if langs and len(langs) > 12:
        shown.append((f"Other ({len(langs) - 12})", sum(b for _, b in langs[12:])))
    desc = languages_alt(langs)
    row = 24
    ty = 96
    H = ty + row * max(len(shown), 1) + 8
    d = Doc(w, H, "Languages by bytes", desc)
    _frame(d, "middle")
    _header(d, "Languages", pad)
    d.style("@keyframes gr{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
            ".bar{transform-box:fill-box;transform-origin:left center;"
            "animation:gr 1s cubic-bezier(.22,.61,.36,1) backwards}")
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
        d.text(w - pad, y, fmt_bytes(b), 11.5 if not mobile else 10.5, "mono",
               C["text2"], anchor="end")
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
                        f"last push {r['pushed'] or 'unavailable'}" for r in rows) + ".")


def activity(a: dict, rows: list[dict], mobile: bool = False) -> str:
    tiles = _activity_tiles(a)
    desc = activity_alt(a, rows)
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    cols = 2 if mobile else 4
    cw = (w - 2 * pad) / cols
    ch = 68
    nrows = (len(tiles) + cols - 1) // cols
    t0 = 62
    table_y = t0 + nrows * ch + 18
    H = table_y + 52 + 30 * len(rows)
    d = Doc(w, H, "Activity", desc)
    _frame(d, "bottom")
    _header(d, "GitHub Activity", pad)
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
        d.text(colx[3] - 10, y, r["pushed"] or "\u2014", 12, "mono", C["text2"], anchor="end")
        d.add(f'<line x1="{pad}" y1="{y + 12}" x2="{w - pad}" y2="{y + 12}" '
              f'stroke="{C["border"]}" stroke-opacity=".6"/>')
    return d.render()
