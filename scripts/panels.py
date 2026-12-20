"""Panels: an editorial profile, split into separate rounded cards.

Every slice is its own SVG card on a transparent canvas, so stacked slices in
the README read as separate sheets with small gaps. Project cards keep links
clickable because each one is its own <picture>.

Colour system: four colours on a golden-ratio split (paper 60%, ink 27%,
ember 10%, pine 3%), with hue separation set by the golden angle. All surface
tints come from mixing these four.

Icons: Lucide (MIT/ISC) for interface marks; Simple Icons (CC0) for tech chips.
Motion is quiet and stays readable without it: one-time entrance reveals, a
slow pill sheen, a soft workflow pulse, a heatmap scan, and a bar replay.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from svgkit import C, LEVELS, Doc, fmt_bytes, fmt_int, png_data_uri, text_width, wrap

ROOT = Path(__file__).resolve().parent
UI = json.loads((ROOT / "data" / "ui_icons.json").read_text(encoding="utf-8"))
W, MW = 880, 420
CARD_W, CARD_MW = 440, 180   # project card slices, one per grid column
PAD, MPAD = 40, 24
R = 18
GAP = 5                      # transparent margin above and below each card


# ------------------------------------------------------------------ helpers
def _card(d: Doc, x=0.5, y=GAP, w=None, h=None, fill=None, stroke=None, r=R):
    w = (d.w - 1) if w is None else w
    h = (d.h - 2 * GAP) if h is None else h
    d.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
          f'fill="{fill or C["card"]}" stroke="{stroke or C["border"]}"/>')


def _icon(d: Doc, name: str, x: float, y: float, size: float = 16,
          color: str | None = None, sw: float = 1.8, opacity: float | None = None):
    """Lucide outline icon at (x, y) with a square `size`."""
    col = color or C["text"]
    body = UI[name]
    op = f' opacity="{opacity}"' if opacity is not None else ""
    d.add(f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" '
          f'viewBox="0 0 24 24" fill="none" stroke="{col}" color="{col}" '
          f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{op}>'
          f'{body}</svg>')


def _anim(d: Doc, extra: str = ""):
    """Shared entrance CSS. Elements stay visible when motion is off."""
    d.style(
        "@keyframes rv{from{opacity:0;transform:translateY(7px)}"
        "to{opacity:1;transform:translateY(0)}}"
        ".rv{animation:rv .55s cubic-bezier(.22,.61,.36,1) backwards}"
        "@keyframes pop{from{opacity:0;transform:scale(.92)}"
        "to{opacity:1;transform:scale(1)}}"
        ".pop{transform-box:fill-box;transform-origin:center;"
        "animation:pop .55s cubic-bezier(.22,.61,.36,1) backwards}"
        + extra)


def _section_head(d: Doc, title: str, note: str = "", icon: str | None = None,
                  icon_color: str | None = None, pad: int = PAD):
    x = pad
    if icon:
        _icon(d, icon, pad, 30, 21, icon_color or C["pine"], 1.9)
        x = pad + 29
    d.text(x, 52, title, 29, "display", C["text"], spacing=-0.2,
           cls="rv", extra='style="animation-delay:.05s"')
    if note:
        d.text(d.w - pad, 50, note, 10, "mono", C["muted"], anchor="end")
    d.add(f'<line x1="{pad}" y1="68.5" x2="{d.w - pad}" y2="68.5" stroke="{C["border"]}"/>')


def _mobile_head(d: Doc, title: str, note: str, icon: str,
                 icon_color: str | None = None, rule_y: float = 62.5):
    _icon(d, icon, MPAD, rule_y - 31, 18, icon_color or C["pine"], 1.9)
    d.text(MPAD + 25, 46, title, 25, "display", C["text"], spacing=-0.2)
    d.text(MW - MPAD, 44, note, 9, "mono", C["muted"], anchor="end")
    d.add(f'<line x1="{MPAD}" y1="{rule_y}" x2="{MW - MPAD}" y2="{rule_y}" '
          f'stroke="{C["border"]}"/>')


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


# -------------------------------------------------------------------- band
def band(title: str, mobile: bool = False) -> str:
    """Slim heading card above the project grid."""
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    h = 78 if mobile else 84
    d = Doc(w, h, title)
    _card(d)
    if mobile:
        _icon(d, "folder-kanban", pad, 29, 19, C["pine"], 1.9)
        d.text(pad + 26, 50, title, 24, "display", C["text"], spacing=-0.2)
    else:
        _icon(d, "folder-kanban", pad, 32, 21, C["pine"], 1.9)
        d.text(pad + 29, 53, title, 29, "display", C["text"], spacing=-0.2)
    d.text(w - pad, 48 if mobile else 51, "selected work", 9 if mobile else 10,
           "mono", C["muted"], anchor="end")
    return d.render()


def band_alt(title: str, cfg: dict) -> str:
    return f"{title}: " + ", ".join(p["name"] for p in cfg["projects"]) + "."


# -------------------------------------------------------------------- hero
def _project_host(cfg: dict, p: dict) -> str:
    live = p.get("live") or f"github.com/{cfg['username']}/{p['repo']}"
    return live.split("//")[-1].rstrip("/")


def hero_alt(cfg: dict, hs: dict) -> str:
    bits = ["Al Shahriar Sowan.", cfg["headline"],
            "Selected work: " + ", ".join(p["name"] for p in cfg["projects"][:3]) + "."]
    if hs.get("public_repos") is not None:
        bits.append(f"{fmt_int(hs['public_repos'])} public repositories.")
    if hs.get("projects") is not None:
        bits.append(f"{fmt_int(hs['projects'])} public projects.")
    if hs.get("last_push"):
        bits.append(f"Latest push {hs['last_push']}.")
    return " ".join(bits)


def _headline(d: Doc, x: float, ys: list[float], lines: list[str], size: float,
              spacing: float = -0.5, step_delay: float = 0.08):
    """Display lines; a final period is drawn in the accent colour."""
    for i, (t, y) in enumerate(zip(lines, ys)):
        extra = f'style="animation-delay:{.05 + i * step_delay:.2f}s"'
        if i == len(lines) - 1 and t.endswith("."):
            d.rich(x, y, [(t[:-1], C["text"]), (".", C["accent"])], size, "display",
                   spacing=spacing, cls="rv", extra=extra)
        else:
            d.text(x, y, t, size, "display", C["text"], spacing=spacing, cls="rv",
                   extra=extra)


def hero(cfg: dict, hs: dict, mobile: bool = False) -> str:
    desc = hero_alt(cfg, hs)
    if mobile:
        return _hero_mobile(cfg, hs, desc)
    pad = PAD
    H = 342
    d = Doc(W, H, cfg["headline"], desc)
    _anim(d, "@keyframes dotp{0%,100%{opacity:1}50%{opacity:.55}}"
             ".dotp{animation:dotp 4.5s ease-in-out infinite}")
    _card(d)

    # identity row
    logo = 32
    d.add(f'<image x="{pad}" y="33" width="{logo}" height="{logo}" '
          f'preserveAspectRatio="xMidYMid meet" '
          f'href="{png_data_uri(ROOT / "data" / "logo_as.png")}"/>')
    d.text(pad + logo + 12, 55, "Al Shahriar Sowan", 14.5, "sans-semi", C["text"],
           spacing=-0.1)
    d.add(f'<circle class="dotp" cx="{W - pad - 96}" cy="50" r="3" fill="{C["pine"]}"/>')
    d.text(W - pad, 54, f"@{cfg['username']}", 10, "mono", C["muted"], anchor="end")

    # headline, wrapped in the left column
    size = 54
    lines = wrap(cfg["headline"], size, 520, "display")
    ys = [140 + i * 60 for i in range(len(lines))]
    _headline(d, pad, ys, lines, size)

    # selected work list on the right
    lx, rx = 592, W - pad
    d.text(lx, 108, "Selected work", 19, "display-i", C["text2"], spacing=-0.1,
           cls="rv", extra='style="animation-delay:.1s"')
    for i, p in enumerate(cfg["projects"][:3]):
        base = 140 + i * 44
        delay = .16 + i * .07
        d.add(f'<g class="rv" style="animation-delay:{delay:.2f}s">')
        d.text(lx, base, p["name"], 14.5, "sans-semi", C["text"], spacing=-0.2)
        host = _fit(_project_host(cfg, p), 9, rx - lx - 30)
        d.text(lx, base + 15, host, 9, "mono", C["muted"])
        _icon(d, "globe", rx - 16, base - 17, 16, C["pine"], 1.8)
        if i:
            d.add(f'<line x1="{lx}" y1="{base - 24:.1f}" x2="{rx}" y2="{base - 24:.1f}" '
                  f'stroke="{C["border"]}"/>')
        d.add("</g>")

    # stats row: three real figures only
    rule_y = 256
    d.add(f'<line x1="{pad}" y1="{rule_y}" x2="{W - pad}" y2="{rule_y}" '
          f'stroke="{C["border"]}"/>')
    stats = [("book-open", "Public repositories", fmt_int(hs.get("public_repos"))),
             ("boxes", "Public projects", fmt_int(hs.get("projects"))),
             ("git-commit-horizontal", "Latest push", hs.get("last_push") or "\u2014")]
    cw = (W - 2 * pad) / 3
    for j, (ic, label, val) in enumerate(stats):
        x = pad + j * cw + (0 if j == 0 else 22)
        delay = .22 + j * .08
        d.add(f'<g class="rv" style="animation-delay:{delay:.2f}s">')
        d.text(x, 302, val, 33 if len(val) <= 5 else 26, "display", C["text"],
               spacing=-0.2)
        _icon(d, ic, x, 310, 14, C["pine"], 1.9)
        d.text(x + 20, 322, label, 11, "sans", C["text2"])
        if j:
            d.add(f'<line x1="{pad + j * cw:.1f}" y1="280" x2="{pad + j * cw:.1f}" '
                  f'y2="322" stroke="{C["border"]}"/>')
        d.add("</g>")
    return d.render()


def _hero_mobile(cfg: dict, hs: dict, desc: str) -> str:
    pad = MPAD
    size = 38
    lines = wrap(cfg["headline"], size, MW - 2 * pad, "display")
    ys = [102 + i * 44 for i in range(len(lines))]
    rule_y = ys[-1] + 34
    value_y = rule_y + 42
    label_y = value_y + 18
    H = int(label_y + 20)
    d = Doc(MW, H, cfg["headline"], desc)
    _anim(d)
    _card(d)

    logo = 28
    d.add(f'<image x="{pad}" y="25" width="{logo}" height="{logo}" '
          f'preserveAspectRatio="xMidYMid meet" '
          f'href="{png_data_uri(ROOT / "data" / "logo_as.png")}"/>')
    d.text(pad + logo + 10, 44, "Al Shahriar Sowan", 13, "sans-semi", C["text"])
    d.text(MW - pad, 43, f"@{cfg['username']}", 9, "mono", C["muted"], anchor="end")

    _headline(d, pad, ys, lines, size, spacing=-0.4)

    d.add(f'<line x1="{pad}" y1="{rule_y}" x2="{MW - pad}" y2="{rule_y}" '
          f'stroke="{C["border"]}"/>')
    stats = [("book-open", "Repositories", fmt_int(hs.get("public_repos"))),
             ("boxes", "Projects", fmt_int(hs.get("projects"))),
             ("git-commit-horizontal", "Latest push", hs.get("last_push") or "\u2014")]
    cw = (MW - 2 * pad) / 3
    for j, (ic, label, val) in enumerate(stats):
        x = pad + j * cw
        d.add(f'<g class="rv" style="animation-delay:{.15 + j * .07:.2f}s">')
        d.text(x, value_y, val, 25 if len(val) <= 5 else 18, "display", C["text"],
               spacing=-0.2)
        _icon(d, ic, x, label_y - 11, 12, C["pine"], 1.9)
        d.text(x + 16, label_y, label, 9, "sans", C["text2"])
        d.add("</g>")
    return d.render()


# ----------------------------------------------------------------- contact
CONTACT_URL = "https://alshahriarsowan.runs-on.dev/contact"


def contact_alt() -> str:
    return "Have a project in mind? Contact me. Opens the contact page."


def contact(mobile: bool = False) -> str:
    """Dark call-to-action card. The README wraps this whole slice in a link."""
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    h = 150 if mobile else 112
    d = Doc(w, h, "Contact me", contact_alt())
    _anim(d, "@keyframes swn{0%,58%{transform:translateX(0);opacity:0}"
             "62%{opacity:1}76%{opacity:1}"
             "84%,100%{transform:translateX(420px);opacity:0}}"
             ".swn{opacity:0;animation:swn 7s ease-in-out 1.2s infinite}")
    _card(d, fill=C["ink"], stroke=C["ink"])
    if mobile:
        d.text(pad, 49, "Have a project in mind?", 27, "display-i", C["paper"],
               spacing=-0.2, cls="rv")
        pill_h = 44
        py = 76
    else:
        d.text(pad, 66, "Have a project in mind?", 30, "display-i", C["paper"],
               spacing=-0.2, cls="rv")
        pill_h = 46
        py = (h - pill_h) / 2
    tw = text_width("Contact me", 13.5, "sans-semi")
    pill_w = 18 + 15 + 7 + tw + 20
    px = pad if mobile else w - pad - pill_w
    d.add(f'<defs><linearGradient id="shg" x1="0" y1="0" x2="1" y2="0">'
          '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
          '<stop offset=".5" stop-color="#FFFFFF" stop-opacity=".9"/>'
          '<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
          f'<clipPath id="pillclip"><rect x="{px:.1f}" y="{py:.1f}" width="{pill_w:.1f}" '
          f'height="{pill_h}" rx="{pill_h / 2}"/></clipPath></defs>')
    d.add(f'<rect x="{px:.1f}" y="{py:.1f}" width="{pill_w:.1f}" height="{pill_h}" '
          f'rx="{pill_h / 2}" fill="{C["paper"]}"/>')
    d.add(f'<g clip-path="url(#pillclip)"><rect class="swn" x="{px - 140:.1f}" '
          f'y="{py:.1f}" width="130" height="{pill_h}" fill="url(#shg)"/></g>')
    _icon(d, "mail", px + 18, py + (pill_h - 15) / 2, 15, C["accent-ink"], 2.0)
    d.text(px + 18 + 15 + 7, py + pill_h / 2 + 4.8, "Contact me", 13.5, "sans-semi",
           C["ink"])
    return d.render()


# ---------------------------------------------------------------- workflow
STEP_ICONS = ["circle-alert", "lightbulb", "clipboard-list", "terminal",
              "flask-conical", "rocket"]


def workflow_alt(cfg: dict) -> str:
    steps = "; ".join(f"{i:02d} {s['title']}: {s['description']}"
                      for i, s in enumerate(cfg["workflow"], 1))
    return f"What I do: {steps}."


def workflow(cfg: dict, mobile: bool = False) -> str:
    if mobile:
        return _workflow_mobile(cfg)
    steps = cfg["workflow"]
    cols, gap, row_gap = 3, 28, 22
    cw = (W - 2 * PAD - gap * (cols - 1)) / cols
    wrapped = [wrap(s["description"], 12.5, cw, "sans") for s in steps]
    rows = max(len(w) for w in wrapped)
    cell_h = 90 + 17.5 * (rows - 1) + 22
    num_rows = (len(steps) + cols - 1) // cols
    H = int(92 + (num_rows - 1) * (cell_h + row_gap) + 90 + 17.5 * (rows - 1) + 22 + GAP)
    d = Doc(W, H, "What I do", workflow_alt(cfg))
    _anim(d, "@keyframes bge{0%,100%{fill:#D9E0D6}7%,13%{fill:#F3DBCD}}"
             ".bge{animation:bge 12s ease-in-out infinite}")
    _card(d)
    _section_head(d, "What I do", "01 \u2014 06", icon="workflow")

    for i, (s, lines) in enumerate(zip(steps, wrapped)):
        r, c = divmod(i, cols)
        x = PAD + c * (cw + gap)
        top = 92 + r * (cell_h + row_gap)
        d.add(f'<line x1="{x:.1f}" y1="{top - 2:.1f}" x2="{x + cw:.1f}" y2="{top - 2:.1f}" '
              f'stroke="{C["border2"]}"/>')
        d.add(f'<rect class="bge" style="animation-delay:{i * 2:.1f}s" x="{x:.1f}" '
              f'y="{top + 8:.1f}" width="34" height="34" rx="10" fill="{C["pine-soft"]}"/>')
        _icon(d, STEP_ICONS[i % len(STEP_ICONS)], x + 8.5, top + 16.5, 17,
              C["pine-ink"], 1.9)
        d.text(x + cw, top + 29, f"{i + 1:02d}", 10.5, "mono", C["accent-ink"],
               anchor="end")
        d.text(x, top + 68, s["title"], 25, "display", C["text"], spacing=-0.2)
        ty = top + 90
        for ln in lines:
            d.text(x, ty, ln, 12.5, "sans", C["text2"])
            ty += 17.5
    return d.render()


def _workflow_mobile(cfg: dict) -> str:
    steps = cfg["workflow"]
    tx = MPAD + 42
    avail = MW - tx - MPAD
    wrapped = [wrap(s["description"], 12, avail, "sans") for s in steps]
    items, y = [], 84.0
    for s, lines in zip(steps, wrapped):
        items.append((y, s["title"], lines))
        y = y + 44 + 16.5 * (len(lines) - 1) + 20
    H = int(y - 16 + 16 + GAP)
    d = Doc(MW, H, "What I do", workflow_alt(cfg))
    _anim(d, "@keyframes bge{0%,100%{fill:#D9E0D6}7%,13%{fill:#F3DBCD}}"
             ".bge{animation:bge 12s ease-in-out infinite}")
    _card(d)
    _mobile_head(d, "What I do", "01 \u2014 06", "workflow")
    for i, (top, title, lines) in enumerate(items):
        if i:
            d.add(f'<line x1="{MPAD}" y1="{top - 12:.1f}" x2="{MW - MPAD}" '
                  f'y2="{top - 12:.1f}" stroke="{C["border"]}"/>')
        d.add(f'<rect class="bge" style="animation-delay:{i * 2:.1f}s" x="{MPAD}" '
              f'y="{top + 2:.1f}" width="30" height="30" rx="9" fill="{C["pine-soft"]}"/>')
        _icon(d, STEP_ICONS[i % len(STEP_ICONS)], MPAD + 7.5, top + 9.5, 15,
              C["pine-ink"], 1.9)
        d.text(tx, top + 22, title, 22, "display", C["text"], spacing=-0.2)
        d.text(MW - MPAD, top + 20, f"{i + 1:02d}", 9.5, "mono", C["accent-ink"],
               anchor="end")
        ty = top + 44
        for ln in lines:
            d.text(tx, ty, ln, 12, "sans", C["text2"])
            ty += 16.5
    return d.render()


# ------------------------------------------------------------------- stack
def _chip_w(name: str, icons: dict) -> float:
    return (48 if icons.get(name) else 27) + text_width(name, 12.5)


def _chip(d: Doc, x: float, y: float, name: str, icons: dict, delay: float = 0.0):
    ic = icons.get(name)
    w = _chip_w(name, icons)
    d.add(f'<g class="rv" style="animation-delay:{delay:.2f}s">')
    d.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="32" rx="16" '
          f'fill="{C["tile"]}" stroke="{C["border"]}"/>')
    if ic:
        # monochrome icons keep the four-colour rule.
        d.add(f'<svg x="{x + 11:.1f}" y="{y + 8:.1f}" width="16" height="16" '
              f'viewBox="0 0 24 24"><path fill="{C["ink"]}" fill-opacity=".82" '
              f'd="{ic["path"]}"/></svg>')
        d.text(x + 34, y + 20.5, name, 12.5, "sans", C["text"])
    else:
        d.text(x + 13, y + 20.5, name, 12.5, "sans", C["text"])
    d.add("</g>")
    return w


def stack_alt(cfg: dict) -> str:
    return "Tech stack. " + " ".join(
        f"{g['group']}: {', '.join(g['items'])}." for g in cfg["stack"])


def stack(cfg: dict, icons: dict, mobile: bool = False) -> str:
    groups = cfg["stack"]
    w, pad = (MW, MPAD) if mobile else (W, PAD)
    label_w = 0 if mobile else 170
    max_x = w - pad
    y, last_line = 92.0, 92.0
    rows = []
    for g in groups:
        rows.append((g, y))
        if mobile:
            d_lines = []
            x, line_y = pad, y + 24
            for name in g["items"]:
                cw = _chip_w(name, icons)
                if x + cw > max_x and x > pad:
                    x, line_y = pad, line_y + 40
                d_lines.append((x, line_y, name))
                x += cw + 8
            last_line = line_y
            y = last_line + 32 + 30
        else:
            x, line_y = pad + label_w, y
            d_lines = []
            for name in g["items"]:
                cw = _chip_w(name, icons)
                if x + cw > max_x and x > pad + label_w:
                    x, line_y = pad + label_w, line_y + 40
                d_lines.append((x, line_y, name))
                x += cw + 8
            last_line = line_y
            y = last_line + 40 + 18
        rows[-1] = (g, rows[-1][1], d_lines)
    H = int(last_line + 32 + 24 + GAP)
    d = Doc(w, H, "Tech stack", stack_alt(cfg))
    _anim(d)
    _card(d)
    if mobile:
        _mobile_head(d, "Tech stack", "tools", "layers")
    else:
        _section_head(d, "Tech stack", "tools I build with", icon="layers")
    for gi, (g, gy, items) in enumerate(rows):
        if gi:
            ry = gy - 14
            d.add(f'<line x1="{pad}" y1="{ry:.1f}" x2="{w - pad}" y2="{ry:.1f}" '
                  f'stroke="{C["border"]}"/>')
        if mobile:
            d.text(pad, gy + 12, g["group"], 12.5, "sans-semi", C["text"])
        else:
            d.add(f'<rect x="{pad}" y="{gy + 12.5:.1f}" width="5" height="5" rx="1.5" '
                  f'fill="{C["pine"]}"/>')
            d.text(pad + 12, gy + 21, g["group"], 12.5, "sans-semi", C["text"])
        for j, (x, iy, name) in enumerate(items):
            _chip(d, x, iy, name, icons, gi * .09 + j * .025)
    return d.render()


# ---------------------------------------------------------------- projects
def _host(p: dict, meta: dict) -> str:
    return (p.get("live") or f"github.com/{meta['full_name']}").split("//")[-1].rstrip("/")


def project_alt(p: dict, meta: dict) -> str:
    kind = f"{p['kind']}. " if p.get("kind") else ""
    tags = f"Built with {', '.join(p['tags'])}. " if p.get("tags") else ""
    return f"{p['name']}: {kind}{p['description']} {tags}{_host(p, meta)}."


def _project_lines(p: dict, mobile: bool) -> list[str]:
    if mobile:
        return _clamp(p["description"], 11.5, 149.5, 2)
    return _clamp(p["description"], 13, 389.5, 3)


def project_height(p: dict, mobile: bool) -> int:
    """Slice height, including the transparent top and bottom margins."""
    n = len(_project_lines(p, mobile))
    if mobile:
        card_top = 4
        last = card_top + 58 + 15.5 * (n - 1)
        return int(round(last + 16 + 4))
    card_top = GAP
    last = card_top + 90 + 19 * (n - 1)
    tags_top = last + 14
    meta_base = tags_top + 22 + 24
    return int(round(meta_base + 18 + GAP))


def _project_meta(d: Doc, x: float, y: float, meta: dict, kind: str, max_x: float):
    items = []
    if kind:
        items.append((None, kind))
    if meta.get("stars") is not None:
        items.append(("star", fmt_int(meta["stars"])))
    if meta.get("language"):
        items.append(("code-xml", meta["language"]))
    if meta.get("pushed"):
        items.append(("clock", meta["pushed"]))
    if not items:
        items = [(None, meta.get("host") or meta.get("full_name", ""))]
    cur = x
    for ic, s in items:
        size = 10.5
        tw = text_width(s, size, "mono")
        need = (12 + 5 if ic else 0) + tw
        if cur + need > max_x and cur > x:
            break
        if ic:
            _icon(d, ic, cur, y - 11, 12, C["pine"], 1.9)
            cur += 12 + 5
            d.text(cur, y, s, size, "mono", C["text2"])
        else:
            d.text(cur, y, s, size, "mono", C["muted"])
        cur += tw + 13


def project_card(p: dict, meta: dict, mobile: bool, col: int, height: int) -> str:
    d = Doc(CARD_MW if mobile else CARD_W, height, p["name"], project_alt(p, meta))
    _anim(d, "@keyframes bl{0%{stroke-dashoffset:1000;stroke-opacity:0}"
             "7%{stroke-opacity:.5}86%{stroke-opacity:.5}"
             "100%{stroke-dashoffset:0;stroke-opacity:0}}"
             ".bl{animation:bl 9s linear infinite}"
             "@keyframes fl{0%,100%{transform:translateY(0)}"
             "50%{transform:translateY(-2.4px)}}"
             ".fl{animation:fl 5.5s ease-in-out infinite}"
             "@keyframes cin{from{opacity:0;transform:translateY(8px)}"
             "to{opacity:1;transform:translateY(0)}}"
             ".cin{animation:cin .5s cubic-bezier(.22,.61,.36,1) backwards}")
    x = 0.5 if col == 0 else 6.0
    if mobile:
        cw, pad, card_top, icon = 173.5, 12, 4, 26
        rrect = 14
    else:
        cw, pad, card_top, icon = 433.5, 22, GAP, 44
        rrect = 16
    d.add(f'<g class="cin" style="animation-delay:{col * .08:.2f}s">')
    d.add(f'<rect x="{x}" y="{card_top}" width="{cw}" height="{height - 2 * card_top}" '
          f'rx="{rrect}" fill="{C["tile"]}" stroke="{C["border"]}"/>')
    if not mobile:
        d.add(f'<rect class="bl" style="animation-delay:{col * 1.1:.1f}s" x="{x}" '
              f'y="{card_top}" width="{cw}" height="{height - 2 * card_top}" '
              f'rx="{rrect}" fill="none" stroke="{C["accent"]}" stroke-width="1.2" '
              f'stroke-opacity="0" pathLength="1000" stroke-dasharray="130 870"/>')

    # icon tile (gentle float)
    ix, iy = x + pad, card_top + (14 if mobile else 20)
    d.add(f'<g class="fl" style="animation-delay:{col * .5:.1f}s">')
    d.add(f'<rect x="{ix:.1f}" y="{iy:.1f}" width="{icon}" height="{icon}" '
          f'rx="{8 if mobile else 12}" fill="{C["raised"]}" stroke="{C["border"]}"/>')
    ip = 3 if mobile else 5
    d.add(f'<image x="{ix + ip:.1f}" y="{iy + ip:.1f}" width="{icon - 2 * ip}" '
          f'height="{icon - 2 * ip}" preserveAspectRatio="xMidYMid meet" '
          f'href="{png_data_uri(ROOT / p["icon"])}"/>')
    d.add("</g>")

    tx = ix + icon + (9 if mobile else 14)
    if mobile:
        fit_w = x + cw - pad - tx - 8
        d.text(tx, card_top + 31, _fit(p["name"], 12.5, fit_w, "sans-semi"), 12.5,
               "sans-semi", C["text"], spacing=-0.2)
        ty = card_top + 58
        for ln in _project_lines(p, mobile):
            d.text(ix, ty, ln, 11.5, "sans", C["text2"])
            ty += 15.5
        d.add("</g>")
        return d.render()

    # desktop card
    rx = x + cw - pad
    fit_w = rx - tx - 26
    d.text(tx, card_top + 39, _fit(p["name"], 17.5, fit_w, "sans-semi"), 17.5,
           "sans-semi", C["text"], spacing=-0.3)
    d.text(tx, card_top + 58, _fit(_host(p, meta), 10, rx - tx), 10, "mono",
           C["text2"])
    _icon(d, "external-link", rx - 16, card_top + 24, 16, C["pine"], 1.9)

    ty = card_top + 90
    for ln in _project_lines(p, mobile):
        d.text(ix, ty, ln, 13, "sans", C["text2"])
        ty += 19

    # tag chips
    tags_top = ty - 19 + 14
    tx0 = ix
    for tag in p.get("tags", [])[:3]:
        tw = text_width(tag, 10.5)
        chip_w = tw + 18
        if tx0 + chip_w > rx:
            break
        d.add(f'<rect x="{tx0:.1f}" y="{tags_top:.1f}" width="{chip_w:.1f}" height="22" '
              f'rx="11" fill="{C["raised"]}"/>')
        d.text(tx0 + 9, tags_top + 15, tag, 10.5, "sans", C["text2"])
        tx0 += chip_w + 6

    # meta line at the bottom: icons from Lucide replace words
    meta_y = height - GAP - 18
    _project_meta(d, ix, meta_y, meta, p.get("kind", ""), rx)
    d.add("</g>")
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
    weeks = cal["weeks"] if cal else []
    if mobile:
        gy = 84.0
        step = min(7.15, (w - 2 * pad) / max(len(weeks), 52))
        cell = step - 1.3
        gx = pad
        rule_y = gy + 7 * step + 16
        value_y = rule_y + 25
        label_y = value_y + 16
        H = int(label_y + 20)
    else:
        gy, gx, step, cell = 100.0, 62.0, 14.6, 11.6
        rule_y = gy + 7 * step + 22
        value_y = rule_y + 36
        label_y = value_y + 20
        H = int(label_y + 22)
    grid_w = max(len(weeks) * step - (step - cell), cell)
    d = Doc(w, H, "Contributions, last 12 months", desc)
    _anim(d, "@keyframes rvk{from{opacity:0}to{opacity:1}}"
             ".wk{animation:rvk .5s ease backwards}"
             "@keyframes scan{0%{transform:translateX(0);opacity:0}"
             "5%{opacity:.14}42%{transform:translateX(" + f"{grid_w:.1f}px" + ");opacity:.14}"
             "50%,100%{transform:translateX(" + f"{grid_w:.1f}px" + ");opacity:0}}"
             ".scan{opacity:0;animation:scan 16s linear infinite}")
    _card(d)
    if mobile:
        _mobile_head(d, "Contributions", "last 12 months", "flame", C["accent-ink"])
    else:
        _section_head(d, "Contributions", "last 12 months \u00b7 may include private",
                      icon="flame", icon_color=C["accent-ink"])

    # soft scanning band behind the cells
    d.add(f'<defs><clipPath id="heatclip"><rect x="{gx:.1f}" y="{gy:.1f}" '
          f'width="{grid_w:.1f}" height="{7 * step:.1f}" rx="3"/></clipPath></defs>')
    d.add(f'<g clip-path="url(#heatclip)"><rect class="scan" x="{gx:.1f}" y="{gy:.1f}" '
          f'width="{max(cell * 4, 18):.1f}" height="{7 * step:.1f}" fill="{C["accent"]}"/></g>')

    last_x, seen = -99, None
    for i, wk in enumerate(weeks):
        m = dt.date.fromisoformat(wk["contributionDays"][0]["date"]).strftime("%b").lower()
        if m != seen:
            x = gx + i * step
            if x - last_x > (20 if mobile else 30):
                d.text(x, gy - 10, m, 8.5 if mobile else 9.5, "mono", C["text2"])
                last_x = x
            seen = m
    if not mobile:
        for row, lab in ((1, "mon"), (3, "wed"), (5, "fri")):
            d.text(pad, gy + row * step + cell - 1, lab, 9.5, "mono", C["text2"])
    lvl = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
           "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
    for i, wk in enumerate(weeks):
        d.add(f'<g class="wk" style="animation-delay:{i * .012:.3f}s">')
        for day in wk["contributionDays"]:
            row = dt.date.fromisoformat(day["date"]).isoweekday() % 7
            d.add(f'<rect x="{gx + i * step:.1f}" y="{gy + row * step:.1f}" '
                  f'width="{cell:.1f}" height="{cell:.1f}" rx="2" '
                  f'fill="{LEVELS[lvl.get(day["contributionLevel"], 0)]}">'
                  f'<title>{day["date"]}: {day["contributionCount"]}</title></rect>')
        d.add("</g>")

    d.add(f'<line x1="{pad}" y1="{rule_y:.1f}" x2="{w - pad}" y2="{rule_y:.1f}" '
          f'stroke="{C["border"]}"/>')
    items = [(fmt_int(total), "contributions"),
             (fmt_int(cur), "current streak, days"),
             (fmt_int(lng), "longest streak, days")]
    if mobile:
        cw = (w - 2 * pad) / 3
        for j, (v, lab) in enumerate(items):
            d.text(pad + j * cw, value_y, v, 23, "display", C["text"], spacing=-0.2,
                   cls="rv", extra=f'style="animation-delay:{.1 + j * .08:.2f}s"')
            d.text(pad + j * cw, label_y, lab.replace(", days", ""), 9, "sans", C["text2"])
    else:
        x = pad
        for j, (v, lab) in enumerate(items):
            d.text(x, value_y, v, 33, "display", C["text"], spacing=-0.2,
                   cls="rv", extra=f'style="animation-delay:{.1 + j * .08:.2f}s"')
            vw = text_width(v, 33, "display", -0.2)
            d.text(x + vw + 10, label_y, lab, 11, "sans", C["text2"])
            x += max(vw + 10 + text_width(lab, 11, "sans"), 150) + 30
        more_w = text_width("more", 9.5, "mono")
        lx = w - pad - 5 * 14 - 8 - more_w
        d.text(lx - 8, label_y, "less", 9.5, "mono", C["text2"], anchor="end")
        for k, col in enumerate(LEVELS):
            d.add(f'<rect x="{lx + k * 14:.1f}" y="{label_y - 10:.1f}" width="10.5" '
                  f'height="10.5" rx="2" fill="{col}"/>')
        d.text(lx + 5 * 14 - 3.5 + 8, label_y, "more", 9.5, "mono", C["text2"])
    return d.render()


# --------------------------------------------------------------- languages
SHADES = ["#D94A18", "#1E6B5B", "#17140F", "#E69170", "#79A497", "#75726B"]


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
    bar_y, bar_h, ty, row = (76, 12, 114, 23) if mobile else (90, 14, 136, 24)
    H = int(ty + row * max(len(shown) - 1, 0) + 26 + GAP)
    d = Doc(w, H, "Languages by bytes", desc)
    _anim(d, "@keyframes grow{0%{transform:scaleX(0)}7%,88%{transform:scaleX(1)}"
             "96%,100%{transform:scaleX(0)}}"
             ".bar{transform-box:fill-box;transform-origin:left center;"
             "animation:grow 9s cubic-bezier(.22,.61,.36,1) .8s infinite}")
    _card(d)
    if mobile:
        _mobile_head(d, "Languages", "by bytes", "code-xml", rule_y=60.5)
    else:
        _section_head(d, "Languages", "by bytes \u00b7 public non-fork repos", icon="code-xml")

    # segmented bar, rounded at both ends by a clip path
    bx, bw = pad, w - 2 * pad
    d.add(f'<defs><clipPath id="barclip"><rect x="{bx}" y="{bar_y}" width="{bw}" '
          f'height="{bar_h}" rx="{bar_h / 2}"/></clipPath></defs>')
    x = bx
    segs = []
    for i, (n, b) in enumerate(shown):
        sw = bw * b / total
        bwid = max(sw - 2, .8)
        segs.append(f'<rect x="{x:.1f}" y="{bar_y}" width="{bwid:.1f}" height="{bar_h}" '
                    f'fill="{SHADES[min(i, len(SHADES) - 1)]}"/>')
        x += sw
    d.add(f'<g clip-path="url(#barclip)"><g class="bar">' + "".join(segs) + "</g></g>")

    c_pct = w - pad - (66 if mobile else 108)
    for i, (n, b) in enumerate(shown):
        y = ty + i * row
        sh = SHADES[min(i, len(SHADES) - 1)]
        d.add(f'<g class="rv" style="animation-delay:{.12 + i * .03:.2f}s">')
        d.add(f'<rect x="{pad}" y="{y - (8 if mobile else 9)}" width="8" height="8" rx="2" '
              f'fill="{sh}"/>')
        d.text(pad + 17, y, _fit(n, 11.5 if mobile else 12, c_pct - 42 - pad - 17),
               11.5 if mobile else 12, "sans", C["text"])
        if not mobile:
            lead_x1 = pad + 17 + text_width(n, 12) + 8
            if lead_x1 < c_pct - 56:
                d.add(f'<line x1="{lead_x1:.0f}" y1="{y - 4}" x2="{c_pct - 54}" y2="{y - 4}" '
                      f'stroke="{C["border"]}" stroke-dasharray="1 5"/>')
        d.text(c_pct, y, f"{b / total * 100:.1f}%", 11 if not mobile else 10, "mono",
               C["text"], anchor="end")
        d.text(w - pad, y, fmt_bytes(b), 10.5 if not mobile else 9, "mono",
               C["text2"], anchor="end")
        d.add("</g>")
    return d.render()


# ---------------------------------------------------------------- activity
TILE_ICONS = ["folder", "star", "git-fork", "git-commit-horizontal",
              "git-pull-request", "circle-dot", "calendar-days", "trending-up"]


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
    gap = 8 if mobile else 10
    tw = (w - 2 * pad - gap * (cols - 1)) / cols
    th = 72
    t0 = 82.0 if mobile else 92.0
    nrows = (len(tiles) + cols - 1) // cols
    grid_bottom = t0 + nrows * th + (nrows - 1) * gap
    table_y = grid_bottom + (18 if mobile else 22)
    first_row = table_y + 28 + (21 if mobile else 22)
    row_h = 30
    H = int(first_row + row_h * (len(rows) - 1) + 18 + GAP)
    d = Doc(w, H, "Activity", desc)
    _anim(d)
    _card(d)
    if mobile:
        _mobile_head(d, "Activity", "public only", "chart-no-axes-column", rule_y=60.5)
    else:
        _section_head(d, "Activity", "public only", icon="chart-no-axes-column")

    for i, (label, val, note) in enumerate(tiles):
        r, c = divmod(i, cols)
        x = pad + c * (tw + gap)
        y = t0 + r * (th + gap)
        d.add(f'<g class="rv" style="animation-delay:{.04 + i * .045:.2f}s">')
        d.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{tw:.1f}" height="{th}" rx="12" '
              f'fill="{C["raised"]}"/>')
        d.text(x + 14, y + 18, label, 10.5, "sans", C["text2"])
        _icon(d, TILE_ICONS[i % len(TILE_ICONS)], x + tw - 14 - 15, y + 12, 15,
              C["pine"], 1.9)
        d.text(x + 14, y + 45, fmt_int(val), 27, "display",
               C["text"] if val is not None else C["text2"], spacing=-0.2)
        d.text(x + 14, y + 60, note, 8.5, "mono", C["muted"])
        d.add("</g>")

    # project table
    d.add(f'<rect x="{pad}" y="{table_y:.1f}" width="{w - 2 * pad}" height="28" rx="8" '
          f'fill="{C["raised"]}"/>')
    if mobile:
        cx = [pad + 10, 240, 310, w - pad - 10]
    else:
        cx = [pad + 14, 462, 604, w - pad - 14]
    for j, hd in enumerate(["project", "my commits", "stars", "last push"]):
        if j == 0:
            d.text(cx[j], table_y + 18, hd, 9.5, "mono", C["text2"])
        else:
            d.text(cx[j], table_y + 18, hd, 9.5, "mono", C["text2"], anchor="end")
    for i, r in enumerate(rows):
        y = first_row + i * row_h
        d.add(f'<g class="rv" style="animation-delay:{.22 + i * .06:.2f}s">')
        d.text(cx[0], y, _fit(r["name"], 12.5 if mobile else 13, cx[1] - cx[0] - 12,
                              "sans-semi"), 12.5 if mobile else 13, "sans-semi", C["text"])
        d.text(cx[1], y, fmt_int(r["commits"]), 11 if mobile else 11.5, "mono",
               C["text"] if r["commits"] is not None else C["text2"], anchor="end")
        d.text(cx[2], y, fmt_int(r["stars"]), 11 if mobile else 11.5, "mono",
               C["text"] if r["stars"] is not None else C["text2"], anchor="end")
        d.text(cx[3], y, r["pushed"] or "\u2014", 9.5 if mobile else 10.5, "mono",
               C["text2"], anchor="end")
        d.add(f'<line x1="{pad}" y1="{y + 10}" x2="{w - pad}" y2="{y + 10}" '
              f'stroke="{C["border"]}" stroke-opacity=".7"/>')
        d.add("</g>")
    return d.render()
