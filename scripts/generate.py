#!/usr/bin/env python3
"""Draw assets/: an Everforest Linux desktop, one screen with four tiled windows.

    pip install fonttools uharfbuzz
    python3 scripts/generate.py

Palette: https://github.com/sainnhe/everforest (medium contrast).
All lettering is converted to paths, because GitHub will not load fonts in SVGs.
"""

import io
import random
import re
from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent

W, H = 900, 1536

THEMES = {
    "dark": dict(desk="#232A2E", win="#2D353B", line="#475258", text="#D3C6AA",
                 soft="#9DA9A0", sky="#343F44", orb="#DBBC7F", far="#3D484D",
                 mid="#425047", near="#232A2E", green="#A7C080", aqua="#83C092",
                 blue="#7FBBB3", purple="#D699B6", red="#E67E80",
                 yellow="#DBBC7F", orange="#E69875", key="#A7C080", on="#232A2E",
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

    def icon(self, slug, x, y, size, fill):
        """A logo from icons/, recoloured and fitted into a square."""
        source = (ROOT / "icons" / f"{slug}.svg").read_text()
        box = float(re.search(r'viewBox="0 0 ([\d.]+)', source).group(1))
        paths = "".join(f'<path d="{d}"/>' for d in re.findall(r'\sd="([^"]+)"', source))
        rule = ' fill-rule="evenodd"' if "evenodd" in source else ""
        self.add(f'<g fill="{fill}"{rule} transform="translate({x:.1f} {y:.1f}) '
                 f'scale({size / box:.5f})">{paths}</g>')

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


def appear(p, delay, draw):
    """Fade in whatever draw() adds, once, after delay seconds."""
    start = len(p.body)
    draw()
    p.body[start:] = [f'<g class="in" style="animation-delay:{delay:.2f}s">',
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
          f'fill="{p.c["win"]}" style="--w:{w:.0f}px;animation-delay:{delay}s;'
          f'animation-timing-function:steps({len(command)})"/>')


def desktop(theme):
    p = Panel(H, theme)
    c = p.c

    # Top bar: one rounded strip with numbered workspaces, host and place.
    def capsule(x, y, w, h, fill):
        p.add(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="{fill}"/>')

    capsule(20, 20, 860, 60, c["win"])
    capsule(28, 28, 248, 44, c["desk"])
    capsule(32, 32, 64, 36, c["green"])
    p.text(64, 59, "1", BOLD, 26, c["on"], "middle")
    for i in range(1, 5):
        p.text(84 + i * 42, 59, str(i + 1), MEDIUM, 26, c["soft"], "middle")
    p.text(W / 2, 59, "devnixbyte", BOLD, 26, c["text"], "middle")
    w = REGULAR.width("Delhi, India", 26) + 44
    capsule(872 - w, 28, w, 44, c["desk"])
    p.text(872 - w / 2, 59, "Delhi, India", REGULAR, 26, c["text"], "middle")

    # Window 1: who.
    window(p, 20, 96, 860, 240)
    prompt(p, 52, 148, "whoami", 0.3)
    appear(p, 0.9, lambda: p.text(51, 230, "Devender Singh", BOLD, 48, c["text"]))
    appear(p, 1.2, lambda: p.text(52, 296, "Into DevOps, Linux and AI engineering",
                                  MEDIUM, 30, c["text"]))

    # Window 2: fetch.
    window(p, 20, 352, 860, 568, active=True)
    prompt(p, 52, 404, "fetch", 1.6)

    def logo():
        """A laptop running a tiled desktop. Its terminal keeps printing lines."""
        def box(x, y, w, h, fill, rx=4, extra=""):
            p.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
                  f'fill="{fill}"{extra}/>')

        box(58, 540, 232, 168, c["line"], 14)
        box(68, 550, 212, 148, c["desk"], 6)
        box(76, 558, 196, 10, c["win"])
        box(76, 574, 120, 116, c["win"], 6, f' stroke="{c["green"]}" stroke-width="2"')
        box(202, 574, 70, 55, c["sky"], 6)
        box(202, 635, 70, 55, c["win"], 6)
        p.add(f'<circle cx="252" cy="590" r="7" fill="{c["orb"]}"/>'
              f'<path d="M202 620Q222 600 240 614T272 610V623Q272 629 266 629H208'
              f'Q202 629 202 623Z" fill="{c["mid"]}"/>')
        lines = ((84, 584, 70, "green"), (84, 598, 96, "text"), (96, 612, 62, "aqua"),
                 (96, 626, 80, "blue"), (84, 640, 44, "yellow"), (84, 654, 90, "text"),
                 (84, 668, 56, "orange"))
        for i, (x, y, w, name) in enumerate(lines):
            box(x, y, w, 6, c[name], 3, f' class="code" style="animation-delay:{i * 0.35:.2f}s"')
        for i, (w, name) in enumerate(((44, "purple"), (30, "soft"), (52, "soft"))):
            box(210, 647 + i * 13, w, 5, c[name], 2)
        p.add(f'<path d="M34 712H314L298 732Q294 736 286 736H62Q54 736 50 732Z" '
              f'fill="{c["line"]}"/>')
        box(146, 712, 56, 7, c["desk"], 3)
    p.add('<g transform="translate(0 -10)">')
    appear(p, 2.1, logo)
    p.add("</g>")

    me = (("course", "CSE (Data Science)"), ("year", "Final year"),
          ("graduates", "mid-2027"), ("city", "Delhi, India"))
    machine = (("os", "CachyOS (Arch-based)"), ("wm", "niri"), ("display", "Wayland"),
               ("shell", "zsh"), ("terminal", "Ghostty"),
               )
    rows = [(460 + i * 40, r) for i, r in enumerate(me)]
    rows += [(644 + i * 40, r) for i, r in enumerate(machine)]
    for n, (y, (key, value)) in enumerate(rows):
        def row():
            p.text(324, y, key, BOLD, 26, c["key"])
            p.text(500, y, value, REGULAR, 26, c["text"])
        appear(p, 2.2 + n * 0.11, row)
    appear(p, 2.2, lambda: p.add(f'<path d="M324 604H824" stroke="{c["line"]}" stroke-width="2"/>'))

    for i, name in enumerate(("red", "orange", "yellow", "green", "aqua", "blue", "purple")):
        appear(p, 3.5 + i * 0.07, lambda: p.add(
            f'<rect x="{500 + i * 44}" y="828" width="36" height="22" rx="4" fill="{c[name]}"/>'))

    def cursor():
        prompt(p, 52, 888)
        p.add(f'<rect class="blink" x="{52 + MEDIUM.width("~ $ ", 26):.0f}" y="866" width="15" '
              f'height="28" fill="{c["text"]}"/>')
    appear(p, 4.1, cursor)

    # Window 3: skills. An empty key continues the row above.
    window(p, 20, 936, 860, 384)
    prompt(p, 52, 988, "skills", 4.3)
    skills = (
        ("languages", "green", (("Python", "python"), ("C++", "cplusplus"),
                                ("JavaScript", "javascript"), ("Bash", "gnubash"))),
        ("", "green", (("Lua", "lua"), ("Nix", "nixos"), ("HTML", "html5"), ("CSS", "css"))),
        ("web", "aqua", (("Node.js", "nodedotjs"), ("React", "react"), ("MySQL", "mysql"), ("Vercel", "vercel"))),
        ("systems", "blue", (("Linux", "linux"), ("Arch", "archlinux"), ("Windows", "windows"), ("macOS", "apple"))),
        ("", "blue", (("BSD", "freebsd"), ("systemd", "systemd"), ("pacman", "pacman"))),
        ("editors", "yellow", (("Vim", "vim"), ("Neovim", "neovim"), ("VS Code", "vscode"),
                               ("Helix", "helix"))),
        ("tools", "orange", (("git", "git"), ("GitHub", "github"),
                             ("GitHub Actions", "githubactions"))),
    )
    for n, (key, colour, items) in enumerate(skills):
        def line():
            y = 1048 + n * 42
            if key:
                p.text(52, y, key, BOLD, 26, c["key"])
            x = 260
            for name, slug in items:
                p.icon(slug, x, y - 22, 26, c[colour])
                p.text(x + 34, y, name, REGULAR, 26, c["text"])
                x += 34 + REGULAR.width(name, 26) + 22
            assert x - 22 <= 852, f"skill row {n} is too wide"
        appear(p, 4.9 + n * 0.11, line)

    # Window 4: the wallpaper, with fireflies (falling seeds by day) and a shooting star.
    p.add('<g transform="translate(0 400)">')
    p.add('<clipPath id="wall"><rect x="20" y="936" width="860" height="180" rx="12"/></clipPath>'
          '<g clip-path="url(#wall)">'
          f'<rect x="20" y="936" width="860" height="180" fill="{c["sky"]}"/>'
          f'<circle cx="760" cy="994" r="28" fill="{c["orb"]}"/>'
          f'<path class="star" d="M180 952l70 22" stroke="{c["orb"]}" stroke-width="3" '
          'stroke-linecap="round" fill="none"/>'
          f'<path d="M20 1052C170 990 300 1030 430 1040S650 980 880 1020V1116H20Z" fill="{c["far"]}"/>'
          f'<path d="M20 1074C190 1040 330 1080 500 1060S760 1040 880 1062V1116H20Z" fill="{c["mid"]}"/>')
    p.grove(4, 50, 300, 1064, 34, 66, 27, c["mid"])
    p.grove(9, 590, 870, 1056, 30, 62, 27, c["mid"])
    p.add(f'<path d="M20 1102C250 1080 520 1120 880 1092V1116H20Z" fill="{c["near"]}"/>')
    p.grove(2, 24, 190, 1112, 46, 104, 32, c["near"])
    p.grove(7, 730, 884, 1108, 40, 96, 32, c["near"])
    flies = ((250, 1050, 0), (340, 1020, 1.7), (430, 1074, 3.1), (520, 1036, 0.8),
             (610, 1066, 2.4), (690, 1030, 4.0))
    for x, y, d in flies:
        p.add(f'<circle class="fly" cx="{x}" cy="{y}" r="4.5" fill="{c["spark"]}" '
              f'style="animation-delay:-{d}s,-{d * 0.6:.1f}s"/>')
    p.add(f'</g><rect x="20" y="936" width="860" height="180" rx="12" fill="none" '
          f'stroke="{c["line"]}" stroke-width="3"/></g>')

    p.style = (
        ".in{animation:in .45s ease-out both}"
        "@keyframes in{from{opacity:0;transform:translateX(-10px)}}"
        ".type{transform:translateX(var(--w));animation:type .5s both}"
        "@keyframes type{from{transform:translateX(0)}}"
        ".blink{animation:blink 1.4s steps(1) infinite}"
        "@keyframes blink{50%{opacity:0}}"
        ".fly{animation:drift 7s ease-in-out infinite alternate,glow 3.4s ease-in-out infinite}"
        "@keyframes drift{33%{transform:translate(22px,-18px)}66%{transform:translate(-8px,-30px)}"
        "100%{transform:translate(18px,-6px)}}"
        "@keyframes glow{50%{opacity:.2}}"
        ".star{opacity:0;animation:star 9s ease-in 5s infinite}"
        "@keyframes star{0%{opacity:0;transform:translate(0,0)}3%{opacity:1}"
        "12%,100%{opacity:0;transform:translate(260px,82px)}}"
        ".code{transform-box:fill-box;transform-origin:left;animation:code 6s ease-out infinite both}"
        "@keyframes code{0%{transform:scaleX(0)}8%,92%{transform:scaleX(1)}100%{transform:scaleX(0)}}"
        "@media (prefers-reduced-motion:reduce)"
        "{.in,.type,.blink,.fly,.star,.code{animation:none}}")
    return p.svg("A Linux desktop. Devender Singh. Into DevOps, Linux and AI engineering. "
                 "Course: CSE (Data Science), final year, graduating mid-2027. City: Delhi, "
                 "India. OS: CachyOS (Arch-based). Window manager: niri, on Wayland. Shell: zsh. "
                 "Terminal: Ghostty. Skills. "
                 "Languages: Python, C++, JavaScript, Bash, Lua, Nix, HTML, CSS. Web: Node.js, "
                 "React, MySQL, Vercel. Systems: Linux, Arch, Windows, macOS, BSD, systemd, pacman. Editors: Vim, "
                 "Neovim, VS Code, Helix. Tools: git, GitHub, GitHub Actions.")


PANELS = {"linux-desktop-2": desktop}


def main():
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for name, draw in PANELS.items():
        for theme in THEMES:
            (out / f"{name}-{theme}.svg").write_text(draw(theme))


if __name__ == "__main__":
    main()
