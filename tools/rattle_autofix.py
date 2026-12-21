#!/usr/bin/env python3
"""
AnimeRattle Rattle Auto-Fixer (tools/rattle_autofix.py)

Automatically rewrites common LLM Rust-isms into valid Rattle (#![dialect(Rust)])
code before invoking `bin/rattle`:
  1. Auto-inserts `#![dialect(Rust)]` at line 1 if missing.
  2. Rewrites `for <var> in <start>..<end> { ... }` and `..=` loops into
     Rattle-safe `while` loops with explicit `usize` increments.
  3. Converts bare integer literals inside float-only constructors
     (`Vec3::new`, `Color::new`, `xf_at`, `Camera::perspective`) into `f64`
     literals (`0` -> `0.0`, `-1` -> `-1.0`).
  4. Auto-injects missing `use <crate>::{...};` imports for any `lego_*`,
     `fluid_v4`, `director_v3`, `biomes_*`, `vfx_*`, or core `studio_engine`
     symbols called in the file.

Usage:
  python3 tools/rattle_autofix.py scene.rt --output /tmp/fixed.rt
  python3 tools/rattle_autofix.py scene.rt --in-place
  python3 tools/rattle_autofix.py scene.rt --check
"""
import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = REPO_ROOT / "rattle_ai" / "assets_registry.json"
LIB_DIR = REPO_ROOT / "rattle_ai" / "lib"

# Known float-only constructors and which argument indices must be f64.
# None means ALL arguments must be f64.
FLOAT_ARG_FUNCS = {
    "Vec3::new": None,
    "Color::new": None,
    "xf_at": {1, 2, 3},          # (pos: Vec3, rx: f64, ry: f64, rz: f64)
    "Camera::perspective": None, # (fov: f64, aspect: f64)
}

STUDIO_ENGINE_SYMBOLS = {
    # Types
    "Camera", "Char2D", "Color", "MeshInstance", "PBRMaterial", "PointLight", "Prefab", "PrefabInstance", "Scene", "TriMesh", "Vec3", "Xform",
    # Constants
    "WIDTH", "HEIGHT", "FRAMES",
    "TEX_MAP_UV", "TEX_MAP_TRIPLANAR",
    "SKY_SUNSET", "SKY_ALPINE_NOON", "SKY_NIGHT_AURORA", "SKY_NEON_CYBER", "SKY_STUDIO_COVE", "SKY_CUSTOM",
    "MOOD_CALM", "MOOD_ANGRY", "MOOD_SURPRISED", "MOOD_SMUG", "MOOD_HAPPY",
    "POSE_IDLE", "POSE_WALK", "POSE_WAVE", "POSE_POINT", "POSE_EXPLAIN", "POSE_CELEBRATE",
    "POSE_CROUCH_PRY", "POSE_LEAN_INSPECT", "POSE_SHOCKED_JUMP", "POSE_HANDS_ON_HIPS",
    # Free functions
    "add_box", "add_round_box", "add_sphere", "add_cylinder", "add_capsule", "add_cone",
    "pbr", "xf_at", "render_movie", "render_movie_with_overlay",
    "auto_blink", "viseme_from_text_time",
    "fmin", "fmax", "clamp01", "fract",
    "load_obj_file", "parse_obj_str", "build_canyon_cliff_mesh", "load_ppm_texture", "parse_ppm_bytes",
}


def build_symbol_map() -> dict[str, str]:
    """Return {symbol_name: crate_name} for all known library crates."""
    sym_map: dict[str, str] = {}

    # 1. Load from assets_registry.json (fast, covers all 38 lego_* crates)
    if REGISTRY_PATH.exists():
        try:
            reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
            for item in reg.get("assets", []):
                fn_name = item.get("fn")
                crate_name = item.get("crate")
                if fn_name and crate_name:
                    sym_map[fn_name] = crate_name
        except Exception:
            pass

    # 2. Scan rattle_ai/lib/*.rt for top-level (unindented) `pub fn`, `pub struct`, and `pub const` declarations
    if LIB_DIR.exists():
        pub_re = re.compile(r"^pub\s+(?:fn|struct|const)\s+([A-Za-z_][A-Za-z0-9_]*)\b", re.MULTILINE)
        for rt_file in sorted(LIB_DIR.glob("*.rt")):
            crate = rt_file.stem
            try:
                src = rt_file.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            for m in pub_re.finditer(src):
                name = m.group(1)
                if name not in sym_map and name not in STUDIO_ENGINE_SYMBOLS:
                    sym_map[name] = crate

    return sym_map


