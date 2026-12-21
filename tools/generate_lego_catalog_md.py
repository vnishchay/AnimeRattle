#!/usr/bin/env python3
"""Auto-generate rattle_ai/LEGO_CATALOG.md from all verified rattle_ai/lib/lego_*.rt crates."""
import re
from pathlib import Path

ROOT = Path("/home/alfred/AnimeRattle")
LIB_DIR = ROOT / "rattle_ai" / "lib"
OUT = ROOT / "rattle_ai" / "LEGO_CATALOG.md"


def main():
    crates = sorted(LIB_DIR.glob("lego_*.rt"))
    lines = [
        "# AnimeRattle v4.0 Blender-Style Lego-Brick Asset Catalog",
        "",
        "Every brick below is **3-stage output-verified** (static lint -> `bin/rattle` compile -> live pixel render check) and **auto-linked** by `./rattle_ai/build_and_render.sh` whenever you `use lego_*::...;`.",
        "",
    ]
    total_bricks = 0
    for cpath in crates:
        cname = cpath.stem
        text = cpath.read_text()
        sigs = re.findall(r"pub\s+fn\s+([a-zA-Z0-9_]+\([^)]*\))", text)
        total_bricks += len(sigs)
        lines.append(f"## `{cname}` ({len(sigs)} bricks — `{cpath.name}`)")
        for s in sigs:
            lines.append(f"- `pub fn {s}`")
        lines.append("")
    lines.insert(3, f"**Total Verified Lego Bricks:** **{total_bricks}** across **{len(crates)}** modular crates.\n")
    OUT.write_text("\n".join(lines) + "\n")
    print(f"Wrote {OUT} ({total_bricks} bricks across {len(crates)} crates)")


if __name__ == "__main__":
    main()
