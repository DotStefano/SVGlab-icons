#!/usr/bin/env python3
"""Bring existing icons closer to the house style (STYLE.md) automatically.

    python3 scripts/autostyle.py Carpeta/Icono.svg [...]     # rewrite those files in place
    python3 scripts/autostyle.py --dry Carpeta/Icono.svg     # print the result, change nothing

What it does, per icon:
  1. removes drop shadows / blur filters;
  2. pulls off-palette colours towards the nearest palette tone (keeps gradient steps distinct);
  3. scales line widths so the main outline is ~1.4 on the 160 canvas;
  4. gives flat icons (no gradients at all) a soft light→base gradient per fill colour.
It never touches text, shapes or layout. Graphs, arrows and Templates stay flat.
"""
from __future__ import annotations

import math
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_style import PAL, PAL_LAB, STROKE_RANGE, TOL, _lab, expand  # noqa: E402

FLAT_CATEGORIES = {"Graficos_y_Simbolos", "Flechas_y_Vias", "Templates"}
# standard warning signs and colour-coded charts keep their exact colours
KEEP_AS_IS = re.compile(r"(Nuclear|Toxic|Signal|Biohazard|Hazard|Riesgo|Peligro)_?Symbol|Symbol|Circle_(Sixths|Quarters)", re.I)
TARGET_STROKE = 1.4
PULL_TO = TOL * 0.6  # colours end up this close (ΔE) to their palette tone


def lab_to_hex(L: float, a: float, b: float) -> str:
    fy = (L + 16) / 116
    fx, fz = fy + a / 500, fy - b / 200
    def inv(t: float) -> float:
        return t ** 3 if t ** 3 > 0.008856 else (t - 16 / 116) / 7.787
    x, y, z = inv(fx) * 0.95047, inv(fy), inv(fz) * 1.08883
    r = 3.2406 * x - 1.5372 * y - 0.4986 * z
    g = -0.9689 * x + 1.8758 * y + 0.0415 * z
    bl = 0.0557 * x - 0.2040 * y + 1.0570 * z
    def enc(c: float) -> int:
        c = 1.055 * c ** (1 / 2.4) - 0.055 if c > 0.0031308 else 12.92 * c
        return max(0, min(255, round(c * 255)))
    return "#{:02X}{:02X}{:02X}".format(enc(r), enc(g), enc(bl))


