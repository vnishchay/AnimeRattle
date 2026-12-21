#!/usr/bin/env python3
"""Static geometry, lighting & Rattle hygiene linter for AnimeRattle v3.0 modules."""
import re
import sys
from pathlib import Path


def lint_file(path: Path, is_lib: bool = True):
    text = path.read_text()
    issues = []
    if is_lib and "#![dialect(Rust)]" not in text:
        issues.append("ERROR: missing `#![dialect(Rust)]`")
    if is_lib and re.search(r"\bfn\s+main\s*\(", text):
        issues.append("ERROR: library defines `fn main()`")
    for m in re.finditer(r"add_sphere\([^;]*Vec3::zero\(\)", text):
        line = text[:m.start()].count("\n") + 1
        issues.append(f"ERROR:{line}: zero-scale sphere (`Vec3::zero()` in `add_sphere`)")
    for m in re.finditer(r"with_pattern\(\s*(\d+)\s*\)", text):
        pat = int(m.group(1))
        if pat > 5:
            line = text[:m.start()].count("\n") + 1
            issues.append(f"ERROR:{line}: invalid pattern id {pat} (must be 0..=5)")
    for m in re.finditer(r"sun\.direction\s*=\s*Vec3::new\([^,]+,\s*(-\d+(?:\.\d+)?)", text):
        line = text[:m.start()].count("\n") + 1
        issues.append(f"ERROR:{line}: sun.direction.y is negative ({m.group(1)}) -> sun underground")
    if is_lib:
        for m in re.finditer(r"scene\.(sun|rim|ambient_sky|ambient_ground)\s*=", text):
            line = text[:m.start()].count("\n") + 1
            issues.append(f"WARN:{line}: library mutates global `scene.{m.group(1)}`")
    return issues


def main():
    paths = [Path(p) for p in sys.argv[1:]]
    if not paths:
        paths = sorted(Path("/home/alfred/AnimeRattle/rattle_ai/lib").glob("*.rt"))
    fail = 0
    for p in paths:
        issues = lint_file(p, is_lib=("lib" in p.parts))
        errs = [i for i in issues if i.startswith("ERROR")]
        status = "PASS" if not errs else "FAIL"
        print(f"[{status}] {p} ({len(issues)} notices)")
        for i in issues:
            print(f"  {i}")
        if errs:
            fail += 1
    raise SystemExit(1 if fail else 0)


if __name__ == "__main__":
    main()
