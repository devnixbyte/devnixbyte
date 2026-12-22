#!/usr/bin/env python3
"""Draw the rack panels in assets/.

    pip install fonttools uharfbuzz
    python3 scripts/generate.py

Every panel is a 900 wide faceplate with the same screws and left margin, so the
stack reads as one rack. All lettering is converted to paths.
"""

from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent

W = 900
LEFT, RIGHT = 80, W - 80    # content grid, shared by every panel

ORANGE = "#E8590C"
AMBER = "#E0A100"

THEMES = {
    "dark": dict(metal="#24282B", line="#3A4045", text="#E8E4DA",
                 soft="#B3B0A8", recess="#16181A"),
    "light": dict(metal="#E2DDD1", line="#B9B2A3", text="#1E2022",
                  soft="#47494B", recess="#F3F0E8"),
}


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


class Panel:
    def __init__(self, height, theme):
        self.h = height
        self.c = c = THEMES[theme]
        self.defs = {}
        self.body = []
        self.style = ""
        self.add(f'<rect x="1" y="1" width="{W - 2}" height="{height - 2}" rx="10" '
                 f'fill="{c["metal"]}" stroke="{c["line"]}" stroke-width="2"/>')
        for x in (32, W - 32):
            for y in (32, height - 32):
                self.add(f'<circle cx="{x}" cy="{y}" r="8" fill="none" stroke="{c["line"]}" '
                         f'stroke-width="2"/><path d="M{x - 4} {y + 4}l8 -8" '
                         f'stroke="{c["line"]}" stroke-width="2"/>')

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

    def svg(self, label):
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items())
        style = f"<style>{self.style}</style>" if self.style else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" '
                f'viewBox="0 0 {W} {self.h}" role="img" aria-label="{escape(label)}">'
                f'{style}<defs>{defs}</defs>{"".join(self.body)}</svg>\n')


def nameplate(theme):
    p = Panel(420, theme)
    c = p.c
    p.text(LEFT - 4, 186, "Devender Singh", BOLD, 128, c["text"], track=0.5)

    p.add(f'<circle class="blink" cx="{LEFT + 9}" cy="232" r="9" fill="{ORANGE}"/>')
    p.text(LEFT + 34, 245, "Looking for DevOps / Linux engineer roles", MED, 40, c["text"])

    p.add(f'<path d="M{LEFT} 292H{RIGHT}" stroke="{c["line"]}" stroke-width="2"/>')
    p.text(LEFT, 342, "Final-year CSE, Data Science", MONO, 26, c["soft"])
    p.text(LEFT, 378, "Graduating mid-2027", MONO, 26, c["soft"])
    p.text(RIGHT, 378, "Delhi, India", MONO, 26, c["soft"], "end")

    p.style = (".blink{animation:b 3.2s ease-in-out infinite}"
               "@keyframes b{0%,50%,100%{opacity:1}75%{opacity:.25}}"
               "@media (prefers-reduced-motion:reduce){.blink{animation:none}}")
    return p.svg("Devender Singh. Looking for DevOps and Linux engineer roles. "
                 "Delhi, India. Final-year CSE (Data Science) student, "
                 "graduating mid-2027.")


def project(theme):
    p = Panel(230, theme)
    c = p.c
    p.text(LEFT - 2, 112, "mcu-explorer", BOLD, 68, c["text"], track=0.5)
    p.text(LEFT, 164, "Marvel films and series", MED, 34, c["soft"])

    # Two drive bays.
    for i, label in enumerate(("nightly sync", "154 tests")):
        y = 48 + i * 74
        x = RIGHT - 330
        p.add(f'<rect x="{x}" y="{y}" width="330" height="60" rx="5" fill="{c["recess"]}" '
              f'stroke="{c["line"]}" stroke-width="2"/>'
              f'<path d="M{x + 22} {y + 14}v32M{x + 32} {y + 14}v32" stroke="{c["line"]}" '
              f'stroke-width="4" stroke-linecap="round"/>'
              f'<circle cx="{x + 302}" cy="{y + 30}" r="6" fill="{AMBER}"/>')
        p.text(x + 56, y + 39, label, MONO, 26, c["text"])
    return p.svg("mcu-explorer, Marvel films and series. Nightly sync, 154 tests. "
                 "Links to the repository.")


def tools(theme):
    p = Panel(270, theme)
    c = p.c
    names = ("Linux", "systemd", "pacman", "git", "GitHub Actions")
    xs = [LEFT + 60 + i * 155 for i in range(len(names))]
    p.text(LEFT, 72, "CachyOS (Arch-based), every day", MED, 34, c["text"])
    for x, name in zip(xs, names):
        p.add(f'<rect x="{x - 30}" y="112" width="60" height="48" rx="5" '
              f'fill="{c["recess"]}" stroke="{c["line"]}" stroke-width="2"/>'
              f'<path d="M{x - 14} 112v10M{x - 5} 112v10M{x + 4} 112v10M{x + 13} 112v10" '
              f'stroke="{c["soft"]}" stroke-width="2"/>')
        p.text(x, 236, name, SEMI, 30, c["text"], "middle", track=0.5)
    # Patch cables, each drawn from a plug seated in its port.
    for a, b, colour in ((0, 2, ORANGE), (3, 4, AMBER)):
        x1, x2 = xs[a], xs[b]
        p.add(f'<path d="M{x1} 148C{x1} 214 {x2} 214 {x2} 148" fill="none" '
              f'stroke="{colour}" stroke-width="5" stroke-linecap="round"/>')
        for x in (x1, x2):
            p.add(f'<rect x="{x - 11}" y="132" width="22" height="22" rx="3" fill="{colour}"/>')
    return p.svg("Daily system: CachyOS (Arch-based). Tools: Linux, systemd, pacman, "
                 "git, GitHub Actions.")


PANELS = {"nameplate": nameplate, "project": project, "tools": tools}


def main():
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for name, draw in PANELS.items():
        for theme in THEMES:
            (out / f"{name}-{theme}.svg").write_text(draw(theme))


if __name__ == "__main__":
    main()
