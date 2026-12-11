"""Panel renderers. Each returns an SVG string. Desktop panels are 880 wide,
mobile variants 420 wide. All motion is CSS, disabled by
prefers-reduced-motion, and every element is visible without animation."""
from __future__ import annotations

import datetime as dt
import math
from pathlib import Path

from svgkit import C, EASE, LEVELS, Doc, fmt_bytes, fmt_int, png_data_uri, text_width, wrap

ROOT = Path(__file__).resolve().parent
W, MW = 880, 420

SPIN = "@keyframes spin{to{transform:rotate(360deg)}}"
FLOAT = "@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-3px)}}"
REVEAL = "@keyframes rv{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}"
GROW = "@keyframes gr{from{transform:scaleX(0)}to{transform:scaleX(1)}}"


def _icon_tile(d: Doc, x, y, size, icon_path: Path, pad=6, r=12):
    d.add(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{r}" '
          f'fill="{C["raised"]}" stroke="{C["border"]}"/>')
    inner = size - 2 * pad
    d.add(f'<image x="{x + pad}" y="{y + pad}" width="{inner}" height="{inner}" '
          f'preserveAspectRatio="xMidYMid meet" href="{png_data_uri(icon_path)}"/>')


def _header(d: Doc, title: str, right: str = "", x=28, y=44):
    d.text(x, y, title, 18, "sans-semi")
    if right:
        d.text(d.w - x, y, right, 11, "mono", C["text2"], anchor="end")


