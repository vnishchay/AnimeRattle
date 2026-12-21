#!/usr/bin/env python3
"""
AnimeRattle Zero-Syntax-Error Scene Compiler v2 (tools/scene_compiler.py)

Compiles a declarative JSON scene manifest into a 100%-valid pure-Rattle (`.rt`)
film file backed by:
  - All 2,992 presets in `rattle_ai/assets_registry.json` (with animated pos/yaw + easing)
  - 6 procedural biomes (`biomes_clean`)
  - 10 animated VFX layers (`vfx_clean`)
  - 3D SPH metaball liquid (`FluidSPH`) & 2D shallow-water waves (`FluidGrid`) via `fluid_v4`
  - Custom `.OBJ` triangle meshes (`load_obj_file`)
  - Articulated 2D-in-3D `Char2D` hosts with pose blending, gaze, brow, torso_tilt &
    optional compile-time `words.json` frame-accurate lip-sync
  - Camera easing (`linear`, `ease_in`, `ease_out`, `ease_in_out`, `smoothstep`),
    `orbit` arcs, and `handheld` organic camera sway

Usage:
  python3 tools/scene_compiler.py --schema
  python3 tools/scene_compiler.py my_scene.json -o my_scene.rt
  python3 tools/scene_compiler.py my_scene.json -o my_scene.rt \
      --render /tmp/shot.png --render-args "540 960 24 --still 12 --spp 2 --no-scale"
"""
import argparse
import difflib
import hashlib
import json
import math
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = REPO_ROOT / "rattle_ai" / "assets_registry.json"
BUILD_RENDER_SH = REPO_ROOT / "rattle_ai" / "build_and_render.sh"
TEX_CACHE_DIR = REPO_ROOT / ".rattle_cache" / "tex"

POSE3D_MAP = {
    "idle": "POSE3D_IDLE",
    "walk": "POSE3D_WALK",
    "wave": "POSE3D_WAVE",
    "point": "POSE3D_POINT",
    "explain": "POSE3D_EXPLAIN",
    "celebrate": "POSE3D_CELEBRATE",
    "sit": "POSE3D_SIT",
    "run": "POSE3D_RUN",
}

PROP3D_MAP = {
    "none": "PROP3D_NONE",
    "crowbar": "PROP3D_CROWBAR",
    "cane": "PROP3D_CANE",
    "spoon": "PROP3D_SPOON",
    "clipboard": "PROP3D_CLIPBOARD",
    "flashlight": "PROP3D_FLASHLIGHT",
    "phone": "PROP3D_PHONE",
}


def ensure_ppm_texture(tex_path: str, base_dir: Path | None = None) -> str:
    """Return a .ppm/.arx path readable by studio_engine, auto-converting PNG/JPG via Pillow."""
    p = Path(tex_path)
    if not p.is_absolute() and base_dir is not None and (base_dir / p).exists():
        p = (base_dir / p).resolve()
    elif not p.is_absolute() and (REPO_ROOT / p).exists():
        p = (REPO_ROOT / p).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Texture file not found: {p}")
    if p.suffix.lower() in (".ppm", ".arx"):
        return str(p).replace("\\", "/")
    TEX_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
    out_ppm = TEX_CACHE_DIR / f"{p.stem}_{h}.ppm"
    if not out_ppm.exists():
        from PIL import Image
        im = Image.open(p).convert("RGB")
        im.save(out_ppm, format="PPM")
    return str(out_ppm).replace("\\", "/")

SKY_MAP = {
    "sunset": "SKY_SUNSET",
    "alpine_noon": "SKY_ALPINE_NOON",
    "noon": "SKY_ALPINE_NOON",
    "night_aurora": "SKY_NIGHT_AURORA",
    "night": "SKY_NIGHT_AURORA",
    "neon_cyber": "SKY_NEON_CYBER",
    "cyber": "SKY_NEON_CYBER",
    "studio_cove": "SKY_STUDIO_COVE",
    "studio": "SKY_STUDIO_COVE",
    "custom": "SKY_CUSTOM",
}

MOOD_MAP = {
    "calm": "MOOD_CALM",
    "neutral": "MOOD_CALM",
    "angry": "MOOD_ANGRY",
    "surprised": "MOOD_SURPRISED",
    "shocked": "MOOD_SURPRISED",
    "smug": "MOOD_SMUG",
    "happy": "MOOD_HAPPY",
}

POSE_MAP = {
    "idle": "POSE_IDLE",
    "walk": "POSE_WALK",
    "wave": "POSE_WAVE",
    "point": "POSE_POINT",
    "explain": "POSE_EXPLAIN",
    "celebrate": "POSE_CELEBRATE",
    "crouch_pry": "POSE_CROUCH_PRY",
    "lean_inspect": "POSE_LEAN_INSPECT",
    "shocked_jump": "POSE_SHOCKED_JUMP",
    "hands_on_hips": "POSE_HANDS_ON_HIPS",
}

BIOME_MAP = {
    "alpine_lake": "build_alpine_lake",
    "torii_sunset": "build_torii_sunset",
    "cyberpunk_street": "build_cyberpunk_street",
    "scifi_corridor": "build_scifi_corridor",
    "tropical_ocean": "build_tropical_ocean",
    "snowy_cabin": "build_snowy_cabin",
}

VFX_MAP = {
    "aurora": "add_aurora_borealis",
    "portal": "add_swirling_portal",
    "cherry_blossoms": "add_cherry_blossoms",
    "fireflies": "add_fireflies",
    "snowfall": "add_snowfall",
    "lanterns": "add_floating_lanterns",
    "campfire": "add_campfire",
    "rune_ring": "add_magic_rune_ring",
    "crystal_cluster": "add_crystal_cluster",
    "shockwave": "add_shockwave_ring",
}

EASING_TYPES = {"linear", "ease_in", "ease_out", "ease_in_out", "smoothstep"}

