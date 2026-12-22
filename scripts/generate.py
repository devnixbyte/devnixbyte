#!/usr/bin/env python3
"""Draw assets/: an Everforest Linux desktop, one screen with four tiled windows.

    pip install fonttools uharfbuzz
    python3 scripts/generate.py

Palette: https://github.com/sainnhe/everforest (medium contrast).
All lettering is converted to paths, because GitHub will not load fonts in SVGs.
"""

import hashlib
import io
import json
import random
import re
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent

W = 900                           # tall layout, for phones; its height varies
WIDE_W, WIDE_H = 1556, 1266        # two columns, for everything else
GROW = 58                          # extra height that the larger skills need

THEMES = {
    "dark": dict(desk="#1E2326", win="#272E33", line="#414B50", text="#D3C6AA",
                 soft="#9DA9A0", sky="#2E383C", orb="#DBBC7F", far="#3D484D",
                 mid="#425047", near="#1E2326", green="#A7C080", aqua="#83C092",
                 blue="#7FBBB3", purple="#D699B6", red="#E67E80",
                 yellow="#DBBC7F", orange="#E69875", key="#A7C080", on="#1E2326",
                 spark="#DBBC7F",),
    "light": dict(desk="#E6E2CC", win="#FDF6E3", line="#BDC3AF", text="#4F5B62",
                  soft="#5C6A72", sky="#F4F0D9", orb="#DFA000", far="#E0DCC7",
                  mid="#BDC9A0", near="#829181", green="#8DA101", aqua="#35A77C",
                  blue="#3A94C5", purple="#DF69BA", red="#F85552",
                  yellow="#DFA000", orange="#F57D26", key="#5F6E00", on="#FDF6E3",
                  spark="#F57D26",),
}


class Font:
    def __init__(self, key, weight):
        self.key = key
        tt = instantiateVariableFont(TTFont(ROOT / "fonts" / "JetBrainsMono-Variable.ttf"),
                                     {"wght": weight})
        data = io.BytesIO()
        tt.save(data)
        self.tt = TTFont(io.BytesIO(data.getvalue()))
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(data.getvalue()))

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"calt": False, "liga": False})
        return list(zip(buf.glyph_infos, buf.glyph_positions))

    def width(self, text, size):
        return sum(p.x_advance for _, p in self.shape(text)) * size / self.upem

    def path(self, gid):
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.0f}")
        self.glyphs[self.order[gid]].draw(pen)
        return pen.getCommands()


BOLD = Font("b", 800)
MEDIUM = Font("m", 600)
REGULAR = Font("r", 400)


class Panel:
    def __init__(self, width, height, theme):
        self.w, self.h = width, height
        self.c = THEMES[theme]
        self.defs = {}
        self.body = [f'<rect width="{width}" height="{height}" fill="{self.c["desk"]}"/>']
        self.style = ""

    def add(self, markup):
        self.body.append(markup)

    def text(self, x, y, text, font, size, fill, anchor="start"):
        assert size >= 26, f"{text!r} is below the 26 unit minimum"
        w = font.width(text, size)
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        s = size / font.upem
        pen, uses = 0, []
        for info, pos in font.shape(text):
            d = font.path(info.codepoint)
            if d:
                ref = f"{font.key}{info.codepoint}"
                self.defs[ref] = d
                uses.append(f'<use href="#{ref}" x="{pen + pos.x_offset:.0f}"/>')
            pen += pos.x_advance
        self.add(f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) '
                 f'scale({s:.5f} {-s:.5f})">{"".join(uses)}</g>')

    def icon(self, slug, x, y, size, fill):
        """A logo from icons/, recoloured and fitted into a square."""
        source = (ROOT / "icons" / f"{slug}.svg").read_text()
        box = float(re.search(r'viewBox="0 0 ([\d.]+)', source).group(1))
        paths = "".join(f'<path d="{d}"/>' for d in re.findall(r'\sd="([^"]+)"', source))
        rule = ' fill-rule="evenodd"' if "evenodd" in source else ""
        self.add(f'<g fill="{fill}"{rule} transform="translate({x:.1f} {y:.1f}) '
                 f'scale({size / box:.5f})">{paths}</g>')

    def svg(self, label):
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(label, {'"': '&quot;'})}">'
                f'<style>{self.style}</style><defs>{defs}</defs>'
                f'<clipPath id="screen"><rect width="{self.w}" height="{self.h}" rx="18"/></clipPath>'
                f'<g clip-path="url(#screen)">{"".join(self.body)}</g></svg>\n')


GLYPHS = {
    "cap": "M1 9L12 4L23 9L12 14ZM6 12V18Q12 22 18 18V12M23 9V16",
    "calendar": "M3 5H21V21H3ZM3 10H21M8 2V7M16 2V7",
    "flag": "M5 22V3M5 4H19L15 9L19 14H5",
    "pin": "M12 22C5 14 5 11 5 9a7 7 0 0 1 14 0c0 2 0 5-7 13ZM12 7v4M10 9h4",
    "disc": "M12 2a10 10 0 1 0 .1 0ZM12 9a3 3 0 1 0 .1 0Z",
    "tiles": "M3 4H11V20H3ZM15 4H21V10H15ZM15 14H21V20H15Z",
    "screen": "M2 4H22V17H2ZM8 21H16M12 17V21",
    "shell": "M4 6L11 12L4 18M13 19H21",
    "terminal": "M2 4H22V20H2ZM6 9L9 12L6 15M12 15H17",
}


def card(p, x, y, w, h, colour, delay, draw):
    """A chip like the skill chips, popping in the same way."""
    start = len(p.body)
    p.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{p.c["desk"]}" '
          f'stroke="{p.c[colour]}" stroke-width="2" stroke-opacity=".45"/>')
    draw()
    p.body[start:] = [f'<g class="pop" style="animation-delay:{BOOT + delay * PACE:.2f}s">',
                      *p.body[start:], "</g>"]


def icon_line(p, shape, x, y, colour):
    p.add(f'<path transform="translate({x} {y})" d="{shape}" fill="none" stroke="{p.c[colour]}" '
          f'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')


SHOWN = 3   # projects drawn in the picture; the README links them all


def load_projects():
    """projects.json: a list of {"name", "about", "link"}, with an optional "site"."""
    projects = json.loads((ROOT / "projects.json").read_text())
    for entry in projects:
        missing = [key for key in ("name", "about", "link") if not entry.get(key)]
        if missing:
            raise SystemExit(f"projects.json: {entry.get('name', 'an entry')} needs {', '.join(missing)}")
        for key in ("link", "site"):
            if entry.get(key) and not entry[key].startswith("https://"):
                raise SystemExit(f"projects.json: {entry['name']}: {key} must start with https://")
    return projects


def projects_height():
    """A card for each project shown, then a line saying more are coming."""
    shown = min(len(load_projects()), SHOWN)
    return 210 + 134 * max(shown, 1)   # never less than the two contact cards


def wrap(text, width, lines=2):
    """Break text into at most this many lines, ending in ... if it will not fit."""
    out = textwrap.wrap(text, width)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][:width - 3].rstrip() + "..."
    return out


