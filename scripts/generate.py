#!/usr/bin/env python3
"""Draw the profile panels in assets/: an Everforest landscape in two parts.

    pip install fonttools uharfbuzz
    python3 scripts/generate.py

Palette: https://github.com/sainnhe/everforest (medium contrast).
All lettering is converted to paths, because GitHub will not load fonts in SVGs.
"""

import io
import random
from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent

W = 900
LEFT = 64

# far, mid and near are the three layers of the forest, back to front.
THEMES = {
    "dark": dict(sky="#2D353B", text="#D3C6AA", soft="#9DA9A0", orb="#DBBC7F",
                 far="#3D484D", mid="#425047", near="#232A2E", spark="#A7C080",
                 green="#A7C080", aqua="#83C092", blue="#7FBBB3",
                 yellow="#DBBC7F", orange="#E69875"),
    "light": dict(sky="#FDF6E3", text="#4F5B62", soft="#5C6A72", orb="#DFA000",
                  far="#E6E2CC", mid="#BDC9A0", near="#829181", spark="#F57D26",
                  green="#8DA101", aqua="#35A77C", blue="#3A94C5",
                  yellow="#DFA000", orange="#F57D26"),
}


class Font:
    def __init__(self, key, weight):
        self.key = key
        tt = instantiateVariableFont(TTFont(ROOT / "fonts" / "Outfit-Variable.ttf"),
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
        hb.shape(self.hb, buf)
        return list(zip(buf.glyph_infos, buf.glyph_positions))

    def width(self, text, size):
        return sum(p.x_advance for _, p in self.shape(text)) * size / self.upem

    def path(self, gid):
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.0f}")
        self.glyphs[self.order[gid]].draw(pen)
        return pen.getCommands()


BOLD = Font("b", 700)
MEDIUM = Font("m", 500)
REGULAR = Font("r", 400)


class Panel:
    def __init__(self, height, theme):
        self.h = height
        self.c = THEMES[theme]
        self.defs = {}
        self.body = [f'<rect width="{W}" height="{height}" fill="{self.c["sky"]}"/>']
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

    def ridge(self, fill, start, curves):
        """A hill from the left edge to the right, filled down to the bottom."""
        self.add(f'<path d="M0 {start}{curves}V{self.h}H0Z" fill="{fill}"/>')

    def pine(self, x, base, height, fill):
        half, top = height * .23, base - height
        pts = [(x, top)]
        for tier, spread in ((.36, .58), (.64, .8), (.93, 1.0)):
            pts += [(x + half * spread, top + height * tier),
                    (x + half * spread * .45, top + height * (tier - .06))]
        pts[-1] = (x + 3, top + height * .93)
        pts += [(x + 3, base), (x - 3, base)]
        pts += [(2 * x - px, py) for px, py in reversed(pts[1:-2])]
        d = "L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
        self.add(f'<path d="M{d}Z" fill="{fill}"/>')

    def grove(self, seed, x0, x1, base, low, high, step, fill):
        rng = random.Random(seed)
        x = x0
        while x <= x1:
            self.pine(x, base + rng.uniform(-6, 6), rng.uniform(low, high), fill)
            x += step * rng.uniform(.7, 1.3)

    def svg(self, label):
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items())
        style = f"<style>{self.style}</style>" if self.style else ""
        clip = f'<clipPath id="card"><rect width="{W}" height="{self.h}" rx="18"/></clipPath>'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" '
                f'viewBox="0 0 {W} {self.h}" role="img" aria-label="{escape(label)}">'
                f'{style}<defs>{clip}{defs}</defs>'
                f'<g clip-path="url(#card)">{"".join(self.body)}</g></svg>\n')


def hero(theme):
    p = Panel(580, theme)
    c = p.c
    # Moon at night, low sun in the morning. It sets behind the far ridge.
    p.add(f'<circle cx="742" cy="342" r="46" fill="{c["orb"]}"/>')

    size = min(124, 124 * (W - 2 * LEFT) / BOLD.width("Devender Singh", 124))
    p.text(LEFT - 4, 160, "Devender Singh", BOLD, size, c["text"])
    p.text(LEFT, 222, "Looking for DevOps / Linux engineer roles", MEDIUM, 36, c["text"])
    p.text(LEFT, 280, "Final-year CSE, Data Science", REGULAR, 28, c["soft"])
    p.text(LEFT, 318, "Graduating mid-2027, Delhi, India", REGULAR, 28, c["soft"])

    p.ridge(c["far"], 430, "C150 370 270 380 400 420S620 340 720 370S850 410 900 390")
    p.ridge(c["mid"], 480, "C130 450 230 430 360 466S600 500 700 456S840 430 900 440")
    p.grove(4, 30, 260, 474, 40, 82, 30, c["mid"])
    p.grove(9, 640, 890, 462, 44, 96, 30, c["mid"])
    p.ridge(c["near"], 530, "C160 500 300 560 470 550S760 500 900 525")
    p.grove(2, 0, 190, 548, 60, 150, 34, c["near"])
    p.grove(7, 740, 905, 548, 56, 136, 34, c["near"])

    # One firefly, or one falling leaf by day. The only thing that moves.
    p.add(f'<circle class="blink" cx="330" cy="478" r="6" fill="{c["spark"]}"/>')
    p.style = (".blink{animation:b 3.6s ease-in-out infinite}"
               "@keyframes b{0%,45%,100%{opacity:1}72%{opacity:.1}}"
               "@media (prefers-reduced-motion:reduce){.blink{animation:none}}")
    return p.svg("Devender Singh. Looking for DevOps and Linux engineer roles. "
                 "Final-year CSE (Data Science) student, graduating mid-2027. "
                 "Delhi, India.")


def tools(theme):
    p = Panel(270, theme)
    c = p.c
    p.text(W / 2, 76, "CachyOS (Arch-based), every day", MEDIUM, 34, c["text"], "middle")

    items = (("Linux", "green"), ("systemd", "aqua"), ("pacman", "blue"),
             ("git", "orange"), ("GitHub Actions", "yellow"))
    gap = 50
    widths = [REGULAR.width(n, 28) for n, _ in items]
    x = (W - sum(widths) - gap * (len(items) - 1)) / 2
    for (name, colour), w in zip(items, widths):
        p.add(f'<rect x="{x:.1f}" y="112" width="{w:.1f}" height="5" rx="2.5" fill="{c[colour]}"/>')
        p.text(x, 156, name, REGULAR, 28, c["text"])
        x += w + gap

    # The forest floor closes the page.
    p.ridge(c["far"], 222, "C160 190 300 196 450 222S750 190 900 206")
    p.grove(5, 20, 880, 244, 22, 46, 38, c["mid"])
    p.ridge(c["near"], 244, "C220 230 380 262 560 248S800 232 900 244")
    return p.svg("Daily system: CachyOS (Arch-based). Tools: Linux, systemd, pacman, "
                 "git, GitHub Actions.")


PANELS = {"hero": hero, "tools": tools}


def main():
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for name, draw in PANELS.items():
        for theme in THEMES:
            (out / f"{name}-{theme}.svg").write_text(draw(theme))


if __name__ == "__main__":
    main()
