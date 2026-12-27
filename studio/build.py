#!/usr/bin/env python3
"""profile.toml + themes.toml + studio/data/stats.json → every drawing and every README.

    python3 studio/build.py            write everything
    python3 studio/build.py --stats    only what shows live numbers (what the workflow runs)
    python3 studio/build.py --check    fail when something on disk is not what the config says
"""
import json
import math
import sys
import tomllib
from datetime import date, timedelta
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True
import art
from kit import CH, CW, FS, board, cells, film, sheet

ROOT = Path(__file__).resolve().parent.parent
CFG = tomllib.loads((ROOT / "profile.toml").read_text())
THEMES = tomllib.loads((ROOT / "themes.toml").read_text())
STATS = json.loads((ROOT / "studio/data/stats.json").read_text())
ME = CFG["me"]
W = 880
OUT = {}


def emit(path, draw):
    """One drawing in both themes: <path>-dark.svg and <path>-light.svg."""
    for name, th in THEMES.items():
        OUT[f"{path}-{name}.svg"] = draw(th)


def picture(path, alt, width="100%"):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{path}-dark.svg">'
            f'<img src="{path}-light.svg" width="{width}" alt="{escape(alt)}"></picture>')


# ── the profile's hero: two hands and the cube between them ─────────────────
def hero():
    H, art_h = 566, 500
    n, secs = 72, 9
    frames, yaws = art.cube(ME["mark"], n=n)
    cx, cy = W / 2, 186
    ox, oy = cx - frames[0].w * CW / 2, cy - frames[0].h * CH / 2
    human, machine = art.hand("human"), art.hand("machine")
    label = f'{ME["name"]}: {ME["line1"]}, {ME["line2"]}, {ME["sub"]}'

    def draw(th):
        bcss, bg = board(th, W, art_h, 11, (cx, 200, 470, 250))
        c1, cubes = film(frames, ox, oy, secs, "c")
        c2, left = film(human, -14, 150, 1.8, "a")
        c3, right = film(machine, W + 14 - machine[0].w * CW, 34, 1.2, "b")
        hud = "".join(f'<text class="hud c{" first" if i == 0 else ""}" x="18" y="24" fill="{th["mute"]}" style="animation-delay:{i * secs / n - secs:.3f}s">'
                      f'{escape(ME["name"].upper())} · YAW={y:05.1f}° · GLASS</text>' for i, y in enumerate(yaws))
        body = (bg + left + right + cubes + hud +
                f'<text class="hud" x="{W - 18}" y="24" text-anchor="end" fill="{th["mute"]}">HUMAN // MACHINE</text>'
                f'<g text-anchor="middle"><text class="sans" x="{cx}" y="388" font-size="48" fill="{th["ink"]}">{escape(ME["line1"])}</text>'
                f'<text class="sans" x="{cx}" y="438" font-size="48" fill="{th["mute"]}">{escape(ME["line2"])}</text>'
                f'<text x="{cx - 8}" y="474" font-size="13" letter-spacing="3" fill="{th["fg"]}">{escape(ME["sub"].upper())}</text></g>'
                f'<rect class="cur" x="{cx + len(ME["sub"]) * (13 * .6 + 3) / 2 - 2:.1f}" y="462" width="8" height="15"/>' +
                cells(th, ME["cells"], W, art_h))
        return sheet(th, W, H, label, body, bcss + c1 + c2 + c3, ("geist-mono", "geist"))
    emit("assets/hero", draw)
    return label