def projects_window(p, x, y, w, h):
    projects = load_projects()[:SHOWN]
    window(p, x, y, w, h)
    prompt(p, x + 32, y + 48, "ls projects", 6.4)

    def empty():
        cx, cy = x + 70, y + 131
        p.add(f'<circle cx="{cx}" cy="{cy}" r="27" fill="none" stroke="{p.c["line"]}" stroke-width="8"/>'
              f'<circle class="spin" cx="{cx}" cy="{cy}" r="27" fill="none" stroke="{p.c["yellow"]}" '
              f'stroke-width="8" stroke-linecap="round" stroke-dasharray="50 120"/>')
        p.text(x + 120, y + 124, "in the pipeline", BOLD, 40, p.c["yellow"])
        p.text(x + 120, y + 166, "More projects on the way", REGULAR, 30, p.c["text"])

    if not projects:
        card(p, x + 20, y + 70, w - 40, h - 88, "yellow", 7.0, empty)
    for n, entry in enumerate(projects):
        top = y + 70 + n * 134

        def one():
            p.icon("github", x + w - 72, top + 14, 30, p.c["soft"])
            p.text(x + 40, top + 40, wrap(entry["name"], int((w - 130) / 19), 1)[0], BOLD, 32, p.c["yellow"])
            for i, line in enumerate(wrap(entry["about"], int((w - 80) / 15.6))):
                p.text(x + 40, top + 76 + i * 32, line, REGULAR, 26, p.c["text"])
        card(p, x + 20, top, w - 40, 122, "yellow", 7.0 + n * 0.2, one)

    def more():
        # A small server rack with blinking lights: more is on the way.
        top = y + 70 + len(projects) * 134
        cx, cy = x + 70, top + 61
        c = p.c
        for unit in range(3):
            row = cy - 32 + unit * 23
            p.add(f'<rect x="{cx - 32}" y="{row}" width="64" height="19" rx="4" fill="{c["win"]}" '
                  f'stroke="{c["aqua"]}" stroke-width="3"/>')
            for k in range(3):
                p.add(f'<circle class="led" cx="{cx - 21 + k * 11}" cy="{row + 9.5}" r="3.5" '
                      f'fill="{c["yellow" if k == 2 else "green"]}" style="animation-duration:'
                      f'{0.6 + (unit * 3 + k) % 4 * 0.3:.1f}s;animation-delay:{k * 0.1:.1f}s"/>')
            p.add(f'<path d="M{cx + 10} {row + 9.5}h13" stroke="{c["aqua"]}" stroke-width="3" '
                  'stroke-linecap="round"/>')
        p.text(x + 120, top + 54, "in the pipeline", BOLD, 32, p.c["yellow"])
        p.text(x + 120, top + 92, "More projects on the way", REGULAR, 26, p.c["text"])
    if projects:
        card(p, x + 20, y + 70 + len(projects) * 134, w - 40, 122, "yellow", 7.4, more)


def contact_window(p, x, y, w, h):
    window(p, x, y, w, h)
    prompt(p, x + 32, y + 48, "contact", 7.4)

    def email():
        p.add(f'<g transform="translate({x + 46} {y + 107}) scale(2)">')
        icon_line(p, "M3 5H21V19H3ZM3 6L12 13L21 6", 0, 0, "orange")
        p.add("</g>")
        p.text(x + 118, y + 124, "email", BOLD, 30, p.c["orange"])
        p.text(x + 118, y + 166, EMAIL, REGULAR, 40, p.c["text"])
    card(p, x + 20, y + 70, w - 40, 122, "orange", 8.0, email)

    def linkedin():
        p.add(f'<rect x="{x + 46}" y="{y + 240}" width="50" height="50" rx="9" fill="{p.c["blue"]}"/>')
        p.text(x + 71, y + 276, "in", BOLD, 32, p.c["on"], "middle")
        p.text(x + 118, y + 258, "linkedin", BOLD, 30, p.c["blue"])
        p.text(x + 118, y + 300, LINKEDIN.split("linkedin.com/")[1].strip("/"), REGULAR, 34, p.c["text"])
    card(p, x + 20, y + 204, w - 40, 122, "blue", 8.2, linkedin)


def window(p, x, y, w, h, active=False):
    c = p.c
    p.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{c["win"]}" '
          f'stroke="{c["green"] if active else c["line"]}" stroke-width="3"/>')


# Seconds the boot screen takes before the desktop's own animations begin.
BOOT = 4.2
EMAIL = "devenix7@gmail.com"
LINKEDIN = "https://www.linkedin.com/in/devnix/"
PACE = 0.5    # below 1 plays the reveals faster


def appear(p, delay, draw):
    """Fade in whatever draw() adds, once, after delay seconds."""
    start = len(p.body)
    draw()
    p.body[start:] = [f'<g class="in" style="animation-delay:{BOOT + delay * PACE:.2f}s">',
                      *p.body[start:], "</g>"]


def prompt(p, x, y, command="", delay=0.0):
    """A shell prompt. The command is uncovered one character at a time."""
    p.text(x, y, "~ $", MEDIUM, 26, p.c["key"])
    if not command:
        return
    cx = x + MEDIUM.width("~ $ ", 26)
    w = REGULAR.width(command, 26) + 6
    p.text(cx, y, command, REGULAR, 26, p.c["soft"])
    p.add(f'<rect class="type" x="{cx - 2:.0f}" y="{y - 27}" width="{w:.0f}" height="36" '
          f'fill="{p.c["win"]}" style="--w:{w:.0f}px;animation-delay:{BOOT + delay * PACE:.2f}s;'
          f'animation-timing-function:steps({len(command)})"/>')


def boot_screen(p):
    """Code rain, then a login screen that unlocks and slides away.

    It is invisible unless animation runs, so a still image shows the desktop.
    """
    c, mid = p.c, p.w / 2
    rng = random.Random(7)   # the same rain on every build

    def timed(cls, delay, draw):
        start = len(p.body)
        draw()
        p.body[start:] = [f'<g class="{cls}" style="animation-delay:{delay:.2f}s">', *p.body[start:], "</g>"]

    p.add(f'<g class="boot"><rect width="{p.w}" height="{p.h}" fill="{c["desk"]}"/>')

    # The rain: columns of code falling at their own speeds. Kept light, so
    # that each frame is quick to draw.
    length, step = 10, 32
    drops = 2 if p.w > p.h else 3
    reach = p.h + length * step
    p.add('<g class="rain">')
    for x in range(14, p.w - 20, 52):
        secs = reach / rng.uniform(480, 720)
        offset = rng.random()
        for drop in range(drops):
            late = secs * ((offset + drop / drops) % 1)
            p.add(f'<g class="fall" style="--to:{p.h}px;animation-duration:{secs:.2f}s;'
                  f'animation-delay:-{late:.2f}s">')
            for i in range(length):
                head = i == length - 1
                p.add(f'<g opacity="{1 if head else (i + 1) / length * .85:.2f}">')
                p.text(x, i * step, rng.choice("01ABCDEF{}<>$#/|=+*;:"), BOLD if head else REGULAR, 26,
                       c["text" if head else "green"])
                p.add("</g>")
            p.add("</g>")
    p.add("</g>")

    # Centred on the wide screen; kept near the top on a phone, where only
    # the top of the tall picture is in view.
    p.add(f'<g transform="translate(0 {150 if p.w > p.h else 0})">')

    def card():
        p.add(f'<rect x="{mid - 250}" y="140" width="500" height="480" rx="28" fill="{c["desk"]}" '
              f'fill-opacity=".92" stroke="{c["line"]}" stroke-width="3"/>')
        # The striped sun from the wallpaper, above the name.
        p.add(f'<circle cx="{mid}" cy="262" r="86" fill="{c["orange"]}"/>'
              f'<path d="M{mid - 86} 262a86 86 0 0 1 172 0z" fill="{c["yellow"]}"/>')
        for y, h in ((274, 4), (292, 6), (312, 8), (334, 10)):
            p.add(f'<rect x="{mid - 90}" y="{y}" width="180" height="{h}" fill="{c["desk"]}"/>')
    timed("rise", 1.7, card)

    # The name is decoded: each letter flickers, then locks in from the left.
    name = "devnixbyte"
    wide = BOLD.width(name[0], 48)
    for i, letter in enumerate(name):
        x, lock = mid - BOLD.width(name, 48) / 2 + i * wide, 2.15 + i * 0.09
        for k in range(int((lock - 1.95) / 0.12)):
            timed("scr", 1.95 + k * 0.12,
                  lambda: p.text(x, 428, rng.choice("01ABCDEF<>$#/|=+*"), BOLD, 48, c["green"]))
        timed("dot", lock, lambda: p.text(x, 428, letter, BOLD, 48, c["text"]))

    def field(colour):
        p.add(f'<rect x="{mid - 180}" y="466" width="360" height="66" rx="33" fill="{c["win"]}" '
              f'stroke="{c[colour]}" stroke-width="3"/>')

    timed("rise", 1.8, lambda: field("line"))
    timed("dot", 3.65, lambda: field("green"))
    for i in range(9):
        timed("dot", 2.6 + i * 0.12,
              lambda: p.add(f'<circle cx="{mid - 112 + i * 28}" cy="499" r="8" fill="{c["text"]}"/>'))
    timed("dot", 3.75, lambda: p.text(mid, 588, "Welcome", MEDIUM, 30, c["green"], "middle"))
    p.add("</g>")
    p.add(f'<rect y="{p.h - 8}" width="{p.w}" height="8" fill="{c["green"]}"/></g>')


