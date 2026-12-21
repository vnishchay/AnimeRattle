#!/usr/bin/env python3
"""
AnimeRattle External 3D Asset Importer (tools/import_asset.py)

Zero-dependency pure-Python converter that imports external 3D models
(.stl binary/ASCII, .glb glTF 2.0 binary, or .obj), normalizes scale,
centers XZ at origin, rests min-Y on y=0.0, and writes a clean triangulated
`.obj` mesh ready for `studio_engine::load_obj_file` and `tools/scene_compiler.py`.

Usage:
  python3 tools/import_asset.py model.stl -o assets/obj/my_prop.obj --height 2.0
  python3 tools/import_asset.py model.glb -o assets/obj/my_hero.obj --height 1.8
"""
import argparse
import json
import struct
import sys
from pathlib import Path


def parse_stl(path: Path) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    data = path.read_bytes()
    # Detect binary STL: 80-byte header + 4-byte uint32 count + 50 bytes per tri
    if len(data) >= 84:
        tri_count = struct.unpack_from("<I", data, 80)[0]
        if 84 + tri_count * 50 == len(data):
            verts: list[tuple[float, float, float]] = []
            faces: list[tuple[int, int, int]] = []
            vmap: dict[tuple[float, float, float], int] = {}
            offset = 84
            for _ in range(tri_count):
                # skip 12-byte normal
                v0 = struct.unpack_from("<3f", data, offset + 12)
                v1 = struct.unpack_from("<3f", data, offset + 24)
                v2 = struct.unpack_from("<3f", data, offset + 36)
                offset += 50
                idxs = []
                for v in (v0, v1, v2):
                    key = (round(v[0], 6), round(v[1], 6), round(v[2], 6))
                    if key not in vmap:
                        vmap[key] = len(verts)
                        verts.append(key)
                    idxs.append(vmap[key])
                faces.append((idxs[0], idxs[1], idxs[2]))
            return verts, faces

    # Fallback: ASCII STL
    text = data.decode("utf-8", errors="ignore")
    verts = []
    faces = []
    vmap = {}
    cur: list[int] = []
    for line in text.splitlines():
        parts = line.strip().split()
        if len(parts) == 4 and parts[0].lower() == "vertex":
            key = (round(float(parts[1]), 6), round(float(parts[2]), 6), round(float(parts[3]), 6))
            if key not in vmap:
                vmap[key] = len(verts)
                verts.append(key)
            cur.append(vmap[key])
            if len(cur) == 3:
                faces.append((cur[0], cur[1], cur[2]))
                cur = []
    return verts, faces


def parse_glb(path: Path) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    """Minimal pure-Python glTF 2.0 binary (.glb) mesh extractor."""
    data = path.read_bytes()
    if len(data) < 12 or data[:4] != b"glTF":
        raise ValueError(f"Not a valid GLB file: {path}")
    _magic, version, _total_len = struct.unpack_from("<4sII", data, 0)
    if version != 2:
        raise ValueError(f"Unsupported GLB version: {version}")

    offset = 12
    gltf_json = None
    bin_chunk = b""
    while offset + 8 <= len(data):
        chunk_len, chunk_type = struct.unpack_from("<I4s", data, offset)
        chunk_data = data[offset + 8 : offset + 8 + chunk_len]
        offset += 8 + chunk_len
        if chunk_type == b"JSON":
            gltf_json = json.loads(chunk_data.decode("utf-8"))
        elif chunk_type == b"BIN\x00":
            bin_chunk = chunk_data

    if not gltf_json:
        raise ValueError("GLB missing JSON chunk")

    accessors = gltf_json.get("accessors", [])
    buffer_views = gltf_json.get("bufferViews", [])

    def read_accessor(acc_idx: int) -> list:
        acc = accessors[acc_idx]
        bv = buffer_views[acc["bufferView"]]
        byte_off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        count = acc["count"]
        comp_type = acc["componentType"]
        acc_type = acc["type"]
        fmt_map = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
        ncomp_map = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
        fmt = fmt_map[comp_type]
        ncomp = ncomp_map[acc_type]
        elem_size = struct.calcsize(f"<{ncomp}{fmt}")
        stride = bv.get("byteStride", elem_size)
        out = []
        for i in range(count):
            vals = struct.unpack_from(f"<{ncomp}{fmt}", bin_chunk, byte_off + i * stride)
            out.append(vals[0] if ncomp == 1 else vals)
        return out

    all_verts: list[tuple[float, float, float]] = []
    all_faces: list[tuple[int, int, int]] = []

    for mesh in gltf_json.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos_acc = prim.get("attributes", {}).get("POSITION")
            if pos_acc is None:
                continue
            base = len(all_verts)
            positions = read_accessor(pos_acc)
            for p in positions:
                all_verts.append((float(p[0]), float(p[1]), float(p[2])))
            if "indices" in prim:
                idxs = read_accessor(prim["indices"])
                for i in range(0, len(idxs) - 2, 3):
                    all_faces.append((base + int(idxs[i]), base + int(idxs[i + 1]), base + int(idxs[i + 2])))
            else:
                for i in range(0, len(positions) - 2, 3):
                    all_faces.append((base + i, base + i + 1, base + i + 2))

    return all_verts, all_faces