# ── organisations: a card on the profile, a banner on their own page ────────
def org_art(o, w, h, scale, n, side):
    cols, rows = round(w / (CW * scale)), round(h / (CH * scale))
    if o["art"] == "void":
        return art.void(cols, rows, n)
    if o["art"] == "lab":
        return art.lab(cols, rows, n)
    return art.slop(cols, rows, n, (int(cols * side) - 24, max(1, (rows - 34) // 2)))


def org(o):
    login = o["login"]
    label = f'{login}: {o["sub"]}'
    wide = o.get("wide", False)
    cw, ch, ah, s = (W, 232, 150, 1) if wide else (432, 296, 214, .72)    # the card
    small = org_art(o, cw, ah, s, 40, .5)

    def card(th):
        css, body = film(small, 0, 0, 8, "f")
        led = next((c for c in o["cells"] if c.get("led")), None)
        state = led["v"][0] if led else ""
        return sheet(th, cw, ch, label, f'<g transform="scale({s})">{body}</g>'
                     f'<rect y="{ah}" width="{cw}" height="{ch - ah}" fill="{th["bg"]}"/><path class="ln" d="M0 {ah + .5}H{cw}"/>'
                     f'<text class="sans" x="18" y="{ah + 36}" font-size="25" fill="{th["ink"]}">{escape(login)}</text>'
                     f'<text x="18" y="{ah + 60}" font-size="13" fill="{th["mute"]}">{escape(o["sub"])}</text>'
                     f'<text x="{cw - 18}" y="{ah + 60}" font-size="12" text-anchor="end" fill="{th["fg"]}">{escape(state)}</text>'
                     f'<rect class="led" x="{cw - 18 - len(state) * 7.2 - 14:.1f}" y="{ah + 52}" width="6" height="6"/>',
                     css, ("geist-mono", "geist"))
    emit(f"assets/org-{login.lower()}", card)

    H, art_h = 416, 350                        # the banner
    side = .74
    if o["art"] == "void":
        big, ox = art.void(104, 37, 60, .92), W * side - 52 * CW - 40
    else:
        big, ox = org_art(o, W, art_h, 1, 40, side), 0

    def banner(th):
        css, body = film(big, ox, 0, 10 if o["art"] == "void" else 8, "f")
        bcss, bg = board(th, W, art_h, len(login), (W * side - 40, art_h / 2, 400, 300)) if o["art"] == "void" else ("", "")
        fade = (f'<defs><linearGradient id="fd"><stop offset=".18" stop-color="{th["bg"]}" stop-opacity=".94"/><stop offset=".56" stop-color="{th["bg"]}" stop-opacity="0"/></linearGradient></defs>'
                f'<rect width="{W}" height="{art_h}" fill="url(#fd)"/>') if o["art"] != "void" else ""
        return sheet(th, W, H, label, bg + body + fade +
                     f'<text class="hud" x="28" y="34" fill="{th["mute"]}">{escape(login.upper() if login.islower() else login)}</text>'
                     f'<text class="sans" x="26" y="184" font-size="52" fill="{th["ink"]}">{escape(o["line1"])}</text>'
                     f'<text class="sans" x="26" y="238" font-size="52" fill="{th["mute"]}">{escape(o["line2"])}</text>'
                     f'<text x="29" y="278" font-size="12.5" letter-spacing="2.4" fill="{th["fg"]}">{escape(o["sub"].upper())}</text>'
                     f'<rect class="cur" x="{34 + len(o["sub"]) * (12.5 * .6 + 2.4):.1f}" y="266" width="8" height="15"/>' +
                     cells(th, o["cells"], W, art_h), css + bcss, ("geist-mono", "geist"))
    emit(f"orgs/{login}/profile/assets/banner", banner)
    return label


# ── small pieces ────────────────────────────────────────────────────────────
def head(i, title):
    slug = title.replace(" ", "-")

    def draw(th):
        s = sheet(th, W, 40, title, "", "", ("geist-mono", "doto"), 0, False)
        style = s[s.index("<style>"):s.index("</style>") + 8]
        x = 44 + len(title) * 10.8
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 40" width="{W}" height="40" role="img" aria-label="{escape(title)}">{style}'
                f'<defs><linearGradient id="l"><stop stop-color="{th["mute"]}"/><stop offset="1" stop-color="{th["mute"]}" stop-opacity="0"/></linearGradient></defs>'
                f'<text class="dot" x="0" y="29" font-size="24" fill="{th["ink"]}">{i:02d}</text>'
                f'<text x="42" y="26" font-size="13" letter-spacing="3" fill="{th["fg"]}">{escape(title.upper())}</text>'
                f'<rect x="{x + 12}" y="21" width="{W - x - 12}" height="1" fill="url(#l)"/></svg>\n')
    emit(f"assets/head-{slug}", draw)
    return picture(f"assets/head-{slug}", title)


def project(i, p):
    h = 58

    def draw(th):
        st = p["state"]
        body = (f'<text class="dot" x="18" y="38" font-size="24" fill="{th["mute"]}">{i:02d}</text>'
                f'<path class="ln" d="M62.5 0V{h}"/><text class="sans" x="80" y="37" font-size="21" fill="{th["ink"]}">{escape(p["name"])}</text>'
                f'<text x="216" y="25" font-size="12.5" fill="{th["fg"]}">{escape(p["say"])}</text>'
                f'<text x="216" y="43" font-size="11" letter-spacing=".6" fill="{th["mute"]}">{escape(p["tags"])}</text>'
                f'<text x="{W - 40}" y="34" font-size="12" text-anchor="end" fill="{th["fg"]}">{escape(st)}</text>'
                f'<rect class="led" x="{W - 40 - len(st) * 7.2 - 14:.1f}" y="26" width="6" height="6" style="animation-delay:-{i * .37:.2f}s"/>'
                f'<text x="{W - 26}" y="34" font-size="13" fill="{th["mute"]}">→</text>'
                f'<path class="run" d="M0 {h - .5}H{W}" stroke="{th["ink"]}" fill="none"/>')
        css = f".run{{stroke-dasharray:60 {W + 60};animation:run 9s linear {i * .55:.2f}s infinite both}}@keyframes run{{from{{stroke-dashoffset:60}}45%,to{{stroke-dashoffset:-{W}}}}}"
        return sheet(th, W, h, f'{p["name"]}: {p["say"]}', body, css, ("geist-mono", "geist", "doto"), 8, False)
    emit(f'assets/project-{p["name"].lower()}', draw)


# ── telemetry ───────────────────────────────────────────────────────────────
def numbers():
    days = [(date.fromisoformat(d), c) for d, c in STATS["days"]]
    live = [d for d, c in days if c]
    best = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        best = max(best, run)
    if days and days[-1][1] == 0:              # today is not over: the streak still stands
        run = 0
        for _, c in reversed(days[:-1]):
            if not c:
                break
            run += 1
    return {"days": days, "first": live[0] if live else date.today(), "total": sum(c for _, c in days),
            "current": run, "best": best, "busiest": max((c for _, c in days), default=0), "active": len(live)}


def telemetry():
    n = numbers()
    H, bw = 396, 560
    last = n["days"][-1][0]
    sunday = lambda d: d - timedelta(days=(d.weekday() + 1) % 7)
    weeks = min(53, max(CFG["telemetry"]["min_weeks"], (sunday(last) - sunday(n["first"])).days // 7 + 1))
    start = sunday(last) - timedelta(weeks=weeks - 1)
    shown = [(d, c) for d, c in n["days"] if d >= start]
    top = max((c for _, c in shown), default=1) or 1
    hw = min(18, (bw - 40) / (weeks + 7))
    hh = hw / 2
    tall = 92
    total_b = sum(b for _, b in STATS["languages"]) or 1
    langs = [(name, b / total_b) for name, b in STATS["languages"][:CFG["telemetry"]["languages"]]]
    label = (f'{n["total"]:,} contributions in the last year, {n["active"]} active days, current streak {n["current"]} days, '
             f'best {n["best"]}, busiest day {n["busiest"]}. Languages: ' + ", ".join(f"{a} {p:.0%}" for a, p in langs))

    def draw(th):
        body = [f'<text class="hud" x="18" y="24" fill="{th["mute"]}">CONTRIBUTIONS · LAST {weeks} WEEKS</text>']
        ox = 20 + 7 * hw + (bw - 40 - (weeks + 7) * hw) / 2
        oy = (300 - (weeks + 7) * hh) / 2 + 58
        for d, c in shown:                     # back to front
            i, j = (sunday(d) - start).days // 7, (d - sunday(d)).days
            x, y = ox + (i - j) * hw, oy + (i + j) * hh
            z = 3 + math.sqrt(c / top) * tall if c else 0
            a, b = hw * .84, hh * .84
            roof = f"M{x:.1f} {y - z - b:.1f}l{a:.1f} {b:.1f}l{-a:.1f} {b:.1f}l{-a:.1f} {-b:.1f}z"
            if not c:
                body.append(f'<path d="{roof}" fill="none" stroke="{th["line"]}"/>')
                continue
            lv = min(1, .25 + .75 * math.sqrt(c / top))
            now = ' class="led"' if d == last else ""
            body.append(f'<g stroke="{th["bg"]}" stroke-width=".6"><path d="M{x - a:.1f} {y - z:.1f}l{a:.1f} {b:.1f}v{z:.1f}l{-a:.1f} {-b:.1f}z" fill="{th["faint"]}"/>'
                        f'<path d="M{x + a:.1f} {y - z:.1f}l{-a:.1f} {b:.1f}v{z:.1f}l{a:.1f} {-b:.1f}z" fill="{th["line"]}"/>'
                        f'<path d="{roof}" fill="{th["bg"]}"/><path{now} d="{roof}" fill="{th["ink"]}" fill-opacity="{lv:.2f}"/></g>')
        x = bw
        body.append(f'<path class="ln" d="M{x + .5} 0V318M{x} 122.5H{W}M{x} 220.5H{W}M{x + 160.5} 122V318M0 318.5H{W}"/>')
        big = lambda bx, by, k, v, fs: (f'<text class="k" x="{bx}" y="{by}">{k}</text>'
                                       f'<text class="dot" x="{bx - 2}" y="{by + fs * 1.0 + 4:.0f}" font-size="{fs}" fill="{th["ink"]}">{v}</text>')
        body += [big(x + 20, 28, "LAST 12 MONTHS", f'{n["total"]:,}', 66), big(x + 20, 148, "STREAK", f'{n["current"]}d', 42),
                 big(x + 180, 148, "BEST", f'{n["best"]}d', 42), big(x + 20, 246, "BUSIEST DAY", n["busiest"], 42), big(x + 180, 246, "ACTIVE DAYS", n["active"], 42)]
        # languages as one strip: solid to hollow
        body.append(f'<text class="k" x="18" y="340">LANGUAGES · PUBLIC REPOSITORIES</text>')
        fills = [(th["ink"], 1), (th["fg"], .85), (th["mute"], .8), (th["faint"], 1), (th["line"], 1)]
        rest = max(0, 1 - sum(p for _, p in langs))
        widths = [max(6, p * (W - 36)) for _, p in langs]
        fix = (W - 36 - rest * (W - 36) - 3 * (len(langs) - 1)) / sum(widths)
        bx, tx = 18, 18
        for i, ((name, p), wd) in enumerate(zip(langs, widths)):
            col, op = fills[min(i, 4)]
            body.append(f'<rect x="{bx:.1f}" y="350" width="{wd * fix:.1f}" height="8" fill="{col}" opacity="{op}"/>')
            bx += wd * fix + 3
            pct = f"{p:.0%}" if p >= .01 else "<1%"
            body.append(f'<rect x="{tx}" y="371" width="7" height="7" fill="{col}" opacity="{op}"/><text x="{tx + 14}" y="379" font-size="12" fill="{th["fg"]}">{escape(name.lower())} <tspan fill="{th["mute"]}">{escape(pct)}</tspan></text>')
            tx += 14 + (len(name) + 1 + len(pct)) * 7.2 + 26
        return sheet(th, W, H, label, "".join(body), "", ("geist-mono", "doto"))
    emit("assets/telemetry", draw)
    return label


# ── pages ───────────────────────────────────────────────────────────────────
def readme(hero_alt, org_alts, tele_alt):
    link = lambda url, inner: f'<a href="{url}">{inner}</a>'
    L = ["<!-- Written by studio/build.py from profile.toml. Edit that, not this. -->", "",
         link(ME["url"], picture("assets/hero", hero_alt)), "", head(1, "organisations"), "", '<p align="center">']
    L += [link(f'https://github.com/{o["login"]}', picture(f'assets/org-{o["login"].lower()}', a, "98.6%" if o.get("wide") else "49%")) for o, a in zip(CFG["org"], org_alts)]
    L += ["</p>", "", head(2, "project index"), ""]
    L += [link(p["url"], picture(f'assets/project-{p["name"].lower()}', f'{p["name"]}: {p["say"]} ({p["state"]})')) for p in CFG["project"]]
    L += ["", head(3, "telemetry"), "", picture("assets/telemetry", tele_alt), "",
          '<p align="center"><sub>' + " &nbsp;·&nbsp; ".join(link(x["url"], escape(x["name"])) for x in CFG["link"]) + "</sub></p>", ""]
    OUT["README.md"] = "\n".join(L)


def org_page(o, alt):
    body = (ROOT / "orgs" / f'{o["login"]}.md')
    OUT[f'orgs/{o["login"]}/profile/README.md'] = (
        f'<a href="{o["url"]}">{picture("assets/banner", alt)}</a>\n\n' + (body.read_text() if body.exists() else ""))


def main():
    if "--stats" in sys.argv:                  # the README holds the numbers too, as the picture's text
        alt = telemetry()
        page = ROOT / "README.md"
        text = page.read_text()
        at = text.index('<source media="(prefers-color-scheme: dark)" srcset="assets/telemetry-dark.svg">')
        a = text.index('alt="', at) + 5
        OUT["README.md"] = text[:a] + escape(alt) + text[text.index('"', a):]
    else:
        h = hero()
        alts = [org(o) for o in CFG["org"]]
        for i, p in enumerate(CFG["project"], 1):
            project(i, p)
        readme(h, alts, telemetry())
        for o, a in zip(CFG["org"], alts):
            org_page(o, a)
    stale = [p for p, s in OUT.items() if not (ROOT / p).exists() or (ROOT / p).read_text() != s]
    if "--check" in sys.argv:
        print("\n".join(f"stale: {p}" for p in stale) or f"{len(OUT)} files match the config")
        sys.exit(bool(stale))
    for p in stale:
        (ROOT / p).parent.mkdir(parents=True, exist_ok=True)
        (ROOT / p).write_text(OUT[p])
    print(f"{len(stale)} of {len(OUT)} files written")


main()
