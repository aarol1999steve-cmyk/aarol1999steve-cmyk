"""Draws every picture on the profile.

    pip install fonttools uharfbuzz
    python scripts/render_cards.py

Reads data/github.json (written by .github/workflows/cards.yml) and writes
cards/*.svg. Lettering is converted to outlines, so it looks the same everywhere.
"""
import base64
import datetime as dt
import io
import json
import math
import random
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/github.json"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "cards"

INK, COAL, WHITE = "#0c0b0d", "#2a2528", "#ffffff"
CRIMSON, STEEL, KHAKI, MIST, SKY = "#c4200d", "#1f4559", "#b9986a", "#dfe5e8", "#9cc0d1"
SOFT = "#b9b2b4"
HEAT = {"NONE": COAL, "FIRST_QUARTILE": "#6d160c", "SECOND_QUARTILE": "#b3200f",
        "THIRD_QUARTILE": "#f0492c", "FOURTH_QUARTILE": "#ffc2a3"}
LANG_COLOURS = ["#f0492c", KHAKI, SKY, "#f3efe9", "#6f8f9e"]


# ---------------------------------------------------------------- lettering
class Face:
    def __init__(self, name):
        tt = TTFont(ROOT / "assets/fonts" / f"{name}.woff")
        tt.flavor = None
        raw = io.BytesIO()
        tt.save(raw)
        self.glyphs, self.order, self.upem = tt.getGlyphSet(), tt.getGlyphOrder(), tt["head"].unitsPerEm
        self.font = hb.Font(hb.Face(raw.getvalue()))

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf)
        return [(self.order[i.codepoint], p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def width(self, text, size):
        return sum(g[1] for g in self.shape(text)) * size / self.upem

    def path(self, text, x, y, size):
        k = size / self.upem
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".removesuffix(".0"))
        for name, adv, dx, dy in self.shape(text):
            self.glyphs[name].draw(TransformPen(pen, (k, 0, 0, -k, x + dx * k, y - dy * k)))
            x += adv * k
        return pen.getCommands()


GOTHIC = Face("grenze-gotisch-latin-700-normal")
BODY = Face("archivo-latin-500-normal")
BOLD = Face("archivo-latin-700-normal")


def text(face, s, x, y, size, fill, anchor="start"):
    shift = {"start": 0, "middle": .5, "end": 1}[anchor] * face.width(s, size)
    return f'<path fill="{fill}" d="{face.path(s, x - shift, y, size)}"/>'


def wrap(face, s, size, width):
    lines, line = [], ""
    for word in s.split():
        trial = f"{line} {word}".strip()
        if line and face.width(trial, size) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def image(name, x, y, w, h, extra=""):
    b64 = base64.b64encode((ROOT / "assets" / name).read_bytes()).decode()
    return f'<image href="data:image/webp;base64,{b64}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" {extra}/>'


def save(name, w, h, label, body, css="", radius=10):
    """Animations only ever start from or pass through hidden states: with motion off, all is visible."""
    esc = label.replace("&", "&amp;").replace("<", "&lt;")
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
        f"<title>{esc}</title><style>{css}"
        "@media(prefers-reduced-motion:reduce){*{animation:none!important}.fx{display:none}}</style>"
        f'<clipPath id="card"><rect width="{w}" height="{h}" rx="{radius}"/></clipPath>'
        f'<g clip-path="url(#card)">{body}</g></svg>\n', encoding="utf-8")


# --------------------------------------------------------------------- hero
def hero(name, w, h, scale, left, top, hem, size, lines, intro):
    pw, ph = 1920 * scale, 1080 * scale
    at = lambda x, y: (left + x * scale, top + y * scale)
    neck, eyes = at(990, 450), [at(938, 446), at(1019, 442)]
    rnd = random.Random(7)
    embers = "".join(
        f'<circle class="ember fx" cx="{rnd.uniform(0, w):.0f}" cy="{hem + 30:.0f}" r="{rnd.uniform(1.2, 3):.1f}" '
        f'fill="{rnd.choice(["#ff5a3d", CRIMSON, "#ff9a5c"])}" '
        f'style="animation-duration:{rnd.uniform(5, 10):.1f}s;animation-delay:-{rnd.uniform(0, 10):.1f}s;'
        f'--dx:{rnd.uniform(20, 120):.0f}px"/>' for _ in range(26))
    glow = "".join(f'<circle class="eye" cx="{x:.1f}" cy="{y:.1f}" r="{26 * scale:.1f}" fill="url(#eye)"/>' for x, y in eyes)
    # The light that runs along the sword, clipped to the blade.
    blade = " ".join(f"{x:.0f},{y:.0f}" for x, y in (at(135, 214), at(905, 312), at(900, 425), at(125, 338)))
    y, words = hem + size * .98, ""
    for line in lines:
        words += text(GOTHIC, line, w * .045, y, size, WHITE)
        y += size * .86
    y += size * -.86 + 34
    for i, line in enumerate(intro):
        words += text(BOLD if i == 0 else BODY, line, w * .045 + 2, y, 17 if w > 500 else 15.5, WHITE if i == 0 else SOFT)
        y += 25
    body = (
        '<defs><radialGradient id="eye"><stop stop-color="#ff3a1c"/><stop offset=".35" stop-color="#ff3a1c" stop-opacity=".75"/>'
        '<stop offset="1" stop-color="#ff3a1c" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="shine"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".75"/>'
        f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><clipPath id="blade"><polygon points="{blade}"/></clipPath></defs>'
        f'<rect width="{w}" height="{h}" fill="#fff"/>'
        f'<g class="cape">{image("cape.webp", left, top, pw, ph)}</g>'
        f'{image("knight.webp", left, top, pw, ph)}{glow}'
        f'<g clip-path="url(#blade)"><rect class="shine fx" x="{left - 90:.0f}" y="{top}" width="90" height="{ph:.0f}" fill="url(#shine)"/></g>'
        f'<path fill="{CRIMSON}" d="M0 {hem + 6}L{w} {hem - w * .055 - 12:.0f}V{hem - w * .055 + 10:.0f}L0 {hem + 20}Z"/>'
        f'<path fill="{INK}" d="M0 {hem + 14}L{w} {hem - w * .055 + 4:.0f}V{h}H0Z"/>{embers}{words}')
    css = (f".cape{{transform-origin:{neck[0]:.0f}px {neck[1]:.0f}px;animation:sway 7s ease-in-out infinite alternate}}"
           "@keyframes sway{from{transform:skewY(-1.2deg) scaleX(.99)}to{transform:skewY(1.6deg) scaleX(1.02)}}"
           ".eye{animation:eye 3.6s ease-in-out infinite alternate}@keyframes eye{from{opacity:.35}to{opacity:1}}"
           f".shine{{animation:shine 6s ease-in-out infinite}}@keyframes shine{{0%,45%{{transform:none}}100%{{transform:translateX({pw * .6:.0f}px)}}}}"
           f".ember{{opacity:0;animation:ember linear infinite}}@keyframes ember{{0%{{opacity:0}}12%{{opacity:.95}}100%{{opacity:0;transform:translate(var(--dx),-{hem}px)}}}}")
    save(name, w, h, "Aarol Stanley Lobo, BCA student at Nitte University, Karnataka", body, css)


# --------------------------------------------------------------- statistics
def load():
    if not DATA.exists():
        return None
    user = json.loads(DATA.read_text())
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"], d["contributionLevel"])
            for wk in weeks for d in wk["contributionDays"]]
    langs = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            langs[edge["node"]["name"]] = langs.get(edge["node"]["name"], 0) + edge["size"]
    return {"weeks": weeks, "days": days, "langs": sorted(langs.items(), key=lambda kv: -kv[1])}