SCHEMA_DOC = {
    "title": "Optional film title",
    "quality": "standard | first_light",
    "fps": 24,
    "threads": 8,
    "words_json": "Optional path to words.json ([{word, start, end}, ...]) for exact lip-sync",
    "shots": [
        {
            "name": "shot_0_hero",
            "proof_times": [0.25, 1.75],
            "hero_time": 1.25,
            "sky_texture": "Optional path to sky texture",
            "sky_exposure": 1.0,
            "duration": 3.0,
            "sky": "sunset | alpine_noon | night_aurora | neon_cyber | studio_cove",
            "biome": "Optional: alpine_lake | torii_sunset | cyberpunk_street | scifi_corridor | tropical_ocean | snowy_cabin",
            "sun": {
                "direction": [0.45, 0.35, -0.82],
                "color": [1.0, 0.78, 0.45],
                "intensity": 3.5,
            },
            "ground": {
                "color": [0.84, 0.74, 0.60],
                "roughness": 0.45,
                "metallic": 0.0,
                "pattern": 1,
                "size": [42.0, 0.4, 42.0],
                "pos": [0.0, -0.2, -8.0],
            },
            "water": {
                "surface_y": -0.2,
                "width": 30.0,
                "depth": 30.0,
                "z_center": -6.0,
                "tint": [0.10, 0.40, 0.60],
                "amp": 0.04,
            },
            "lights": [
                {"pos": [0.0, 4.0, -3.0], "color": [1.0, 0.85, 0.6], "intensity": 8.0}
            ],
            "assets": [
                {
                    "id": "car.sedan.crimson (any ID from tools/asset_browser.py)",
                    "pos": [-2.0, 0.0, -5.0],
                    "pos_end": [2.0, 0.0, -5.0],
                    "yaw": 0.4,
                    "yaw_end": 0.4,
                    "easing": "linear | ease_in | ease_out | ease_in_out | smoothstep",
                    "time_offset": 0.0,
                }
            ],
            "obj_meshes": [
                {
                    "path": "assets/obj/lantern_hero.obj",
                    "material": "auto | mtl | override",
                    "yaw": 0.0,
                    "bump": 0.57,
                    "pos": [0.0, 0.0, -4.0],
                    "scale": 1.0,
                    "color": [0.85, 0.72, 0.45],
                    "roughness": 0.35,
                    "metallic": 0.2,
                    "pattern": 0,
                }
            ],
            "vfx": [
                {"type": "fireflies", "pos": [0.0, 2.0, -5.0], "spread": 4.0, "count": 24},
                {"type": "aurora", "y_base": 9.0, "z_pos": -20.0},
            ],
            "fluids": [
                {
                    "type": "sph",
                    "tank_min": [-1.1, 0.5, -0.7],
                    "tank_max": [1.1, 2.5, 0.7],
                    "block_center": [-0.5, 1.2, 0.0],
                    "stream_origin": [-0.6, 2.1, 0.0],
                    "stream_vel": [2.0, -1.6, 0.0],
                    "obstacle": {"pos": [0.1, 0.9, 0.0], "radius": 0.32},
                    "color": [0.45, 0.90, 1.0],
                    "foam": True,
                },
                {
                    "type": "wave_grid",
                    "pos": [0.0, 0.3, -4.0],
                    "width": 4.2,
                    "depth": 4.2,
                    "color": [0.08, 0.36, 0.56],
                    "splashes": [{"step": 4, "x": 0.0, "z": 0.0, "radius": 0.25, "strength": -0.11}],
                },
            ],
            "characters": [
                {
                    "role": "scientist | worker | boss | mogul",
                    "pos": [2.0, 0.0, -3.5],
                    "pos_end": [2.0, 0.0, -3.5],
                    "lean": 0.0,
                    "mood": "happy | calm | angry | surprised | smug",
                    "pose": "wave",
                    "pose_end": "celebrate",
                    "hat": 0,
                    "glasses": True,
                    "view": 0.0,
                    "torso_tilt": 0.0,
                    "gaze": [0.0, 0.0],
                    "brow": 0.0,
                    "speaking": True,
                    "words_per_sec": 2.6,
                }
            ],
            "camera": {
                "fov": 48.0,
                "pos": [-1.2, 3.4, 6.2],
                "pos_end": [1.2, 3.0, 5.0],
                "target": [0.0, 2.4, -9.0],
                "target_end": [0.0, 2.4, -9.0],
                "easing": "smoothstep",
                "orbit_angle": 0.0,
                "handheld": 0.0,
            },
        }
    ],
}


def f64(val: Any) -> str:
    """Format a number as a valid Rattle f64 literal."""
    v = float(val)
    s = f"{v:.6f}".rstrip("0")
    if s.endswith("."):
        s += "0"
    if s == "-0.0":
        s = "0.0"
    return s


def ease_u_expr(easing: str) -> str:
    e = easing.lower()
    if e not in EASING_TYPES:
        raise ValueError(f"Unknown easing `{easing}`. Valid: {sorted(EASING_TYPES)}")
    if e == "linear":
        return "u"
    if e == "ease_in":
        return "(u * u)"
    if e == "ease_out":
        return "(1.0 - (1.0 - u) * (1.0 - u))"
    if e == "smoothstep":
        return "(u * u * (3.0 - 2.0 * u))"
    # ease_in_out (cubic)
    return "(if u < 0.5 { 4.0 * u * u * u } else { 1.0 - 4.0 * (1.0 - u) * (1.0 - u) * (1.0 - u) })"


def vec3_expr(v: list[float], v_end: list[float] | None = None, u_var: str = "u") -> str:
    if not v_end or v_end == v:
        return f"Vec3::new({f64(v[0])}, {f64(v[1])}, {f64(v[2])})"
    parts = []
    for a, b in zip(v, v_end):
        da = float(b) - float(a)
        if abs(da) < 1e-9:
            parts.append(f64(a))
        elif da > 0:
            parts.append(f"({f64(a)} + {u_var} * {f64(da)})")
        else:
            parts.append(f"({f64(a)} - {u_var} * {f64(-da)})")
    return f"Vec3::new({parts[0]}, {parts[1]}, {parts[2]})"


def scalar_lerp_expr(a: float, b: float | None = None, u_var: str = "u") -> str:
    if b is None or abs(float(b) - float(a)) < 1e-9:
        return f64(a)
    da = float(b) - float(a)
    if da > 0:
        return f"({f64(a)} + {u_var} * {f64(da)})"
    return f"({f64(a)} - {u_var} * {f64(-da)})"


def color_expr(c: list[float]) -> str:
    return f"Color::new({f64(c[0])}, {f64(c[1])}, {f64(c[2])})"


def load_registry() -> dict[str, dict[str, Any]]:
    if not REGISTRY_PATH.exists():
        raise FileNotFoundError(f"Asset registry not found: {REGISTRY_PATH}")
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return {a["id"]: a for a in reg.get("assets", [])}


