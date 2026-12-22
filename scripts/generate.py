#!/usr/bin/env python3
"""Draw assets/: an Everforest Linux desktop, one screen with three tiled windows.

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

W, H = 900, 820

THEMES = {
    "dark": dict(desk="#232A2E", win="#2D353B", line="#475258", text="#D3C6AA",
                 soft="#9DA9A0", sky="#343F44", orb="#DBBC7F", far="#3D484D",
                 mid="#425047", near="#232A2E", green="#A7C080", aqua="#83C092",
                 blue="#7FBBB3", purple="#D699B6", red="#E67E80",
                 yellow="#DBBC7F", orange="#E69875", key="#A7C080", on="#232A2E"),
    "light": dict(desk="#E6E2CC", win="#FDF6E3", line="#BDC3AF", text="#4F5B62",
                  soft="#5C6A72", sky="#F4F0D9", orb="#DFA000", far="#E0DCC7",
                  mid="#BDC9A0", near="#829181", green="#8DA101", aqua="#35A77C",
                  blue="#3A94C5", purple="#DF69BA", red="#F85552",
                  yellow="#DFA000", orange="#F57D26", key="#5F6E00", on="#FDF6E3"),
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
        hb.shape(self.hb, buf)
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
    def __init__(self, height, theme):
        self.h = height
        self.c = THEMES[theme]
        self.defs = {}
        self.body = [f'<rect width="{W}" height="{height}" fill="{self.c["desk"]}"/>']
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
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" '
                f'viewBox="0 0 {W} {self.h}" role="img" aria-label="{escape(label)}">'
                f'<style>{self.style}</style><defs>{defs}</defs>'
                f'<clipPath id="screen"><rect width="{W}" height="{self.h}" rx="18"/></clipPath>'
                f'<g clip-path="url(#screen)">{"".join(self.body)}</g></svg>\n')


def window(p, x, y, w, h, active=False):
    c = p.c
    p.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{c["win"]}" '
          f'stroke="{c["green"] if active else c["line"]}" stroke-width="3"/>')


def prompt(p, x, y, command):
    p.text(x, y, "~ $", MEDIUM, 26, p.c["key"])
    if command:
        p.text(x + MEDIUM.width("~ $ ", 26), y, command, REGULAR, 26, p.c["soft"])


def desktop(theme):
    p = Panel(H, theme)
    c = p.c

    # Top bar: workspaces, host, place.
    window(p, 20, 20, 860, 60)
    for i in range(5):
        x = 34 + i * 46
        if i == 0:
            p.add(f'<rect x="{x}" y="31" width="40" height="38" rx="8" fill="{c["green"]}"/>')
        p.text(x + 20, 59, str(i + 1), MEDIUM, 26, c["on"] if i == 0 else c["soft"], "middle")
    p.text(W / 2, 59, "devnixbyte", MEDIUM, 26, c["text"], "middle")
    p.text(860, 59, "Delhi, India", REGULAR, 26, c["soft"], "end")

    # Window 1: who.
    window(p, 20, 96, 860, 320, active=True)
    prompt(p, 52, 148, "whoami")
    p.text(50, 252, "Devender Singh", BOLD, 86, c["text"])
    p.text(52, 316, "Looking for DevOps / Linux engineer roles", MEDIUM, 30, c["text"])
    p.text(52, 374, "Final-year CSE, Data Science. Graduating mid-2027", REGULAR, 26, c["soft"])

    # Window 2: the machine.
    window(p, 20, 432, 540, 368)
    prompt(p, 52, 484, "fetch")
    rows = (("os", "CachyOS (Arch-based)"), ("init", "systemd"), ("packages", "pacman"),
            ("vcs", "git"), ("ci", "GitHub Actions"))
    for i, (key, value) in enumerate(rows):
        y = 536 + i * 40
        p.text(52, y, key, BOLD, 26, c["key"])
        p.text(204, y, value, REGULAR, 26, c["text"])
    for i, name in enumerate(("red", "orange", "yellow", "green", "aqua", "blue", "purple")):
        p.add(f'<rect x="{204 + i * 44}" y="720" width="36" height="22" rx="4" fill="{c[name]}"/>')
    prompt(p, 52, 776, "")
    p.add(f'<rect class="blink" x="{52 + MEDIUM.width("~ $ ", 26):.0f}" y="754" width="15" '
          f'height="28" fill="{c["text"]}"/>')

    # Window 3: the wallpaper.
    p.add('<clipPath id="wall"><rect x="576" y="432" width="304" height="368" rx="12"/></clipPath>'
          '<g clip-path="url(#wall)">'
          f'<rect x="576" y="432" width="304" height="368" fill="{c["sky"]}"/>'
          f'<circle cx="800" cy="520" r="34" fill="{c["orb"]}"/>'
          f'<path d="M576 640C640 590 700 600 750 630S840 590 880 600V800H576Z" fill="{c["far"]}"/>'
          f'<path d="M576 690C650 650 710 660 770 690S850 670 880 660V800H576Z" fill="{c["mid"]}"/>')
    p.grove(4, 590, 700, 690, 46, 96, 28, c["mid"])
    p.grove(9, 790, 880, 678, 40, 88, 28, c["mid"])
    p.add(f'<path d="M576 760C660 735 740 790 880 745V800H576Z" fill="{c["near"]}"/>')
    p.grove(2, 584, 680, 776, 70, 160, 34, c["near"])
    p.grove(7, 806, 884, 772, 60, 130, 34, c["near"])
    p.add(f'</g><rect x="576" y="432" width="304" height="368" rx="12" fill="none" '
          f'stroke="{c["line"]}" stroke-width="3"/>')

    p.style = (".blink{animation:b 1.8s steps(1) infinite}"
               "@keyframes b{50%{opacity:0}}"
               "@media (prefers-reduced-motion:reduce){.blink{animation:none}}")
    return p.svg("A Linux desktop. Devender Singh, Delhi, India. Looking for DevOps and "
                 "Linux engineer roles. Final-year CSE (Data Science) student, graduating "
                 "mid-2027. OS: CachyOS (Arch-based). Init: systemd. Packages: pacman. "
                 "Version control: git. CI: GitHub Actions.")


PANELS = {"desktop": desktop}


def main():
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for name, draw in PANELS.items():
        for theme in THEMES:
            (out / f"{name}-{theme}.svg").write_text(draw(theme))


if __name__ == "__main__":
    main()
