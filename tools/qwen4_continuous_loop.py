#!/usr/bin/env python3
"""Continuous 8-Worker Qwen4 Overnight Lego-Brick Refill & Verification Loop.

Runs inside `cmux` workspace `qwen4-engine` all night:
- Checks all 10 Lego-Brick crates in `rattle_ai/lib/lego_*.rt`
- Identifies any missing bricks from the 80-brick master catalog
- Dispatches 8 parallel Qwen4 workers with 3-stage verification (lint -> compile -> 48x48 render)
- Safely merges verified bricks into existing crates (preserving all previously verified bricks!)
- Repeats until 100% complete, keeping Qwen4 actively utilized all night.
"""
import concurrent.futures
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/alfred/AnimeRattle")
LIB_DIR = ROOT / "rattle_ai" / "lib"
LOG_STATUS = ROOT / "factory" / "continuous_loop_status.json"

# Import task lists & helpers from our two verified factory modules
sys.path.insert(0, str(ROOT / "tools"))
import qwen4_lego_factory as f1
import qwen4_lego_overnight as f2
import qwen4_overnight_daemon as f3

ALL_BRICKS = list(f1.LEGO_TASKS) + list(f2.TASKS) + list(f3.BRICKS)


def existing_fns(crate_path: Path):
    if not crate_path.exists():
        return set()
    text = crate_path.read_text()
    return set(re.findall(r"\bpub\s+fn\s+([a-zA-Z0-9_]+)\s*\(", text))


def merge_brick_into_crate(crate: str, fn_name: str, code: str) -> bool:
    crate_path = LIB_DIR / f"{crate}.rt"
    if crate_path.exists():
        cur = crate_path.read_text()
        if f"pub fn {fn_name}(" in cur:
            return True
        candidate = cur.rstrip() + "\n\n" + code.strip() + "\n"
    else:
        candidate = f1.HEADER + "\n\n" + code.strip() + "\n"
    ok, stage, diag = f1.compile_and_render_test(f"chk_{crate}", candidate, None)
    if ok:
        crate_path.write_text(candidate)
        return True
    print(f"[MERGE FAIL] {crate}::{fn_name} ({stage}): {diag[:200]}", flush=True)
    return False


def main():
    round_num = 0
    while True:
        round_num += 1
        missing = []
        present_count = 0
        for crate, fn_name, call_expr, prompt in ALL_BRICKS:
            fns = existing_fns(LIB_DIR / f"{crate}.rt")
            if fn_name in fns:
                present_count += 1
            else:
                missing.append((crate, fn_name, call_expr, prompt))

        ts = datetime.now(timezone.utc).isoformat()
        print(f"\n=== CONTINUOUS LOOP ROUND {round_num} ({ts}) | Verified: {present_count}/{len(ALL_BRICKS)} | Missing: {len(missing)} ===", flush=True)
        LOG_STATUS.write_text(json.dumps({
            "round": round_num,
            "timestamp": ts,
            "verified": present_count,
            "total": len(ALL_BRICKS),
            "missing": [f"{c}::{fn}" for c, fn, _, _ in missing],
        }, indent=2) + "\n")

        if not missing:
            print("=== ALL 80/80 LEGO BRICKS VERIFIED! Sleeping 300s before re-check ===", flush=True)
            time.sleep(300)
            continue

        batch = missing[:16]  # 16 bricks per round across 8 parallel workers
        added = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            futs = [ex.submit(f1.run_brick, c, fn, ce, p) for (c, fn, ce, p) in batch]
            for fut in concurrent.futures.as_completed(futs):
                c, fn, code, info = fut.result()
                if code and merge_brick_into_crate(c, fn, code):
                    added += 1
                    print(f"[MERGED] {c}::{fn} -> rattle_ai/lib/{c}.rt", flush=True)
        print(f"=== ROUND {round_num} DONE: +{added} new bricks merged ===", flush=True)
        time.sleep(15)


if __name__ == "__main__":
    main()