def projects_label():
    listed = "; ".join(f"{e['name']}, {e['about']}" for e in load_projects())
    if listed:
        return f"Projects: {listed}. More in the pipeline."
    return "Projects: in the pipeline, more on the way."


KEY = 0.085   # seconds per typed character


def type_in_turn(parts, start):
    """Run the windows one after another: open, type the command, print the output.

    Every window with a command is retimed, in page order. Returns the parts and
    when each of those windows should open.
    """
    opens = {}
    delay = re.compile(r"animation-delay:([\d.]+)s")
    cover = re.compile(r'<rect class="type" ([^>]*?)style="--w:(\d+)px;animation-delay:[\d.]+s;'
                       r'animation-timing-function:steps\((\d+)\)"/>')
    at = start
    frame = re.compile(r'<rect (x="[^"]*" y="[^"]*" width="[^"]*" height="[^"]*" rx="12") fill="[^"]*" '
                       r'stroke="[^"]*" stroke-width="3"/>')
    typing = [i for i, part in enumerate(parts) if cover.search("\x00".join(part))]
    for index in typing:
        markup = "\x00".join(parts[index])
        command = cover.search(markup)
        box, width, letters = command.group(1), command.group(2), int(command.group(3))
        opens[index] = at
        lit, at = at, at + 0.5          # let the window open before typing
        took = letters * KEY
        output = at + took + 0.2
        # The reveals keep their order, squeezed into at most this long.
        old = [float(m.group(1)) for tag in re.findall(r'<g class="(?:in|pop)" [^>]*>', markup)
               for m in [delay.search(tag)]]
        first, span = min(old), max(old) - min(old)
        length = min(span, 1.1)

        def retime(tag):
            when = float(delay.search(tag.group(0)).group(1))
            new = output + ((when - first) / span * length if span else 0)
            return delay.sub(f"animation-delay:{new:.2f}s", tag.group(0))

        markup = re.sub(r'<g class="(?:in|pop)" [^>]*>', retime, markup)
        # The cover slides off the command, with a caret riding its left edge.
        timing = f"--w:{width}px;animation-delay:{at:.2f}s;animation-timing-function:steps({letters})"
        caret = re.sub(r'width="\d+"', 'width="14"', box)
        caret = re.sub(r'fill="[^"]*"', f'fill="{CARET}"', caret)
        # Once typed, the cover is removed, so nothing stale can stay over the text.
        typed = (f'<g class="gone" style="animation-delay:{at + took + 0.1:.2f}s">'
                 f'<rect class="type" {box}style="{timing};animation-duration:{took:.2f}s"/></g>'
                 f'<rect class="caret" {caret}style="--w:{width}px;animation-delay:{at:.2f}s,{at:.2f}s;'
                 f'animation-duration:{took:.2f}s,{took + 0.2:.2f}s;'
                 f'animation-timing-function:steps({letters}),linear"/>')
        markup = markup.replace(command.group(0), typed)
        # This window is highlighted until the next one starts.
        until = output + length + 0.25
        box_of = frame.search(markup)
        markup = (markup[:box_of.end()]
                  + f'<rect class="focus" {box_of.group(1)} fill="none" stroke="{FOCUS}" stroke-width="3" '
                    f'style="animation-delay:{lit:.2f}s;animation-duration:{until - lit:.2f}s"/>'
                  + markup[box_of.end():])
        parts[index] = markup.split("\x00")
        at = until
    # When everything has been typed, the highlight goes back to fetch and stays.
    markup = "\x00".join(parts[typing[1]])
    box_of = frame.search(markup)
    markup = (markup[:box_of.end()]
              + f'<rect class="focus home" {box_of.group(1)} fill="none" stroke="{FOCUS}" stroke-width="3" '
                f'style="animation-delay:{at:.2f}s;animation-fill-mode:forwards"/>'
              + markup[box_of.end():])
    parts[typing[1]] = markup.split("\x00")
    return parts, opens


