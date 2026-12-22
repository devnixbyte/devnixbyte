#!/usr/bin/env python3
"""Draw the rack panels in assets/.

    pip install fonttools uharfbuzz
    python3 scripts/generate.py

Every panel is 900 wide and a whole number of rack units tall, so the rails,
screws and unit numbers line up. All lettering is converted to paths.
"""

from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent

W = 900
U = 90                      # height of one rack unit
POST = 58                   # width of each rail post
PLATE_X0, PLATE_X1 = POST, W - POST
LEFT, RIGHT = 112, W - 112  # content grid inside the faceplate

ORANGE = "#E8590C"
AMBER = "#E0A100"
INK = "#16181A"             # lettering on orange
TAPE = "#DCD1A8"
TAPE_INK = "#1E2022"

THEMES = {
    "dark": dict(bg="#16181A", metal="#24282B", line="#3A4045", text="#E8E4DA",
                 soft="#B3B0A8", recess="#1B1E20", screw="#30353A",
                 bezel="#0F1011"),
    "light": dict(bg="#F3F0E8", metal="#E2DDD1", line="#B9B2A3", text="#1E2022",
                  soft="#47494B", recess="#D5CFC1", screw="#CFC8B8",
                  bezel="#1E2022"),
}

# Top to bottom: name and height in units. Real racks number from the bottom.
RACK = [("nameplate", 7), ("project", 3), ("incident", 5), ("patch", 3),
        ("contact", 1)]


def first_unit(name):
    """Highest unit number occupied by a panel."""
    top = sum(h for _, h in RACK)
    for n, h in RACK:
        if n == name:
            return top
        top -= h
    raise KeyError(name)


class Font:
    def __init__(self, key, filename):
        path = ROOT / "fonts" / filename
        self.key = key
        self.tt = TTFont(path)
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        self.upem = self.tt["head"].unitsPerEm
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf)
        return list(zip(buf.glyph_infos, buf.glyph_positions))

    def path(self, gid):
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.0f}")
        self.glyphs[self.order[gid]].draw(pen)
        return pen.getCommands()


BOLD = Font("b", "BarlowCondensed-Bold.ttf")
SEMI = Font("s", "BarlowCondensed-SemiBold.ttf")
MED = Font("m", "BarlowCondensed-Medium.ttf")
MONO = Font("t", "B612Mono-Regular.ttf")
HAND = Font("h", "Kalam-Regular.ttf")