def parse_obj(path: Path) -> tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]:
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        if parts[0] == "v" and len(parts) >= 4:
            verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
        elif parts[0] == "f" and len(parts) >= 4:
            idxs = [int(tok.split("/")[0]) - 1 for tok in parts[1:]]
            for i in range(1, len(idxs) - 1):
                faces.append((idxs[0], idxs[i], idxs[i + 1]))
    return verts, faces


def normalize_mesh(
    verts: list[tuple[float, float, float]],
    target_height: float | None = 1.5,
    z_up_to_y_up: bool = False,
) -> list[tuple[float, float, float]]:
    if not verts:
        raise ValueError("Mesh contains zero vertices")
    if z_up_to_y_up:
        verts = [(x, z, -y) for (x, y, z) in verts]

    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    cx = 0.5 * (min(xs) + max(xs))
    cz = 0.5 * (min(zs) + max(zs))
    min_y = min(ys)
    height = max(ys) - min_y
    scale = (target_height / height) if (target_height and height > 1e-6) else 1.0

    return [((x - cx) * scale, (y - min_y) * scale, (z - cz) * scale) for (x, y, z) in verts]


def write_obj(
    out_path: Path,
    verts: list[tuple[float, float, float]],
    faces: list[tuple[int, int, int]],
    name: str,
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# Imported by AnimeRattle tools/import_asset.py ({len(verts)} verts, {len(faces)} tris)", f"o {name}"]
    for x, y, z in verts:
        lines.append(f"v {x:.6f} {y:.6f} {z:.6f}")
    for a, b, c in faces:
        lines.append(f"f {a + 1} {b + 1} {c + 1}")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Import external .stl / .glb / .obj into normalized AnimeRattle .obj")
    parser.add_argument("input", type=Path, help="Input .stl, .glb, or .obj file")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output .obj path (e.g. assets/obj/prop.obj)")
    parser.add_argument("--height", type=float, default=1.5, help="Normalize mesh height in world units (0 = keep raw scale)")
    parser.add_argument("--z-up", action="store_true", help="Convert Z-up coordinates (common in STL/CAD) to Y-up")
    args = parser.parse_args()

    ext = args.input.suffix.lower()
    if ext == ".stl":
        verts, faces = parse_stl(args.input)
    elif ext == ".glb":
        verts, faces = parse_glb(args.input)
    elif ext == ".obj":
        verts, faces = parse_obj(args.input)
    else:
        print(f"error: unsupported extension `{ext}` (supported: .stl, .glb, .obj)", file=sys.stderr)
        return 2

    norm_verts = normalize_mesh(verts, target_height=(args.height if args.height > 0 else None), z_up_to_y_up=args.z_up)
    write_obj(args.output, norm_verts, faces, name=args.output.stem)
    print(f"[import_asset] {args.input} -> {args.output} ({len(norm_verts)} verts, {len(faces)} tris)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
