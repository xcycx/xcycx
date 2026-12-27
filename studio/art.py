"""The five moving drawings, each a list of character grids that loops without a seam."""
import math
import random
from pathlib import Path

from kit import Grid

DATA = Path(__file__).parent / "data"
TAU = math.tau
SHADE = " ░▒▓█"
GLYPHS = {   # 5×7 letters for the faces of the cube
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "10001", "10001", "01010", "00100", "01000", "10000"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
}


def _smooth(x):
    return 4 * x ** 3 if x < .5 else 1 - (2 - 2 * x) ** 3 / 2


def cube(mark, cols=46, rows=27, n=72):
    """A glass cube seen down its diagonal. It rests, sways, then makes a half turn; opposite faces
    carry the same letter, so a half turn is a whole loop. Returns the frames and the yaw of each."""
    left, top, right = mark
    frames, yaws = [], []
    S = rows * 1.05 / 3.5                     # cell heights per unit
    asp = .6 / 1.05
    corners = [(a, b, c) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    edges = [(p, q) for p in corners for q in corners if p < q and sum(i != j for i, j in zip(p, q)) == 1]
    for f in range(n):
        t = f / n
        spin = _smooth(min(1, max(0, (t - .6) / .4)))
        yaw = math.pi / 4 + spin * math.pi + .09 * math.sin(TAU * t)
        pitch = math.atan(1 / math.sqrt(2)) + .05 * math.sin(TAU * t * 2) + .2 * math.sin(spin * math.pi)
        cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)

        def view(p):                          # world → screen right, up, towards the eye
            x, y, z = p
            X, Z = x * cy - z * sy, x * sy + z * cy
            return X, y * cp - Z * sp, y * sp + Z * cp

        def world(X, Y, Z):
            y, z = Y * cp + Z * sp, -Y * sp + Z * cp
            return X * cy + z * sy, y, -X * sy + z * cy

        g = Grid(cols, rows)
        d = world(0, 0, 1)

        def hit(cx, cy_):                     # the nearest face under a point, and where on it
            o = world((cx - cols / 2) * asp / S, -(cy_ - rows / 2) / S, 0)
            best = None
            for a in range(3):
                if abs(d[a]) < 1e-6:
                    continue
                side = 1 if d[a] > 0 else -1
                k = (side - o[a]) / d[a]
                q = [o[i] + d[i] * k for i in range(3)]
                if all(abs(q[i]) <= 1.0001 for i in range(3)) and (best is None or k < best[0]):
                    best = (k, a, side, q)
            return best

        def ink(b):                           # is this point of a face part of its letter?
            _, a, side, q = b
            if a == 1:                        # the top letter turns with the eye, so it always reads upright
                u, v = q[0] * cy - q[2] * sy, q[0] * sy + q[2] * cy
                ch = top
            elif a == 0:
                u, v, ch = -q[2] * side, -q[1], right
            else:
                u, v, ch = q[0] * side, -q[1], left
            c, r = math.floor((u / .62 + 1) * 2.5), math.floor((v / .74 + 1) * 3.5)
            return 0 <= c < 5 and 0 <= r < 7 and GLYPHS[ch][r][c] == "1"

        for y in range(rows):
            for x in range(cols):
                b = hit(x + .5, y + .5)
                if not b:
                    continue
                _, a, side, q = b
                # oil on the glass
                u, v = q[(a + 1) % 3], q[(a + 2) % 3]
                s = math.sin(3.1 * u + 1.7 * math.sin(2.3 * v + TAU * t) + a * 2) * math.cos(2.7 * v - a)
                if s > .86:
                    g.put(x, y, "=" if s > .95 else "-", 1)
                elif s > .8:
                    g.put(x, y, ":", 0)
                elif (x * 7 + y * 13) % 29 == 0:
                    g.put(x, y, "·", 0)
                k = sum(1 for i in range(3) for j in range(3)
                        if (h := hit(x + (i + .5) / 3, y + (j + .5) / 3)) and ink(h))
                if k:
                    g.put(x, y, SHADE[min(4, 1 + k * 4 // 10)], 3 if k > 4 else 2)
        # edges: the far three first and faint, the near ones over them
        far = min(corners, key=lambda p: view(p)[2])
        for p, q in sorted(edges, key=lambda e: far not in e):
            (x0, y0, _), (x1, y1, _) = view(p), view(q)
            x0, x1 = (cols / 2 + v * S / asp for v in (x0, x1))
            y0, y1 = (rows / 2 - v * S for v in (y0, y1))
            tone = 0 if far in (p, q) else 2
            if abs(x1 - x0) * .9 > abs(y1 - y0):
                if x0 > x1:
                    x0, y0, x1, y1 = x1, y1, x0, y0
                for x in range(math.floor(x0), math.floor(x1) + 1):
                    yy = y0 + (y1 - y0) * min(1, max(0, (x + .5 - x0) / (x1 - x0)))
                    r = math.floor(yy)
                    if tone or (x, r) not in g.c:
                        g.put(x, r, "¯-_"[min(2, int((yy - r) * 3))], tone)
            else:
                if y0 > y1:
                    x0, y0, x1, y1 = x1, y1, x0, y0
                slope = (x1 - x0) / max(.01, y1 - y0)
                for y in range(math.floor(y0), math.floor(y1) + 1):
                    x = math.floor(x0 + (x1 - x0) * min(1, max(0, (y + .5 - y0) / max(.01, y1 - y0))))
                    if tone or (x, y) not in g.c:
                        g.put(x, y, "│" if abs(slope) < .35 else "\\" if slope > 0 else "/", tone)
        frames.append(g)
        yaws.append(math.degrees(yaw) % 360)
    return frames, yaws


def hand(name, n=6):
    """One of the two hands from xcy.cx. The person's is drawn in soft marks, the machine's in hex and blocks."""
    lv = [[int(c) if c != " " else 0 for c in r] for r in (DATA / f"hand-{name}.txt").read_text().split("\n")]
    rnd = random.Random(name)
    w, h = max(map(len, lv)), len(lv)
    still = {(x, y): rnd.random() for y in range(h) for x in range(w)}
    frames = []
    for f in range(n):
        g = Grid(w, h)
        for y, row in enumerate(lv):
            for x, v in enumerate(row):
                if not v:
                    continue
                s = still[x, y]
                flick = rnd.random() < .05
                if name == "machine":
                    v = min(9, v * 2)
                    ch = rnd.choice("0123456789ABCDEF") if (s < .14 or flick) and v > 3 else " .-=+##•••"[v]
                    tone = 3 if v > 7 else 2 if v > 5 else 1 if v > 3 else 0
                else:
                    ch = " .:-+*#%@@"[max(1, v - 1) if flick else min(9, v + (s > .8))]
                    tone = 3 if v > 5 else 2 if v > 3 else 1 if v > 1 else 0
                g.put(x, y, ch, tone)
        frames.append(g)
    return frames


def void(cols, rows, n=60, scale=1.0):
    """A black hole: a tilted disc of glyphs around nothing, its far side bent over the top."""
    frames = []
    R = rows * 1.05 / 2 * .43 * scale         # radius of the hole, in cell heights
    asp, tilt = .6 / 1.05, .24
    rnd = random.Random(7)
    stars = [(rnd.randrange(cols), rnd.randrange(rows), rnd.random()) for _ in range(cols * rows // 42)]
    ramp = " .·:-=+*#%@"
    for f in range(n):
        t = f / n
        g = Grid(cols, rows)
        for x, y, p in stars:
            tw = math.sin(TAU * (t * (1 + int(p * 3)) + p))
            if tw > -.3:
                g.put(x, y, "+" if tw > .93 else "." if p < .6 else "·", 1 if tw > .7 else 0)

        def disc(r, a, gain):                 # brightness of the disc at a radius and an angle
            swirl = (.8 + .3 * math.sin(3 * a + 9 * math.log(r) - TAU * 3 * t)
                     + .22 * math.sin(7 * a - 6 * r + TAU * -7 * t * 1) + .16 * math.sin(2 * a + 15 * r - TAU * 2 * t))
            fall = min(1, (r - 1.32) / .16) * max(0, 1 - (r - 1.32) / 2.1) ** 1.3
            return max(0, swirl) * fall * gain * (1 - .5 * math.cos(a))    # the side coming towards us is brighter

        for y in range(rows):
            for x in range(cols):
                X, Y = (x + .5 - cols / 2) * asp / R, (y + .5 - rows / 2) / R
                X, Y = X * .978 + Y * .208, Y * .978 - X * .208            # a slight lean
                rr = math.hypot(X, Y)
                b = 0.
                q = math.hypot(X, Y / tilt)
                front = Y > 0
                if q > 1.32 and (front or rr > 1.02):
                    b = disc(q, math.atan2(Y / tilt, X), 1.45)
                if rr > 1.0 and not (front and b > .12):
                    # light from behind, bent around the edge: a thin ring, thicker above
                    a = math.atan2(Y, X)
                    ring = math.exp(-((rr - 1.09) / .05) ** 2) * .85
                    lift = 1.32 + (rr - 1.12) * 2.4
                    halo = disc(lift, a, .95 if Y < 0 else .5) if rr > 1.12 else 0
                    b = max(b, ring, halo)
                elif rr <= 1.0 and not (front and b > .03):
                    g.put(x, y, " ")
                    continue
                if b > .07:
                    g.put(x, y, ramp[min(10, 1 + int(b * 9))], 3 if b > .72 else 2 if b > .42 else 1 if b > .2 else 0)
        frames.append(g)
    return frames


def lab(cols, rows, n=60):
    """A layer of ternary weights, +, 0 and -, that keeps learning: the field settles into new shapes while a read head runs over it."""
    rnd = random.Random(11)
    grain = [[rnd.uniform(-.34, .34) for _ in range(cols)] for _ in range(rows)]
    frames = []
    for f in range(n):
        t = f / n
        g = Grid(cols, rows)
        c1, s1 = math.cos(TAU * t), math.sin(TAU * t)
        head = t * cols
        for y in range(rows):
            for x in range(cols):
                u, v = x * .085, y * .17
                wx = u + .8 * math.sin(v * 1.2 + c1) + .3 * math.sin(u * 1.7 - s1)
                wy = v + .8 * math.cos(u * .9 + s1)
                w = math.sin(wx * 1.5) * math.cos(wy * 1.6) + .45 * math.sin(wx * .7 - wy * 2.1) + grain[y][x]
                back = (head - x) % cols                  # cells since the read head passed
                lit = 1 if back < 9 else 0
                if back < 1:
                    g.put(x, y, "#", 3)
                elif w > .42:
                    g.put(x, y, "+", min(3, (2 if w > .8 else 1) + lit))
                elif w < -.42:
                    g.put(x, y, "-", min(3, (2 if w < -.8 else 1) + lit))
                elif (x + y) % 2 == 0:
                    g.put(x, y, "0" if lit else "·", lit)
        frames.append(g)
    return frames


def slop(cols, rows, n=60, at=None):
    """The penguin, solid, in a field of drifting contour noise. Now and then it melts and pulls itself together."""
    tux = [[int(c) if c != " " else 0 for c in r] for r in (DATA / "tux.txt").read_text().rstrip("\n").split("\n")]
    tw, th = max(map(len, tux)), len(tux)
    ox, oy = at or ((cols - tw) // 2, (rows - th) // 2)
    rnd = random.Random(3)
    drip = [rnd.random() ** 2 for _ in range(tw)]
    drip = [(drip[max(0, i - 1)] + 2 * drip[i] + drip[min(tw - 1, i + 1)]) / 4 for i in range(tw)]
    frames = []
    for f in range(n):
        t = f / n
        g = Grid(cols, rows)
        c1, s1 = math.cos(TAU * t), math.sin(TAU * t)
        m = _smooth(min(1, max(0, (t - .45) / .3))) * (1 - _smooth(min(1, max(0, (t - .8) / .12))))
        for y in range(rows):
            for x in range(cols):
                u, v = x * .072, y * .126
                wx = u + .9 * math.sin(v * 1.3 + c1) + .4 * math.sin(u * 2.1 - s1)
                wy = v + .9 * math.cos(u * 1.1 + s1) + .4 * math.cos(v * 2.4 + c1)
                k = math.sin(wx * 1.7) + math.sin(wy * 1.9 + wx * .6) + .5 * math.sin(wx * 3.1 - wy * 2.3)
                line = abs((k * 1.35) % 1 - .5) * 2       # 1 on a contour
                gate = math.sin(wx * .9 + 2) + math.cos(wy * .8)
                b = line * max(0, min(1, gate * .5 + .5))
                if b > .3:
                    g.put(x, y, "·" if b < .5 else ":" if b < .66 else "+" if b < .8 else "*" if b < .92 else "#",
                          0 if b < .72 else 1 if b < .93 else 2)
                elif (x + y) % 2 == 0:
                    g.put(x, y, ".", 0)
        slip = int(t * n) in (int(.44 * n), int(.9 * n))
        for y in range(rows - oy):
            for x in range(tw):
                y0 = th * .42
                sy = y if y < y0 else y0 + (y - y0) / (1 + m * (.12 + 1.5 * drip[x]))
                sx = x + (3 if slip and 6 < y < 14 else 0)
                r = int(sy)
                val = tux[r][sx] if r < th and sx < len(tux[r]) else 0
                if val:
                    g.put(ox + x, oy + y, SHADE[min(4, 1 + val * 3 // 7)], 3 if val > 2 else 2)
                elif any(r + j < th and 0 <= sx + i < len(tux[max(0, r + j)]) and 0 < tux[max(0, r + j)][sx + i]
                         for i in (-2, -1, 1, 2) for j in (-1, 0, 1)):
                    g.put(ox + x, oy + y, " ")            # a dark rim, so the noise never touches the drawing
        frames.append(g)
    return frames