class Panel:
    def __init__(self, name, theme):
        self.name = name
        self.units = dict(RACK)[name]
        self.h = self.units * U
        self.c = THEMES[theme]
        self.defs = {}
        self.body = []
        self.style = ""
        self.chassis()

    def add(self, markup):
        self.body.append(markup)

    def width(self, font, text, size, track=0):
        adv = sum(p.x_advance for _, p in font.shape(text))
        return adv * size / font.upem + track * max(len(text) - 1, 0)

    def text(self, x, y, text, font, size, fill, anchor="start", track=0):
        assert size >= 26, f"{text!r} is below the 26 unit minimum"
        w = self.width(font, text, size, track)
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        s = size / font.upem
        pen, uses = 0, []
        for info, pos in font.shape(text):
            gid = info.codepoint
            d = font.path(gid)
            if d:
                ref = f"{font.key}{gid}"
                self.defs[ref] = d
                uses.append(f'<use href="#{ref}" x="{pen + pos.x_offset:.0f}"'
                            f' y="{pos.y_offset:.0f}"/>')
            pen += pos.x_advance + track / s
        self.add(f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) '
                 f'scale({s:.5f} {-s:.5f})">{"".join(uses)}</g>')
        return w

    def screw(self, x, y, angle):
        c = self.c
        self.add(
            f'<g transform="translate({x} {y})">'
            f'<circle r="11" fill="{c["screw"]}" stroke="{c["soft"]}" stroke-width="1.5"/>'
            f'<path transform="rotate({angle})" d="M-6 0H6M0 -6V6" fill="none" '
            f'stroke="{c["soft"]}" stroke-width="2.5" stroke-linecap="round"/></g>')

    def chassis(self):
        c = self.c
        self.add(f'<rect width="{W}" height="{self.h}" fill="{c["bg"]}"/>')
        # Faceplate, with a hairline gap above and below it.
        self.add(f'<rect x="{PLATE_X0}" y="3" width="{PLATE_X1 - PLATE_X0}" '
                 f'height="{self.h - 6}" rx="3" fill="{c["metal"]}" '
                 f'stroke="{c["line"]}" stroke-width="2"/>')
        # Rail posts: square cage-nut holes, three to a unit.
        for x in (1, W - POST + 7):
            self.add(f'<path d="M{x} 0V{self.h}M{x + POST - 8} 0V{self.h}" '
                     f'stroke="{c["line"]}" stroke-width="2"/>')
        top = first_unit(self.name)
        for i in range(self.units):
            y = i * U
            for hx in (40, W - 52):
                for k in (15, 45, 75):
                    self.add(f'<rect x="{hx}" y="{y + k - 6}" width="12" height="12" '
                             f'fill="{c["recess"]}" stroke="{c["line"]}" stroke-width="2"/>')
            self.add(f'<path d="M2 {y}h{POST - 10}M{W - POST + 8} {y}h{POST - 10}" '
                     f'stroke="{c["line"]}" stroke-width="2"/>')
            self.text(20, y + 54, str(top - i), MONO, 26, c["soft"], "middle")
        # Faceplate ears.
        seed = top * 37
        for n, x in enumerate((PLATE_X0 + 22, PLATE_X1 - 22)):
            for m, y in enumerate((30, self.h - 30)):
                self.screw(x, y, (seed + n * 53 + m * 29) % 90)

    def slots(self, x, y, count, length, pitch=16):
        for i in range(count):
            self.add(f'<rect x="{x + i * pitch}" y="{y}" width="6" height="{length}" '
                     f'rx="3" fill="{self.c["recess"]}" stroke="{self.c["line"]}" '
                     f'stroke-width="1.5"/>')

    def tape(self, cx, cy, text, angle):
        """A strip of masking tape with a handwritten note and torn ends."""
        w, h = self.width(HAND, text, 34) + 44, 56
        x0, y0 = -w / 2, -h / 2
        torn = [(x0, y0), (-x0, y0)]
        torn += [(-x0 + dx, y0 + dy) for dx, dy in ((-5, 9), (2, 20), (-4, 33), (1, 45), (-3, h))]
        torn += [(x0, -y0)]
        torn += [(x0 + dx, y0 + dy) for dx, dy in ((5, 46), (-1, 32), (4, 21), (-2, 10))]
        pts = " ".join(f"{x:.0f},{y:.0f}" for x, y in torn)
        self.add(f'<g transform="translate({cx} {cy}) rotate({angle})">'
                 f'<polygon points="{pts}" fill="{TAPE}"/>')
        self.text(0, 12, text, HAND, 34, TAPE_INK, "middle")
        self.add("</g>")

    def svg(self, label):
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items())
        style = f"<style>{self.style}</style>" if self.style else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" '
                f'viewBox="0 0 {W} {self.h}" role="img" aria-label="{escape(label)}">'
                f'{style}<defs>{defs}</defs>{"".join(self.body)}</svg>\n')


