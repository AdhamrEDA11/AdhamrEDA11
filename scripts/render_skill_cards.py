#!/usr/bin/env python3
"""Rewrite the Skills Gap card numbers from the published run manifest.

The numbers on the card come from one published file in the Skills Gap
repository, `data/history/run_manifest.json`, which the daily run writes and the
site reads. This script fetches that file from the main branch, redraws the two
badge SVGs and rewrites the card's alt text.

It is deliberately quiet and harmless: if the file cannot be read, or a value
is missing, it prints a warning and exits 0 without touching anything. If the
numbers are already current it changes nothing, so the workflow makes no commit.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.request

SOURCE_URL = os.environ.get(
    "SOURCE_URL",
    "https://raw.githubusercontent.com/AdhamrEDA11/skills-gap-courses-vs-jobs/main/data/history/run_manifest.json",
)
TIMEOUT = 30
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "README.md")
SVG_LIGHT = os.path.join(ROOT, "assets", "s-skills-gap.svg")
SVG_DARK = os.path.join(ROOT, "assets", "s-skills-gap-dark.svg")

FONT = "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"

THEMES = {
    "light": {
        "bg": "#f6f8fa",
        "border": "#d0d7de",
        "fg": "#1f2328",
        "muted": "#6e7781",
        "sep": "#d0d7de",
    },
    "dark": {
        "bg": "#161b22",
        "border": "#3d444d",
        "fg": "#e6edf3",
        "muted": "#9198a1",
        "sep": "#30363d",
    },
}

# Arial/Helvetica advance widths, in 1/1000 em. Enough to lay the badge out.
EM = {
    " ": 278, ",": 278, ".": 278, "/": 278, ":": 278, "-": 333,
    "0": 556, "1": 556, "2": 556, "3": 556, "4": 556,
    "5": 556, "6": 556, "7": 556, "8": 556, "9": 556,
    "a": 556, "b": 556, "c": 500, "d": 556, "e": 556, "f": 278, "g": 556,
    "h": 556, "i": 222, "j": 222, "k": 500, "l": 222, "m": 833, "n": 556,
    "o": 556, "p": 556, "q": 556, "r": 333, "s": 500, "t": 278, "u": 556,
    "v": 500, "w": 722, "x": 500, "y": 500, "z": 500,
    "A": 667, "B": 667, "C": 722, "D": 722, "E": 667, "F": 611, "G": 778,
    "H": 722, "I": 278, "J": 500, "K": 667, "L": 556, "M": 833, "N": 722,
    "O": 778, "P": 667, "Q": 778, "R": 722, "S": 667, "T": 611, "U": 722,
    "V": 667, "W": 944, "X": 667, "Y": 667, "Z": 611,
}


def text_width(text: str, size: float, bold: bool = False) -> float:
    units = sum(EM.get(ch, 556) for ch in text)
    width = units / 1000.0 * size
    return width * 1.06 if bold else width


def badge(values, alt, theme):
    """values: list of (value, label). Returns the SVG source."""
    segs = []
    for value, label in values:
        w = max(text_width(value, 13.5, bold=True), text_width(label, 10.5)) + 18
        segs.append((value, label, w))

    x = 14.0
    parts = []
    for i, (value, label, w) in enumerate(segs):
        parts.append(
            f'<text x="{x:.1f}" y="17.5" font-family="{FONT}" font-size="13.5" '
            f'font-weight="600" fill="{theme["fg"]}">{value}</text>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="30.5" font-family="{FONT}" font-size="10.5" '
            f'fill="{theme["muted"]}">{label}</text>'
        )
        x += w
        if i < len(segs) - 1:
            parts.append(
                f'<line x1="{x + 7.5:.1f}" y1="8" x2="{x + 7.5:.1f}" y2="30" '
                f'stroke="{theme["sep"]}"/>'
            )
            x += 15

    width = round(x + 14)
    body = "\n".join(parts)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="38" '
        f'viewBox="0 0 {width} 38" role="img" aria-label="{alt}">\n'
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="37" rx="6" '
        f'fill="{theme["bg"]}" stroke="{theme["border"]}"/>\n'
        f"{body}\n</svg>\n"
    )


def fetch(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "profile-card-updater"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def number(data: dict, key: str):
    value = data.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{key} is not a number: {value!r}")
    return int(value)


def write_if_changed(path: str, text: str) -> bool:
    current = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as handle:
            current = handle.read()
    if current == text:
        return False
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(f"wrote {os.path.relpath(path, ROOT)}")
    return True


def main() -> int:
    try:
        data = fetch(SOURCE_URL)
        postings = number(data, "postings")
        courses = number(data, "courses")
        skills = number(data, "skills_tracked")
        families = number(data, "families_named")
    except Exception as error:  # noqa: BLE001 - a bad fetch must never fail the run
        print(f"WARNING: could not read the published numbers from {SOURCE_URL}: {error}")
        print("WARNING: leaving the profile as it is.")
        return 0

    short = str(data.get("run_label_short") or "").strip()
    long = str(data.get("run_label_long") or "").strip()
    if not short or not long:
        print("WARNING: the manifest carries no run date label; leaving the profile as it is.")
        return 0

    postings_text = f"{postings:,}"
    courses_text = f"{courses:,}"
    skills_text = f"{skills:,}"
    families_text = f"{families:,}"

    alt = (
        f"{postings_text} job postings as of {long}, {courses_text} course items, "
        f"{skills_text} skills tracked, {families_text} role families"
    )
    values = [
        (postings_text, f"job postings, {short}"),
        (courses_text, "course items"),
        (skills_text, "skills tracked"),
        (families_text, "role families"),
    ]

    changed = False
    changed |= write_if_changed(SVG_LIGHT, badge(values, alt, THEMES["light"]))
    changed |= write_if_changed(SVG_DARK, badge(values, alt, THEMES["dark"]))

    with open(README, encoding="utf-8") as handle:
        readme = handle.read()

    def fix_alt(match: re.Match) -> str:
        return f'{match.group(1)}alt="{alt}"'

    new_readme, count = re.subn(
        r'(<img src="assets/s-skills-gap(?:-dark)?\.svg"[^>]*?)alt="[^"]*"',
        fix_alt,
        readme,
    )
    if count == 0:
        print("WARNING: found no Skills Gap badge in README.md; the SVGs were still redrawn.")
    else:
        changed |= write_if_changed(README, new_readme)

    print(f"numbers: {postings_text} postings, {courses_text} course items, "
          f"{skills_text} skills, {families_text} role families ({short})")
    print("changed" if changed else "no change")
    return 0


if __name__ == "__main__":
    sys.exit(main())
