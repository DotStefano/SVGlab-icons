#!/usr/bin/env python3
"""Check icons against the house style (docs/style/palette.json + STYLE.md).

Usage:
    python3 scripts/check_style.py                  # report for the whole collection
    python3 scripts/check_style.py Laboratorio/X.svg Celulas/Y.svg   # check given files (exit 1 if any fails)
    python3 scripts/check_style.py --changed REF    # check icons added/changed since a git ref (CI)
    python3 scripts/check_style.py --list           # print every non-conforming icon with its problems
"""
from __future__ import annotations

import json
import math
import re
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PALETTE = json.loads((ROOT / "docs" / "style" / "palette.json").read_text(encoding="utf-8"))
TOL = PALETTE["tolerance_deltaE"]
TEXT_OK = {"Quimica", "Graficos_y_Simbolos", "Templates"}
SKIP = {"Templates", "docs", "scripts"}
STROKE_RANGE = (0.9, 2.2)      # median outline width as seen on the 160×160 canvas
COLOR_SHARE_MIN = 0.80         # share of colour uses that must be on-palette


def _lab(hexcode: str) -> tuple[float, float, float]:
    rgb = [int(hexcode[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    rgb = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in rgb]
    x = (0.4124 * rgb[0] + 0.3576 * rgb[1] + 0.1805 * rgb[2]) / 0.95047
    y = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    z = (0.0193 * rgb[0] + 0.1192 * rgb[1] + 0.9505 * rgb[2]) / 1.08883
    f = [v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in (x, y, z)]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


PAL = [PALETTE["neutral"][k] for k in PALETTE["neutral"]] + [
    v for fam in PALETTE["families"].values() for v in fam.values()
]
PAL_LAB = [_lab(c) for c in PAL]


def nearest(hexcode: str) -> tuple[str, float]:
    lab = _lab(hexcode)
    best = min(range(len(PAL)), key=lambda i: math.dist(lab, PAL_LAB[i]))
    return PAL[best], math.dist(lab, PAL_LAB[best])


def expand(c: str) -> str | None:
    c = c.strip()
    if re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        return c.upper()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", c):
        return "#" + "".join(ch * 2 for ch in c[1:]).upper()
    named = {"white": "#FFFFFF", "black": "#000000"}
    return named.get(c.lower())


def check(path: Path) -> list[str]:
    s = path.read_text(encoding="utf-8")
    cat = path.parent.name
    problems: list[str] = []

    uses = Counter()
    for c in re.findall(r'(?:fill|stroke|stop-color|flood-color)\s*[=:]\s*"?([#\w]+)', s):
        h = expand(c)
        if h:
            uses[h] += 1
    total = sum(uses.values())
    if total:
        off = {c: n for c, n in uses.items() if nearest(c)[1] > TOL}
        share = 1 - sum(off.values()) / total
        if share < COLOR_SHARE_MIN:
            worst = sorted(off, key=lambda c: -off[c])[:3]
            problems.append(
                f"colores fuera de paleta ({round(100 * (1 - share))}% de usos): "
                + ", ".join(f"{c}→{nearest(c)[0]}" for c in worst)
            )
        if "#000000" in uses:
            problems.append("usa negro puro (#000000); el contorno debe ser el tono oscuro de su familia")

    if re.search(r"<filter\b|feDropShadow|feGaussianBlur", s):
        problems.append("usa filtros/sombras; el volumen se da con degradados, no con sombras")

    if "<text" in s and cat not in TEXT_OK:
        problems.append("contiene texto; las etiquetas van en la figura, no en el icono")

    m = re.search(r'<g transform="translate\([^)]*\) scale\(([\d.]+)\)"', s)
    scale = float(m.group(1)) if m else 1.0
    widths = [float(w) * scale for w in re.findall(r'stroke-width\s*[=:]\s*"?([\d.]+)', s)]
    widths = [w for w in widths if w > 0]
    if widths:
        med = statistics.median(widths)
        if not STROKE_RANGE[0] <= med <= STROKE_RANGE[1]:
            problems.append(f"grosor de línea {med:.2f} (debe estar entre {STROKE_RANGE[0]} y {STROKE_RANGE[1]})")

    vb = re.search(r'viewBox="([^"]+)"', s)
    if vb:
        _, _, w, h = (float(v) for v in vb.group(1).split())
        if max(w, h) != 160:
            problems.append(f"lienzo {w:g}×{h:g}; el lado mayor debe ser 160")
    return problems


def icon_files() -> list[Path]:
    return sorted(
        p for p in ROOT.glob("*/*.svg") if p.parent.name not in SKIP and not p.parent.name.startswith(".")
    )


def main() -> int:
    args = sys.argv[1:]
    if args and args[0] == "--changed":
        ref = args[1]
        out = subprocess.run(
            ["git", "diff", "--name-only", "--diff-filter=AM", ref, "--", "*.svg"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.split()
        files = [ROOT / f for f in out if Path(f).parts[0] not in SKIP and (ROOT / f).exists()]
        strict = True
    elif args and args[0] != "--list":
        files = [ROOT / a for a in args]
        strict = True
    else:
        files = icon_files()
        strict = False

    failing = {}
    for p in files:
        probs = check(p)
        if probs:
            failing[p.relative_to(ROOT).as_posix()] = probs

    if strict or "--list" in args:
        for f, probs in failing.items():
            print(f"✗ {f}")
            for pr in probs:
                print(f"    - {pr}")
    if strict:
        print(f"{len(files) - len(failing)}/{len(files)} iconos cumplen el estilo.")
        return 1 if failing else 0

    by_cat = defaultdict(lambda: [0, 0])
    reasons = Counter()
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        by_cat[p.parent.name][0] += 1
        if rel in failing:
            by_cat[p.parent.name][1] += 1
            for pr in failing[rel]:
                reasons[re.sub(r"\s[\d.]+$", "", pr.split(" (")[0].split(":")[0].split(";")[0].strip())] += 1
    print(f"Cumplen el estilo: {len(files) - len(failing)}/{len(files)}\n")
    print("Por categoría (no cumplen / total):")
    for cat, (tot, bad) in sorted(by_cat.items(), key=lambda x: -x[1][1]):
        print(f"  {cat:<26} {bad:>4} / {tot}")
    print("\nMotivos:")
    for r, n in reasons.most_common():
        if n:
            print(f"  {n:>4}  {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