# --------------------------------------------------------------------- hero
def hero(cfg: dict, mobile: bool = False) -> str:
    projects = cfg["projects"]
    names = ", ".join(p["name"] for p in projects)
    w, h = (MW, 400) if mobile else (W, 320)
    d = Doc(w, h, "I turn ideas into shipped software.",
            f"Hero panel. Headline: I turn ideas into shipped software. "
            f"Project icons orbiting: {names}.")
    d.panel()
    d.style(SPIN + ".orb{transform-box:view-box;animation:spin linear infinite}"
            ".up{transform-box:fill-box;transform-origin:center;animation:spin linear infinite reverse}")
    l1, l2 = cfg["headline"]
    flow = "plan → orchestrate → build → design → ship"
    if mobile:
        d.text(w / 2, 70, l1, 32, "sans-semi", anchor="middle", spacing=-0.6)
        d.text(w / 2, 110, l2, 32, "sans-semi", anchor="middle", spacing=-0.6)
        d.text(w / 2, 144, flow, 10.5, "mono", C["text2"], anchor="middle")
        cx, cy, radii, sizes = w / 2, 272, (42, 76, 108), (34, 46, 38)
    else:
        d.text(44, 132, l1, 46, "sans-semi", spacing=-1.2)
        d.text(44, 186, l2, 46, "sans-semi", spacing=-1.2)
        d.text(46, 232, flow, 13, "mono", C["text2"])
        cx, cy, radii, sizes = 690, 160, (62, 102, 140), (40, 58, 44)
    # orbits, dashed outer ring reads as the farthest plane
    for i, r in enumerate(radii):
        dash = ' stroke-dasharray="2 5"' if i == 2 else ""
        d.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{C["border"]}"{dash}/>')
    d.add(f'<circle cx="{cx}" cy="{cy}" r="3" fill="{C["text"]}"/>'
          f'<circle cx="{cx}" cy="{cy}" r="12" fill="none" stroke="{C["border"]}"/>')
    # depth: middle orbit is nearest (largest, full opacity)
    plan = [(1, 64, 1.0, -35, ""), (2, 92, 0.72, 150, "-"), (0, 44, 0.85, 80, "")]
    for (orbit, dur, op, ang, rev), p in zip(plan, projects):
        r, s = radii[orbit], sizes[orbit]
        x = cx + r * math.cos(math.radians(ang)) - s / 2
        y = cy + r * math.sin(math.radians(ang)) - s / 2
        direction = "reverse" if rev else "normal"
        counter = "normal" if rev else "reverse"
        d.add(f'<g class="orb" style="transform-origin:{cx}px {cy}px;animation-duration:{dur}s;'
              f'animation-direction:{direction}" opacity="{op}">'
              f'<g class="up" style="animation-duration:{dur}s;animation-direction:{counter}">')
        _icon_tile(d, round(x, 1), round(y, 1), s, ROOT / p["icon"], pad=max(4, s // 9), r=s // 4)
        d.add("</g></g>")
    return d.render()


# ------------------------------------------------------------- capabilities
def capabilities(cfg: dict, mobile: bool = False) -> str:
    caps = cfg["capabilities"]
    desc = "Capabilities pipeline: " + "; ".join(
        f"{c['title']}: {', '.join(c['lines'])}" for c in caps) + ". Design carries extra weight."
    period = 6.0
    if mobile:
        return _capabilities_mobile(cfg, caps, desc, period)
    widths = [188 if c.get("focus") else 150 for c in caps]
    gap = 14
    x0 = (W - (sum(widths) + gap * (len(caps) - 1))) / 2
    xs, x = [], x0
    for wd in widths:
        xs.append(x)
        x += wd + gap
    centers = [xs[i] + widths[i] / 2 for i in range(len(caps))]
    d = Doc(W, 316, "Capabilities: plan, orchestrate, build, design, ship", desc)
    d.panel()
    _header(d, "Capabilities", "idea → shipped release")
    line_y, card_y, card_h = 92, 116, 172
    d.add(f'<line x1="{centers[0]}" y1="{line_y}" x2="{centers[-1]}" y2="{line_y}" '
          f'stroke="{C["border"]}" stroke-width="2"/>')
    travel = centers[-1] - centers[0]
    d.style(f"@keyframes sig{{0%{{transform:translateX(0);opacity:1}}"
            f"78%{{transform:translateX({travel:.0f}px);opacity:1}}"
            f"90%,100%{{transform:translateX({travel:.0f}px);opacity:0}}}}"
            f".sig{{animation:sig {period}s {EASE} infinite}}"
            "@keyframes ping{0%,100%{transform:scale(1);opacity:.0}6%{transform:scale(1.9);opacity:.5}"
            "18%{transform:scale(2.6);opacity:0}}"
            f".ping{{transform-box:fill-box;transform-origin:center;opacity:0;animation:ping {period}s ease-out infinite}}")
    for i, c in enumerate(caps):
        focus = bool(c.get("focus"))
        cxn, wd, x = centers[i], widths[i], xs[i]
        delay = (centers[i] - centers[0]) / travel * period * 0.78
        # node on the line
        d.add(f'<circle class="ping" cx="{cxn}" cy="{line_y}" r="7" fill="none" stroke="{C["text"]}" '
              f'style="animation-delay:{delay:.2f}s"/>')
        d.add(f'<circle cx="{cxn}" cy="{line_y}" r="{7 if focus else 5}" fill="{C["text"] if focus else C["card"]}" '
              f'stroke="{C["text"] if focus else C["text2"]}" stroke-width="1.5"/>')
        d.add(f'<line x1="{cxn}" y1="{line_y + 8}" x2="{cxn}" y2="{card_y}" stroke="{C["border"]}"/>')
        # card
        stroke = 'stroke="#FFFFFF" stroke-opacity=".55"' if focus else f'stroke="{C["border"]}"'
        d.add(f'<rect x="{x}" y="{card_y}" width="{wd}" height="{card_h}" rx="12" '
              f'fill="{C["raised"] if focus else C["base"]}" {stroke}/>')
        d.text(x + 16, card_y + 26, f"0{i + 1}", 11, "mono", C["text2"])
        if focus:
            tw = text_width("focus", 10, "mono") + 16
            d.add(f'<rect x="{x + wd - 16 - tw}" y="{card_y + 13}" width="{tw}" height="18" rx="9" '
                  f'fill="{C["text"]}"/>')
            d.text(x + wd - 16 - tw / 2, card_y + 25.5, "focus", 10, "mono", C["base"], anchor="middle")
        d.text(x + 16, card_y + 56, c["title"], 19 if focus else 16, "sans-semi")
        ty = card_y + 84
        for ln in c["lines"]:
            for part in wrap(ln, 12.5, wd - 32):
                d.text(x + 16, ty, part, 12.5, "sans", C["text"] if focus else C["text2"])
                ty += 18
    d.add(f'<g class="sig"><circle cx="{centers[0]}" cy="{line_y}" r="11" fill="{C["text"]}" opacity=".12"/>'
          f'<circle cx="{centers[0]}" cy="{line_y}" r="4" fill="{C["text"]}"/></g>')
    return d.render()


def _capabilities_mobile(cfg, caps, desc, period):
    lx, cx0, cw = 34, 58, MW - 58 - 18
    blocks, y = [], 74
    for c in caps:
        lines = [p for ln in c["lines"] for p in wrap(ln, 12.5, cw - 32)]
        hgt = 58 + 18 * len(lines) + (8 if c.get("focus") else 0)
        blocks.append((y, hgt, lines))
        y += hgt + 12
    H = y + 6
    d = Doc(MW, H, "Capabilities: plan, orchestrate, build, design, ship", desc)
    d.panel()
    _header(d, "Capabilities", "", x=20)
    mids = [b[0] + 28 for b in blocks]
    travel = mids[-1] - mids[0]
    d.add(f'<line x1="{lx}" y1="{mids[0]}" x2="{lx}" y2="{mids[-1]}" stroke="{C["border"]}" stroke-width="2"/>')
    d.style(f"@keyframes sig{{0%{{transform:translateY(0);opacity:1}}78%{{transform:translateY({travel:.0f}px);opacity:1}}"
            f"90%,100%{{transform:translateY({travel:.0f}px);opacity:0}}}}.sig{{animation:sig {period}s {EASE} infinite}}")
    for i, (c, (by, bh, lines)) in enumerate(zip(caps, blocks)):
        focus = bool(c.get("focus"))
        d.add(f'<circle cx="{lx}" cy="{mids[i]}" r="{7 if focus else 5}" fill="{C["text"] if focus else C["card"]}" '
              f'stroke="{C["text"] if focus else C["text2"]}" stroke-width="1.5"/>')
        stroke = 'stroke="#FFFFFF" stroke-opacity=".55"' if focus else f'stroke="{C["border"]}"'
        d.add(f'<rect x="{cx0}" y="{by}" width="{cw}" height="{bh}" rx="12" '
              f'fill="{C["raised"] if focus else C["base"]}" {stroke}/>')
        d.text(cx0 + 16, by + 34, c["title"], 18 if focus else 16, "sans-semi")
        d.text(cx0 + cw - 16, by + 33, ("focus · " if focus else "") + f"0{i + 1}", 11, "mono",
               C["text"] if focus else C["text2"], anchor="end")
        ty = by + 58
        for part in lines:
            d.text(cx0 + 16, ty, part, 12.5, "sans", C["text"] if focus else C["text2"])
            ty += 18
    d.add(f'<g class="sig"><circle cx="{lx}" cy="{mids[0]}" r="10" fill="{C["text"]}" opacity=".12"/>'
          f'<circle cx="{lx}" cy="{mids[0]}" r="4" fill="{C["text"]}"/></g>')
    return d.render()


# -------------------------------------------------------------------- stack
def _lum(hex_):
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _tech_tile(d: Doc, x, y, name, icons, delay):
    """48px tile + name below. Items without an official icon in Simple Icons
    get a text mark instead of an invented glyph."""
    d.add(f'<g class="fl" style="animation-delay:{delay:.2f}s">')
    ic = icons.get(name)
    if ic:
        fill = "#FFFFFF" if _lum(ic["hex"]) < 0.18 else f'#{ic["hex"]}'
        d.add(f'<rect x="{x}" y="{y}" width="48" height="48" rx="12" fill="{C["raised"]}" stroke="{C["border"]}"/>'
              f'<svg x="{x + 12}" y="{y + 12}" width="24" height="24" viewBox="0 0 24 24">'
              f'<path fill="{fill}" d="{ic["path"]}"/></svg>')
    else:
        # no official brand icon available: show a plain text mark, never a made-up glyph
        mark = {"OpenAI API": "API", "Cloudflare R2": "R2"}.get(name, name[:3].upper())
        d.add(f'<rect x="{x}" y="{y}" width="48" height="48" rx="12" fill="{C["raised"]}" stroke="{C["border"]}"/>')
        d.text(x + 24, y + 28.5, mark, 11, "mono", C["text"], anchor="middle")
    d.add("</g>")
    words = name.split(" ", 1) if text_width(name, 10.5) > 88 else [name]
    for j, part in enumerate(words):
        d.text(x + 24, y + 66 + j * 13, part, 10.5, "sans", C["text2"], anchor="middle")


def stack(cfg: dict, icons: dict, mobile: bool = False) -> str:
    groups = cfg["stack"]
    desc = "Tech stack. " + " ".join(f"{g['group']}: {', '.join(g['items'])}." for g in groups)
    d_style = FLOAT + ".fl{animation:fl 6s ease-in-out infinite}"
    if mobile:
        per_row, col = 4, 96
        H = 60 + sum(30 + ((len(g["items"]) + per_row - 1) // per_row) * 92 for g in groups) + 4
        d = Doc(MW, H, "Tech stack", desc)
        d.panel(); d.style(d_style)
        _header(d, "Tech stack", "", x=20)
        y, k = 66, 0
        for g in groups:
            d.text(20, y + 12, g["group"].lower(), 11, "mono", C["text2"])
            y += 26
            for i, name in enumerate(g["items"]):
                r, c = divmod(i, per_row)
                _tech_tile(d, 18 + c * col + (col - 48) / 2, y + r * 92, name, icons, (k % 7) * 0.55)
                k += 1
            y += ((len(g["items"]) + per_row - 1) // per_row) * 92 + 4
        return d.render()
    row_h, col, x0 = 92, 92, 196
    H = 64 + row_h * len(groups) + 8
    d = Doc(W, H, "Tech stack", desc)
    d.panel(); d.style(d_style)
    _header(d, "Tech stack", "grouped by where it runs")
    k = 0
    for gi, g in enumerate(groups):
        y = 70 + gi * row_h
        d.text(28, y + 29, g["group"].lower(), 12, "mono", C["text2"])
        if gi:
            d.add(f'<line x1="28" y1="{y - 8}" x2="{W - 28}" y2="{y - 8}" stroke="{C["border"]}" stroke-opacity=".6"/>')
        for i, name in enumerate(g["items"]):
            _tech_tile(d, x0 + i * col + (col - 48) / 2, y, name, icons, (k % 7) * 0.55)
            k += 1
    return d.render()


# ----------------------------------------------------------------- projects
def project_card(p: dict, meta: dict, mobile: bool = False) -> str:
    stars = meta.get("stars")
    lang = meta.get("language")
    meta_line = " · ".join(x for x in (
        None if stars is None else f"{stars} star{'s' if stars != 1 else ''}", lang) if x)
    live_host = p["live"].split("//", 1)[-1].rstrip("/") if p.get("live") else None
    desc = (f"{p['name']}: {p['description']} Tech: {', '.join(p['tags'])}. "
            f"{meta_line + '. ' if meta_line else ''}Repository github.com/{meta['full_name']}"
            + (f"; live at {live_host}" if live_host else "") + ".")
    if mobile:
        lines = wrap(p["description"], 13.5, MW - 40)[:4]
        H = 132 + 20 * len(lines) + 40
        d = Doc(MW, H, p["name"], desc)
        d.panel()
        _icon_tile(d, 20, 20, 60, ROOT / p["icon"], pad=6, r=14)
        d.text(94, 46, p["name"], 20, "sans-semi")
        if meta_line:
            d.text(94, 68, meta_line, 11, "mono", C["text2"])
        y = 112
        for ln in lines:
            d.text(20, y, ln, 13.5, "sans", C["text2"]); y += 20
        _chips(d, 20, y - 2, p["tags"])
        d.text(20, H - 18, live_host or f"github.com/{meta['full_name']}", 11, "mono", C["text2"])
        return d.render()
    x = 172
    lines = wrap(p["description"], 14, W - x - 40)[:2]
    chip_y = 92 + 21 * (len(lines) - 1) + 18
    H = max(172, chip_y + 24 + 28)
    d = Doc(W, H, p["name"], desc)
    d.panel()
    _icon_tile(d, 28, (H - 116) / 2, 116, ROOT / p["icon"], pad=12, r=24)
    d.text(x, 62, p["name"], 23, "sans-semi", spacing=-0.3)
    if meta_line:
        d.text(W - 28, 60, meta_line, 11, "mono", C["text2"], anchor="end")
    y = 92
    for ln in lines:
        d.text(x, y, ln, 14, "sans", C["text2"]); y += 21
    _chips(d, x, chip_y, p["tags"])
    d.text(W - 28, chip_y + 17, live_host or f"github.com/{meta['full_name']}", 11, "mono", C["text2"], anchor="end")
    return d.render()


def _chips(d: Doc, x, y, tags):
    for t in tags:
        tw = text_width(t, 11, "mono") + 20
        d.add(f'<rect x="{x}" y="{y}" width="{tw:.1f}" height="24" rx="12" fill="{C["raised"]}" stroke="{C["border"]}"/>')
        d.text(x + tw / 2, y + 16, t, 11, "mono", C["text2"], anchor="middle")
        x += tw + 8


def small_build_card(b: dict) -> str:
    desc_txt = b.get("description") or "No description on GitHub."
    d = Doc(288, 104, b["name"], f"{b['name']}: {desc_txt} {b.get('language') or ''}".strip())
    d.panel(r=12)
    d.text(18, 32, b["name"], 15, "sans-semi")
    if b.get("language"):
        d.text(270, 31, b["language"], 10.5, "mono", C["text2"], anchor="end")
    y = 56
    for ln in wrap(desc_txt, 12, 252)[:2]:
        d.text(18, y, ln, 12, "sans", C["text2"]); y += 17
    d.text(18, 92, f"github.com/{b['full_name']}"[:44], 10, "mono", C["text2"])
    return d.render()


# ------------------------------------------------------------ contributions
def contributions(cal: dict | None, stats: dict, mobile: bool = False) -> str:
    w = MW if mobile else W
    total, cur, lng = stats.get("total"), stats.get("current_streak"), stats.get("longest_streak")
    desc = (f"Contribution calendar, last 12 months: {fmt_int(total)} contributions, current streak "
            f"{fmt_int(cur)} days, longest streak {fmt_int(lng)} days. Totals may include private contributions.")
    if mobile:
        step, cell, gx, gy, H = 7.1, 5.6, 18, 74, 200
    else:
        step, cell, gx, gy, H = 14.5, 11, 60, 82, 246
    d = Doc(w, H, "Contributions, last 12 months", desc)
    d.panel()
    d.style(REVEAL + ".wk{animation:rv .45s ease backwards}")
    _header(d, "Contributions", "last 12 months", x=20 if mobile else 28)
    if not cal:
        d.text(w / 2, H / 2, "N/A: contribution data unavailable", 13, "mono", C["text2"], anchor="middle")
        return d.render()
    weeks = cal["weeks"]
    # month labels
    last_x, seen = -99, None
    for i, wk in enumerate(weeks):
        first = dt.date.fromisoformat(wk["contributionDays"][0]["date"])
        m = first.strftime("%b")
        if m != seen:
            x = gx + i * step
            if x - last_x > (26 if mobile else 30):
                d.text(x, gy - 9, m, 9 if mobile else 10, "mono", C["text2"])
                last_x = x
            seen = m
    if not mobile:
        for row, lab in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            d.text(26, gy + row * step + cell - 1.5, lab, 9.5, "mono", C["text2"])
    lvl = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    for i, wk in enumerate(weeks):
        d.add(f'<g class="wk" style="animation-delay:{i * 0.022:.3f}s">')
        for day in wk["contributionDays"]:
            row = dt.date.fromisoformat(day["date"]).isoweekday() % 7  # Sunday=0
            fill = LEVELS[lvl.get(day["contributionLevel"], 0)]
            d.add(f'<rect x="{gx + i * step:.1f}" y="{gy + row * step:.1f}" width="{cell}" height="{cell}" '
                  f'rx="{cell / 4:.1f}" fill="{fill}"><title>{day["date"]}: {day["contributionCount"]}</title></rect>')
        d.add("</g>")
    sy = gy + 7 * step + (30 if mobile else 34)
    items = [(fmt_int(total), "contributions"), (fmt_int(cur), "current streak, days"),
             (fmt_int(lng), "longest streak, days")]
    if mobile:
        colw = (w - 40) / 3
        for j, (v, lab) in enumerate(items):
            d.text(20 + j * colw, sy, v, 18, "sans-semi")
            d.text(20 + j * colw, sy + 18, lab.replace(", days", ""), 10, "mono", C["text2"])
    else:
        x = 28
        for v, lab in items:
            d.text(x, sy, v, 20, "sans-semi")
            vw = text_width(v, 20, "sans-semi")
            d.text(x + vw + 8, sy - 1, lab, 11, "mono", C["text2"])
            x += vw + 8 + text_width(lab, 11, "mono") + 36
        lx = W - 28 - (5 * 15) - 34
        d.text(lx - 8, sy - 1, "less", 10, "mono", C["text2"], anchor="end")
        for k, col in enumerate(LEVELS):
            d.add(f'<rect x="{lx + k * 15}" y="{sy - 11}" width="11" height="11" rx="2.5" fill="{col}"/>')
        d.text(lx + 5 * 15 + 4, sy - 1, "more", 10, "mono", C["text2"])
    return d.render()


# ---------------------------------------------------------------- languages
def languages(langs: list[tuple[str, int]] | None, note: str, mobile: bool = False) -> str:
    w = MW if mobile else W
    total = sum(b for _, b in langs) if langs else 0
    shown = langs[:14] if langs else []
    rest = langs[14:] if langs else []
    if rest:
        shown = shown + [(f"Other ({len(rest)} languages)", sum(b for _, b in rest))]
    desc = "Languages by bytes across public non-fork repositories: " + "; ".join(
        f"{n} {b / total * 100:.1f}% ({fmt_bytes(b)})" for n, b in shown) + "." if total else "Languages: N/A."
    row = 30
    H = 70 + row * max(len(shown), 1) + (58 if mobile else 44)
    d = Doc(w, H, "Languages by bytes", desc)
    d.panel()
    d.style(GROW + ".bar{transform-box:fill-box;transform-origin:left center;animation:gr .9s "
            f"{EASE} backwards}}")
    px = 20 if mobile else 28
    _header(d, "Languages", f"{fmt_bytes(total)} total" if total else "", x=px)
    if not shown:
        d.text(w / 2, 100, "N/A: language data unavailable", 13, "mono", C["text2"], anchor="middle")
        return d.render()
    if mobile:
        nx, bx, bw, pxr = px, 132, 150, w - px
    else:
        nx, bx, bw, pxr = px, 220, 450, w - px
    for i, (name, b) in enumerate(shown):
        y = 76 + i * row
        pct = b / total * 100
        label = name if text_width(name, 13) < bx - nx - 10 else name[:14] + "…"
        d.text(nx, y + 9, label, 12.5 if mobile else 13, "sans", C["text"])
        d.add(f'<rect x="{bx}" y="{y}" width="{bw}" height="8" rx="4" fill="#161616"/>')
        fw = max(bw * pct / 100, 2)
        shade = "#FFFFFF" if i == 0 else "#D4D4D8" if i < 3 else "#A1A1AA"
        d.add(f'<rect class="bar" style="animation-delay:{i * 0.07:.2f}s" x="{bx}" y="{y}" '
              f'width="{fw:.1f}" height="8" rx="4" fill="{shade}"/>')
        if mobile:
            d.text(pxr, y + 9, f"{pct:.1f}% · {fmt_bytes(b)}", 10.5, "mono", C["text2"], anchor="end")
        else:
            d.text(bx + bw + 70, y + 9, f"{pct:.1f}%", 12, "mono", C["text"], anchor="end")
            d.text(pxr, y + 9, fmt_bytes(b), 12, "mono", C["text2"], anchor="end")
    ny = 76 + len(shown) * row + 14
    for j, ln in enumerate(wrap(note, 10.5, w - 2 * px, "mono")):
        d.text(px, ny + j * 15, ln, 10.5, "mono", C["text2"])
    return d.render()


# ----------------------------------------------------------------- activity
def activity(a: dict, rows: list[dict], mobile: bool = False) -> str:
    tiles = [
        ("Public repos", a.get("public_repos"), "public"),
        ("Stars received", a.get("stars"), "non-fork repos"),
        ("Forks received", a.get("forks"), "non-fork repos"),
        ("Commits", a.get("commits"), "public, search index"),
        ("Pull requests", a.get("prs"), "public"),
        ("Issues", a.get("issues"), "public"),
        ("Contributions, all time", a.get("contrib_all"),
         "may include private" + (", partial" if a.get("contrib_all_partial") else "")),
        ("Contributions, 12 months", a.get("contrib_year"), "may include private"),
    ]
    desc = "Activity. " + "; ".join(f"{t}: {fmt_int(v)} ({n})" for t, v, n in tiles) + ". Projects: " + "; ".join(
        f"{r['name']} {fmt_int(r['commits'])} commits by me, {fmt_int(r['stars'])} stars, last push {r['pushed'] or 'N/A'}"
        for r in rows) + "."
    w = MW if mobile else W
    px = 20 if mobile else 28
    cols = 2 if mobile else 4
    gap = 10
    tw = (w - 2 * px - gap * (cols - 1)) / cols
    th = 78
    trows = (len(tiles) + cols - 1) // cols
    ty0 = 64
    table_y = ty0 + trows * (th + gap) + 18
    H = table_y + 34 + 36 * len(rows) + 46
    d = Doc(w, H, "Activity", desc)
    d.panel()
    _header(d, "Activity", "" if mobile else "public GitHub data", x=px)
    for i, (label, val, note) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = px + c * (tw + gap), ty0 + r * (th + gap)
        d.add(f'<rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="{th}" rx="10" fill="{C["base"]}" stroke="{C["border"]}"/>')
        d.text(x + 14, y + 22, label, 11.5, "sans", C["text2"])
        d.text(x + 14, y + 51, fmt_int(val), 22, "sans-semi", C["text"] if val is not None else C["text2"])
        d.text(x + 14, y + 68, note, 9.5, "mono", C["text2"])
    # table
    if mobile:
        colx = [px, 200, 280, w - px]
    else:
        colx = [px, 380, 540, w - px]
    heads = ["Project", "My commits", "Stars", "Last push"]
    for j, hd in enumerate(heads):
        anchor = "end" if j == 3 else "start"
        d.text(colx[j], table_y + 12, hd, 11, "mono", C["text2"], anchor=anchor)
    d.add(f'<line x1="{px}" y1="{table_y + 24}" x2="{w - px}" y2="{table_y + 24}" stroke="{C["border"]}"/>')
    for i, r in enumerate(rows):
        y = table_y + 52 + i * 36
        d.text(colx[0], y, r["name"], 13.5, "sans-semi")
        d.text(colx[1], y, fmt_int(r["commits"]), 13, "mono", C["text"] if r["commits"] is not None else C["text2"])
        d.text(colx[2], y, fmt_int(r["stars"]), 13, "mono")
        d.text(colx[3], y, r["pushed"] or "N/A", 13, "mono", C["text2"], anchor="end")
        if i < len(rows) - 1:
            d.add(f'<line x1="{px}" y1="{y + 14}" x2="{w - px}" y2="{y + 14}" stroke="{C["border"]}" stroke-opacity=".5"/>')
    note = ("My commits: commits on the default branch linked to this account. "
            "N/A means the API did not return the figure.")
    for j, ln in enumerate(wrap(note, 10, w - 2 * px, "mono")):
        d.text(px, H - 30 + j * 14 - (14 if mobile and len(wrap(note, 10, w - 2 * px, 'mono')) > 2 else 0),
               ln, 10, "mono", C["text2"])
    return d.render()