def _hsl_hue(hexcode: str) -> float:
    import colorsys
    r, g, b = (int(hexcode[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hls(r, g, b)[0] * 360


def _chroma(lab) -> float:
    return math.hypot(lab[1], lab[2])


def snap(hexcode: str) -> str:
    lab = _lab(hexcode)
    if hexcode == "#000000":
        return "#334155"
    # never change what a colour means: only palette tones of the same hue qualify
    cands = list(range(len(PAL)))
    if _chroma(lab) > 15:
        h0 = _hsl_hue(hexcode)
        cands = [
            k for k in cands
            if _chroma(PAL_LAB[k]) > 8 and min(abs(h0 - _hsl_hue(PAL[k])), 360 - abs(h0 - _hsl_hue(PAL[k]))) <= 15
        ]
        if not cands:
            return hexcode
    i = min(cands, key=lambda k: math.dist(lab, PAL_LAB[k]))
    d = math.dist(lab, PAL_LAB[i])
    if d <= TOL:
        return hexcode
    t = 1 - PULL_TO / d  # move along the line towards the palette tone
    new = tuple(lab[j] + (PAL_LAB[i][j] - lab[j]) * t for j in range(3))
    # keep most of the original lightness so contrast between parts survives
    new = (lab[0] + (new[0] - lab[0]) * 0.35, new[1], new[2])
    return lab_to_hex(*new)


def lighten(hexcode: str, amount: float) -> str:
    L, a, b = _lab(hexcode)
    return lab_to_hex(L + (100 - L) * amount, a * (1 - amount * 0.6), b * (1 - amount * 0.6))


def fix(path: Path) -> str:
    s = path.read_text(encoding="utf-8")
    if KEEP_AS_IS.search(path.stem):
        return s
    cat = path.parent.name
    stem = (path.parent.name[:4] + re.sub(r"[^A-Za-z0-9]", "", path.stem)).lower()

    # 1. shadows / filters
    s = re.sub(r"<filter\b.*?</filter>", "", s, flags=re.S)
    s = re.sub(r'\s+filter="url\(#[^)]+\)"', "", s)
    s = re.sub(r"filter\s*:\s*url\(#[^)]+\)\s*;?", "", s)

    # 2. colours
    def recolor(m: re.Match) -> str:
        h = expand(m.group(2))
        return m.group(1) + (snap(h) if h else m.group(2))
    s = re.sub(r'((?:fill|stroke|stop-color|flood-color)\s*=\s*")([#\w]+)', recolor, s)
    s = re.sub(r"((?:fill|stroke|stop-color)\s*:\s*)(#[0-9A-Fa-f]{3,6})\b", recolor, s)

    # 3. line weight
    m = re.search(r'<g transform="translate\([^)]*\) scale\(([\d.]+)\)"', s)
    scale = float(m.group(1)) if m else 1.0
    widths = [float(w) * scale for w in re.findall(r'stroke-width\s*[=:]\s*"?([\d.]+)', s) if float(w) > 0]
    # line-art icons (cycles, arrows, helices, rings) are drawn with the stroke itself: keep it
    shapes = re.findall(r"<(?:path|circle|ellipse|rect|polygon|polyline|line)\b[^>]*>", s)
    group_none = bool(re.search(r'<(?:svg|g)\b[^>]*\sfill="none"', s))
    def unfilled(t: str) -> bool:
        if t.startswith(("<line", "<polyline")) or 'fill="none"' in t:
            return True
        return group_none and " fill=" not in t
    line_art = bool(shapes) and sum(map(unfilled, shapes)) / len(shapes) >= 0.4
    if widths and not line_art:
        med = statistics.median(widths)
        if not STROKE_RANGE[0] <= med <= STROKE_RANGE[1]:
            k = TARGET_STROKE / med
            fmt = lambda v: f"{v:.3f}".rstrip("0").rstrip(".")
            s = re.sub(r'(stroke-width\s*=\s*")([\d.]+)', lambda q: q.group(1) + fmt(float(q.group(2)) * k), s)
            s = re.sub(r"(stroke-width\s*:\s*)([\d.]+)", lambda q: q.group(1) + fmt(float(q.group(2)) * k), s)

    # 4. soft volume for completely flat icons
    if cat not in FLAT_CATEGORIES and "Gradient" not in s:
        fills = {}
        def grad(m: re.Match) -> str:
            tag, before, color, after = m.group(1), m.group(2), m.group(3), m.group(4)
            h = expand(color)
            if not h or h in ("#FFFFFF",) or _lab(h)[0] > 94:
                return m.group(0)
            gid = fills.setdefault(h, f"as_{stem}_{len(fills)}")
            return f'<{tag}{before}fill="url(#{gid})"{after}'
        s = re.sub(r'<(path|circle|ellipse|rect|polygon)\b([^>]*?)fill="(#[0-9A-Fa-f]{3,6})"([^>]*>)', grad, s)
        if fills:
            defs = "".join(
                f'<linearGradient id="{gid}" x1="0%" y1="0%" x2="100%" y2="100%">'
                f'<stop offset="0%" stop-color="{lighten(h, 0.45)}"/><stop offset="100%" stop-color="{h}"/></linearGradient>'
                for h, gid in fills.items()
            )
            if "<defs>" in s:
                s = s.replace("<defs>", "<defs>" + defs, 1)
            else:
                s = re.sub(r"(<svg\b[^>]*>)", r"\1<defs>" + defs + "</defs>", s, count=1)
    # tidy empty defs left by filter removal
    s = re.sub(r"<defs>\s*</defs>\s*", "", s)
    return s


def main() -> int:
    args = sys.argv[1:]
    dry = "--dry" in args
    for a in [x for x in args if x != "--dry"]:
        p = Path(a)
        out = fix(p)
        if dry:
            print(out)
        else:
            p.write_text(out, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