def _find_matching_brace(src: str, open_pos: int) -> int:
    """Return index of '}' matching '{' at open_pos, ignoring strings & comments."""
    n = len(src)
    depth = 0
    i = open_pos
    while i < n:
        ch = src[i]
        # Line comment
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            nl = src.find("\n", i)
            i = n if nl == -1 else nl + 1
            continue
        # Block comment
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            end = src.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        # String literal
        if ch == '"':
            i += 1
            while i < n:
                if src[i] == "\\":
                    i += 2
                    continue
                if src[i] == '"':
                    i += 1
                    break
                i += 1
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _find_matching_paren(src: str, open_pos: int) -> int:
    """Return index of ')' matching '(' at open_pos, ignoring strings & comments."""
    n = len(src)
    depth = 0
    i = open_pos
    while i < n:
        ch = src[i]
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            nl = src.find("\n", i)
            i = n if nl == -1 else nl + 1
            continue
        if ch == '"':
            i += 1
            while i < n:
                if src[i] == "\\":
                    i += 2
                    continue
                if src[i] == '"':
                    i += 1
                    break
                i += 1
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _split_top_level_args(arg_str: str) -> list[str]:
    """Split comma-separated arguments respecting nested parens/brackets/strings."""
    args: list[str] = []
    cur: list[str] = []
    depth = 0
    in_str = False
    i = 0
    while i < len(arg_str):
        ch = arg_str[i]
        if in_str:
            cur.append(ch)
            if ch == "\\" and i + 1 < len(arg_str):
                cur.append(arg_str[i + 1])
                i += 2
                continue
            if ch == '"':
                in_str = False
            i += 1
            continue
        if ch == '"':
            in_str = True
            cur.append(ch)
        elif ch in "([{":
            depth += 1
            cur.append(ch)
        elif ch in ")]}":
            depth -= 1
            cur.append(ch)
        elif ch == "," and depth == 0:
            args.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    if cur or args:
        args.append("".join(cur))
    return args


def fix_dialect_header(src: str, changes: list[str]) -> str:
    if "#![dialect(Rust)]" not in src:
        changes.append("Inserted missing `#![dialect(Rust)]` header")
        return "#![dialect(Rust)]\n" + src
    return src


def fix_for_range_loops(src: str, changes: list[str]) -> str:
    """Rewrite `for var in start..end { body }` and `..=` into `while` loops."""
    for_re = re.compile(
        r"(^[ \t]*)for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\s+([^\n{]+?)\s*(\.\.=?)\s*([^\n{]+?)\s*\{",
        re.MULTILINE,
    )
    # Process repeatedly from innermost/first match until none remain
    guard = 0
    while guard < 200:
        guard += 1
        m = for_re.search(src)
        if not m:
            break
        indent, var, start_expr, op, end_expr = m.groups()
        open_brace = m.end() - 1
        close_brace = _find_matching_brace(src, open_brace)
        if close_brace == -1:
            break

        body = src[open_brace + 1 : close_brace]
        cmp_op = "<=" if op == "..=" else "<"
        start_clean = start_expr.strip()
        end_clean = end_expr.strip()

        # Infer loop counter type: i32 if negative literal appears, else usize
        var_type = "i32" if start_clean.startswith("-") or end_clean.startswith("-") else "usize"
        inner_indent = indent + "    "

        # Safely increment before any `continue;` inside this loop body (top-level only)
        if "continue;" in body:
            body = re.sub(r"\bcontinue;", f"{{ {var} += 1; continue; }}", body)

        # Ensure trailing newline before increment
        body_stripped = body.rstrip(" \t")
        if body_stripped and not body_stripped.endswith("\n"):
            body_out = body_stripped + f"\n{inner_indent}{var} += 1;\n{indent}"
        else:
            body_out = body_stripped + f"{inner_indent}{var} += 1;\n{indent}"

        replacement = (
            f"{indent}let mut {var}: {var_type} = {start_clean};\n"
            f"{indent}while {var} {cmp_op} {end_clean} {{{body_out}}}"
        )
        src = src[: m.start()] + replacement + src[close_brace + 1 :]
        changes.append(f"Rewrote `for {var} in {start_clean}{op}{end_clean}` -> `while` loop")
    return src


