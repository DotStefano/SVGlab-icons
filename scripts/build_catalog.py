#!/usr/bin/env python3
"""Validate every SVG and regenerate the catalog (index.html, README.md, docs/banner.svg).

Usage:
    python3 scripts/build_catalog.py           # validate + rewrite the catalog files
    python3 scripts/build_catalog.py --check   # validate + fail if the catalog is out of date (CI)

Adding icons: drop the .svg files into a category folder and run the script.
Titles and search tags live in docs/catalog.json; new files get a title from their
file name, which you can then edit there. A new folder becomes a new category.
"""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
META = ROOT / "docs" / "catalog.json"
INDEX = ROOT / "index.html"
README = ROOT / "README.md"
BANNER = ROOT / "docs" / "banner.svg"
SKIP_DIRS = {"docs", "scripts", ".git", ".github", "node_modules"}
TEMPLATES = "Templates"
NAME_RE = re.compile(r"^[A-Za-z0-9_]+\.svg$")
SVG_NS = "{http://www.w3.org/2000/svg}"


# ---------------------------------------------------------------- validation
def validate(path: Path, text: str, errors: list[str]) -> set[str]:
    rel = path.relative_to(ROOT).as_posix()
    if not NAME_RE.match(path.name):
        errors.append(f"{rel}: file name must use only letters, digits and _")
    try:
        root = ET.fromstring(text.encode("utf-8"))
    except ET.ParseError as e:
        errors.append(f"{rel}: not well-formed XML ({e})")
        return set()
    if root.tag != SVG_NS + "svg":
        errors.append(f"{rel}: root element is not <svg> in the SVG namespace")
    if not root.get("viewBox"):
        errors.append(f"{rel}: missing viewBox")
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag in ("script", "foreignObject", "iframe", "embed", "object"):
            errors.append(f"{rel}: forbidden element <{tag}>")
        for k, v in el.attrib.items():
            name = k.split("}")[-1]
            if name.lower().startswith("on"):
                errors.append(f"{rel}: event handler attribute {name}")
            if name == "href" and not v.startswith(("#", "data:image/")):
                errors.append(f"{rel}: external link {v[:60]}")
            if "javascript:" in v.lower():
                errors.append(f"{rel}: javascript: URL")
            if name == "paint-order":
                errors.append(f"{rel}: paint-order is not supported by many editors; draw a halo text behind instead")
        if tag == "image":
            errors.append(f"{rel}: embedded raster <image>; keep icons fully vector")
    # ids that are referenced (gradients, filters, clip paths…) must be unique repo-wide
    referenced = set(re.findall(r"url\(#([^)]+)\)", text)) | set(re.findall(r'href="#([^"]+)"', text))
    return {i for i in re.findall(r'\bid="([^"]+)"', text) if i in referenced}


# ---------------------------------------------------------------- helpers
def title_from_file(stem: str) -> str:
    return stem.replace("_", " ")


def tags_for(title: str, label: str, is_template: bool) -> list[str]:
    words = set(re.findall(r"[^\s()/·,]+", title.lower()))
    words.add(label.lower().split(" (")[0].replace("📐 ", ""))
    if is_template:
        words |= {"template", "plantilla", "diagrama"}
    return sorted(w for w in words if w)


def svg_payload(text: str) -> str:
    text = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", text)
    return text.replace("\r\n", "\n").strip()


def html_attr(s: str) -> str:
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def sort_key(p: str) -> str:
    return p.lower()


