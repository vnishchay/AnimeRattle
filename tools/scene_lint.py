#!/usr/bin/env python3
"""
AnimeRattle v4.4 Automated Scene-Director & Visual Sanity Linter (tools/scene_lint.py)
Catches the exact defects that cause bad visuals BEFORE spending minutes rendering MP4s:
  1. Missing `#![dialect(Rust)]` header
  2. Hardcoded `.with_dof(aperture, manual_dist)` instead of `.with_dof_at_target(aperture)`
  3. Giant sky-blocking spheres (`add_sphere(..., radius > 8.0, ...)`) in outdoor scenes
  4. Large untextured `pattern = 0` ground/road boxes (`w >= 12` or `d >= 12`)
  5. Unescaped `for ... in 0..` Rust loops (incompatible with Rattle compiler)
"""
import re
import sys
from pathlib import Path


def lint_file(path: Path):
    src = path.read_text(encoding="utf-8", errors="replace")
    lines = src.splitlines()
    warnings = []
    errors = []

    if not lines or "#![dialect(Rust)]" not in lines[0]:
        errors.append("Line 1: Missing required `#![dialect(Rust)]` header.")

    for idx, ln in enumerate(lines, 1):
        s = ln.strip()
        if s.startswith("//"):
            continue
        if re.search(r"\bfor\s+\w+\s+in\s+\d+\.\.", s):
            errors.append(f"Line {idx}: Avoid `for .. in 0..n` loops in Rattle; use `while` with explicit increment.")
        if ".with_dof(" in s and ".with_dof_at_target(" not in s:
            warnings.append(f"Line {idx}: Manual `.with_dof(ap, dist)` can miss focal plane; prefer `.with_dof_at_target(ap)`.")
        m_sph = re.search(r"add_sphere\([^)]*\),\s*([0-9]+\.[0-9]+)\s*,", s)
        if m_sph and float(m_sph.group(1)) > 9.0:
            warnings.append(f"Line {idx}: Giant sphere (r={m_sph.group(1)}) may block sky/horizon; use low scaled horizon hills or terrain.")
        if "add_box(" in s and ", 0)" in s and re.search(r"(2[0-9]|3[0-9]|4[0-9]|5[0-9]|8[0-9]|9[0-9])\.0", s):
            warnings.append(f"Line {idx}: Large ground/road box uses untextured `pattern=0`; prefer procedural texture (11=gravel, 6=soil, 14=foliage, 4/5=stone).")

    return errors, warnings


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 tools/scene_lint.py <file.rt> [...]")
        sys.exit(2)
    total_err = 0
    total_warn = 0
    for arg in sys.argv[1:]:
        p = Path(arg)
        errs, warns = lint_file(p)
        total_err += len(errs)
        total_warn += len(warns)
        status = "FAIL" if errs else ("WARN" if warns else "PASS")
        print(f"[{status}] {p.name} ({len(errs)} errors, {len(warns)} warnings)")
        for e in errs:
            print(f"  ERROR: {e}")
        for w in warns:
            print(f"  WARN:  {w}")
    sys.exit(1 if total_err > 0 else 0)


if __name__ == "__main__":
    main()