def fix_float_literals_in_ctors(src: str, changes: list[str]) -> str:
    """Convert bare integer args inside known f64-only constructors to `X.0`."""
    int_lit_re = re.compile(r"^(\s*)(-?\d+)(\s*)$")
    count = 0

    for fn_name, allowed_indices in FLOAT_ARG_FUNCS.items():
        pattern = re.compile(r"\b" + re.escape(fn_name) + r"\s*\(")
        pos = 0
        while True:
            m = pattern.search(src, pos)
            if not m:
                break
            open_paren = m.end() - 1
            close_paren = _find_matching_paren(src, open_paren)
            if close_paren == -1:
                pos = m.end()
                continue
            inner = src[open_paren + 1 : close_paren]
            args = _split_top_level_args(inner)
            modified = False
            new_args = []
            for idx, arg in enumerate(args):
                if allowed_indices is None or idx in allowed_indices:
                    im = int_lit_re.match(arg)
                    if im:
                        arg = f"{im.group(1)}{im.group(2)}.0{im.group(3)}"
                        modified = True
                        count += 1
                new_args.append(arg)
            if modified:
                new_inner = ",".join(new_args)
                src = src[: open_paren + 1] + new_inner + src[close_paren:]
                pos = open_paren + 1 + len(new_inner) + 1
            else:
                pos = close_paren + 1

    if count > 0:
        changes.append(f"Converted {count} integer literal(s) to f64 in Vec3/Color/xf_at/Camera constructors")
    return src


def _extract_existing_imports(src: str) -> tuple[set[str], set[str]]:
    """Return (imported_symbols, imported_crates) already present in `use ...;` lines."""
    imported_syms: set[str] = set()
    imported_crates: set[str] = set()

    # Match multi-line or single-line `use crate_name::{...};` or `use crate_name::sym;`
    use_re = re.compile(r"^\s*use\s+([A-Za-z_][A-Za-z0-9_]*)::([^;]+);", re.MULTILINE)
    for m in use_re.finditer(src):
        crate = m.group(1)
        body = m.group(2).strip()
        imported_crates.add(crate)
        if body.startswith("{") and body.endswith("}"):
            for item in body[1:-1].split(","):
                tok = item.strip().split(" as ")[-1].strip()
                if tok:
                    imported_syms.add(tok)
        elif body == "*":
            imported_syms.add(f"{crate}::*")
        else:
            imported_syms.add(body.split(" as ")[-1].strip())
    return imported_syms, imported_crates


def _strip_comments_and_strings(src: str) -> str:
    """Remove comments and string literals so identifier scans don't false-match."""
    out = re.sub(r"//[^\n]*", "", src)
    out = re.sub(r"/\*.*?\*/", "", out, flags=re.DOTALL)
    out = re.sub(r'"(?:\\.|[^"\\])*"', '""', out)
    return out