# ---------------------------------------------------------------- build
def build() -> tuple[dict[Path, str], list[str]]:
    errors: list[str] = []
    meta = json.loads(META.read_text(encoding="utf-8"))
    cats = meta["categories"]
    info = meta["icons"]

    folders = sorted(
        d.name for d in ROOT.iterdir()
        if d.is_dir() and d.name not in SKIP_DIRS and not d.name.startswith(".")
        and any(d.glob("*.svg"))
    )
    known = {c["slug"] for c in cats}
    for f in folders:
        if f not in known:
            cats.append({"slug": f, "label": f.replace("_", " "), "readme": f"🗂️ {f.replace('_', ' ')}"})
    cats = [c for c in cats if c["slug"] in folders]
    meta["categories"] = cats

    id_owner: dict[str, str] = {}
    files_by_cat: dict[str, list[Path]] = defaultdict(list)
    seen = set()
    icons = []
    for c in cats:
        files = sorted((ROOT / c["slug"]).glob("*.svg"), key=lambda p: sort_key(p.name))
        files_by_cat[c["slug"]] = files
        for p in files:
            rel = p.relative_to(ROOT).as_posix()
            seen.add(rel)
            text = p.read_text(encoding="utf-8")
            for i in validate(p, text, errors):
                if i in id_owner and id_owner[i] != rel:
                    errors.append(f"{rel}: id '{i}' is also used in {id_owner[i]} (gradients/filters would clash when inlined)")
                id_owner.setdefault(i, rel)
            is_tpl = c["slug"] == TEMPLATES
            entry = info.get(rel)
            if entry is None:
                t = title_from_file(p.stem)
                entry = info[rel] = {"title": t, "tags": tags_for(t, c["label"], is_tpl)}
            item = {
                "id": f"{c['slug']}__{p.stem}",
                "filename": p.name,
                "path": rel,
                "category": c["slug"],
                "categoryLabel": c["label"],
                "title": entry["title"],
                "tags": entry["tags"],
            }
            if is_tpl:
                item["isTemplate"] = True
            item["svg"] = svg_payload(text)
            icons.append(item)
    meta["icons"] = {k: info[k] for k in sorted(info) if k in seen}

    counts = {c["slug"]: len(files_by_cat[c["slug"]]) for c in cats}
    n_tpl = counts.get(TEMPLATES, 0)
    n_icons = sum(v for k, v in counts.items() if k != TEMPLATES)
    out: dict[Path, str] = {}

    out[META] = json.dumps(meta, ensure_ascii=False, indent=1) + "\n"

    # ---- index.html
    html = INDEX.read_text(encoding="utf-8")
    cat_json = [{"slug": c["slug"], "label": c["label"], "count": counts[c["slug"]]} for c in cats]
    html = re.sub(r"(?m)^(\s*const CATEGORIES = ).*$",
                  lambda m: m.group(1) + json.dumps(cat_json, ensure_ascii=False) + ";", html, count=1)
    html = re.sub(r"(?m)^(\s*const ICONS = ).*$",
                  lambda m: m.group(1) + json.dumps(icons, ensure_ascii=False) + ";", html, count=1)
    html = re.sub(r"\d+ iconos · \d+ templates", f"{n_icons} iconos · {n_tpl} templates", html)
    out[INDEX] = html

    # ---- README.md
    md = README.read_text(encoding="utf-8")
    md = re.sub(r"\b\d+ editable scientific SVG icons", f"{n_icons} editable scientific SVG icons", md)
    md = re.sub(r"Icons-\d+_SVG", f"Icons-{n_icons}_SVG", md)
    md = re.sub(r"Icons: \d+ SVG", f"Icons: {n_icons} SVG", md)
    md = re.sub(r"Templates-\d+_SVG", f"Templates-{n_tpl}_SVG", md)
    md = re.sub(r"Templates: \d+ SVG", f"Templates: {n_tpl} SVG", md)
    md = re.sub(r"repository-structure-\d+-svg-icons", f"repository-structure-{n_icons}-svg-icons", md)
    md = re.sub(r"Repository Structure \(\d+ SVG Icons\)", f"Repository Structure ({n_icons} SVG Icons)", md)
    md = re.sub(r"collection of \d+ editable", f"collection of {n_icons} editable", md)
    md = re.sub(r"\b\d+ ready-to-edit 16:9", f"{n_tpl} ready-to-edit 16:9", md)
    md = re.sub(r"Diagram Templates \(\d+\)", f"Diagram Templates ({n_tpl})", md)
    md = re.sub(r"diagram-templates-\d+", f"diagram-templates-{n_tpl}", md)
    md = re.sub(r"(├── Templates/\s+)\(\d+ ", lambda m: f"{m.group(1)}({n_tpl} ", md)

    def tree_line(m: re.Match) -> str:
        slug = m.group(2)
        if slug not in counts or slug == TEMPLATES:
            return m.group(0)
        return f"{m.group(1)}{slug}/{m.group(3)}({counts[slug]} icons)"
    md = re.sub(r"(├── |└── )(\w+)/(\s+)\(\d+ icons\)", tree_line, md)

    def details(m: re.Match) -> str:
        block = m.group(0)
        links = re.findall(r'<a href="([^"/]+)/', block)
        if not links:
            return block
        slug = links[0]
        if slug not in files_by_cat:
            return block
        width = re.search(r'width="(\d+)"', block).group(1)
        lines = []
        for p in files_by_cat[slug]:
            rel = p.relative_to(ROOT).as_posix()
            alt = html_attr(meta["icons"].get(rel, {}).get("title") or p.stem.replace("_", " "))
            lines.append(f'<a href="{rel}"><img src="{rel}" width="{width}" alt="{alt}" title="{alt}"></a>')
        block = re.sub(r"(<summary><b>.*?</b> )\(\d+\)", lambda s: f"{s.group(1)}({counts[slug]})", block)
        return re.sub(r"<p>\n.*?\n</p>", lambda _: "<p>\n" + "\n".join(lines) + "\n</p>", block, count=1, flags=re.S)
    md = re.sub(r"<details[^>]*>.*?</details>", details, md, flags=re.S)

    # categories that are new and have no gallery block yet
    present = set(re.findall(r'<details[^>]*>\s*<summary>.*?</summary>\s*<br>\s*<p>\s*<a href="([^"/]+)/', md, re.S))
    missing = [c for c in cats if c["slug"] not in present and c["slug"] != TEMPLATES]
    if missing and "## 🗂️ Repository Structure" in md:
        add = ""
        for c in missing:
            lines = "\n".join(
                f'<a href="{p.relative_to(ROOT).as_posix()}"><img src="{p.relative_to(ROOT).as_posix()}" width="80" alt="{html_attr(meta["icons"][p.relative_to(ROOT).as_posix()]["title"])}" title="{html_attr(meta["icons"][p.relative_to(ROOT).as_posix()]["title"])}"></a>'
                for p in files_by_cat[c["slug"]])
            add += f"<details>\n<summary><b>{c['readme']}</b> ({counts[c['slug']]})</summary>\n<br>\n<p>\n{lines}\n</p>\n</details>\n\n"
        md = md.replace("## 🗂️ Repository Structure", add + "## 🗂️ Repository Structure", 1)
    out[README] = md

    # ---- banner
    if BANNER.exists():
        b = BANNER.read_text(encoding="utf-8")
        b = re.sub(r"\b\d+ editable (scientific )?SVG icons", lambda m: f"{n_icons} editable {m.group(1) or ''}SVG icons", b)
        b = re.sub(r"\b\d+ diagram templates", f"{n_tpl} diagram templates", b)
        out[BANNER] = b

    return out, errors


def main() -> int:
    check = "--check" in sys.argv
    out, errors = build()
    for e in errors:
        print("ERROR", e)
    stale = [p for p, text in out.items() if not p.exists() or p.read_text(encoding="utf-8") != text]
    if check:
        for p in stale:
            print("OUT OF DATE", p.relative_to(ROOT), "— run: python3 scripts/build_catalog.py")
        return 1 if errors or stale else 0
    if errors:
        print(f"{len(errors)} problem(s): fix them and run again. Catalog not written.")
        return 1
    for p in stale:
        p.write_text(out[p], encoding="utf-8", newline="\n")
        print("updated", p.relative_to(ROOT))
    print("catalog OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