def streaks(days):
    """Current and longest run of active days. A quiet today does not end the current run."""
    longest = run = 0
    for _, count, _ in days:
        run = run + 1 if count else 0
        longest = max(longest, run)
    tail = days[:-1] if days and not days[-1][1] else days
    current = 0
    for _, count, _ in reversed(tail):
        if not count:
            break
        current += 1
    return current, longest


def stats(name, w, data, shown):
    wide = w > 500
    pad = 38 if wide else 22
    if data:
        current, longest = streaks(data["days"])
        total = sum(d[1] for d in data["days"])
        figures = [(f"{total:,}", "contributions in a year"), (f"{current:,}", f"day{'' if current == 1 else 's'}, current streak"),
                   (f"{longest:,}", f"day{'' if longest == 1 else 's'}, longest streak"), (f"{sum(1 for d in data['days'] if d[1]):,}", "active days")]
        weeks = data["weeks"][-shown:]
    else:
        figures = [("–", "contributions in a year"), ("–", "days, current streak"), ("–", "days, longest streak"), ("–", "active days")]
        weeks = [{"contributionDays": [{"date": None, "contributionLevel": "NONE"}] * 7}] * shown
    body, y = "", 0
    if wide:
        col = (w - 2 * pad) / 4
        for i, (num, label) in enumerate(figures):
            x = pad + i * col
            body += text(GOTHIC, num, x, 92, 78, WHITE) + text(BODY, label, x + 2, 120, 15, SOFT)
        y = 176
    else:
        for i, (num, label) in enumerate(figures):
            x, yy = pad + (i % 2) * (w - 2 * pad) / 2, 74 + (i // 2) * 104
            body += text(GOTHIC, num, x, yy, 66, WHITE) + text(BODY, label, x + 2, yy + 24, 14.5, SOFT)
        y = 246

    # The sword: one column of the blade per week, one cell per day.
    step = 11 if wide else 11.4
    cell, hilt = step - 2.2, 108 if wide else 66
    x0, tall = pad + hilt, 7 * step
    x1, mid = x0 + shown * step, y + tall / 2
    e = 9  # steel edge around the cells
    tip = min(w - pad + 14, x1 + 58)
    steel = f"M{x0 - 10:.1f} {y - e}H{x1 + 2:.1f}L{tip:.1f} {mid:.1f}L{x1 + 2:.1f} {y + tall + e}H{x0 - 10:.1f}Z"
    body += ('<defs><linearGradient id="steel" x2="0" y2="1"><stop stop-color="#f3efe9"/><stop offset=".09" stop-color="#7d7478"/>'
             '<stop offset=".5" stop-color="#3a3337"/><stop offset=".91" stop-color="#5b5257"/><stop offset="1" stop-color="#d8cfc6"/></linearGradient>'
             '<linearGradient id="shine"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".3"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
             f'<clipPath id="sword"><path d="{steel}"/></clipPath></defs>'
             f'<path d="{steel}" fill="url(#steel)"/><rect x="{x0 - 2:.1f}" y="{y - 2:.1f}" width="{shown * step + 2:.1f}" height="{tall + 2:.1f}" fill="{INK}"/>')
    gx = x0 - 12
    grip = pad + 10
    body += (f'<rect x="{grip}" y="{mid - 8:.1f}" width="{gx - grip:.1f}" height="16" fill="{CRIMSON}"/>'
             + "".join(f'<path d="M{gx - 16 - i * 10:.1f} {mid - 8:.1f}l-7 16" stroke="#7a0f08" stroke-width="3"/>'
                       for i in range(int((gx - grip - 20) // 10)))
             + f'<circle cx="{grip}" cy="{mid:.1f}" r="13" fill="{KHAKI}"/><circle cx="{grip}" cy="{mid:.1f}" r="5" fill="{INK}"/>'
             + f'<path fill="{KHAKI}" d="M{gx + 4:.1f} {y - 32:.1f}q-20 12 -14 34V{y + tall - 2:.1f}q-6 22 14 34q-3 -20 4 -34V{y + 2:.1f}q-7 -14 -4 -34Z"/>')
    last_month, last_x = None, -99
    for c, week in enumerate(weeks):
        x, cells = x0 + c * step, ""
        found = week["contributionDays"]
        for d in found:
            row = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7 if d["date"] else None
            if row is not None:
                cells += f'<rect x="{x:.1f}" y="{y + row * step:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="{HEAT[d["contributionLevel"]]}"/>'
        if not data:
            cells = "".join(f'<rect x="{x:.1f}" y="{y + r * step:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="{COAL}"/>' for r in range(7))
        body += f'<g class="wk" style="animation-delay:{c * .025:.2f}s">{cells}</g>'
        if data:
            first = dt.date.fromisoformat(found[0]["date"])
            if first.month != last_month and x - last_x > 34 and x < x1 - 20:
                body += text(BODY, first.strftime("%b"), x, y + tall + 32, 13.5, SOFT)
                last_x = x
            last_month = first.month
    body += f'<g clip-path="url(#sword)"><rect class="shine fx" x="{x0 - 120:.0f}" y="{y - e}" width="110" height="{tall + 2 * e:.0f}" fill="url(#shine)"/></g>'

    # Key
    y += tall + (66 if wide else 64)
    if not data:
        body += text(BODY, "The numbers arrive with the first daily refresh.", pad, y, 15, SOFT)
        h = y + 32
    else:
        period = "Each column of the blade is a week" if wide else f"Last {shown} weeks"
        body += text(BODY, period, pad, y, 14, SOFT)
        key = w - pad - 5 * 14 - 42
        body += text(BODY, "Less", key - 8, y, 14, SOFT, "end")
        for i, colour in enumerate(HEAT.values()):
            body += f'<rect x="{key + i * 14}" y="{y - 10:.1f}" width="11" height="11" fill="{colour}"/>'
        body += text(BODY, "More", w - pad, y, 14, SOFT, "end")
        h = y + 32
        size = sum(v for _, v in data["langs"])
        if size:
            top = data["langs"][:4]
            rest = size - sum(v for _, v in top)
            parts = top + ([("Other", rest)] if rest else [])
            y += 50
            body += text(BOLD, "Languages in my public repositories", pad, y, 16, WHITE)
            y += 16
            x, full = pad, w - 2 * pad - 3 * (len(parts) - 1)
            floor = 4
            scale = (full - floor * len(parts)) / size
            for i, (_, v) in enumerate(parts):
                bar = floor + v * scale
                body += f'<rect x="{x:.1f}" y="{y}" width="{bar:.1f}" height="12" fill="{LANG_COLOURS[i]}"/>'
                x += bar + 3
            y += 36
            x = pad
            for i, (lang, v) in enumerate(parts):
                pct = v / size * 100
                label = f"{lang} {'<1' if pct < 1 else round(pct)}%"
                width = 18 + BODY.width(label, 14.5) + 24
                if x + width - 24 > w - pad:
                    x, y = pad, y + 26
                body += f'<rect x="{x:.1f}" y="{y - 10:.1f}" width="11" height="11" fill="{LANG_COLOURS[i]}"/>' + text(BODY, label, x + 18, y, 14.5, WHITE)
                x += width
            h = y + 32
    h = round(h)
    css = (".wk{animation:wk .5s ease-out backwards}@keyframes wk{from{opacity:0}}"
           f".shine{{animation:shine 7s ease-in-out infinite}}@keyframes shine{{0%,40%{{transform:none}}100%{{transform:translateX({x1 - x0 + 260:.0f}px)}}}}")
    save(name, w, h, "GitHub activity: " + ", ".join(f"{a} {b}" for a, b in figures),
         f'<rect width="{w}" height="{h}" fill="{INK}"/>' + body, css)


# ------------------------------------------------------------------- skills
def skills(name, w, size):
    main = ["Java", "Python", "SQL", "HTML & CSS", "JavaScript", "VB.Net"]
    also = "Swing, JDBC, MySQL, SQLite, Android, React, TypeScript, Vite, Framer Motion, WebGL"
    pad = 38 if w > 500 else 22
    x, y, body, gap = pad, size * .98 + 8, "", size * .5
    for word in main:
        width = GOTHIC.width(word, size)
        if x + width > w - pad:
            x, y = pad, y + size * .92
        body += text(GOTHIC, word, x, y, size, WHITE)
        x += width + gap
    y += 40
    for line in wrap(BODY, "Also used in projects: " + also, 16, w - 2 * pad):
        body += text(BODY, line, pad, y, 16, WHITE)
        y += 24
    h = round(y + 8)
    waves = "".join(f'<path d="M{w * .3:.0f} {h + 20}C{w * .55:.0f} {h - 40 - i * 26} {w * .7:.0f} {h * .7 - i * 20:.0f} {w + 20} {h * .15 + i * 34:.0f}" '
                    f'fill="none" stroke="#a81a0a" stroke-width="{16 - i * 2}"/>' for i in range(5))
    save(name, w, h, "Skills: " + ", ".join(main) + ". Also used in projects: " + also,
         f'<rect width="{w}" height="{h}" fill="{CRIMSON}"/>{waves}{body}')


# ----------------------------------------------------------------- projects
def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" {extra}/>'


def art_records():
    rows = "".join(rect(284, 76 + i * 22, 24, 8, "#7fa3b5") + rect(314, 76 + i * 22, 50 - i % 3 * 9, 8, "#c9d9e0") for i in range(5))
    return (rect(270, 44, 118, 146, INK) + rect(270, 44, 118, 18, WHITE) + "".join(rect(276 + i * 10, 50, 6, 6, STEEL) for i in range(3))
            + f'<g class="scan">{rect(274, 69, 110, 22, CRIMSON)}</g>' + rows)


def art_library():
    out, x = "", 268
    for wd, ht, colour in ((18, 108, INK), (14, 92, CRIMSON), (22, 120, STEEL), (13, 100, "#f3e6d0"), (17, 112, "#7a0f08")):
        out += rect(x, 180 - ht, wd, ht, colour) + rect(x, 180 - ht + 14, wd, 4, KHAKI) + rect(x, 162, wd, 4, KHAKI)
        x += wd + 2
    return out + f'<g class="book">{rect(368, 78, 16, 102, INK, "transform=\"rotate(-11 368 180)\"")}</g>' + rect(256, 180, 142, 7, INK)


def art_todo():
    out = rect(288, 34, 88, 160, INK, 'rx="12"') + rect(295, 48, 74, 132, WHITE, 'rx="3"')
    for i, colour in enumerate((CRIMSON, KHAKI, STEEL, STEEL)):
        y = 60 + i * 29
        out += rect(302, y, 14, 14, colour, 'rx="3"') + rect(322, y + 4, 40 - i * 5, 6, "#aab6bc")
        if i < 2:
            out += f'<path class="tick" style="animation-delay:{i * .8}s" d="M305 {y + 7}l3.5 4 6-8" fill="none" stroke="#fff" stroke-width="2.4" stroke-dasharray="16"/>'
    return out


def art_weather():
    rays = "".join(f'<path d="M{330 + 40 * math.cos(a):.1f} {92 + 40 * math.sin(a):.1f}L{330 + 52 * math.cos(a):.1f} {92 + 52 * math.sin(a):.1f}"/>'
                   for a in (i * math.pi / 6 for i in range(12)))
    drops = "".join(f'<path class="drop" style="animation-delay:{i * .35}s" d="M{312 + i * 20} 172l-6 14"/>' for i in range(4))
    return (f'<g class="spin" stroke="{CRIMSON}" stroke-width="5">{rays}</g><circle cx="330" cy="92" r="30" fill="{CRIMSON}"/>'
            f'<path fill="#fff" d="M302 162a22 22 0 0 1 2-44a30 30 0 0 1 56-6a25 25 0 0 1 8 50Z"/><g stroke="{STEEL}" stroke-width="4">{drops}</g>')


def art_shop():
    out = ""
    for i, colour in enumerate((KHAKI, SKY, MIST, INK)):
        x, y = 274 + i % 2 * 58, 40 + i // 2 * 70
        out += rect(x, y, 52, 64, WHITE) + rect(x + 6, y + 6, 40, 34, colour) + rect(x + 6, y + 46, 26, 5, INK) + rect(x + 6, y + 54, 16, 5, CRIMSON)
    return out + (f'<g class="pop"><circle cx="384" cy="176" r="19" fill="{INK}"/>{text(BOLD, "2", 384, 183, 19, WHITE, "middle")}</g>')


def art_site():
    return image("helmet.webp", 226, 60, 186, 175.4)


PROJECTS = [
    ("student-records", "Student Management System", "Add, edit, delete and search student records, then turn them into reports.", "Java, Swing, JDBC, SQL", STEEL, WHITE, art_records),
    ("library", "Library Management System", "Book inventory, members, issue and return, with late fines worked out.", "Python, MySQL", KHAKI, INK, art_library),
    ("to-do", "Android To-Do App", "Categories, priorities and due dates, all saved on the phone.", "Android, Java, SQLite, Material UI", MIST, INK, art_todo),
    ("weather", "Weather App", "Real-time conditions from an API, with location search and a unit switch.", "JavaScript, Fetch API, CSS3", SKY, INK, art_weather),
    ("shop", "E-commerce UI Design", "A shop front end: product listings, a working cart, responsive layouts.", "HTML, CSS, JavaScript", CRIMSON, WHITE, art_shop),
    ("portfolio-site", "Portfolio Website", "A painting cut into layers, so the cape moves in the wind.", "React, TypeScript, WebGL", "#f3efe9", INK, art_site),
]


def project(pid, title, summary, stack, ground, ink, art):
    size, y, body = 35, 50, ""
    for line in wrap(GOTHIC, title, size, 222):
        body += text(GOTHIC, line, 22, y, size, ink)
        y += 31
    y += 2
    for line in wrap(BODY, summary, 15, 200 if pid == "portfolio-site" else 232):
        body += text(BODY, line, 22, y, 15, ink)
        y += 20
    body += text(BOLD, stack, 22, 220, 14, ink)
    css = (".scan{animation:scan 6s steps(5) infinite}@keyframes scan{to{transform:translateY(110px)}}"
           ".book{transform-origin:368px 180px;animation:book 4s ease-in-out infinite alternate}@keyframes book{to{transform:rotate(5deg)}}"
           ".tick{animation:tick 5s ease-out infinite}@keyframes tick{0%{stroke-dashoffset:16}15%,100%{stroke-dashoffset:0}}"
           ".spin{transform-origin:330px 92px;animation:spin 24s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}"
           ".drop{animation:drop 1.4s linear infinite}@keyframes drop{0%{opacity:0;transform:translate(4px,-8px)}40%{opacity:1}100%{opacity:0;transform:translate(-4px,10px)}}"
           ".pop{transform-origin:384px 176px;animation:pop 3s ease-in-out infinite}@keyframes pop{0%,80%,100%{transform:none}90%{transform:scale(1.25)}}")
    save(f"project-{pid}", 410, 244, f"{title}. {summary} {stack}", rect(0, 0, 410, 244, ground) + f'<g transform="translate(0 8)">{art()}</g>' + body, css)


def main():
    OUT.mkdir(exist_ok=True)
    data = load()
    hero("hero", 840, 560, 840 / 1920, 0, 0, 414, 92, ["Aarol Stanley Lobo"],
         ["BCA student at Nitte University, Karnataka"])
    hero("hero-narrow", 420, 560, .36, -148, -20, 336, 74, ["Aarol", "Stanley Lobo"],
         ["BCA student at Nitte University, Karnataka"])
    stats("stats", 840, data, 53)
    stats("stats-narrow", 420, data, 24)
    skills("skills", 840, 59)
    skills("skills-narrow", 420, 56)
    for spec in PROJECTS:
        project(*spec)


if __name__ == "__main__":
    main()