def fix_missing_imports(src: str, changes: list[str], sym_map: dict[str, str]) -> str:
    """Auto-inject missing `use <crate>::{...};` for called library & engine symbols."""
    # Don't inject into library crates themselves if they define the symbol
    clean = _strip_comments_and_strings(src)
    defined_locally = set(re.findall(r"\b(?:fn|struct|const|enum)\s+([A-Za-z_][A-Za-z0-9_]*)\b", clean))
    imported_syms, _ = _extract_existing_imports(clean)

    # Also skip anything already called with explicit crate::path
    qualified_calls = set(re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*::([A-Za-z_][A-Za-z0-9_]*)\b", clean))

    # Find identifiers used in code (excluding use lines)
    code_no_use = re.sub(r"^\s*use\s+[^;]+;", "", clean, flags=re.MULTILINE)
    used_idents = set(re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\b", code_no_use))

    missing_by_crate: dict[str, list[str]] = {}

    for ident in sorted(used_idents):
        if ident in imported_syms or ident in defined_locally:
            continue
        # Check studio_engine first
        if ident in STUDIO_ENGINE_SYMBOLS:
            if "studio_engine::*" in imported_syms:
                continue
            if ident in qualified_calls and re.search(rf"\bstudio_engine::{re.escape(ident)}\b", code_no_use):
                continue
            # Avoid false positives on method names (`.foo()`) or associated fns (`Type::new()`)
            if ident[0].isupper() or re.search(rf"(?<!\.)(?<!::)\b{re.escape(ident)}\s*\(", code_no_use):
                missing_by_crate.setdefault("studio_engine", []).append(ident)
        elif ident in sym_map:
            crate = sym_map[ident]
            if f"{crate}::*" in imported_syms:
                continue
            if re.search(rf"\b{re.escape(crate)}::{re.escape(ident)}\b", code_no_use):
                continue
            if ident[0].isupper() or re.search(rf"(?<!\.)(?<!::)\b{re.escape(ident)}\s*\(", code_no_use):
                missing_by_crate.setdefault(crate, []).append(ident)

    if not missing_by_crate:
        return src

    import_lines = []
    for crate in sorted(missing_by_crate.keys()):
        syms = sorted(set(missing_by_crate[crate]))
        if len(syms) == 1:
            import_lines.append(f"use {crate}::{syms[0]};")
        else:
            import_lines.append(f"use {crate}::{{{', '.join(syms)}}};")
        changes.append(f"Auto-imported {', '.join(syms)} from `{crate}`")

    block = "\n".join(import_lines) + "\n"

    # Insert right after `#![dialect(Rust)]` line
    m = re.search(r"^#!\[dialect\(Rust\)\][ \t]*\r?\n", src, re.MULTILINE)
    if m:
        return src[: m.end()] + block + src[m.end() :]
    return block + src


def autofix_source(src: str, is_lib: bool = False) -> tuple[str, list[str]]:
    """Run all safe Rattle auto-fixes and return (fixed_source, list_of_changes)."""
    changes: list[str] = []
    fixed = fix_dialect_header(src, changes)
    fixed = fix_for_range_loops(fixed, changes)
    fixed = fix_float_literals_in_ctors(fixed, changes)
    if not is_lib:
        sym_map = build_symbol_map()
        fixed = fix_missing_imports(fixed, changes, sym_map)
    return fixed, changes


def main() -> int:
    parser = argparse.ArgumentParser(description="Auto-fix common Rust-isms in Rattle (.rt) files")
    parser.add_argument("input", type=Path, help="Input .rt file")
    parser.add_argument("-o", "--output", type=Path, help="Write fixed source to this path")
    parser.add_argument("-i", "--in-place", action="store_true", help="Modify input file in place")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if changes would be made")
    parser.add_argument("--lib", action="store_true", help="Treat file as a library crate (skip auto-imports)")
    parser.add_argument("-q", "--quiet", action="store_true", help="Suppress change summary")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"error: file not found: {args.input}", file=sys.stderr)
        return 2

    src = args.input.read_text(encoding="utf-8")
    fixed, changes = autofix_source(src, is_lib=args.lib)

    if args.check:
        if changes:
            if not args.quiet:
                print(f"[autofix] {args.input}: {len(changes)} fix(es) needed:", file=sys.stderr)
                for c in changes:
                    print(f"  - {c}", file=sys.stderr)
            return 1
        return 0

    if args.in_place:
        if changes:
            args.input.write_text(fixed, encoding="utf-8")
    elif args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(fixed, encoding="utf-8")
    else:
        sys.stdout.write(fixed)

    if not args.quiet and changes:
        print(f"[autofix] applied {len(changes)} fix(es) to {args.input}:", file=sys.stderr)
        for c in changes:
            print(f"  - {c}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