def nameplate(theme):
    p = Panel("nameplate", theme)
    c = p.c
    p.slots(RIGHT - 7 * 16 + 10, 524, 7, 56)

    p.text(LEFT - 6, 226, "Devender", BOLD, 164, c["text"], track=1)
    p.text(LEFT - 6, 368, "Singh", BOLD, 164, c["text"], track=1)
    p.text(RIGHT, 368, "Delhi, India", MONO, 26, c["text"], "end")

    role = "Looking for DevOps / Linux engineer roles"
    w = p.width(SEMI, role, 36, 0.5)
    p.add(f'<rect x="{LEFT}" y="432" width="{w + 36:.0f}" height="56" rx="3" fill="{ORANGE}"/>')
    p.text(LEFT + 18, 472, role, SEMI, 36, INK, track=0.5)

    p.text(LEFT, 542, "Final-year CSE, Data Science", MONO, 26, c["soft"])
    p.text(LEFT, 578, "Graduating mid-2027", MONO, 26, c["soft"])
    return p.svg("Devender Singh. Looking for DevOps and Linux engineer roles. "
                 "Delhi, India. Final-year CSE (Data Science) student, "
                 "graduating mid-2027.")


def incident(theme):
    p = Panel("incident", theme)
    c = p.c
    p.text(LEFT - 2, 94, "13 failed nightly runs", BOLD, 62, c["text"], track=0.5)
    p.text(LEFT, 138, "mcu-explorer, December 2026", MONO, 26, c["soft"])

    pitch, gap, r = 49, 28, 17
    span = 12 * pitch + gap
    x0 = (W - span) / 2
    xs = [x0 + i * pitch + (gap if i >= 9 else 0) for i in range(13)]
    cy = 216

    # Recessed light bar, one window for each cause.
    for a, b in ((xs[0], xs[8]), (xs[9], xs[12])):
        p.add(f'<rect x="{a - 24:.1f}" y="{cy - 34}" width="{b - a + 48:.1f}" height="68" '
              f'rx="6" fill="{c["recess"]}" stroke="{c["line"]}" stroke-width="2"/>')
    for i, x in enumerate(xs):
        colour = ORANGE if i < 9 else AMBER
        p.add(f'<circle cx="{x:.1f}" cy="{cy}" r="{r + 5}" fill="{c["bezel"]}"/>')
        cls = ' class="blink"' if i == 12 else ""
        p.add(f'<g{cls}><circle cx="{x:.1f}" cy="{cy}" r="{r}" fill="{colour}"/>'
              f'<path d="M{x - 9:.1f} {cy - 2}a9 9 0 0 1 7 -7" fill="none" stroke="#FFF" '
              f'stroke-opacity=".6" stroke-width="3" stroke-linecap="round"/></g>')
        p.text(x, 282, str(i + 1), MONO, 26, c["soft"], "middle")

    for a, b, title, when in ((xs[0], xs[8], "Pull request blocked", "9 to 17 Dec"),
                              (xs[9], xs[12], "Tests broke", "18 to 21 Dec")):
        mid = (a + b) / 2
        p.add(f'<path d="M{a - 18:.1f} 300v12H{b + 18:.1f}v-12M{mid:.1f} 312v10" '
              f'fill="none" stroke="{c["soft"]}" stroke-width="2"/>')
        p.text(mid, 364, title, SEMI, 40, c["text"], "middle", track=0.5)
        p.text(mid, 404, when, MONO, 26, c["soft"], "middle")

    p.tape(712, 90, "not fixed yet", -3.5)

    # The newest run is still failing, so its light is the one that blinks.
    p.style = (".blink{animation:b 2.8s ease-in-out infinite}"
               "@keyframes b{0%,45%,100%{opacity:1}60%,85%{opacity:.2}}"
               "@media (prefers-reduced-motion:reduce){.blink{animation:none}}")
    return p.svg("13 failed nightly runs of mcu-explorer, 9 to 21 December 2026, shown "
                 "as 13 status lights. Runs 1 to 9, 9 to 17 December: pull request "
                 "blocked. Runs 10 to 13, 18 to 21 December: tests broke. "
                 "Not fixed yet.")


PANELS = {"nameplate": nameplate, "incident": incident}


def main():
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for name, draw in PANELS.items():
        for theme in THEMES:
            (out / f"{name}-{theme}.svg").write_text(draw(theme))


if __name__ == "__main__":
    main()
