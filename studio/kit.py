"""The parts every drawing shares: a character grid, animated frames, the frame with corner ticks,
the circuit board behind it, and the embedded fonts. Standard library only."""
import base64
import random
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
FS = 9.0                      # art glyphs: size, cell width, cell height
CW, CH = FS * 0.6, FS * 1.05


def font(name):
    return base64.b64encode((HERE / "fonts" / f"{name}.woff2").read_bytes()).decode()


class Grid:
    """A character grid with four tones per cell: 0 faint, 1 mute, 2 fg, 3 ink."""

    def __init__(self, w, h):
        self.w, self.h, self.c = w, h, {}

    def put(self, x, y, ch, tone=2):
        if 0 <= x < self.w and 0 <= y < self.h:
            if ch == " ":
                self.c.pop((x, y), None)
            else:
                self.c[x, y] = (ch, tone)

    def text(self, x, y, s, tone=2):
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, tone)

    def svg(self, ox, oy):
        out = []
        for tone in range(4):
            rows = {}
            for (x, y), (ch, t) in self.c.items():
                if t == tone:
                    rows.setdefault(y, {})[x] = ch
            spans = []
            for y in sorted(rows):
                r = rows[y]
                x0, x1 = min(r), max(r)
                s = "".join(r.get(x, " ") for x in range(x0, x1 + 1))
                spans.append(f'<tspan x="{ox + x0 * CW:.1f}" y="{oy + (y + .8) * CH:.1f}">{escape(s)}</tspan>')
            if spans:
                out.append(f'<text class="g t{tone}">{"".join(spans)}</text>')
        return "".join(out)


def film(grids, ox, oy, seconds, key):
    """Stack the frames and show one at a time, each a hair longer than its turn so no gap can show.
    Without animation the first one stays."""
    n = len(grids)
    css = (f".{key}{{visibility:hidden;animation:{key} {seconds}s step-end infinite}}"
           f"@keyframes {key}{{0%{{visibility:visible}}{100 / n + .06:.3f}%{{visibility:hidden}}to{{visibility:hidden}}}}")
    body = "".join(
        f'<g class="{key}{" first" if i == 0 else ""}" style="animation-delay:{i * seconds / n - seconds:.3f}s">{g.svg(ox, oy)}</g>'
        for i, g in enumerate(grids))
    return css, body


def sheet(th, w, h, label, body, css="", fonts=("geist-mono",), ticks=14, top=True):
    """A framed drawing in one theme."""
    faces = "".join(f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{font(n)})}}" for n in fonts)
    style = f"""{faces}
text{{font-family:geist-mono,ui-monospace,monospace;white-space:pre}}
.g{{font-size:{FS}px}}.t0{{fill:{th['faint']}}}.t1{{fill:{th['mute']}}}.t2{{fill:{th['fg']}}}.t3{{fill:{th['ink']}}}
.sans{{font-family:geist,system-ui,sans-serif;letter-spacing:-.03em}}.dot{{font-family:doto,geist-mono,monospace}}
.hud{{font-size:10px;letter-spacing:.14em}}.k{{font-size:10px;letter-spacing:.16em;fill:{th['mute']}}}.v{{font-size:12.5px;fill:{th['fg']}}}
.ln{{stroke:{th['line']};fill:none}}.tk{{stroke:{th['mute']};fill:none}}
.led{{fill:{th['ink']};animation:pulse 1.7s steps(5,jump-none) infinite}}.cur{{fill:{th['ink']};animation:blink 1s step-end infinite}}
@keyframes pulse{{50%{{opacity:.25}}}}@keyframes blink{{50%{{opacity:.1}}}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}.first{{visibility:visible}}"""
    t = ticks
    x1, y1 = w - .5, h - .5
    tick = "".join(f"M{x} {y + sy * t}V{y}H{x + sx * t}" for x, y, sx, sy in
                   ((.5, .5, 1, 1), (x1, .5, -1, 1), (.5, y1, 1, -1), (x1, y1, -1, -1)))
    sheen = f'<path d="M0 .5H{w}" stroke="{th["fg"]}" opacity=".7"/>' if top else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(label)}">'
            f"<style>{style}</style>"
            f'<defs><pattern id="scan" width="3" height="3" patternUnits="userSpaceOnUse"><path d="M0 .5H3" stroke="{th["ink"]}" stroke-opacity="{th["scan"]}"/></pattern></defs>'
            f'<rect width="{w}" height="{h}" fill="{th["bg"]}"/>{body}'
            f'<rect width="{w}" height="{h}" fill="url(#scan)"/><rect class="ln" x=".5" y=".5" width="{w - 1}" height="{h - 1}"/>{sheen}<path class="tk" d="{tick}"/></svg>\n')


