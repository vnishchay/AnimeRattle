#!/usr/bin/env python3
"""
AnimeRattle v4.1 CLI Asset Browser (tools/asset_browser.py)
Search 2,500+ verified reusable 3D world entities (cars, bikes, houses, forts,
palaces, clouds, sun, moon, stars, fluid waterfalls/fountains/ponds, temples,
markets, bridges, trees, furniture, animals) and get instant Rattle snippets.
"""
import argparse
import json
from pathlib import Path

REG_PATH = Path(__file__).resolve().parent.parent / "rattle_ai" / "assets_registry.json"


def main():
    ap = argparse.ArgumentParser(description="AnimeRattle v4.1 Asset Browser")
    ap.add_argument("--stats", action="store_true", help="Show total crates, builders, and category counts")
    ap.add_argument("--search", "-s", default="", help="Search by keyword (e.g. palace, car, bike, moon, fountain)")
    ap.add_argument("--category", "-c", default="", help="Filter by category (e.g. vehicles, forts_palaces, fluid_water)")
    ap.add_argument("--get", "-g", default="", help="Print full copy-paste Rattle code for an exact asset ID")
    ap.add_argument("--limit", "-n", type=int, default=20, help="Max results to show")
    args = ap.parse_args()

    data = json.loads(REG_PATH.read_text(encoding="utf-8"))
    assets = data["assets"]

    if args.stats:
        print(f"AnimeRattle v{data['version']} Asset Registry")
        print(f"  Crates:   {data['total_crates']}")
        print(f"  Builders: {data['total_builders']}")
        print(f"  Presets:  {data['total_presets']:,}")
        cats = {}
        for a in assets:
            cats[a["category"]] = cats.get(a["category"], 0) + 1
        print("\nCategories:")
        for k, v in sorted(cats.items(), key=lambda x: -x[1]):
            print(f"  {k:<22} {v:>5,}")
        return

    if args.get:
        for a in assets:
            if a["id"] == args.get:
                print(f"// Asset: {a['id']} ({a['category']})")
                print(f"use {a['crate']}::{a['fn']};")
                print(a["snippet"])
                return
        print(f"Not found: {args.get}")
        return

    q = args.search.lower().strip()
    cat = args.category.lower().strip()
    hits = []
    for a in assets:
        if cat and a["category"].lower() != cat:
            continue
        if q:
            hay = (a["id"] + " " + a["category"] + " " + a["crate"] + " " + " ".join(a["tags"])).lower()
            if not all(tok in hay for tok in q.split()):
                continue
        hits.append(a)

    print(f"Found {len(hits):,} matching assets (showing up to {args.limit}):")
    for a in hits[: args.limit]:
        print(f"  {a['id']:<44} [{a['crate']}] -> {a['snippet']}")


if __name__ == "__main__":
    main()