def load_words_schedule(words_path: Path) -> list[tuple[float, float, int]]:
    """Convert words.json into [(start, end, viseme_id), ...] for compile-time lip-sync."""
    raw = json.loads(words_path.read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else raw.get("words", [])
    schedule: list[tuple[float, float, int]] = []
    for idx, w in enumerate(items):
        start = float(w.get("start", 0.0))
        end = float(w.get("end", start + 0.18))
        text = str(w.get("word", w.get("text", ""))).lower()
        if any(ch in text for ch in "ao"):
            vis = 3
        elif any(ch in text for ch in "eu"):
            vis = 2
        elif any(ch in text for ch in "iy"):
            vis = 1
        else:
            vis = (idx % 3) + 1
        schedule.append((start, end, vis))
    return schedule


def mesh_config(obj, base_dir, detailed):
    """Explicit surface overrides win in auto mode. Otherwise retain authored materials."""
    path = Path(obj["path"])
    if not path.is_absolute():
        for directory in (base_dir, REPO_ROOT, Path.cwd()):
            if directory and (directory / path).is_file():
                path = (directory / path).resolve()
                break
    mode = obj.get("material", "auto")
    if mode not in ("auto", "mtl", "override"):
        raise ValueError(f"Unknown material mode: {mode}")
    override = any(k in obj for k in ("color", "roughness", "metallic", "pattern", "glass_ior"))
    if mode == "auto" and not override and path.is_file():
        with path.open(encoding="utf-8", errors="replace") as src:
            mode = "mtl" if any(line.split()[:1] == ["mtllib"] for line in src) else "override"
    if (detailed or mode == "mtl") and not path.is_file():
        raise FileNotFoundError(f"OBJ not found: {path}")
    if mode != "mtl" and ("bump" in obj or obj.get("yaw") or obj.get("yaw_end")):
        raise ValueError(f"{path}: bump or yaw requires material=mtl")
    return path.as_posix(), mode == "mtl"


def shot_proofs(shot, index, start, duration, fps, total_frames):
    """Convert local action cues to presentation frames within this shot."""
    first = math.ceil(start*fps - 1e-7)
    stop = min(total_frames, math.ceil((start+duration)*fps - 1e-7))
    times = shot.get("proof_times", [])
    if not isinstance(times, list):
        raise ValueError(f"Shot {index}: proof_times must be an array of local seconds")
    points = [("proof", t) for t in times]
    if "hero_time" in shot:
        points.append(("hero", shot["hero_time"]))
    for label, seconds in points:
        if (type(seconds) not in (int, float) or not 0 <= seconds < duration or first >= stop):
            raise ValueError(f"Shot {index}: {label} time {seconds!r} has no frame in this shot")
        nearest = math.floor((start + seconds)*fps + 0.5)
        yield label, min(stop-1, max(first, nearest))


def compile_manifest(manifest: dict[str, Any], base_dir: Path | None = None) -> str:
    registry = load_registry()
    shots = manifest.get("shots", [])
    if not shots:
        raise ValueError("Manifest must contain at least one entry in `shots`")

    fps = int(manifest.get("fps", 24))
    threads = int(manifest.get("threads", 8))
    quality = manifest.get("quality", "standard")
    if quality not in ("standard", "first_light"):
        raise ValueError(f"Unknown quality: {quality}")
    detailed = quality == "first_light"
    if fps < 1 or threads < 1:
        raise ValueError("fps and threads must be positive")
    meshes = {}
    title = str(manifest.get("title", "Compiled AnimeRattle Scene"))

    words_schedule: list[tuple[float, float, int]] = []
    if manifest.get("words_json"):
        wp = Path(manifest["words_json"])
        if not wp.is_absolute() and base_dir is not None:
            wp = base_dir / wp
        if wp.exists():
            words_schedule = load_words_schedule(wp)
        else:
            raise FileNotFoundError(f"words_json not found: {wp}")

    studio_imports = {
        "Camera", "Color", "Scene", "Vec3", "WIDTH", "HEIGHT", "render_movie",
    }
    crate_imports: dict[str, set[str]] = {}

    if detailed:
        crate_imports["first_light"] = {"first_light"}
    total_duration = 0.0
    for s_idx, shot in enumerate(shots):
        dur = float(shot.get("duration", 2.0))
        if dur <= 0.0:
            raise ValueError(f"Shot {s_idx} duration must be > 0")
        total_duration += dur

        sky_key = str(shot.get("sky", "sunset")).lower()
        if sky_key not in SKY_MAP:
            raise ValueError(f"Shot {s_idx}: unknown sky `{sky_key}`. Valid: {sorted(SKY_MAP)}")
        studio_imports.add(SKY_MAP[sky_key])

        if shot.get("biome"):
            bkey = str(shot["biome"]).lower()
            if bkey not in BIOME_MAP:
                raise ValueError(f"Shot {s_idx}: unknown biome `{bkey}`. Valid: {sorted(BIOME_MAP)}")
            crate_imports.setdefault("biomes_clean", set()).add(BIOME_MAP[bkey])

        if shot.get("ground") is not None:
            studio_imports.update({"add_box", "pbr", "xf_at"})

        if shot.get("lights"):
            studio_imports.add("PointLight")

        for pi_grp in shot.get("prefab_instances", []):
            aid = pi_grp.get("id")
            if aid not in registry:
                suggestions = difflib.get_close_matches(str(aid), list(registry.keys()), n=5, cutoff=0.3)
                raise ValueError(f"Shot {s_idx} prefab_instances: unknown asset id `{aid}`. Closest: {suggestions}")
            entry = registry[aid]
            crate_imports.setdefault(entry["crate"], set()).add(entry["fn"])
            studio_imports.add("xf_at")

        for ch3 in shot.get("characters_3d", []):
            crate_imports.setdefault("char3d_rig", set()).add("Char3D")
            studio_imports.add("auto_blink")
            if ch3.get("speaking", True) and not words_schedule:
                studio_imports.add("viseme_from_text_time")
            mood_key = str(ch3.get("mood", "calm")).lower()
            if mood_key not in MOOD_MAP:
                raise ValueError(f"Shot {s_idx}: unknown 3D char mood `{mood_key}`")
            if str(ch3.get("role", "scientist")).lower() not in ("boss", "mogul"):
                studio_imports.add(MOOD_MAP[mood_key])
            pose_key = str(ch3.get("pose", "idle")).lower()
            if pose_key not in POSE3D_MAP:
                raise ValueError(f"Shot {s_idx}: unknown 3D pose `{pose_key}`. Valid: {sorted(POSE3D_MAP)}")
            crate_imports["char3d_rig"].add(POSE3D_MAP[pose_key])
            if ch3.get("pose_end"):
                pe_key = str(ch3["pose_end"]).lower()
                if pe_key not in POSE3D_MAP:
                    raise ValueError(f"Shot {s_idx}: unknown 3D pose_end `{pe_key}`")
                crate_imports["char3d_rig"].add(POSE3D_MAP[pe_key])
            if ch3.get("prop"):
                pr_key = str(ch3["prop"]).lower()
                if pr_key not in PROP3D_MAP:
                    raise ValueError(f"Shot {s_idx}: unknown 3D prop `{pr_key}`. Valid: {sorted(PROP3D_MAP)}")
                crate_imports["char3d_rig"].add(PROP3D_MAP[pr_key])

        bumps = {}
        for index, obj in enumerate(shot.get("obj_meshes", [])):
            path, use_mtl = mesh_config(obj, base_dir, detailed)
            meshes[s_idx, index] = (path, use_mtl)
            if use_mtl:
                bump = float(obj.get("bump", 0.57 if detailed else 0.0))
                if bump != bumps.setdefault(path, bump):
                    raise ValueError(f"{path}: instances in one shot share the same bump strength")
                crate_imports.setdefault("first_light", set()).add("place_detailed_obj")
            else:
                studio_imports.update({"load_obj_file", "pbr", "PBRMaterial"})

        for vfx in shot.get("vfx", []):
            vtype = str(vfx.get("type", "")).lower()
            if vtype not in VFX_MAP:
                raise ValueError(f"Shot {s_idx}: unknown vfx `{vtype}`. Valid: {sorted(VFX_MAP)}")
            crate_imports.setdefault("vfx_clean", set()).add(VFX_MAP[vtype])

        for fl in shot.get("fluids", []):
            ftype = str(fl.get("type", "")).lower()
            if ftype == "sph":
                crate_imports.setdefault("fluid_v4", set()).add("FluidSPH")
                studio_imports.add("PBRMaterial")
            elif ftype == "wave_grid":
                crate_imports.setdefault("fluid_v4", set()).add("FluidGrid")
                studio_imports.add("PBRMaterial")
            else:
                raise ValueError(f"Shot {s_idx}: unknown fluid type `{ftype}`. Valid: ['sph', 'wave_grid']")

        for ch in shot.get("characters", []):
            studio_imports.update({"Char2D", "auto_blink"})
            if ch.get("speaking", True) and not words_schedule:
                studio_imports.add("viseme_from_text_time")
            mood_key = str(ch.get("mood", "calm")).lower()
            if mood_key not in MOOD_MAP:
                raise ValueError(f"Shot {s_idx}: unknown mood `{mood_key}`. Valid: {sorted(MOOD_MAP)}")
            role = str(ch.get("role", "scientist")).lower()
            if role in ("worker", "scientist"):
                studio_imports.add(MOOD_MAP[mood_key])
            pose_key = str(ch.get("pose", "idle")).lower()
            if pose_key not in POSE_MAP:
                raise ValueError(f"Shot {s_idx}: unknown pose `{pose_key}`. Valid: {sorted(POSE_MAP)}")
            studio_imports.add(POSE_MAP[pose_key])
            if ch.get("pose_end"):
                pe_key = str(ch["pose_end"]).lower()
                if pe_key not in POSE_MAP:
                    raise ValueError(f"Shot {s_idx}: unknown pose_end `{pe_key}`. Valid: {sorted(POSE_MAP)}")
                studio_imports.add(POSE_MAP[pe_key])

        for a_idx, asset in enumerate(shot.get("assets", [])):
            aid = asset.get("id")
            if aid not in registry:
                suggestions = difflib.get_close_matches(str(aid), list(registry.keys()), n=5, cutoff=0.3)
                hint = f" Closest matches: {suggestions}" if suggestions else " Run `python3 tools/asset_browser.py --search <keyword>`."
                raise ValueError(f"Shot {s_idx} asset[{a_idx}]: unknown asset id `{aid}`.{hint}")
            entry = registry[aid]
            crate_imports.setdefault(entry["crate"], set()).add(entry["fn"])

    total_frames = max(1, int(round(total_duration * fps)))

    lines: list[str] = [
        "#![dialect(Rust)]",
        f"// Auto-generated by tools/scene_compiler.py — {title}",
        f"// Duration: {total_duration:.2f}s ({total_frames} frames @ {fps} fps)",
        "",
        "use studio_engine::{",
        f"    {', '.join(sorted(studio_imports))},",
        "};",
    ]
    for crate in sorted(crate_imports.keys()):
        fns = sorted(crate_imports[crate])
        if len(fns) == 1:
            lines.append(f"use {crate}::{fns[0]};")
        else:
            lines.append(f"use {crate}::{{{', '.join(fns)}}};")

    lines.append("")
    lines.append(f"const MOVIE_FRAMES: usize = {total_frames};")
    lines.append("")

    if words_schedule:
        lines.append("fn synced_viseme(t: f64) -> i32 {")
        for start, end, vis in words_schedule:
            lines.append(f"    if t >= {f64(start)} && t <= {f64(end)} {{ return {vis}; }}")
        lines.append("    0")
        lines.append("}")
        lines.append("")

    lines.append("fn build_frame(t: f64) -> (Scene, Camera) {")
    lines.append("    let mut scene = Scene::new();")
    lines.append("    scene.time = t;")
    lines.append("    let aspect = (WIDTH as f64) / (HEIGHT as f64);")
    lines.append("")

    t_cursor = 0.0
    for s_idx, shot in enumerate(shots):
        dur = float(shot.get("duration", 2.0))
        t_end = t_cursor + dur
        shot_name = shot.get("name", f"shot_{s_idx}")

        if len(shots) == 1:
            indent = "    "
            lines.append(f"    // Shot {s_idx}: {shot_name} (0.00s .. {t_end:.2f}s)")
            lines.append("    let tl = t;")
        else:
            indent = "        "
            if s_idx == 0:
                lines.append(f"    if t < {f64(t_end)} {{")
            elif s_idx == len(shots) - 1:
                lines.append("    } else {")
            else:
                lines.append(f"    }} else if t < {f64(t_end)} {{")
            lines.append(f"{indent}// Shot {s_idx}: {shot_name} ({t_cursor:.2f}s .. {t_end:.2f}s)")
            lines.append(f"{indent}let tl = t - {f64(t_cursor)};")

        lines.append(f"{indent}let mut u = tl / {f64(dur)};")
        lines.append(f"{indent}if u < 0.0 {{ u = 0.0; }}")
        lines.append(f"{indent}if u > 1.0 {{ u = 1.0; }}")

        lines.append(f"{indent}// @shot-start {t_cursor:.9f}")
        for marker, frame in shot_proofs(shot, s_idx, t_cursor, dur, fps, total_frames):
            lines.append(f"{indent}// @{marker} {frame}")
        if detailed:
            lines.append(f"{indent}first_light(&mut scene);")
        # Sky & sun
        sky_const = SKY_MAP[str(shot.get("sky", "sunset")).lower()]
        lines.append(f"{indent}scene.set_sky_preset({sky_const});")

        # Optional procedural biome backdrop
        if shot.get("biome"):
            bfn = BIOME_MAP[str(shot["biome"]).lower()]
            lines.append(f"{indent}{bfn}(&mut scene, t);")

        if shot.get("sky_texture"):
            path = ensure_ppm_texture(shot["sky_texture"], base_dir)
            lines.append(f"{indent}let sky_id = scene.load_texture({json.dumps(path, ensure_ascii=False)});")
            lines.append(f"{indent}scene.set_sky_texture(sky_id, {f64(shot.get('sky_exposure', 1.0))});")
        sun = shot.get("sun")
        if sun:
            if "direction" in sun:
                lines.append(f"{indent}scene.sun.direction = {vec3_expr(sun['direction'])}.normalize();")
            if "color" in sun:
                lines.append(f"{indent}scene.sun.color = {color_expr(sun['color'])};")
            if "intensity" in sun:
                lines.append(f"{indent}scene.sun.intensity = {f64(sun['intensity'])};")

        # Atmospheric fog, volumetric sun god-rays, and multi-mip bloom
        fog = shot.get("fog")
        if fog:
            lines.append(
                f"{indent}scene.set_fog({f64(fog.get('density', 0.02))}, "
                f"{f64(fog.get('height_falloff', 0.08))}, "
                f"{color_expr(fog.get('color', [0.62, 0.74, 0.90]))}, "
                f"{f64(fog.get('aerial_perspective', 0.70))});"
            )
        gr = shot.get("god_rays")
        if gr:
            lines.append(
                f"{indent}scene.set_god_rays({f64(gr.get('strength', 0.5))}, "
                f"{f64(gr.get('max_dist', 28.0))}, {int(gr.get('steps', 12))});"
            )
        bl = shot.get("bloom")
        if bl:
            lines.append(
                f"{indent}scene.set_bloom({f64(bl.get('strength', 0.35))}, "
                f"{f64(bl.get('threshold', 0.85))}, {f64(bl.get('knee', 0.35))});"
            )

        # Ground plane (with optional UV/triplanar image texture & normal map)
        ground = shot.get("ground")
        if ground is not None:
            g_col = ground.get("color", [0.80, 0.72, 0.58])
            g_rough = ground.get("roughness", 0.5)
            g_metal = ground.get("metallic", 0.0)
            g_pat = int(ground.get("pattern", 1))
            g_size = ground.get("size", [42.0, 0.4, 42.0])
            g_pos = ground.get("pos", [0.0, -0.2, -8.0])
            gmat = f"pbr({color_expr(g_col)}, {f64(g_rough)}, {f64(g_metal)}, {g_pat})"
            if ground.get("texture"):
                ppm = ensure_ppm_texture(ground["texture"], base_dir)
                lines.append(f'{indent}let g_tex_id = scene.load_texture("{ppm}");')
                gmat += ".with_texture(g_tex_id)"
                if "triplanar_scale" in ground:
                    gmat += f".with_triplanar({f64(ground['triplanar_scale'])})"
                elif "uv_scale" in ground:
                    gmat += f".with_uv_scale({f64(ground['uv_scale'])})"
            if ground.get("normal_map"):
                nppm = ensure_ppm_texture(ground["normal_map"], base_dir)
                lines.append(f'{indent}let g_ntex_id = scene.load_texture("{nppm}");')
                gmat += f".with_normal_map(g_ntex_id, {f64(ground.get('bump', 1.0))})"
            elif "bump" in ground:
                gmat += f".with_bump({f64(ground['bump'])})"
            lines.append(
                f"{indent}add_box(&mut scene, xf_at({vec3_expr(g_pos)}, 0.0, 0.0, 0.0), "
                f"{f64(g_size[0])}, {f64(g_size[1])}, {f64(g_size[2])}, {gmat});"
            )

        # Water plane
        water = shot.get("water")
        if water:
            lines.append(
                f"{indent}scene.set_water({f64(water.get('surface_y', -0.2))}, "
                f"{f64(water.get('width', 30.0))}, {f64(water.get('depth', 30.0))}, "
                f"{f64(water.get('z_center', -6.0))}, "
                f"{color_expr(water.get('tint', [0.10, 0.40, 0.60]))}, "
                f"{f64(water.get('amp', 0.04))});"
            )

        # Point lights
        for lt in shot.get("lights", []):
            lines.append(
                f"{indent}scene.add_point_light(PointLight {{ "
                f"position: {vec3_expr(lt['pos'])}, "
                f"color: {color_expr(lt.get('color', [1.0, 0.9, 0.75]))}, "
                f"intensity: {f64(lt.get('intensity', 6.0))} }});"
            )

        # Reusable Lego assets (all 2,992 presets supported)
        for asset in shot.get("assets", []):
            entry = registry[asset["id"]]
            pos = asset.get("pos", [0.0, 0.0, -6.0])
            pos_end = asset.get("pos_end")
            yaw = float(asset.get("yaw", 0.0))
            yaw_end = asset.get("yaw_end")
            t_off = float(asset.get("time_offset", 0.0))
            easing = str(asset.get("easing", "linear"))
            snippet = entry["snippet"]

            lines.append(f"{indent}{{ // {asset['id']}")
            lines.append(f"{indent}    let eu = {ease_u_expr(easing)};")
            lines.append(f"{indent}    let pos = {vec3_expr(pos, pos_end, 'eu')};")
            if "yaw" in snippet:
                lines.append(f"{indent}    let yaw: f64 = {scalar_lerp_expr(yaw, yaw_end, 'eu')};")
            if abs(t_off) > 1e-9:
                lines.append(f"{indent}    let t = t + {f64(t_off)};")
            lines.append(f"{indent}    {snippet}")
            lines.append(f"{indent}}}")

        # Instanced Lego Prefabs (register once, place dozens/hundreds via TLAS BVH)
        for pi_idx, pi_grp in enumerate(shot.get("prefab_instances", [])):
            entry = registry[pi_grp["id"]]
            snippet_sub = entry["snippet"].replace("&mut scene", "&mut sub")
            lines.append(f"{indent}{{ // Instanced Prefab: {pi_grp['id']}")
            lines.append(f"{indent}    let mut sub = Scene::new();")
            lines.append(f"{indent}    let pos = Vec3::new(0.0, 0.0, 0.0);")
            if "yaw" in snippet_sub:
                lines.append(f"{indent}    let yaw: f64 = 0.0;")
            lines.append(f"{indent}    {snippet_sub}")
            lines.append(f"{indent}    let pid_{pi_idx} = scene.register_prefab_from_scene(&sub);")
            for pl in pi_grp.get("placements", []):
                p_pos = pl.get("pos", [0.0, 0.0, -6.0])
                p_yaw = float(pl.get("yaw", 0.0))
                p_sc = pl.get("scale", 1.0)
                if isinstance(p_sc, list):
                    sc_expr = vec3_expr(p_sc)
                else:
                    sc_expr = f"Vec3::new({f64(p_sc)}, {f64(p_sc)}, {f64(p_sc)})"
                lines.append(
                    f"{indent}    scene.add_prefab_instance(pid_{pi_idx}, "
                    f"xf_at({vec3_expr(p_pos)}, 0.0, {f64(p_yaw)}, 0.0), {sc_expr});"
                )
            lines.append(f"{indent}}}")

        # Articulated 3D hierarchical characters (Char3D — 360-degree orbitable)
        for ch3 in shot.get("characters_3d", []):
            role = str(ch3.get("role", "scientist")).lower()
            pos = ch3.get("pos", [0.0, 0.0, -3.5])
            pos_end = ch3.get("pos_end")
            yaw = float(ch3.get("yaw", 0.0))
            yaw_end = ch3.get("yaw_end")
            mood_const = MOOD_MAP[str(ch3.get("mood", "calm")).lower()]
            pose_const = POSE3D_MAP[str(ch3.get("pose", "idle")).lower()]
            easing = str(ch3.get("easing", "smoothstep"))
            pos_e = vec3_expr(pos, pos_end, "c3u")
            yaw_e = scalar_lerp_expr(yaw, yaw_end, "c3u")
            if role == "worker":
                ctor = f"Char3D::worker({pos_e}, {yaw_e}, {mood_const}, t)"
            elif role == "boss":
                ctor = f"Char3D::boss({pos_e}, {yaw_e}, t)"
            elif role == "mogul":
                ctor = f"Char3D::mogul({pos_e}, {yaw_e}, t)"
            elif role == "runner":
                ctor = f"Char3D::runner({pos_e}, {yaw_e}, {mood_const}, t)"
            elif role == "official":
                ctor = f"Char3D::official({pos_e}, {yaw_e}, {mood_const}, t)"
            elif role == "civilian":
                ctor = f"Char3D::civilian({pos_e}, {yaw_e}, {mood_const}, t)"
            else:
                ctor = f"Char3D::scientist({pos_e}, {yaw_e}, {mood_const}, t)"
            chain = [ctor]
            if "scale" in ch3:
                chain.append(f".with_scale({f64(ch3['scale'])})")
            if ch3.get("pose_end"):
                pe_const = POSE3D_MAP[str(ch3["pose_end"]).lower()]
                chain.append(f".with_pose_blend_id({pose_const}, {pe_const}, c3u, t)")
            else:
                chain.append(f".with_pose_id({pose_const}, t)")
            chain.append(".with_blink(auto_blink(t))")
            if ch3.get("prop"):
                chain.append(f".with_prop({PROP3D_MAP[str(ch3['prop']).lower()]})")
            if "hat" in ch3:
                chain.append(f".with_hat({int(ch3['hat'])})")
            if "glasses" in ch3:
                chain.append(f".with_glasses({'true' if ch3['glasses'] else 'false'})")
            if "shirt" in ch3:
                chain.append(f".with_shirt({color_expr(ch3['shirt'])})")
            if "pants" in ch3:
                chain.append(f".with_pants({color_expr(ch3['pants'])})")
            if ch3.get("speaking", True):
                if words_schedule:
                    chain.append(".with_viseme(synced_viseme(t))")
                else:
                    wps = f64(ch3.get("words_per_sec", 2.6))
                    chain.append(f".with_viseme(viseme_from_text_time(t, {wps}))")
            lines.append(f"{indent}{{ let c3u = {ease_u_expr(easing)}; {''.join(chain)}.emit(&mut scene); }}")

        # Custom .OBJ triangle meshes
        for index, obj in enumerate(shot.get("obj_meshes", [])):
            path, use_mtl = meshes[s_idx, index]
            obj_path = json.dumps(path, ensure_ascii=False)
            pos = obj.get("pos", [0.0, 0.0, -5.0])
            scale = f64(obj.get("scale", 1.0))
            if use_mtl:
                blend = ease_u_expr(obj.get("easing", "smoothstep"))
                lines.append(f"{indent}let obj_u_{index} = {blend};")
                xyz = vec3_expr(pos, obj.get("pos_end"), f"obj_u_{index}")
                yaw = scalar_lerp_expr(obj.get("yaw", 0.0), obj.get("yaw_end"), f"obj_u_{index}")
                bump = f64(obj.get("bump", 0.57 if detailed else 0.0))
                lines.append(f"{indent}place_detailed_obj(&mut scene, {obj_path}, {scale}, {xyz}, {yaw}, {bump});")
                continue
            if "glass_ior" in obj:
                mat_expr = f"PBRMaterial::glass({color_expr(obj.get('color', [0.7, 0.92, 1.0]))}, {f64(obj['glass_ior'])})"
            else:
                mat_expr = (
                    f"pbr({color_expr(obj.get('color', [0.8, 0.8, 0.8]))}, "
                    f"{f64(obj.get('roughness', 0.4))}, {f64(obj.get('metallic', 0.0))}, {int(obj.get('pattern', 0))})"
                )
            lines.append(f'{indent}scene.add_trimesh(load_obj_file({obj_path}, {scale}, {vec3_expr(pos, obj.get("pos_end"))}, {mat_expr}));')

        # VFX layers
        for vfx in shot.get("vfx", []):
            vt = str(vfx["type"]).lower()
            vfn = VFX_MAP[vt]
            pos = vfx.get("pos", [0.0, 2.0, -5.0])
            if vt == "aurora":
                lines.append(f"{indent}{vfn}(&mut scene, {f64(vfx.get('y_base', 8.5))}, {f64(vfx.get('z_pos', -18.0))}, t);")
            elif vt in ("portal", "rune_ring"):
                lines.append(f"{indent}{vfn}(&mut scene, {vec3_expr(pos)}, {f64(vfx.get('radius', 2.0))}, t);")
            elif vt in ("cherry_blossoms", "fireflies", "snowfall", "lanterns"):
                lines.append(
                    f"{indent}{vfn}(&mut scene, {vec3_expr(pos)}, {f64(vfx.get('spread', 5.0))}, "
                    f"{int(vfx.get('count', 24))}, t);"
                )
            elif vt == "campfire":
                lines.append(f"{indent}{vfn}(&mut scene, {vec3_expr(pos)}, {f64(vfx.get('scale', 1.0))}, t);")
            elif vt == "crystal_cluster":
                lines.append(
                    f"{indent}{vfn}(&mut scene, {vec3_expr(pos)}, {f64(vfx.get('scale', 1.0))}, "
                    f"{color_expr(vfx.get('color', [0.3, 0.85, 1.0]))});"
                )
            elif vt == "shockwave":
                lines.append(
                    f"{indent}{vfn}(&mut scene, {vec3_expr(pos)}, {f64(vfx.get('radius', 3.0))}, u, "
                    f"{color_expr(vfx.get('color', [0.4, 0.9, 1.0]))});"
                )

        # 3D Fluid physics blocks (SPH metaball liquid & 2D shallow-water wave pool)
        for fl in shot.get("fluids", []):
            ftype = str(fl["type"]).lower()
            if ftype == "sph":
                tmin = fl.get("tank_min", [-1.1, 0.5, -0.7])
                tmax = fl.get("tank_max", [1.1, 2.5, 0.7])
                h = f64(fl.get("smoothing_radius", 0.38))
                blob_r = f64(fl.get("blob_radius", 0.155))
                visc = f64(fl.get("viscosity", 0.14))
                dt = f64(fl.get("dt", 0.015))
                max_p = int(fl.get("max_particles", 48))
                col = fl.get("color", [0.45, 0.90, 1.0])
                lines.append(f"{indent}{{ // FluidSPH")
                lines.append(
                    f"{indent}    let mut sph = FluidSPH::new({vec3_expr(tmin)}, {vec3_expr(tmax)}, {h})"
                    f".with_blob_radius({blob_r}).with_viscosity({visc});"
                )
                obs = fl.get("obstacle")
                if obs:
                    lines.append(f"{indent}    sph.add_obstacle({vec3_expr(obs['pos'])}, {f64(obs.get('radius', 0.32))});")
                if "block_center" in fl:
                    bc = fl["block_center"]
                    lines.append(f"{indent}    sph.add_block({vec3_expr(bc)}, 3, 2, 2, 0.21);")
                lines.append(f"{indent}    let f_steps = ((tl / {dt}) as usize) + 1;")
                lines.append(f"{indent}    let mut fs: usize = 0;")
                lines.append(f"{indent}    while fs < f_steps {{")
                if "stream_origin" in fl:
                    so = fl["stream_origin"]
                    sv = fl.get("stream_vel", [1.8, -1.5, 0.0])
                    lines.append(f"{indent}        if fs % 3 == 0 && sph.particles.len() < {max_p} {{")
                    lines.append(f"{indent}            sph.emit_stream_at({vec3_expr(so)}, {vec3_expr(sv)}, 0.06, fs);")
                    lines.append(f"{indent}        }}")
                lines.append(f"{indent}        sph.step({dt});")
                lines.append(f"{indent}        fs += 1;")
                lines.append(f"{indent}    }}")
                lines.append(f"{indent}    let wmat = PBRMaterial::glass({color_expr(col)}, 1.333).with_roughness(0.01);")
                lines.append(f"{indent}    sph.emit_to_scene(&mut scene, wmat, 0.17);")
                if fl.get("foam", True):
                    lines.append(f"{indent}    sph.emit_foam_droplets(&mut scene, 3.0, PBRMaterial::new(Color::new(0.95, 0.98, 1.0)));")
                lines.append(f"{indent}}}")
            elif ftype == "wave_grid":
                wpos = fl.get("pos", [0.0, 0.35, -4.0])
                nx = int(fl.get("nx", 28))
                nz = int(fl.get("nz", 28))
                ww = f64(fl.get("width", 4.2))
                wd = f64(fl.get("depth", 4.2))
                col = fl.get("color", [0.08, 0.36, 0.56])
                splashes = fl.get("splashes", [{"step": 4, "x": 0.0, "z": 0.0, "radius": 0.25, "strength": -0.11}])
                lines.append(f"{indent}{{ // FluidGrid")
                lines.append(f"{indent}    let mut grid = FluidGrid::new({nx}, {nz}, {ww}, {wd}).with_wave_speed(2.4, 0.991);")
                lines.append(f"{indent}    let g_steps = ((tl / 0.02) as usize) + 1;")
                lines.append(f"{indent}    let mut gs: usize = 0;")
                lines.append(f"{indent}    while gs < g_steps {{")
                for sp in splashes:
                    lines.append(
                        f"{indent}        if gs == {int(sp.get('step', 4))} {{ "
                        f"grid.splash({f64(sp.get('x', 0.0))}, {f64(sp.get('z', 0.0))}, "
                        f"{f64(sp.get('radius', 0.25))}, {f64(sp.get('strength', -0.11))}); }}"
                    )
                lines.append(f"{indent}        grid.step(0.02);")
                lines.append(f"{indent}        gs += 1;")
                lines.append(f"{indent}    }}")
                lines.append(f"{indent}    grid.emit_to_scene(&mut scene, {vec3_expr(wpos)}, PBRMaterial::water({color_expr(col)}));")
                lines.append(f"{indent}}}")

        # Articulated 2D-in-3D characters
        for ch in shot.get("characters", []):
            role = str(ch.get("role", "scientist")).lower()
            pos = ch.get("pos", [0.0, 0.0, -3.5])
            pos_end = ch.get("pos_end")
            lean = f64(ch.get("lean", 0.0))
            mood_const = MOOD_MAP[str(ch.get("mood", "calm")).lower()]
            pose_const = POSE_MAP[str(ch.get("pose", "idle")).lower()]
            easing = str(ch.get("easing", "smoothstep"))

            pos_e = vec3_expr(pos, pos_end, "cu")
            if role == "worker":
                ctor = f"Char2D::worker({pos_e}, {lean}, {mood_const}, t)"
            elif role == "boss":
                purple = f64(ch.get("purple", 0.0))
                ctor = f"Char2D::boss({pos_e}, {lean}, {purple}, t)"
            elif role == "mogul":
                ctor = f"Char2D::mogul({pos_e}, {lean}, t)"
            else:
                ctor = f"Char2D::scientist({pos_e}, {lean}, {mood_const}, t)"

            chain = [ctor]
            if ch.get("pose_end"):
                pose_end_const = POSE_MAP[str(ch["pose_end"]).lower()]
                chain.append(f".with_pose_blend({pose_const}, {pose_end_const}, cu)")
            else:
                chain.append(f".with_pose({pose_const})")
            chain.append(".with_blink(auto_blink(t))")
            if "hat" in ch:
                chain.append(f".with_hat({int(ch['hat'])})")
            if "glasses" in ch:
                chain.append(f".with_glasses({'true' if ch['glasses'] else 'false'})")
            if "view" in ch:
                chain.append(f".with_view({f64(ch['view'])})")
            if "torso_tilt" in ch:
                chain.append(f".with_torso_tilt({f64(ch['torso_tilt'])})")
            if "gaze" in ch:
                g = ch["gaze"]
                chain.append(f".with_gaze({f64(g[0])}, {f64(g[1])})")
            if "brow" in ch:
                chain.append(f".with_brow({f64(ch['brow'])})")
            if ch.get("speaking", True):
                if words_schedule:
                    chain.append(".with_viseme(synced_viseme(t))")
                else:
                    wps = f64(ch.get("words_per_sec", 2.6))
                    chain.append(f".with_viseme(viseme_from_text_time(t, {wps}))")
            lines.append(f"{indent}{{ let cu = {ease_u_expr(easing)}; scene.add_char({''.join(chain)}); }}")

        # Camera (with easing, optional orbit arc, optional handheld sway)
        cam = shot.get("camera", {})
        fov = f64(cam.get("fov", 48.0))
        c_pos = cam.get("pos", [0.0, 3.0, 6.0])
        c_pos_end = cam.get("pos_end")
        c_tgt = cam.get("target", [0.0, 2.0, -8.0])
        c_tgt_end = cam.get("target_end")
        cam_easing = str(cam.get("easing", "smoothstep"))
        orbit_angle = float(cam.get("orbit_angle", 0.0))
        handheld = float(cam.get("handheld", 0.0))

        lines.append(f"{indent}let cam_u = {ease_u_expr(cam_easing)};")
        lines.append(f"{indent}let mut cam_pos = {vec3_expr(c_pos, c_pos_end, 'cam_u')};")
        lines.append(f"{indent}let cam_tgt = {vec3_expr(c_tgt, c_tgt_end, 'cam_u')};")
        if abs(orbit_angle) > 1e-6:
            lines.append(f"{indent}{{ // Orbit camera around target")
            lines.append(f"{indent}    let ang = cam_u * {f64(orbit_angle)};")
            lines.append(f"{indent}    let dx = cam_pos.x - cam_tgt.x;")
            lines.append(f"{indent}    let dz = cam_pos.z - cam_tgt.z;")
            lines.append(f"{indent}    let ca = ang.cos();")
            lines.append(f"{indent}    let sa = ang.sin();")
            lines.append(f"{indent}    cam_pos = Vec3::new(cam_tgt.x + dx * ca - dz * sa, cam_pos.y, cam_tgt.z + dx * sa + dz * ca);")
            lines.append(f"{indent}}}")
        if abs(handheld) > 1e-6:
            hh = f64(handheld)
            lines.append(
                f"{indent}cam_pos = Vec3::new("
                f"cam_pos.x + (t * 2.7).sin() * {hh}, "
                f"cam_pos.y + (t * 3.9).cos() * ({hh} * 0.65), "
                f"cam_pos.z);"
            )
        lines.append(
            f"{indent}let cam = Camera::perspective({fov}, aspect)"
            f".with_position(cam_pos)"
            f".with_target(cam_tgt)"
            f".with_dof_at_target({f64(cam.get('aperture', 0.0021 if detailed else 0.0))});"
        )
        lines.append(f"{indent}(scene, cam)")
        t_cursor = t_end

    if len(shots) > 1:
        lines.append("    }")
    lines.append("}")
    lines.append("")
    lines.append("fn main() {")
    lines.append(f"    render_movie(MOVIE_FRAMES, {threads}, build_frame);")
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile a declarative JSON scene manifest into pure Rattle (.rt)")
    parser.add_argument("manifest", nargs="?", type=Path, help="Path to JSON scene manifest")
    parser.add_argument("-o", "--output", type=Path, help="Output .rt file path")
    parser.add_argument("--base-dir", type=Path, help="Resolve media next to the original manifest")
    parser.add_argument("--schema", action="store_true", help="Print the JSON manifest schema and exit")
    parser.add_argument("--render", type=Path, help="Also render via build_and_render.sh to this .mp4 or .png path")
    parser.add_argument("--render-args", default="", help="Extra args for build_and_render.sh")
    args = parser.parse_args()

    if args.schema:
        print(json.dumps(SCHEMA_DOC, indent=2))
        return 0

    if not args.manifest:
        parser.error("manifest path is required (or pass --schema)")

    manifest_data = json.loads(args.manifest.read_text(encoding="utf-8"))
    rt_code = compile_manifest(manifest_data, base_dir=args.base_dir or args.manifest.resolve().parent)

    out_rt = args.output
    if out_rt is None:
        if args.render:
            out_rt = args.manifest.with_suffix(".rt")
        else:
            sys.stdout.write(rt_code)
            return 0

    out_rt.parent.mkdir(parents=True, exist_ok=True)
    out_rt.write_text(rt_code, encoding="utf-8")
    print(f"[scene_compiler] generated {out_rt} ({len(rt_code.splitlines())} lines)", file=sys.stderr)

    if args.render:
        cmd = [str(BUILD_RENDER_SH), str(out_rt), str(args.render)]
        options = shlex.split(args.render_args)
        if manifest_data.get("quality") == "first_light" and not {"--preview","--storyboard"}.intersection(options):
            if not options or options[0].startswith("--"):
                cmd.extend(["1080","1920",str(manifest_data.get("fps",24))])
            if "--lookdev" not in options:
                options.append("--first-light")
        cmd.extend(options)
        print(f"[scene_compiler] rendering: {' '.join(cmd)}", file=sys.stderr)
        res = subprocess.run(cmd)
        return res.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
