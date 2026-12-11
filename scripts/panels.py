"""Panels, v2: an instrument-console language instead of generic cards.

Shared frame: hairline panel with a faint dot grid, corner registration marks,
a header strip (index, title, live readout) and a rule under it. Data is set
as readouts, not boxed tiles. All motion is CSS, off under
prefers-reduced-motion, and nothing depends on an animation to be visible."""
from __future__ import annotations

import datetime as dt
import math
from pathlib import Path

from svgkit import C, EASE, LEVELS, Doc, fmt_bytes, fmt_int, png_data_uri, text_width, wrap

ROOT = Path(__file__).resolve().parent
W, MW = 880, 420
R = 6  # one radius everywhere

SPIN = "@keyframes spin{to{transform:rotate(360deg)}}"
FLOAT = "@keyframes fl{0%,100%{transform:translateY(0)}50%{transform:translateY(-2px)}}"
REVEAL = "@keyframes rv{from{opacity:0}to{opacity:1}}"
GROW = "@keyframes gr{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
GROWY = "@keyframes gy{from{transform:scaleY(0)}to{transform:scaleY(1)}}"


# ------------------------------------------------------------------ frame
def frame(d: Doc, index: str, title: str, readout: str = "", pad: int = 28, header=True):
    w, h = d.w, d.h
    d.add('<defs><pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">'
          '<circle cx="1" cy="1" r=".8" fill="#FFFFFF" fill-opacity=".045"/></pattern></defs>')
    d.add(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{R}" fill="{C["card"]}" stroke="{C["border"]}"/>')
    d.add(f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{R}" fill="url(#dots)"/>')
    m, L = 8, 9  # registration marks
    for cx, cy, sx, sy in ((m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)):
        d.add(f'<path d="M{cx} {cy + sy * L}V{cy}H{cx + sx * L}" fill="none" stroke="{C["muted"]}" stroke-width="1"/>')
    if not header:
        return
    d.text(pad, 38, index, 11, "mono", C["text2"])
    d.text(pad + text_width(index, 11, "mono") + 12, 39, title, 16, "sans-semi")
    if readout:
        d.text(w - pad, 38, readout, 11, "mono", C["text2"], anchor="end")
    d.add(f'<line x1="{pad}" y1="56.5" x2="{w - pad}" y2="56.5" stroke="{C["border"]}"/>')


def _round_icon(d: Doc, cx, cy, size, path: Path, cid: str):
    r = size / 2
    d.add(f'<clipPath id="{cid}"><circle cx="{cx}" cy="{cy}" r="{r - 2}"/></clipPath>')
    d.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{C["base"]}" stroke="{C["border"]}"/>')
    d.add(f'<image x="{cx - r + 2}" y="{cy - r + 2}" width="{size - 4}" height="{size - 4}" '
          f'clip-path="url(#{cid})" preserveAspectRatio="xMidYMid slice" href="{png_data_uri(path)}"/>')


def _sq_icon(d: Doc, x, y, size, path: Path, r=R):
    d.add(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{r}" fill="{C["base"]}" stroke="{C["border"]}"/>')
    p = max(3, size // 10)
    d.add(f'<image x="{x + p}" y="{y + p}" width="{size - 2 * p}" height="{size - 2 * p}" '
          f'preserveAspectRatio="xMidYMid meet" href="{png_data_uri(path)}"/>')


# -------------------------------------------------------------------- hero
def hero(cfg: dict, hs: dict, mobile: bool = False) -> str:
    projects = cfg["projects"]
    readouts = [f"{len(projects)} projects in orbit"]
    if hs.get("public_repos") is not None:
        readouts.append(f"{hs['public_repos']} public repos")
    if hs.get("last_push"):
        readouts.append(f"last push {hs['last_push']}")
    w, h = (MW, 460) if mobile else (W, 340)
    d = Doc(w, h, "I turn ideas into shipped software.",
            "Hero. Headline: I turn ideas into shipped software. " + ". ".join(readouts) +
            ". Orbiting: " + ", ".join(p["name"] for p in projects) + ".")
    frame(d, "", "", header=False)
    d.style(SPIN + ".orb{transform-box:view-box;animation:spin linear infinite}"
            ".up{transform-box:fill-box;transform-origin:center;animation:spin linear infinite reverse}"
            ".sweep{transform-box:view-box;animation:spin 14s linear infinite}")
    l1, l2 = cfg["headline"]
    if mobile:
        d.text(24, 62, l1, 34, "sans-semi", spacing=-1.1)
        d.text(24, 102, l2, 34, "sans-semi", spacing=-1.1)
        for i, t in enumerate(readouts):
            d.text(24, 136 + i * 17, t, 11, "mono", C["text2"])
        cx, cy, radii, sizes, tick_r = w / 2, 318, (40, 74, 104), (30, 42, 34), 116
    else:
        d.text(40, 112, l1, 54, "sans-semi", spacing=-1.8)
        d.text(40, 172, l2, 54, "sans-semi", spacing=-1.8)
        d.add(f'<line x1="40" y1="214.5" x2="380" y2="214.5" stroke="{C["border"]}"/>')
        for i, t in enumerate(readouts):
            d.text(40, 240 + i * 19, t, 12, "mono", C["text2"])
        cx, cy, radii, sizes, tick_r = 664, 170, (54, 96, 132), (34, 50, 40), 146
    # instrument: crosshair, rings, degree ticks
    d.add(f'<g stroke="{C["border"]}" fill="none">'
          f'<line x1="{cx - tick_r}" y1="{cy}" x2="{cx + tick_r}" y2="{cy}" stroke-dasharray="2 4"/>'
          f'<line x1="{cx}" y1="{cy - tick_r}" x2="{cx}" y2="{cy + tick_r}" stroke-dasharray="2 4"/>'
          + "".join(f'<circle cx="{cx}" cy="{cy}" r="{r}"/>' for r in radii) + "</g>")
    ticks = []
    for deg in range(0, 360, 6):
        a = math.radians(deg)
        ln = 8 if deg % 30 == 0 else 4
        r1, r2 = tick_r, tick_r - ln
        ticks.append(f"M{cx + r1 * math.cos(a):.1f} {cy + r1 * math.sin(a):.1f}"
                     f"L{cx + r2 * math.cos(a):.1f} {cy + r2 * math.sin(a):.1f}")
    d.add(f'<path d="{"".join(ticks)}" stroke="{C["muted"]}" stroke-width="1"/>')
    # radar sweep: a thin wedge, low opacity
    a0, a1 = math.radians(-90), math.radians(-62)
    wedge = (f"M{cx} {cy}L{cx + tick_r * math.cos(a0):.1f} {cy + tick_r * math.sin(a0):.1f}"
             f"A{tick_r} {tick_r} 0 0 1 {cx + tick_r * math.cos(a1):.1f} {cy + tick_r * math.sin(a1):.1f}Z")
    d.add(f'<g class="sweep" style="transform-origin:{cx}px {cy}px"><path d="{wedge}" fill="#FFFFFF" fill-opacity=".05"/>'
          f'<line x1="{cx}" y1="{cy}" x2="{cx + tick_r * math.cos(a1):.1f}" y2="{cy + tick_r * math.sin(a1):.1f}" '
          f'stroke="#FFFFFF" stroke-opacity=".35"/></g>')
    d.add(f'<circle cx="{cx}" cy="{cy}" r="3" fill="{C["text"]}"/>')
    # orbiting projects: middle ring nearest (largest, brightest)
    plan = [(1, 70, 1.0, -28, False), (2, 96, 0.78, 158, True), (0, 48, 0.88, 92, False)]
    for k, ((orbit, dur, op, ang, rev), p) in enumerate(zip(plan, projects)):
        r, s = radii[orbit], sizes[orbit]
        x = cx + r * math.cos(math.radians(ang))
        y = cy + r * math.sin(math.radians(ang))
        d.add(f'<g class="orb" opacity="{op}" style="transform-origin:{cx}px {cy}px;animation-duration:{dur}s;'
              f'animation-direction:{"reverse" if rev else "normal"}">'
              f'<g class="up" style="animation-duration:{dur}s;animation-direction:{"normal" if rev else "reverse"}">')
        _round_icon(d, round(x, 1), round(y, 1), s, ROOT / p["icon"], f"oc{k}")
        d.add("</g></g>")
    return d.render()


# ------------------------------------------------------------ capabilities
def capabilities(cfg: dict, mobile: bool = False) -> str:
    caps = cfg["capabilities"]
    desc = "Capabilities pipeline: " + "; ".join(
        f"{c['title']}: {', '.join(c['lines'])}" for c in caps) + ". Design carries extra weight."
    period = 6.5
    if mobile:
        return _cap_mobile(caps, desc, period)
    pad = 28
    widths = [190 if c.get("focus") else (W - 2 * pad - 190) / 4 for c in caps]
    xs = [pad + sum(widths[:i]) for i in range(len(caps))]
    H, line_y, top = 300, 96, 118
    d = Doc(W, H, "Capabilities: plan, orchestrate, build, design, ship", desc)
    frame(d, "02", "Capabilities", "from idea to shipped release")
    nodes = [xs[i] + 18 for i in range(len(caps))]
    travel = nodes[-1] - nodes[0]
    d.style(f"@keyframes sig{{0%{{transform:translateX(0);opacity:1}}80%{{transform:translateX({travel:.0f}px);opacity:1}}"
            f"92%,100%{{transform:translateX({travel:.0f}px);opacity:0}}}}.sig{{animation:sig {period}s {EASE} infinite}}"
            "@keyframes lit{0%,100%{fill:#0D0D0D}4%,14%{fill:#FFFFFF}24%{fill:#0D0D0D}}"
            f".lit{{animation:lit {period}s linear infinite}}")
    d.add(f'<line x1="{nodes[0]}" y1="{line_y}" x2="{W - pad}" y2="{line_y}" stroke="{C["border"]}" stroke-width="1.5"/>')
    for i, c in enumerate(caps):
        f = bool(c.get("focus"))
        x, wd = xs[i], widths[i]
        if f:
            d.add(f'<rect x="{x}" y="{line_y - 22}" width="{wd}" height="{H - 36 - line_y + 22}" fill="{C["raised"]}"/>'
                  f'<rect x="{x}" y="{line_y - 22}" width="{wd}" height="2" fill="{C["text"]}"/>')
        if i:
            d.add(f'<line x1="{x}" y1="{top}" x2="{x}" y2="{H - 36}" stroke="{C["border"]}"/>')
        delay = (nodes[i] - nodes[0]) / travel * period * 0.8
        node_r = 6 if f else 4.5
        d.add(f'<rect x="{nodes[i] - node_r}" y="{line_y - node_r}" width="{node_r * 2}" height="{node_r * 2}" '
              f'fill="{C["text"] if f else C["card"]}" stroke="{C["text"] if f else C["text2"]}" '
              f'transform="rotate(45 {nodes[i]} {line_y})"/>')
        if not f:
            d.add(f'<rect class="lit" style="animation-delay:{delay:.2f}s" x="{nodes[i] - 2}" y="{line_y - 2}" '
                  f'width="4" height="4" fill="{C["card"]}" transform="rotate(45 {nodes[i]} {line_y})"/>')
        tx = x + 18
        d.text(tx + 18, line_y + 4, f"0{i + 1}", 10.5, "mono", C["text"] if f else C["text2"])
        d.text(tx, top + 32, c["title"], 22 if f else 17, "sans-semi", spacing=-0.4)
        ty = top + 62
        for ln in c["lines"]:
            for part in wrap(ln, 12.5, wd - 34):
                d.text(tx, ty, part, 12.5, "sans", C["text"] if f else C["text2"])
                ty += 18
    d.add(f'<g class="sig"><rect x="{nodes[0] - 4}" y="{line_y - 4}" width="8" height="8" fill="{C["text"]}" '
          f'transform="rotate(45 {nodes[0]} {line_y})"/></g>')
    return d.render()


def _cap_mobile(caps, desc, period):
    pad, lx = 20, 30
    blocks, y = [], 78
    for c in caps:
        lines = [p for ln in c["lines"] for p in wrap(ln, 12.5, MW - 2 * pad - 40)]
        hgt = 46 + 18 * len(lines) + (6 if c.get("focus") else 0)
        blocks.append((y, hgt, lines))
        y += hgt + 8
    H = y + 12
    d = Doc(MW, H, "Capabilities: plan, orchestrate, build, design, ship", desc)
    frame(d, "02", "Capabilities", "", pad=pad)
    mids = [b[0] + 22 for b in blocks]
    travel = mids[-1] - mids[0]
    d.style(f"@keyframes sig{{0%{{transform:translateY(0);opacity:1}}80%{{transform:translateY({travel:.0f}px);opacity:1}}"
            f"92%,100%{{transform:translateY({travel:.0f}px);opacity:0}}}}.sig{{animation:sig {period}s {EASE} infinite}}")
    d.add(f'<line x1="{lx}" y1="{mids[0]}" x2="{lx}" y2="{mids[-1]}" stroke="{C["border"]}" stroke-width="1.5"/>')
    for i, (c, (by, bh, lines)) in enumerate(zip(caps, blocks)):
        f = bool(c.get("focus"))
        if f:
            d.add(f'<rect x="{lx + 14}" y="{by}" width="{MW - pad - lx - 14}" height="{bh}" fill="{C["raised"]}"/>'
                  f'<rect x="{lx + 14}" y="{by}" width="2" height="{bh}" fill="{C["text"]}"/>')
        nr = 6 if f else 4.5
        d.add(f'<rect x="{lx - nr}" y="{mids[i] - nr}" width="{nr * 2}" height="{nr * 2}" '
              f'fill="{C["text"] if f else C["card"]}" stroke="{C["text"] if f else C["text2"]}" '
              f'transform="rotate(45 {lx} {mids[i]})"/>')
        tx = lx + 28
        d.text(tx, by + 28, c["title"], 19 if f else 16, "sans-semi")
        d.text(MW - pad - 10, by + 27, f"0{i + 1}", 10.5, "mono", C["text"] if f else C["text2"], anchor="end")
        ty = by + 50
        for part in lines:
            d.text(tx, ty, part, 12.5, "sans", C["text"] if f else C["text2"]); ty += 18
    d.add(f'<g class="sig"><rect x="{lx - 4}" y="{mids[0] - 4}" width="8" height="8" fill="{C["text"]}" '
          f'transform="rotate(45 {lx} {mids[0]})"/></g>')
    return d.render()


# ------------------------------------------------------------------- stack
def _lum(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _chip(d: Doc, x, y, name, icons, delay):
    ic = icons.get(name)
    tw = text_width(name, 12.5)
    w = (40 if ic else 16) + tw + 14
    d.add(f'<g class="fl" style="animation-delay:{delay:.2f}s">'
          f'<rect x="{x}" y="{y}" width="{w:.1f}" height="36" rx="{R}" fill="{C["base"]}" stroke="{C["border"]}"/>')
    if ic:
        fill = "#FFFFFF" if _lum(ic["hex"]) < 0.18 else f'#{ic["hex"]}'
        d.add(f'<svg x="{x + 12}" y="{y + 9}" width="18" height="18" viewBox="0 0 24 24"><path fill="{fill}" d="{ic["path"]}"/></svg>')
        d.add("</g>")
        d.text(x + 40, y + 22.5, name, 12.5, "sans", C["text"])
    else:  # no official icon: plain text chip, no invented glyph
        d.add("</g>")
        d.text(x + 16, y + 22.5, name, 12.5, "sans", C["text"])
    return w


def stack(cfg: dict, icons: dict, mobile: bool = False) -> str:
    groups = cfg["stack"]
    desc = "Tech stack. " + " ".join(f"{g['group']}: {', '.join(g['items'])}." for g in groups)
    w = MW if mobile else W
    pad = 20 if mobile else 28
    label_w = 0 if mobile else 150
    max_x = w - pad
    # layout pass
    rows, y = [], 78
    for g in groups:
        if mobile:
            y += 22
        x, line_y, items = pad + label_w, y, []
        for name in g["items"]:
            cw = (40 if icons.get(name) else 16) + text_width(name, 12.5) + 14
            if x + cw > max_x:
                x, line_y = pad + label_w, line_y + 44
            items.append((x, line_y, name))
            x += cw + 8
        rows.append((g, y, items))
        y = line_y + 44 + (14 if not mobile else 10)
    H = y + 8
    d = Doc(w, H, "Tech stack", desc)
    frame(d, "03", "Tech stack", "" if mobile else f"{sum(len(g['items']) for g in groups)} tools, 4 groups", pad=pad)
    d.style(FLOAT + ".fl{animation:fl 7s ease-in-out infinite}")
    k = 0
    for gi, (g, gy, items) in enumerate(rows):
        if mobile:
            d.text(pad, gy - 8, g["group"].lower(), 11, "mono", C["text2"])
        else:
            d.text(pad, gy + 22, g["group"].lower(), 11.5, "mono", C["text2"])
            if gi:
                d.add(f'<line x1="{pad}" y1="{gy - 7.5}" x2="{w - pad}" y2="{gy - 7.5}" stroke="{C["border"]}" stroke-dasharray="2 4"/>')
        for x, iy, name in items:
            _chip(d, x, iy, name, icons, (k % 9) * 0.6)
            k += 1
    return d.render()


# ---------------------------------------------------------------- projects
def project_card(p: dict, meta: dict, idx: int, mobile: bool = False) -> str:
    live_host = p["live"].split("//", 1)[-1].rstrip("/") if p.get("live") else None
    stats = [("stars", fmt_int(meta.get("stars"))), ("language", meta.get("language") or "N/A"),
             ("last push", meta.get("pushed") or "N/A")]
    desc = (f"{p['name']}: {p['description']} Tech: {', '.join(p['tags'])}. "
            + ". ".join(f"{k} {v}" for k, v in stats) + f". Repository github.com/{meta['full_name']}"
            + (f"; live at {live_host}" if live_host else "") + ".")
    code = f"P-0{idx}"
    if mobile:
        lines = wrap(p["description"], 13.5, MW - 40)[:4]
        H = 120 + 20 * len(lines) + 44 + 60
        d = Doc(MW, H, p["name"], desc)
        frame(d, "", "", header=False)
        _sq_icon(d, 20, 22, 56, ROOT / p["icon"])
        d.text(92, 44, code, 10.5, "mono", C["text2"])
        d.text(92, 68, p["name"], 21, "sans-semi", spacing=-0.4)
        y = 110
        for ln in lines:
            d.text(20, y, ln, 13.5, "sans", C["text2"]); y += 20
        _tags(d, 20, y - 4, p["tags"])
        sy = y + 46
        d.add(f'<line x1="20" y1="{sy - 18}" x2="{MW - 20}" y2="{sy - 18}" stroke="{C["border"]}"/>')
        cw = (MW - 40) / 3
        for j, (k, v) in enumerate(stats):
            d.text(20 + j * cw, sy, k, 10, "mono", C["text2"])
            d.text(20 + j * cw, sy + 18, v, 12, "mono")
        return d.render()
    x, right = 156, 690
    lines = wrap(p["description"], 14, right - x - 32)[:3]
    H = max(176, 104 + 21 * len(lines) + 40)
    d = Doc(W, H, p["name"], desc)
    frame(d, "", "", header=False)
    _sq_icon(d, 28, 28, 104, ROOT / p["icon"])
    d.text(x, 44, code, 10.5, "mono", C["text2"])
    d.text(x, 74, p["name"], 26, "sans-semi", spacing=-0.6)
    y = 102
    for ln in lines:
        d.text(x, y, ln, 14, "sans", C["text2"]); y += 21
    _tags(d, x, y - 4, p["tags"])
    # telemetry column
    d.add(f'<line x1="{right}" y1="28" x2="{right}" y2="{H - 28}" stroke="{C["border"]}"/>')
    for j, (k, v) in enumerate(stats):
        ry = 46 + j * 38
        d.text(right + 20, ry, k, 10, "mono", C["text2"])
        d.text(right + 20, ry + 17, v, 13, "mono")
    d.text(right + 20, H - 26, (live_host or meta['full_name'])[:28], 10, "mono", C["text2"])
    return d.render()


def _tags(d: Doc, x, y, tags):
    for t in tags:
        tw = text_width(t, 10.5, "mono") + 16
        d.add(f'<rect x="{x}" y="{y}" width="{tw:.1f}" height="22" rx="3" fill="none" stroke="{C["border"]}"/>')
        d.text(x + tw / 2, y + 15, t, 10.5, "mono", C["text2"], anchor="middle")
        x += tw + 6


def small_build_card(b: dict) -> str:
    desc_txt = b.get("description") or "No description on GitHub."
    d = Doc(288, 108, b["name"], f"{b['name']}: {desc_txt} {b.get('language') or ''}".strip())
    frame(d, "", "", header=False)
    d.text(20, 34, b["name"], 15, "sans-semi")
    if b.get("language"):
        d.text(268, 33, b["language"], 10, "mono", C["text2"], anchor="end")
    y = 58
    for ln in wrap(desc_txt, 12, 248)[:2]:
        d.text(20, y, ln, 12, "sans", C["text2"]); y += 17
    return d.render()


# ----------------------------------------------------------- contributions
def contributions(cal: dict | None, stats: dict, mobile: bool = False) -> str:
    w = MW if mobile else W
    pad = 20 if mobile else 28
    total, cur, lng = stats.get("total"), stats.get("current_streak"), stats.get("longest_streak")
    desc = (f"Contributions, last 12 months: {fmt_int(total)}; current streak {fmt_int(cur)} days; "
            f"longest streak {fmt_int(lng)} days. May include private contributions.")
    if mobile:
        step, cell, gx = 7.1, 5.8, pad
    else:
        step, cell, gx = 14.6, 11.6, 64
    spark_y, spark_h = 92 if mobile else 96, 34
    gy = spark_y + spark_h + 30
    H = gy + 7 * step + (78 if mobile else 64)
    d = Doc(w, H, "Contributions, last 12 months", desc)
    frame(d, "05", "Contributions", "last 12 months", pad=pad)
    d.style(REVEAL + ".wk{animation:rv .35s ease backwards}" + GROWY +
            ".sp{transform-box:fill-box;transform-origin:center bottom;animation:gy .6s ease backwards}")
    if not cal:
        d.text(w / 2, H / 2, "N/A: contribution data unavailable", 12, "mono", C["text2"], anchor="middle")
        return d.render()
    weeks = cal["weeks"]
    wk_tot = [sum(x["contributionCount"] for x in wk["contributionDays"]) for wk in weeks]
    peak = max(wk_tot) or 1
    # weekly volume sparkline (bars)
    d.text(gx, spark_y - 10, f"weekly volume, peak {peak}", 10, "mono", C["text2"])
    base = spark_y + spark_h
    for i, t in enumerate(wk_tot):
        bh = max(1, t / peak * spark_h)
        d.add(f'<rect class="sp" style="animation-delay:{i * .015:.3f}s" x="{gx + i * step:.1f}" y="{base - bh:.1f}" '
              f'width="{cell}" height="{bh:.1f}" fill="{"#FFFFFF" if t == peak else "#3F3F46"}"/>')
    d.add(f'<line x1="{gx}" y1="{base + .5}" x2="{gx + len(weeks) * step - (step - cell):.1f}" y2="{base + .5}" stroke="{C["border"]}"/>')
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
            d.add(f'<rect x="{gx + i * step:.1f}" y="{gy + row * step:.1f}" width="{cell}" height="{cell}" rx="1.5" '
                  f'fill="{LEVELS[lvl.get(day["contributionLevel"], 0)]}"><title>{day["date"]}: {day["contributionCount"]}</title></rect>')
        d.add("</g>")
    sy = gy + 7 * step + 38
    items = [(fmt_int(total), "contributions"), (fmt_int(cur), "current streak, days"),
             (fmt_int(lng), "longest streak, days")]
    d.add(f'<line x1="{pad}" y1="{sy - 26}" x2="{w - pad}" y2="{sy - 26}" stroke="{C["border"]}"/>')
    if mobile:
        cw = (w - 2 * pad) / 3
        for j, (v, lab) in enumerate(items):
            d.text(pad + j * cw, sy, v, 18, "sans-semi")
            d.text(pad + j * cw, sy + 18, lab.replace(", days", ""), 9.5, "mono", C["text2"])
    else:
        x = pad
        for v, lab in items:
            d.text(x, sy, v, 20, "sans-semi")
            vw = text_width(v, 20, "sans-semi")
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


def languages(langs, note: str, mobile: bool = False) -> str:
    w = MW if mobile else W
    pad = 20 if mobile else 28
    total = sum(b for _, b in langs) if langs else 0
    shown = list(langs[:12]) if langs else []
    if langs and len(langs) > 12:
        shown.append((f"Other ({len(langs) - 12})", sum(b for _, b in langs[12:])))
    desc = ("Languages by bytes across public non-fork repositories: " + "; ".join(
        f"{n} {b / total * 100:.1f}% ({fmt_bytes(b)})" for n, b in shown) + ".") if total else "Languages: N/A."
    row = 27
    note_lines = wrap(note, 10, w - 2 * pad, "mono")
    H = 120 + row * max(len(shown), 1) + 16 * len(note_lines) + 20
    d = Doc(w, H, "Languages by bytes", desc)
    frame(d, "06", "Languages", f"{fmt_bytes(total)} of code" if total else "", pad=pad)
    d.style(GROW + f".bar{{transform-box:fill-box;transform-origin:left center;animation:gr 1s {EASE} backwards}}")
    if not shown:
        d.text(w / 2, H / 2, "N/A: language data unavailable", 12, "mono", C["text2"], anchor="middle")
        return d.render()
    # spectrum bar
    bx, bw, by = pad, w - 2 * pad, 78
    x = bx
    for i, (n, b) in enumerate(shown):
        sw = bw * b / total
        d.add(f'<rect class="bar" style="animation-delay:{i * .06:.2f}s" x="{x:.1f}" y="{by}" width="{max(sw - 1.5, .8):.1f}" '
              f'height="14" fill="{SHADES[min(i, len(SHADES) - 1)]}"/>')
        x += sw
    # readout table
    ty = 122
    c_pct = w - pad - (78 if mobile else 120)
    for i, (n, b) in enumerate(shown):
        y = ty + i * row
        sh = SHADES[min(i, len(SHADES) - 1)]
        d.add(f'<rect x="{pad}" y="{y - 9}" width="9" height="9" fill="{sh}"/>')
        d.text(pad + 20, y, n, 12.5, "sans", C["text"])
        if not mobile:
            lead_x1 = pad + 20 + text_width(n, 12.5) + 10
            d.add(f'<line x1="{lead_x1:.0f}" y1="{y - 4}" x2="{c_pct - 64}" y2="{y - 4}" stroke="{C["border"]}" stroke-dasharray="1 4"/>')
        d.text(c_pct, y, f"{b / total * 100:.1f}%", 12, "mono", C["text"], anchor="end")
        d.text(w - pad, y, fmt_bytes(b), 12 if not mobile else 11, "mono", C["text2"], anchor="end")
    ny = ty + len(shown) * row + 6
    d.add(f'<line x1="{pad}" y1="{ny - 12}" x2="{w - pad}" y2="{ny - 12}" stroke="{C["border"]}"/>')
    for j, ln in enumerate(note_lines):
        d.text(pad, ny + 6 + j * 15, ln, 10, "mono", C["text2"])
    return d.render()


# ---------------------------------------------------------------- activity
def activity(a: dict, rows: list[dict], mobile: bool = False) -> str:
    tiles = [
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
    desc = "Activity. " + "; ".join(f"{t}: {fmt_int(v)} ({n})" for t, v, n in tiles) + ". Projects: " + "; ".join(
        f"{r['name']} {fmt_int(r['commits'])} commits by me, {fmt_int(r['stars'])} stars, last push {r['pushed'] or 'N/A'}"
        for r in rows) + "."
    w = MW if mobile else W
    pad = 20 if mobile else 28
    cols = 2 if mobile else 4
    cw = (w - 2 * pad) / cols
    ch = 84
    nrows = (len(tiles) + cols - 1) // cols
    t0 = 70
    table_y = t0 + nrows * ch + 26
    H = table_y + 30 + 36 * len(rows) + 50
    d = Doc(w, H, "Activity", desc)
    frame(d, "07", "Activity", "" if mobile else "public GitHub data", pad=pad)
    for i, (label, val, note) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = pad + c * cw, t0 + r * ch
        if c:
            d.add(f'<line x1="{x:.1f}" y1="{y + 8}" x2="{x:.1f}" y2="{y + ch - 10}" stroke="{C["border"]}"/>')
        if r:
            d.add(f'<line x1="{x + (0 if c == 0 else 12):.1f}" y1="{y}" x2="{x + cw - 12:.1f}" y2="{y}" stroke="{C["border"]}" stroke-dasharray="2 4"/>')
        ix = x + (0 if c == 0 else 16)
        d.text(ix, y + 26, label, 10.5, "mono", C["text2"])
        d.text(ix, y + 58, fmt_int(val), 26, "sans-semi", C["text"] if val is not None else C["text2"], spacing=-0.6)
        d.text(ix, y + 75, note, 9.5, "mono", C["text2"])
    colx = [pad, 200, 280, w - pad] if mobile else [pad, 400, 560, w - pad]
    d.add(f'<rect x="{pad}" y="{table_y - 4}" width="{w - 2 * pad}" height="28" fill="{C["raised"]}"/>')
    for j, hd in enumerate(["project", "my commits", "stars", "last push"]):
        d.text(colx[j] + (10 if j == 0 else 0) - (10 if j == 3 else 0), table_y + 14, hd, 10.5, "mono",
               C["text2"], anchor="end" if j == 3 else "start")
    for i, r in enumerate(rows):
        y = table_y + 52 + i * 36
        d.text(colx[0] + 10, y, r["name"], 13.5, "sans-semi")
        d.text(colx[1], y, fmt_int(r["commits"]), 13, "mono", C["text"] if r["commits"] is not None else C["text2"])
        d.text(colx[2], y, fmt_int(r["stars"]), 13, "mono", C["text"] if r["stars"] is not None else C["text2"])
        d.text(colx[3] - 10, y, r["pushed"] or "N/A", 13, "mono", C["text2"], anchor="end")
        d.add(f'<line x1="{pad}" y1="{y + 14}" x2="{w - pad}" y2="{y + 14}" stroke="{C["border"]}" stroke-opacity=".6"/>')
    note = "my commits: default-branch commits linked to this account. N/A: the API did not return the figure."
    nl = wrap(note, 10, w - 2 * pad, "mono")
    for j, ln in enumerate(nl):
        d.text(pad, H - 18 - (len(nl) - 1 - j) * 14, ln, 10, "mono", C["text2"])
    return d.render()