def cells(th, items, w, y, h=66):
    """The row of facts under the art."""
    n = len(items)
    cw = w / n
    out = [f'<rect y="{y}" width="{w}" height="{h}" fill="{th["bg"]}"/><path class="ln" d="M0 {y + .5}H{w}"/>']
    for i, c in enumerate(items):
        x = i * cw
        if i:
            out.append(f'<path class="ln" d="M{x + .5:.1f} {y}V{y + h}"/>')
        out.append(f'<path d="M{x + 16:.1f} {y + .5}h14" stroke="{th["fg"]}"/><text class="k" x="{x + 16:.1f}" y="{y + 21}">{escape(c["k"].upper())}</text>')
        for j, v in enumerate(c["v"]):
            pad = 13 if c.get("led") and j == 0 else 0
            if pad:
                out.append(f'<rect class="led" x="{x + 16:.1f}" y="{y + 32}" width="6" height="6"/>')
            out.append(f'<text class="v" x="{x + 16 + pad:.1f}" y="{y + 39 + j * 16}">{escape(v)}</text>')
    return "".join(out)


def board(th, w, h, seed, clear):
    """Circuit traces with travelling pulses. `clear` = (cx, cy, rx, ry): the ellipse kept quiet for the art."""
    rnd = random.Random(seed)
    used, dim, nodes, pulses, bits = set(), [], [], [], []
    G = 14
    gw, gh = w // G, h // G
    for _ in range(int(gw * gh / 26)):
        x, y = rnd.randrange(1, gw), rnd.randrange(1, gh)
        dx, dy = rnd.choice(((1, 0), (-1, 0), (0, 1), (0, -1)))
        path = [(x, y)]
        for _leg in range(rnd.randint(2, 4)):
            for _step in range(rnd.randint(2, 7)):
                nx, ny = path[-1][0] + dx, path[-1][1] + dy
                if (nx, ny) in used or (nx, ny) in path or not (0 < nx < gw and 0 < ny < gh):
                    break
                path.append((nx, ny))
            px, py = path[-1]                 # a 45° joint, then on in a new or the same direction
            turn = rnd.choice((-1, 1))
            jx, jy = (dx, turn) if dx else (turn, dy)
            if (px + jx, py + jy) in used or not (0 < px + jx < gw and 0 < py + jy < gh):
                break
            path.append((px + jx, py + jy))
            if rnd.random() < .5:
                dx, dy = jx * (dx == 0), jy * (dy == 0)
        if len(path) < 5 or path[0] in used:
            continue
        used.update(path)
        d = "M" + "L".join(f"{a * G} {b * G}" for a, b in path)
        dim.append(d)
        nodes += [(a * G, b * G) for a, b in (path[0], path[-1])]
        if rnd.random() < .3:
            pulses.append((d, len(path) * G * 1.15, rnd.uniform(3, 7), rnd.uniform(0, 7)))
    for _ in range(max(3, w * h // 60000)):  # fields of bits
        bx, by = rnd.randrange(gw) * G, rnd.randrange(gh) * G
        for _b in range(34):
            bits.append(f"M{bx + int(rnd.gauss(0, 5)) * 6} {by + int(rnd.gauss(0, 3)) * 6}h5v5h-5z")
    cx, cy, rx, ry = clear
    css = "".join(f".p{i}{{stroke-dasharray:22 {L:.0f};animation:p{i} {s:.1f}s linear -{o:.1f}s infinite}}"
                  f"@keyframes p{i}{{from{{stroke-dashoffset:22}}to{{stroke-dashoffset:-{L:.0f}}}}}" for i, (_, L, s, o) in enumerate(pulses))
    rings = "".join(f"M{a - 2.5} {b}a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0-5 0" for a, b in nodes)
    svg = (f'<defs><radialGradient id="q" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="translate({cx} {cy}) scale({rx} {ry})">'
           f'<stop offset=".45" stop-color="#000"/><stop offset="1" stop-color="#fff"/></radialGradient>'
           f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="url(#q)"/></mask></defs>'
           f'<g mask="url(#m)" opacity="{th["board"]}"><path d="{"".join(bits)}" fill="{th["line"]}" opacity=".55"/>'
           f'<path class="ln" d="{"".join(dim)}"/><path d="{rings}" fill="{th["bg"]}" stroke="{th["faint"]}"/>'
           + "".join(f'<path class="p{i}" d="{d}" fill="none" stroke="{th["fg"]}" stroke-width="1.3" stroke-linecap="round"/>' for i, (d, *_r) in enumerate(pulses))
           + "</g>")
    return css, svg