def desktop(theme, wide=False):
    tail = projects_height()
    p = (Panel(WIDE_W, WIDE_H + tail - 210, theme) if wide
         else Panel(W, 1862 + 2 * GROW + 2 * tail + 16 + 20, theme))
    c = p.c

    left = 640 if wide else 860   # width of whoami and fetch
    cuts = [len(p.body)]
    # Top bar: one rounded strip with numbered workspaces, host and place.
    def capsule(x, y, w, h, fill):
        p.add(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="{fill}"/>')

    capsule(20, 20, p.w - 40, 60, c["win"])
    capsule(28, 28, 248, 44, c["desk"])
    capsule(32, 32, 64, 36, c["green"])
    p.text(64, 59, "1", BOLD, 26, c["on"], "middle")
    for i in range(1, 5):
        p.text(84 + i * 42, 59, str(i + 1), MEDIUM, 26, c["soft"], "middle")
    p.text(p.w / 2 + 18, 59, "devnixbyte", BOLD, 26, c["text"], "middle")
    p.icon("nixos", p.w / 2 + 18 - BOLD.width("devnixbyte", 26) / 2 - 38, 36, 28, c["blue"])
    # Status tray: wifi, volume and battery.
    x = p.w - 28 - 164
    capsule(x, 28, 164, 44, c["desk"])
    stroke = f'fill="none" stroke="{c["text"]}" stroke-width="3.5" stroke-linecap="round"'

    def wave(d, delay):
        p.add(f'<path class="wave" style="animation-delay:{delay}s" d="{d}" {stroke}/>')

    p.add(f'<circle cx="{x + 37}" cy="60" r="3.5" fill="{c["text"]}"/>')
    wave(f"M{x + 28} 53q9 -8 18 0", 0.3)
    wave(f"M{x + 22} 46q15 -13 30 0", 0.6)
    p.add(f'<path d="M{x + 66} 45h6l9 -8v26l-9 -8h-6z" fill="{c["text"]}"/>')
    wave(f"M{x + 88} 43q7 7 0 14", 1.5)
    wave(f"M{x + 95} 39q12 11 0 22", 1.8)
    p.add(f'<rect x="{x + 116}" y="40" width="30" height="20" rx="5" {stroke}/>'
          f'<rect x="{x + 149}" y="46" width="4" height="8" rx="1.5" fill="{c["text"]}"/>'
          f'<rect class="charge" x="{x + 121}" y="45" width="20" height="10" rx="2" fill="{c["green"]}"/>')

    cuts.append(len(p.body))
    # Window 1: who.
    window(p, 20, 96, left, 240)
    prompt(p, 52, 148, "whoami", 0.3)
    if wide:   # a striped retro sun behind the computer, like the one on the horizon
        def sun():
            p.add(f'<circle cx="584" cy="176" r="66" fill="{c["orange"]}"/>')
            for y, h in ((176, 3), (190, 4), (205, 6), (222, 8)):
                p.add(f'<rect x="512" y="{y}" width="144" height="{h}" fill="{c["win"]}"/>')
        appear(p, 0.9, sun)

    def name():
        p.text(51, 204, "Devender Singh", BOLD, 50, c["text"])
        x = 51 + BOLD.width("Devender Singh", 50) + 10
        p.add(f'<rect class="blink" x="{x:.0f}" y="164" width="14" height="42" rx="2" fill="{c["green"]}"/>')
    appear(p, 0.9, name)

    # "Into", then one chip for each interest, on two rows.
    appear(p, 1.2, lambda: p.text(52, 255, "Into", MEDIUM, 26, c["soft"]))
    for i, (x, y, interest, colour) in enumerate((
            (128, 224, "DevOps", "green"), (260, 224, "Linux", "aqua"),
            (128, 274, "AI engineering", "yellow"), (384, 274, "Open source", "orange"))):
        w = MEDIUM.width(interest, 26) + 28
        card(p, x, y, w, 42, colour, 1.4 + i * 0.2,
             lambda: p.text(x + 14, y + 30, interest, MEDIUM, 26, c[colour]))

    cuts.append(len(p.body))
    # Window 2: fetch.
    window(p, 20, 352, left, 608 + GROW)
    prompt(p, 52, 404, "fetch", 1.6)

    def logo():
        """A retro computer typing to itself."""
        ink, case, dim, glass = "#1A1D26", "#D3C6AA", "#AD9F85", "#1E2326"

        def box(x, y, w, h, fill, rx=4, edge=3.5, extra=""):
            stroke = f' stroke="{ink}" stroke-width="{edge}"' if edge else ""
            p.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{stroke}{extra}/>')

        # Monitor, bezel and screen.
        box(82, 492, 184, 158, case, 22)
        box(98, 508, 152, 112, dim, 16, 0)
        box(106, 516, 136, 96, glass, 12)
        p.add('<path d="M250 498Q263 501 263 516V628Q263 643 250 646Z" fill="#B9AB91"/>'
              '<path d="M112 552V530Q112 522 120 522H152" fill="none" stroke="#475258" '
              'stroke-width="4" stroke-linecap="round"/>')
        for x in (194, 210):
            p.add(f'<circle cx="{x}" cy="636" r="6" fill="{dim}" stroke="{ink}" stroke-width="2"/>')
        lines = ((118, 528, 54, "#A7C080"), (130, 543, 84, "#D3C6AA"), (130, 558, 62, "#83C092"),
                 (118, 573, 92, "#7FBBB3"), (130, 588, 46, "#DBBC7F"))
        for i, (x, y, w, colour) in enumerate(lines):
            box(x, y, w, 7, colour, 3.5, 0, f' class="ln" style="animation-delay:{i * 0.55:.2f}s"')
        box(118, 600, 12, 8, "#D3C6AA", 1, 0, ' class="blink"')
        for i in range(5):
            box(108 + i * 11, 630, 6, 11, dim, 3, 0)
        p.add('<circle class="led" cx="236" cy="636" r="6" fill="#E69875"/>')
        # Stand, drive unit and keyboard.
        box(148, 650, 52, 14, dim, 3)
        box(92, 662, 164, 30, case, 8)
        box(112, 673, 70, 7, glass, 3, 0)
        box(222, 671, 18, 11, "#A7C080", 3, 2.5)
        p.add(f'<path d="M88 704H260L278 732H70Z" fill="{case}" stroke="{ink}" stroke-width="3.5" '
              'stroke-linejoin="round"/>')
        box(70, 732, 208, 9, dim, 3)
        for row, (y, x0, step) in enumerate(((709, 100, 19), (720, 94, 20))):
            for i in range(8):
                box(x0 + i * step, y, 13, 8, "#475258", 2, 0,
                    f' class="key" style="animation-delay:-{((i * 5 + row * 3) % 8) * 0.15:.2f}s"')
    p.add('<g transform="translate(483 -176) scale(.58)">' if wide
          else '<g transform="translate(43.5 203) scale(.75)">')
    appear(p, 2.1, logo)
    p.add("</g>")

    # Two groups, about me and the system, each hung on a tree line.
    groups = (
        ("about", "aqua", 452, (("cap", "course", "CSE (Data Science)"),
                                ("calendar", "year", "Final year"),
                                ("flag", "graduates", "mid-2027"),
                                ("pin", "city", "Delhi, India"))),
        ("system", "green", 680, (("disc", "os", "NixOS, Arch Linux"),
                                  ("tiles", "wm", "niri"),
                                  ("screen", "display", "Wayland"),
                                  ("shell", "shell", "zsh"),
                                  ("terminal", "terminal", "Ghostty"))),
    )
    delay = 2.2
    p.add(f'<g transform="translate({-280 if wide else -40} 0)">')
    for title, colour, top, rows in groups:
        def head():
            w = BOLD.width(title, 26) + 36
            p.add(f'<rect x="322" y="{top - 28}" width="{w:.0f}" height="38" rx="19" '
                  f'fill="{c[colour]}"/>')
            p.text(340, top, title, BOLD, 26, c["on"])
        appear(p, delay, head)
        for n, (glyph, key, value) in enumerate(rows):
            y = top + 46 + n * 40
            last = n == len(rows) - 1

            def row():
                stem = y - 9 if last else y + 31
                p.add(f'<path d="M338 {y - 40 if n else top + 10}V{stem}M338 {y - 9}H358" '
                      f'fill="none" stroke="{c["line"]}" stroke-width="3" stroke-linecap="round"/>')
                p.add(f'<path transform="translate(368 {y - 21})" d="{GLYPHS[glyph]}" fill="none" '
                      f'stroke="{c[colour]}" stroke-width="2.2" stroke-linecap="round" '
                      f'stroke-linejoin="round"/>')
                p.text(404, y, key, BOLD, 26, c[colour])
                if key != "os":
                    logo = {"wm": "niri", "display": "wayland", "shell": "zsh",
                            "terminal": "ghostty"}.get(key)
                    if logo:
                        p.icon(logo, 564, y - 21, 24, c["aqua"])
                    p.text(598 if logo else 564, y, value, REGULAR, 26, c["text"])
                    return
                # Each distro gets its logo, with a divider between them.
                p.icon("nixos", 564, y - 21, 24, c["blue"])
                p.text(598, y, "NixOS", REGULAR, 26, c["text"])
                p.add(f'<path d="M691 {y - 21}v26" stroke="{c["soft"]}" stroke-width="2"/>')
                p.icon("archlinux", 705, y - 21, 24, c["aqua"])
                p.text(739, y, "Arch Linux", REGULAR, 26, c["text"])
            delay += 0.11
            appear(p, delay, row)
        delay += 0.11

    for i, name in enumerate(("red", "orange", "yellow", "green", "aqua", "blue", "purple")):
        appear(p, 3.5 + i * 0.07, lambda: p.add(
            f'<rect x="{564 + i * 40}" y="{882 + GROW}" width="30" height="22" rx="6" fill="{c[name]}"/>'))

    p.add("</g>")

    def cursor():
        prompt(p, 52, 928 + GROW)
        p.add(f'<rect class="blink" x="{52 + MEDIUM.width("~ $ ", 26):.0f}" y="{906 + GROW}" width="15" '
              f'height="28" fill="{c["text"]}"/>')
    appear(p, 4.1, cursor)

    cuts.append(len(p.body))
    p.add(f'<g transform="translate(0 {40 + GROW})">')
    # Window 3: skills. An empty key continues the row above.
    window(p, 20, 936, 860, 594 + GROW)
    prompt(p, 52, 988, "skills", 4.3)
    skills = (
        ("languages", "green", (("Python", "python"), ("C++", "cplusplus"),
                                ("JavaScript", "javascript"))),
        ("", "green", (("Bash", "gnubash"), ("Lua", "lua"), ("Nix", "nixos"))),
        ("web", "aqua", (("HTML", "html5"), ("CSS", "css"), ("React", "react"),
                         ("Node.js", "nodedotjs"))),
        ("database", "purple", (("MySQL", "mysql"),)),
        ("devops", "aqua", (("Docker", "docker"), ("AWS", "aws"), ("Vercel", "vercel"))),
        ("systems", "blue", (("Linux", "linux"), ("Arch Linux", "archlinux"), ("NixOS", "nixos"),
                             ("BSD", "freebsd"))),
        ("", "blue", (("macOS", "apple"), ("Windows", "windows"), ("systemd", "systemd"),
                      ("pacman", "pacman"))),
        ("editors", "yellow", (("Vim", "vim"), ("Neovim", "neovim"), ("VS Code", "vscode"))),
        ("", "yellow", (("Helix", "helix"), ("Zed", "zed"))),
        ("tools", "orange", (("Git", "git"), ("GitHub", "github"),
                             ("GitHub Actions", "githubactions"))),
    )
    # One chip per skill. They pop in, then a highlight passes across them.
    y, count, group = 1010, 0, ""
    for key, colour, items in skills:
        if key and count:   # a little air before each new category
            y += 6
        if key:
            def label():
                p.text(52, y + 33, key, BOLD, 28, c[colour])
            appear(p, 4.8 + count * 0.05, label)
        x = 208
        for name, slug in items:
            w = 52 + REGULAR.width(name, 28)
            start = len(p.body)
            p.add(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="46" rx="12" fill="{c["desk"]}"/>'
                  f'<rect class="glint" x="{x:.1f}" y="{y}" width="{w:.1f}" height="46" rx="12" '
                  f'fill="none" stroke="{c[colour]}" stroke-width="2" '
                  f'style="animation-delay:{BOOT + (6.5 + count * 0.12) * PACE:.2f}s"/>')
            p.icon(slug, x + 9, y + 9, 28, c[colour])
            p.text(x + 43, y + 33, name, REGULAR, 28, c["text"])
            p.body[start:] = [f'<g class="pop" style="animation-delay:{BOOT + (4.8 + count * 0.05) * PACE:.2f}s">',
                              *p.body[start:], "</g>"]
            x += w + 6
            count += 1
        assert x - 6 <= 860, f"skill row at {y} is too wide"
        y += 54

    # Window 4: a retro horizon. Striped sun, wireframe hills, a moving grid.
    split = len(p.body)
    p.add(f'<g transform="translate(0 {138 if wide else 210 + GROW})">')
    top, horizon, bottom = 1336, 1486, 1596
    sky = top + (6 if wide else 0)
    p.add(f'<clipPath id="wall"><rect x="20" y="{sky}" width="860" height="{bottom - sky}" rx="12"/>'
          f'</clipPath><g clip-path="url(#wall)">'
          f'<rect x="20" y="{sky}" width="860" height="{bottom - sky}" fill="{c["desk"]}"/>')
    p.add(f'<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1">'
          f'<stop offset="0" stop-color="{c["blue"]}" stop-opacity=".04"/>'
          f'<stop offset=".55" stop-color="{c["purple"]}" stop-opacity=".2"/>'
          f'<stop offset="1" stop-color="{c["orange"]}" stop-opacity=".45"/></linearGradient>'
          f'<radialGradient id="halo"><stop offset=".45" stop-color="{c["yellow"]}" stop-opacity=".45"/>'
          f'<stop offset="1" stop-color="{c["orange"]}" stop-opacity="0"/></radialGradient>'
          f'<rect x="20" y="{sky}" width="860" height="{horizon - sky}" fill="url(#dusk)"/>')
    if wide:
        for x, y in ((96, 1290), (240, 1318), (382, 1284), (520, 1310), (664, 1288), (810, 1322)):
            p.add(f'<rect class="twinkle" x="{x}" y="{y}" width="5" height="5" fill="{c["text"]}"/>')
    stars = ((70, 1366), (150, 1420), (214, 1358), (290, 1398), (330, 1352), (566, 1372),
             (620, 1412), (688, 1356), (760, 1394), (838, 1368), (110, 1390), (800, 1430))
    for i, (x, y) in enumerate(stars):
        p.add(f'<rect class="twinkle" x="{x}" y="{y}" width="5" height="5" fill="{c["text"]}" '
              f'style="animation-delay:-{i * 0.7:.1f}s"/>')
    p.add(f'<path class="star" d="M120 1352l70 22" stroke="{c["yellow"]}" stroke-width="3" '
          'stroke-linecap="round" fill="none"/>')

    p.add(f'<path class="star late" d="M520 {sky + 14}l60 20" stroke="{c["aqua"]}" stroke-width="3" '
          'stroke-linecap="round" fill="none"/>')
    p.add(f'<circle class="halo" cx="450" cy="{horizon - 14}" r="185" fill="url(#halo)"/>')
    p.add(f'<path d="M20 {horizon}V1446L70 1426L130 1452L196 1404L262 1450L330 1432L392 {horizon}Z'
          f'M508 {horizon}L566 1436L628 1456L706 1402L770 1448L836 1424L880 1440V{horizon}Z" '
          f'fill="{c["purple"]}" fill-opacity=".22"/>')

    # Sun: three flat bands, sliced by gaps that widen towards the horizon.
    p.add(f'<clipPath id="sun"><circle cx="450" cy="{horizon - 14}" r="112"/></clipPath>'
          '<g clip-path="url(#sun)">')
    for y, h, name in ((1350, 54, "yellow"), (1404, 40, "orange"), (1444, 42, "red")):
        p.add(f'<rect x="338" y="{y}" width="224" height="{h}" fill="{c[name]}"/>')
    for i in range(5):
        p.add(f'<rect class="slice" x="338" y="1396" width="224" height="10" fill="{c["desk"]}" '
              f'style="transform:translateY({i * 18}px) scaleY({.2 + i * .2:.1f});'
              f'animation-delay:-{i * 0.8:.1f}s"/>')
    p.add("</g>")

    # A city on the skyline, its windows going on and off.
    towers = ((256, 20, 58), (278, 26, 92), (306, 18, 70), (326, 24, 44),
              (550, 22, 50), (574, 28, 84), (604, 20, 104), (626, 26, 62), (654, 18, 40))
    lit = 0
    for x, w, h in towers:
        p.add(f'<rect x="{x}" y="{horizon - h}" width="{w}" height="{h}" fill="{c["win"]}" '
              f'stroke="{c["purple"]}" stroke-width="1.5"/>')
        if h > 80:
            p.add(f'<path d="M{x + w / 2} {horizon - h}v-14" stroke="{c["purple"]}" stroke-width="1.5"/>'
                  f'<circle class="led" cx="{x + w / 2}" cy="{horizon - h - 16}" r="3" fill="{c["red"]}"/>')
        for wy in range(horizon - h + 8, horizon - 8, 13):
            for wx in range(x + 5, x + w - 6, 9):
                lit += 1
                if lit % 3:
                    p.add(f'<rect class="twinkle" x="{wx}" y="{wy}" width="4" height="6" '
                          f'fill="{c["yellow"]}" style="animation-delay:-{(lit * 7 % 40) / 10:.1f}s"/>')

    # Wireframe hills on both sides.
    for points, ridges in (
            ("20,1486 20,1438 92,1400 150,1452 212,1418 318,1486",
             "M92 1400L104 1486M92 1400L52 1486M212 1418L200 1486M212 1418L256 1486"),
            ("582,1486 668,1424 724,1458 800,1392 880,1446 880,1486",
             "M668 1424L652 1486M668 1424L712 1486M800 1392L772 1486M800 1392L846 1486")):
        p.add(f'<polygon points="{points}" fill="{c["win"]}" stroke="{c["aqua"]}" '
              f'stroke-width="2.5" stroke-linejoin="round"/><path d="{ridges}" fill="none" '
              f'stroke="{c["aqua"]}" stroke-width="1.5"/>')

    # Ground grid in perspective.
    p.add(f'<rect x="20" y="{horizon}" width="860" height="{bottom - horizon}" fill="{c["desk"]}"/>')
    rays = "".join(f"M{450 + i * 22} {horizon}L{450 + i * 110} {bottom}" for i in range(-9, 10))
    p.add(f'<path d="{rays}" stroke="{c["purple"]}" stroke-width="2" fill="none"/>')
    for i in range(6):
        still = (bottom - horizon) * (i / 6) ** 2
        p.add(f'<path class="grid" d="M20 {horizon}H880" stroke="{c["purple"]}" stroke-width="2" '
              f'style="transform:translateY({still:.0f}px);animation-delay:-{i * 2.2 / 6:.2f}s"/>')
    for i, (w, name) in enumerate(((190, "yellow"), (150, "yellow"), (170, "orange"), (120, "orange"),
                                   (136, "red"), (90, "red"), (104, "red"))):
        p.add(f'<rect class="ripple" x="{450 - w / 2}" y="{horizon + 8 + i * 14}" width="{w}" height="5" '
              f'rx="2.5" fill="{c[name]}" fill-opacity=".65" style="animation-delay:-{i * 0.45:.2f}s"/>')
    p.add(f'<path class="halo" d="M20 {horizon}H880" stroke="{c["aqua"]}" stroke-width="12" '
          f'stroke-opacity=".3"/>')
    p.add(f'<path d="M20 {horizon}H880" stroke="{c["aqua"]}" stroke-width="3"/>')
    for i, (y, w, secs) in enumerate(((sky + 30, 150, 46), (sky + 62, 96, 34), (sky + 12, 70, 58))):
        at = (130, 640, 420)[i]
        p.add(f'<g class="cloud" style="transform:translateX({at}px);animation-duration:{secs}s;'
              f'animation-delay:-{secs * (at + 200) / 1100:.1f}s" fill="{c["text"]}" fill-opacity=".13">'
              f'<rect y="{y}" width="{w}" height="10" rx="5"/>'
              f'<rect x="{w * .25:.0f}" y="{y - 9}" width="{w * .45:.0f}" height="12" rx="6"/></g>')
    p.add(f'</g><rect x="20" y="{sky}" width="860" height="{bottom - sky}" rx="12" fill="none" '
          f'stroke="{c["line"]}" stroke-width="3"/></g>')

    p.add("</g>")

    cuts.append(len(p.body))
    # The windows open one after another, the way a tiling desktop fills up.
    # Projects and contact: a third row when wide, stacked at the foot when tall.
    foot = 976 + GROW if wide else 1862 + 2 * GROW
    spots = ((20, foot, 640), (676, foot, 860)) if wide else ((20, foot, 860), (20, foot + tail + 16, 860))
    extra = []
    for draw, spot in zip((projects_window, contact_window), spots):
        start = len(p.body)
        draw(p, *spot, tail)
        extra.append(p.body[start:])
        del p.body[start:]
    parts = [p.body[a:b] for a, b in zip(cuts, cuts[1:])]
    if wide:
        # Skills and the horizon move into a second column, level with the first.
        skills = [f'<g transform="translate(656 {-880 - GROW})">', *p.body[cuts[3]:split], "</g></g>"]
        horizon_part = [f'<g transform="translate(656 {GROW - 814})"><g transform="translate(0 40)">',
                        *p.body[split:cuts[4]], "</g>"]
        parts = [*parts[:3], skills, horizon_part]
    parts += extra
    global CARET, FOCUS
    CARET, FOCUS = c["text"], c["green"]
    parts, opens = type_in_turn(parts, BOOT + 0.7)
    opened = []
    for n, part in enumerate(parts):
        # The bar comes with the desktop. A window with no command (the
        # wallpaper) opens along with the next one that has one.
        when = BOOT - 0.35 if n == 0 else opens.get(n) or min(w for i, w in opens.items() if i > n)
        opened += [f'<g class="open" style="animation-delay:{when:.2f}s">',
                   *part, "</g>"]
    p.body[cuts[0]:] = ['<g class="stage">', *opened, "</g>"]

    boot_screen(p)

    length_px = 10 * 32   # the height of one rain column
    p.style = (
        ".open{transform-box:fill-box;transform-origin:center;"
        "animation:open .9s cubic-bezier(.16,1,.3,1) both}"
        "@keyframes open{from{opacity:0;transform:translateY(24px) scale(.96)}}"
        ".boot{opacity:0;animation:boot 5.5s both}"
        "@keyframes boot{0%{opacity:1;transform:translateY(0);animation-timing-function:linear}"
        "71%{opacity:1;transform:translateY(0);animation-timing-function:cubic-bezier(.6,0,.2,1)}"
        f"98%{{opacity:1;transform:translateY(-{p.h}px)}}100%{{opacity:0;transform:translateY(-{p.h}px)}}}}"
        ".rain{animation:rain 3.6s ease-in-out both}"
        "@keyframes rain{0%{opacity:0}18%,45%{opacity:1}100%{opacity:.16}}"
        f".fall{{animation:fall 2s linear 4}}@keyframes fall{{from{{transform:translateY(-{length_px}px)}}"
        "to{transform:translateY(var(--to))}}"
        ".scr{opacity:0;animation:scr .24s ease-in-out}@keyframes scr{50%{opacity:.85}}"
        ".stage{animation:stage 3.8s}@keyframes stage{0%,100%{visibility:hidden}}"
        ".dot{animation:dot .4s ease-out both}"
        "@keyframes dot{from{opacity:0}}"
        ".rise{animation:rise 1.5s cubic-bezier(.16,1,.3,1) both}"
        "@keyframes rise{from{opacity:0;transform:translateY(46px)}}"
        ".in{animation:in .8s cubic-bezier(.16,1,.3,1) both}"
        "@keyframes in{from{opacity:0;transform:translateX(-10px)}}"
        ".type{transform:translateX(var(--w));animation:type .5s both}"
        "@keyframes type{from{transform:translateX(0)}}"
        ".caret{opacity:0;transform:translateX(var(--w));animation:type .5s both,caret .5s}@keyframes caret{0%,100%{opacity:1}}"
        ".focus{opacity:0;animation:focus 1s}@keyframes focus{0%,100%{opacity:1}}"
        ".gone{animation:gone .01s forwards}@keyframes gone{to{visibility:hidden}}"
        ".blink{animation:blink 1.4s ease-in-out infinite}"
        "@keyframes blink{0%,40%{opacity:1}55%,85%{opacity:0}100%{opacity:1}}"
        ".slice{transform-origin:450px 1396px;transform-box:view-box;animation:slice 4s linear infinite}"
        "@keyframes slice{from{transform:translateY(0) scaleY(.15)}to{transform:translateY(92px) scaleY(1)}}"
        ".grid{animation:grid 2.2s cubic-bezier(.55,0,1,.45) infinite}"
        "@keyframes grid{from{transform:translateY(0)}to{transform:translateY(110px)}}"
        ".pop{transform-box:fill-box;transform-origin:center;animation:pop .7s cubic-bezier(.16,1,.3,1) both}"
        "@keyframes pop{from{opacity:0;transform:translateY(10px) scale(.92)}}"
        ".glint{stroke-opacity:.35;animation:glint 7s ease-in-out infinite}"
        "@keyframes glint{0%,14%,100%{stroke-opacity:.35}6%{stroke-opacity:1}}"
        ".spin{transform-box:fill-box;transform-origin:center;animation:spin 1.6s linear infinite}"
        "@keyframes spin{to{transform:rotate(360deg)}}"
        ".twinkle{animation:twinkle 4s ease-in-out infinite}"
        "@keyframes twinkle{50%{opacity:.2}}"
        ".star{opacity:0;animation:star 5s ease-in 2s infinite}"
        "@keyframes star{0%{opacity:0;transform:translate(0,0)}3%{opacity:1}"
        "22%,100%{opacity:0;transform:translate(260px,82px)}}"
        ".ln{transform-box:fill-box;transform-origin:left;animation:ln 6s steps(10) infinite both}"
        "@keyframes ln{0%{transform:scaleX(0)}12%,90%{transform:scaleX(1)}100%{transform:scaleX(0)}}"
        ".wave{animation:wave 3s ease-in-out infinite}"
        "@keyframes wave{50%{opacity:.25}}"
        ".charge{transform-box:fill-box;transform-origin:left;animation:charge 5s ease-in-out infinite}"
        "@keyframes charge{0%{transform:scaleX(.2)}80%,100%{transform:scaleX(1)}}"
        ".star.late{animation-delay:4.5s}"
        ".halo{animation:halo 4s ease-in-out infinite}"
        "@keyframes halo{50%{opacity:.5}}"
        ".ripple{transform-box:fill-box;transform-origin:center;animation:ripple 3.2s ease-in-out infinite}"
        "@keyframes ripple{50%{transform:scaleX(.55);opacity:.45}}"
        ".cloud{animation:cloud 40s linear infinite}"
        "@keyframes cloud{from{transform:translateX(-200px)}to{transform:translateX(900px)}}"
        ".led{animation:led 2.4s ease-in-out infinite}"
        "@keyframes led{50%{opacity:.3}}"
        ".key{animation:key 1.2s ease-out infinite}"
        "@keyframes key{0%,100%{opacity:.25}10%{opacity:1}45%{opacity:.25}}"
        "@media (prefers-reduced-motion:reduce)"
        "{.home{opacity:1}.in,.type,.caret,.gone,.focus,.blink,.slice,.grid,.twinkle,.star,.key,.ln,.led,.wave,.charge,.halo,.ripple,.cloud,.pop,.glint,.open,.stage,.boot,.dot,.rise,.rain,.fall,.scr,.spin{animation:none}}")
    return p.svg("A Linux desktop. Devender Singh. Into DevOps, Linux and AI engineering. "
                 "Course: CSE (Data Science), final year, graduating mid-2027. City: Delhi, "
                 "India. OS: NixOS and Arch Linux. Window manager: niri, on Wayland. Shell: zsh. "
                 "Terminal: Ghostty. Skills. "
                 "Languages: Python, C++, JavaScript, Bash, Lua, Nix, HTML, CSS. Web: Node.js, "
                 "React, MySQL. Cloud: Docker, AWS, Vercel. Systems: Linux, Arch, Windows, macOS, NixOS, BSD, systemd, pacman. Editors: Vim, "
                 "Neovim, VS Code, Helix, Zed. Tools: git, GitHub, GitHub Actions. "
                 f"{projects_label()} Email: {EMAIL}. LinkedIn: {LINKEDIN}")


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def load_contributions():
    """This year's calendar, as scripts/contributions.py saved it."""
    data = json.loads((ROOT / "contributions.json").read_text())
    days = [day for week in data["weeks"] for day in week]
    return data, [day for day in days if day[2]]


def calendar_label():
    data, active = load_contributions()
    return (f"Contribution calendar for {data['today'][:4]}: {data['total']} contributions "
            f"on {len(active)} days.")


def calendar(theme, wide, start):
    """One square per day, in a terminal window that opens as the page loads.

    The phone layout stacks the two halves of the year.
    """
    data, active = load_contributions()
    weeks, today, year = data["weeks"], data["today"], data["today"][:4]
    halves = [weeks] if wide else [weeks[:27], weeks[27:]]
    width, height = (WIDE_W, 440) if wide else (W, 832)
    p, reveal = terminal(width, height, theme, f"git log --year {year}", start)
    c = p.c

    def cell(x, y, count, future=False):
        box = f'<rect x="{x}" y="{y}" width="23" height="23" rx="5" '
        if future:
            return box + f'fill="none" stroke="{c["line"]}" stroke-width="2" opacity=".6"/>'
        if not count:
            return box + f'fill="{c["desk"]}"/>'
        alpha = .35 if count < 4 else .55 if count < 10 else .78 if count < 20 else 1
        return box + f'fill="{c["green"]}" fill-opacity="{alpha}"/>'

    total = f"{data['total']} contributions in {year}"
    reveal(0, lambda: p.text(width - 52 if wide else 52, 72 if wide else 122, total, BOLD, 26, c["text"],
                             "end" if wide else "start"))

    step, x0 = 27, 104
    column = 0
    for n, half in enumerate(halves):
        top = (130 if wide else 186) + n * 260

        def labels():
            for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
                p.text(52, top + row * step + 21, name, REGULAR, 26, c["soft"])
            seen = None
            for i, week in enumerate(half):
                month = int(week[-1][0][5:7])
                if month != seen:
                    seen = month
                    p.text(x0 + i * step, top - 14, MONTHS[month - 1], REGULAR, 26, c["soft"])
        reveal(0, labels)
        for i, week in enumerate(half):
            reveal(column * 0.01, lambda: p.add("".join(
                cell(x0 + i * step, top + weekday * step, count, date > today)
                for date, weekday, count in week)))
            column += 1

    def foot():
        y = 380 if wide else 728
        p.text(52, y, f"{len(active)} active days", MEDIUM, 26, c["aqua"])
        if active:
            date, _, count = max(active, key=lambda day: day[2])
            p.text(330, y, f"best day: {count} on {int(date[8:])} {MONTHS[int(date[5:7]) - 1]}",
                   MEDIUM, 26, c["yellow"])
        key_y = y if wide else y + 48
        p.text(width - 52, key_y, "more", REGULAR, 26, c["soft"], "end")
        for k, count in enumerate((0, 1, 4, 10, 20)):
            p.add(cell(width - 270 + k * 27, key_y - 19, count))
        p.text(width - 282, key_y, "less", REGULAR, 26, c["soft"], "end")
    reveal(0.6, foot)

    return finish(p, start, calendar_label())


def stats_label():
    data, _ = load_contributions()
    mix = ", ".join(f"{name} {share}" for name, share, _ in language_shares(data))
    return (f"GitHub stats: {data['commits']} commits this year, {data['repos']} public repos, "
            f"{data['followers']} followers. Languages: {mix}.")


def language_shares(data):
    """The five largest languages as (name, percentage text, bytes)."""
    whole = sum(size for _, size in data["languages"]) or 1
    return [(name, f"{100 * size / whole:.0f}%", size) for name, size in data["languages"][:5]]


def stats(theme, wide, start):
    """Three numbers and the language mix, in a terminal window."""
    data, _ = load_contributions()
    width, height = (WIDE_W, 420) if wide else (W, 512)
    p, reveal = terminal(width, height, theme, "gh stats", start)
    c = p.c
    numbers = (("commits this year" if wide else "commits", "commits", "green"), ("public repos", "repos", "aqua"),
               ("followers", "followers", "purple"))
    per_row = 3
    box = (width - 104 - (per_row - 1) * 20) / per_row
    for i, (label, key, colour) in enumerate(numbers):
        x, y = 52 + (i % per_row) * (box + 20), 100 + (i // per_row) * 148

        def tile():
            p.add(f'<rect x="{x:.0f}" y="{y}" width="{box:.0f}" height="128" rx="12" fill="{c["desk"]}" '
                  f'stroke="{c[colour]}" stroke-opacity=".5" stroke-width="2"/>')
            p.text(x + box / 2, y + 64, str(data[key]), BOLD, 52, c[colour], "middle")
            p.text(x + box / 2, y + 106, label, REGULAR, 26, c["text"], "middle")
        reveal(i * 0.08, tile)

    shares = language_shares(data)
    colours = ("green", "yellow", "aqua", "orange", "purple")
    top = 276

    def languages():
        p.text(52, top, "languages in my repos", MEDIUM, 26, c["soft"])
        x, shown = 52.0, sum(size for _, _, size in shares) or 1
        for (_, _, size), colour in zip(shares, colours):
            w = (width - 104) * size / shown
            p.add(f'<rect class="fill" x="{x:.1f}" y="{top + 20}" width="{max(w - 3, 3):.1f}" height="28" '
                  f'rx="3" fill="{c[colour]}" style="animation-delay:{start + 1.2:.2f}s"/>')
            x += w
        x, y = 52, top + 92
        for (name, share, _), colour in zip(shares, colours):
            label = f"{name} {share}"
            w = 30 + REGULAR.width(label, 26)
            if x + w > width - 52:
                x, y = 52, y + 40
            p.add(f'<circle cx="{x + 9}" cy="{y - 9}" r="9" fill="{c[colour]}"/>')
            p.text(x + 30, y, label, REGULAR, 26, c["text"])
            x += w + 48
    reveal(0.4, languages)
    return finish(p, start, stats_label())


def terminal(width, height, theme, command, start):
    """A window that opens at start and types its command, for the pictures below.

    Returns the panel and reveal(delay, draw), which shows output once typed.
    """
    p = Panel(width, height, theme)
    c = p.c
    window(p, 20, 20, width - 40, height - 40)
    cx = 52 + MEDIUM.width("~ $ ", 26)
    p.text(52, 72, "~ $", MEDIUM, 26, c["key"])
    p.text(cx, 72, command, REGULAR, 26, c["soft"])
    took, cover = len(command) * 0.035, REGULAR.width(command, 26) + 6
    began = start + 0.3
    shown = began + took + 0.1
    p.add(f'<g class="gone" style="animation-delay:{began + took + 0.1:.2f}s">'
          f'<rect class="type" x="{cx - 2:.0f}" y="45" width="{cover:.0f}" height="36" fill="{c["win"]}" '
          f'style="--w:{cover:.0f}px;animation-delay:{began:.2f}s;animation-duration:{took:.2f}s;'
          f'animation-timing-function:steps({len(command)})"/></g>')

    def reveal(delay, draw):
        first = len(p.body)
        draw()
        p.body[first:] = [f'<g class="in" style="animation-delay:{shown + delay:.2f}s">', *p.body[first:], "</g>"]
    return p, reveal


def finish(p, start, label):
    p.body[1:] = [f'<g class="open" style="animation-delay:{start:.2f}s">', *p.body[1:], "</g>"]
    p.style = (
        ".open{transform-box:fill-box;transform-origin:center;animation:open .9s cubic-bezier(.16,1,.3,1) both}"
        "@keyframes open{from{opacity:0;transform:translateY(24px) scale(.96)}}"
        ".in{animation:in .6s ease-out both}@keyframes in{from{opacity:0;transform:translateY(8px)}}"
        ".type{transform:translateX(var(--w));animation:type .5s both}@keyframes type{from{transform:translateX(0)}}"
        ".gone{animation:gone .01s forwards}@keyframes gone{to{visibility:hidden}}"
        ".fill{transform-box:fill-box;transform-origin:left;animation:fill 1s cubic-bezier(.16,1,.3,1) both}"
        "@keyframes fill{from{transform:scaleX(0)}}"
        "@media (prefers-reduced-motion:reduce){.open,.in,.type,.gone,.fill{animation:none}}")
    return p.svg(label)


RESUME = "resume.pdf"         # put the real file in the repo root and it takes over
STAND_IN = "resume-soon.pdf"  # linked until then
PORTFOLIO = ""                # the portfolio site's https:// address, once it is live
FILES = "https://github.com/devnixbyte/devnixbyte/blob/main/"


def link_cards():
    """The two windows under the desktop: where each leads and what it says."""
    real = (ROOT / RESUME).exists()
    return (("resume", "open resume.pdf", "resume", FILES + (RESUME if real else STAND_IN),
             "open PDF" if real else "coming soon", "page"),
            ("portfolio", "open portfolio", "portfolio",
             PORTFOLIO or "https://github.com/devnixbyte?tab=repositories",
             "visit site" if PORTFOLIO else "coming soon", "globe"))


def card_label(title, url, action):
    return f"{title.capitalize()}: {action}."


def link_card(theme, wide, entry, start):
    """Half a row: a window that says what it opens, or that it is coming."""
    name, command, title, url, action, shape = entry
    gap = 15   # see-through, on the side that faces the other window
    width, height = (WIDE_W // 2 - gap, 252) if wide else (W // 2 - gap, 252)
    p, reveal = terminal(width, height, theme, command, start)
    c = p.c
    colour = c["green" if shape == "page" else "aqua"]
    def shade(d):
        """A softly filled shape with an outline, in the card's colour."""
        p.add(f'<path d="{d}" fill="{colour}" fill-opacity=".16" stroke="{colour}" stroke-width="4" '
              'stroke-linejoin="round" stroke-linecap="round"/>')

    def line(d):
        p.add(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="4" '
              'stroke-linejoin="round" stroke-linecap="round"/>')

    def page():
        """A resume sheet: folded corner, photo and lines of text."""
        shade("M76 114h40l18 18v52q0 6 -6 6h-52q-6 0 -6 -6v-64q0 -6 6 -6z")
        line("M116 114v12q0 6 6 6h12")
        shade("M94 134a7 7 0 1 0 -14 0a7 7 0 1 0 14 0M77 156q10 -18 20 0z")
        line("M104 146h18M80 168h42M80 179h28")

    def browser():
        """A small browser window showing a page."""
        shade("M74 118h62q8 0 8 8v54q0 8 -8 8h-62q-8 0 -8 -8v-54q0 -8 8 -8z")
        line("M66 136h78M78 127h.1M89 127h.1M100 127h.1")
        shade("M78 147h54v14h-54zM78 170h22v8h-22z")
        line("M112 174h20")

    def body():
        p.add(f'<rect x="44" y="96" width="{width - 88}" height="112" rx="12" fill="{c["desk"]}" '
              f'stroke="{colour}" stroke-opacity=".5" stroke-width="2"/>')
        page() if shape == "page" else browser()
        p.text(158, 146, title, BOLD, 34, colour)
        p.text(158, 188, action, REGULAR, 28, c["text"])
    reveal(0, body)
    # The halves stay exactly half each, so the outer edges line up with the other pictures.
    left = -gap if name == "portfolio" else 0
    return finish(p, start, card_label(title, url, action)).replace(
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}"',
        f'width="{width + gap}" height="{height}" viewBox="{left} 0 {width + gap} {height}"', 1)


def update_links(text, tag):
    """Rewrite the row between the resume markers. No spaces between the two halves."""
    row = ""
    for name, _, title, url, action, _ in link_cards():
        half = (f'<picture><source media="(max-width: 700px)" srcset="assets/{name}-{tag}-tall-dark.svg">'
                f'<img src="assets/{name}-{tag}-dark.svg" width="50%" alt="{card_label(title, url, action)}">'
                "</picture>")
        row += f'<a href="{escape(url, {chr(34): "&quot;"})}">{half}</a>'
    block = f"<!-- resume:start -->\n<p>{row}</p>\n<!-- resume:end -->"
    return re.sub(r"<!-- resume:start -->.*?<!-- resume:end -->", lambda _: block, text, flags=re.S)


def update_readme(tag, calendar_tag, stats_tag, links_tag):
    """Point the README at the new images and relist the projects under them."""
    path = ROOT / "README.md"
    text = path.read_text()
    text = re.sub(r"linux-desktop-[0-9a-f]+(?=(-tall)?-(dark|light)\.svg)", f"linux-desktop-{tag}", text)
    label = escape(projects_label(), {'"': "&quot;"})
    text = re.sub(r"Projects: .*?(?= Email: )", lambda _: label, text)
    text = re.sub(r"calendar-[0-9a-f]+(?=(-tall)?-(dark|light)\.svg)", f"calendar-{calendar_tag}", text)
    text = re.sub(r'Contribution calendar for [^"]*', lambda _: escape(calendar_label()), text)
    text = re.sub(r"stats-[0-9a-f]+(?=(-tall)?-(dark|light)\.svg)", f"stats-{stats_tag}", text)
    text = re.sub(r'GitHub stats: [^"]*', lambda _: escape(stats_label()), text)
    links = []
    for entry in load_projects():
        line = (f'  <a href="{escape(entry["link"], {chr(34): "&quot;"})}"><b>{escape(entry["name"])}</b></a>: '
                f'{escape(entry["about"])}')
        if entry.get("site"):
            line += f' (<a href="{escape(entry["site"], {chr(34): "&quot;"})}">live site</a>)'
        links.append(line + "<br>")
    block = "\n".join(["<!-- projects:start -->", '<p align="center">', *links, "</p>",
                       "<!-- projects:end -->"]) if links else "<!-- projects:start -->\n<!-- projects:end -->"
    text, found = re.subn(r"<!-- projects:start -->.*?<!-- projects:end -->", lambda _: block, text,
                          flags=re.S)
    if not found:
        text = text.rstrip() + "\n\n" + block + "\n"
    text = update_links(text, links_tag)
    path.write_text(text)


def main():
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    images = {(suffix, theme): desktop(theme, wide=not suffix)
              for suffix in ("", "-tall") for theme in THEMES}
    tag = hashlib.sha256("".join(images.values()).encode()).hexdigest()[:8]
    for old in out.glob("linux-desktop-*.svg"):
        old.unlink()
    for (suffix, theme), svg in images.items():
        (out / f"linux-desktop-{tag}{suffix}-{theme}.svg").write_text(svg)
    cards = {(suffix, theme): calendar(theme, not suffix, 0)
             for suffix in ("", "-tall") for theme in THEMES}
    calendar_tag = hashlib.sha256("".join(cards.values()).encode()).hexdigest()[:8]
    for old in out.glob("calendar-*.svg"):
        old.unlink()
    for (suffix, theme), svg in cards.items():
        (out / f"calendar-{calendar_tag}{suffix}-{theme}.svg").write_text(svg)
    panels = {(suffix, theme): stats(theme, not suffix, 0)
              for suffix in ("", "-tall") for theme in THEMES}
    stats_tag = hashlib.sha256("".join(panels.values()).encode()).hexdigest()[:8]
    for old in out.glob("stats-*.svg"):
        old.unlink()
    for (suffix, theme), svg in panels.items():
        (out / f"stats-{stats_tag}{suffix}-{theme}.svg").write_text(svg)
    cards = {(entry[0], suffix, theme): link_card(theme, not suffix, entry, 0)
             for entry in link_cards() for suffix in ("", "-tall") for theme in THEMES}
    links_tag = hashlib.sha256("".join(cards.values()).encode()).hexdigest()[:8]
    for entry in link_cards():
        for old in out.glob(f"{entry[0]}-*.svg"):
            old.unlink()
    for (name, suffix, theme), svg in cards.items():
        (out / f"{name}-{links_tag}{suffix}-{theme}.svg").write_text(svg)
    update_readme(tag, calendar_tag, stats_tag, links_tag)


if __name__ == "__main__":
    main()
