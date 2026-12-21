"""Validate the literal dependencies that the native loader otherwise silently skips."""

import hashlib
import math
import re
import struct
from pathlib import Path

CALL = re.compile(
    r'\b(load_obj_file|load_obj_mtl|register_obj_mtl|load_texture|place_detailed_obj)\s*\(\s*(?:&mut\s+\w+\s*,\s*)?"([^"]+)"'
)
_INT_RE = re.compile(r"^[+-]?[0-9]+$")


def texture(path):
    with path.open("rb") as stream:
        header = stream.read(12)
    if header.startswith(b"ARX1") and len(header) == 12:
        w, h = struct.unpack("<II", header[4:])
        if w and h and path.stat().st_size == 12 + 4 * w * h:
            return
    if header.startswith(b"P6"):
        from PIL import Image

        with Image.open(path) as im:
            im.load()
        return
    raise ValueError(f"{path}: expected a complete ARX1 or binary PPM texture")


def _iter_lines(path):
    with path.open(encoding="utf-8", errors="replace") as stream:
        for lineno, raw in enumerate(stream, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            yield lineno, parts[0], parts[1] if len(parts) == 2 else ""


def _parse_floats(path, lineno, kind, value, minimum):
    tokens = value.split("#", 1)[0].split()
    if len(tokens) < minimum:
        raise ValueError(
            f"{path}:{lineno}: malformed {kind} "
            f"(expected at least {minimum} values, got {len(tokens)})"
        )
    for token in tokens:
        if "_" in token:
            raise ValueError(f"{path}:{lineno}: malformed {kind} value {token!r}")
        try:
            num = float(token)
        except ValueError:
            raise ValueError(
                f"{path}:{lineno}: malformed {kind} value {token!r}"
            ) from None
        if not math.isfinite(num):
            raise ValueError(f"{path}:{lineno}: non-finite {kind} value {token!r}")


def _resolve_index(path, lineno, kind, token, count):
    if not _INT_RE.match(token):
        raise ValueError(f"{path}:{lineno}: malformed {kind} index {token!r}")
    raw = int(token)
    if raw == 0:
        raise ValueError(
            f"{path}:{lineno}: {kind} index 0 is invalid (OBJ indices are 1-based)"
        )
    idx = raw - 1 if raw > 0 else count + raw
    if idx < 0 or idx >= count:
        raise ValueError(
            f"{path}:{lineno}: {kind} index {raw} out of range (defined {kind}: {count})"
        )
    return idx


def _parse_face(path, lineno, value, v_count, vt_count, vn_count):
    tokens = value.split("#", 1)[0].split()
    if len(tokens) < 3:
        raise ValueError(
            f"{path}:{lineno}: face has fewer than 3 vertices (got {len(tokens)})"
        )
    has_all_uv = True
    for token in tokens:
        parts = token.split("/")
        if len(parts) > 3 or not parts[0] or not parts[-1]:
            raise ValueError(f"{path}:{lineno}: malformed face vertex {token!r}")
        _resolve_index(path, lineno, "v", parts[0], v_count)
        if len(parts) >= 2 and parts[1]:
            _resolve_index(path, lineno, "vt", parts[1], vt_count)
        else:
            has_all_uv = False
        if len(parts) == 3 and parts[2]:
            _resolve_index(path, lineno, "vn", parts[2], vn_count)
    return has_all_uv


def inspect_assets(source):
    files, notices, objects = set(), [], []
    calls = set(CALL.findall(re.sub(r"(?m)^\s*//.*$", "", source)))
    # Procedural helpers can declare dependencies not visible at their call site.
    for value in re.findall(r"(?m)^\s*//\s*@asset\s+(.+?)\s*$", source):
        calls.add(
            (
                "load_obj_mtl" if value.lower().endswith(".obj") else "load_texture",
                value,
            )
        )
    for fn, literal in sorted(calls):
        path = Path(literal).resolve()
        files.add(path)
        if fn == "load_texture":
            texture(path)
            continue
        used, defined, maps = set(), set(), set()
        faces = uv = 0
        v_count = vt_count = vn_count = 0
        for lineno, key, value in _iter_lines(path):
            if key == "v":
                _parse_floats(path, lineno, "v", value, 3)
                v_count += 1
            elif key == "vt":
                _parse_floats(path, lineno, "vt", value, 2)
                vt_count += 1
            elif key == "vn":
                _parse_floats(path, lineno, "vn", value, 3)
                vn_count += 1
            elif key == "f":
                has_all_uv = _parse_face(
                    path, lineno, value, v_count, vt_count, vn_count
                )
                faces += 1
                uv += int(has_all_uv)
            elif key == "usemtl":
                if not value:
                    raise ValueError(
                        f"{path}:{lineno}: malformed usemtl (missing material name)"
                    )
                used.add(value)
                if fn != "load_obj_file" and value not in defined:
                    raise ValueError(f"{path}:{lineno}: undefined materials: {value!r}")
            elif key == "mtllib" and fn != "load_obj_file":
                if not value:
                    raise ValueError(
                        f"{path}:{lineno}: malformed mtllib (missing path)"
                    )
                mtl = path.parent / value
                files.add(mtl)
                for mtl_lineno, k, val in _iter_lines(mtl):
                    if k == "newmtl":
                        if not val:
                            raise ValueError(
                                f"{mtl}:{mtl_lineno}: malformed newmtl (missing material name)"
                            )
                        defined.add(val)
                    elif k == "map_Kd":
                        if not val:
                            raise ValueError(
                                f"{mtl}:{mtl_lineno}: malformed map_Kd (missing texture path)"
                            )
                        image = mtl.parent / val
                        try:
                            texture(image)
                        except (OSError, ValueError) as exc:
                            raise ValueError(
                                f"{mtl}:{mtl_lineno}: map_Kd {val}: {exc}"
                            ) from exc
                        maps.add(image)
                        files.add(image)
        if not faces:
            raise ValueError(f"{path}: OBJ has no faces")
        if fn == "load_obj_file":
            notices.append(
                f"{path.name}: single-material override discards OBJ surface assignments"
            )
        elif not used:
            notices.append(f"{path.name}: no face material assignments")
        if maps and uv < faces:
            notices.append(f"{path.name}: {faces - uv} faces lack texture coordinates")
        objects.append(
            {
                "file": literal,
                "faces": faces,
                "materials": len(used & defined),
                "maps": len(maps),
            }
        )
    if not objects:
        notices.append(
            "No literal hero mesh found. Review procedural geometry and surface relief."
        )
    return files, objects, notices


def fingerprint(files, settings):
    digest = hashlib.sha256(repr(settings).encode())
    for path in sorted(files):
        digest.update(str(path).encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()
