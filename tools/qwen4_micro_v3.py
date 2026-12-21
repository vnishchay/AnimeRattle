#!/usr/bin/env python3
"""Qwen4 Micro-Task v3.0 Swarm -> Real Anthropic Rattle Compiler Gate.

Breaks vfx_v3.rt and geo_kitbash3d.rt into 14 small (35-70 line) single-function
micro-tasks so Qwen4-35B-A3B-FP8 never truncates or loops, compiles each micro-task
independently against studio_engine.rt, then assembles & compile-verifies the full crates.
"""
import concurrent.futures
import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

BASE_URL = os.environ.get("QWEN4_BASE_URL", "https://preston-techrepublic-tent-revolution.trycloudflare.com/v1").rstrip("/")
API_KEY = os.environ.get("QWEN4_API_KEY", "")
MODEL = os.environ.get("QWEN4_MODEL", "qwen4")

ROOT = Path("/home/alfred/AnimeRattle")
RATTLE_BIN = ROOT / "bin" / "rattle"
STDLIB = ROOT / "stdlib"
ENGINE = ROOT / "rattle_ai" / "studio_engine.rt"
LIB_DIR = ROOT / "rattle_ai" / "lib"
TMP_DIR = ROOT / "factory" / "tmp_micro_v3"
TMP_DIR.mkdir(parents=True, exist_ok=True)

HEADER = """#![dialect(Rust)]
use std::f64::consts::PI;
use studio_engine::{
    Color, PBRMaterial, PointLight, Scene, Vec3, Xform,
    add_box, add_capsule, add_cone, add_cylinder, add_ellipsoid, add_round_box, add_sphere,
    clamp01, fmax, fmin, fract, pbr, sstep, xf_at, xf_child,
};
"""

SYSTEM_PROMPT = """You write ONE tiny, clean Anthropic Rattle (`#![dialect(Rust)]`) public function (30-75 lines).
DO NOT write `#![dialect(Rust)]`, DO NOT write `use ...;`, DO NOT write `fn main()`.
All these symbols are ALREADY imported above your function:
- `PI: f64`, `Vec3::new(x, y, z)`, `Vec3::zero()`, `.add(o)`, `.sub(o)`, `.scale(s)`, `.normalize()`
- `Color::new(r, g, b)`, `.add(o)`, `.scale(s)`, `.mix(o, t)` (fields are `.r`, `.g`, `.b`)
- `xf_at(pos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`, `xf_child(parent: Xform, lpos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`
- `fmin(a, b)`, `fmax(a, b)`, `clamp01(x)`, `fract(x)`, `sstep(e0, e1, x)`
- `pbr(albedo, roughness, metalness, pattern)` (pattern 0..=5), `PBRMaterial::new(albedo).with_roughness(r).with_metalness(m).with_bump(b).with_emissive(c, s)`
- `PBRMaterial::volumetric(color, density, falloff)`, `PBRMaterial::glow_volume(color, strength, falloff)`, `PBRMaterial::translucent(albedo, opacity)`
- `add_box(scene, xf, w, h, d, mat)`, `add_round_box(scene, xf, w, h, d, bevel, mat)`
- `add_ellipsoid(scene, xf, rx, ry, rz, mat)`, `add_cylinder(scene, xf, radius, height, mat)`
- `add_capsule(scene, xf, radius, height, mat)`, `add_cone(scene, xf, radius, height, mat)`
- `scene.add_point_light(PointLight { position, color, intensity })`

Rules:
1. Output ONLY ONE ```rattle ... ``` block containing your single `pub fn ...` (and tiny private helper if needed, prefixed with the function name).
2. Explicit `f64` literals (`0.0`, `1.0`). Use `while i < n { ... i += 1; }` loops.
3. Keep it concise (30-75 lines). Never repeat expressions. Never pass `Vec3::zero()` to `add_sphere`. Never mutate `scene.sun/rim/ambient_*`.
"""

MICRO_TASKS = [
    # --- vfx_v3 (7 volumetric functions) ---
    ("vfx_v3", "add_aurora_volumetric",
     "Write `pub fn add_aurora_volumetric(scene: &mut Scene, y_base: f64, z_pos: f64, time: f64)` — 18 soft undulating emerald/cyan/violet sky curtains using `add_ellipsoid` with `PBRMaterial::glow_volume(col, strength, 2.2)` so they glow translucently in the sky."),
    ("vfx_v3", "add_portal_volumetric",
     "Write `pub fn add_portal_volumetric(scene: &mut Scene, center: Vec3, radius: f64, time: f64)` — concentric glowing additive portal rings (`add_capsule` in a circle) + soft volumetric core (`PBRMaterial::glow_volume`) + 1 cyan/violet `PointLight`."),
    ("vfx_v3", "add_campfire_volumetric",
     "Write `pub fn add_campfire_volumetric(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)` — 4 crossed charred logs (`add_capsule`), 5 flickering additive flame tongues (`add_cone` with `PBRMaterial::glow_volume`), 6 rising soft smoke puffs (`add_ellipsoid` with `PBRMaterial::volumetric`), and 1 warm flickering `PointLight`."),
    ("vfx_v3", "add_godray_cone",
     "Write `pub fn add_godray_cone(scene: &mut Scene, origin: Vec3, rx: f64, rz: f64, radius: f64, length: f64, color: Color, strength: f64)` — soft outer + bright inner volumetric light cone using `add_cone` with `PBRMaterial::glow_volume`."),
    ("vfx_v3", "add_smoke_plume",
     "Write `pub fn add_smoke_plume(scene: &mut Scene, origin: Vec3, wind: Vec3, scale: f64, count: i32, time: f64)` — billowing rising soft volumetric smoke puffs (`add_ellipsoid` with `PBRMaterial::volumetric`) that drift with `wind`, expand, and fade with height."),
    ("vfx_v3", "add_mist_pool",
     "Write `pub fn add_mist_pool(scene: &mut Scene, center: Vec3, radius: f64, color: Color, time: f64)` — 8 overlapping low ground-hugging translucent mist layers (`add_ellipsoid` with `PBRMaterial::volumetric`)."),
    ("vfx_v3", "add_energy_ring",
     "Write `pub fn add_energy_ring(scene: &mut Scene, center: Vec3, radius: f64, color: Color, time: f64)` — 16 glowing additive capsule segments forming a pulsing horizontal energy shockwave ring around `center`."),

    # --- geo_kitbash3d (7 sculpted primitive kitbash functions) ---
    ("geo_kitbash3d", "add_pine_tree_v3",
     "Write `pub fn add_pine_tree_v3(scene: &mut Scene, pos: Vec3, height: f64, seed: f64)` — anchor `pos.y` = ground; wood-bumped `add_cylinder` trunk + 4 layered `add_cone` evergreen tiers with organic sway."),
    ("geo_kitbash3d", "add_torii_gate_v3",
     "Write `pub fn add_torii_gate_v3(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — anchor `pos.y` = ground; dark stone `add_round_box` bases, vermilion `add_cylinder` pillars, beveled kasagi & nuki crossbeams (`add_round_box`), and central plaque."),
    ("geo_kitbash3d", "add_lantern_post_v3",
     "Write `pub fn add_lantern_post_v3(scene: &mut Scene, pos: Vec3, height: f64, glow: Color)` — anchor `pos.y` = ground; beveled stone plinth, dark iron `add_cylinder` pole, lantern frame, `PBRMaterial::glow_volume` core, `add_cone` cap, and 1 warm `PointLight`."),
    ("geo_kitbash3d", "add_stone_column_v3",
     "Write `pub fn add_stone_column_v3(scene: &mut Scene, pos: Vec3, radius: f64, height: f64)` — anchor `pos.y` = ground; beveled `add_round_box` plinth, bumped marble `add_cylinder` shaft, collar rings, and beveled capital."),
    ("geo_kitbash3d", "add_hero_pedestal_v3",
     "Write `pub fn add_hero_pedestal_v3(scene: &mut Scene, pos: Vec3, radius: f64, height: f64, accent: Color)` — anchor `pos.y` = ground; 3-tier dark metallic `add_cylinder` + `add_round_box` showcase plinth with glowing accent collar and 1 subtle `PointLight`."),
    ("geo_kitbash3d", "add_locomotive_wheel_v3",
     "Write `pub fn add_locomotive_wheel_v3(scene: &mut Scene, pos: Vec3, yaw: f64, radius: f64, spin: f64)` — metallic flanged wheel (`add_cylinder` rotated onto axle), center hub, and 8 radial `add_capsule` spokes rotated by `spin`."),
    ("geo_kitbash3d", "add_wooden_dock_v3",
     "Write `pub fn add_wooden_dock_v3(scene: &mut Scene, pos: Vec3, width: f64, length: f64, planks: i32)` — beveled timber planks (`add_round_box` with pattern 2 + bump) over weathered `add_cylinder` support pilings."),
]


def call_qwen4(messages):
    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "temperature": 0.35,
        "presence_penalty": 0.45,
        "max_tokens": 1400,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=payload,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode())
    msg = data["choices"][0]["message"]
    return (msg.get("content") or msg.get("reasoning_content") or "").strip()


def extract_code(text):
    m = re.search(r"```(?:rattle|rust)?\s*\n(.*?)```", text, re.S)
    code = (m.group(1) if m else text).strip()
    lines = [
        l for l in code.splitlines()
        if not l.strip().startswith("```")
        and not l.strip().startswith("#![dialect")
        and not l.strip().startswith("use ")
    ]
    return "\n".join(lines).strip()


def compile_source(crate_name, src_code):
    src_path = TMP_DIR / f"{crate_name}.rt"
    drv_path = TMP_DIR / f"drv_{crate_name}.rt"
    out_bin = TMP_DIR / f"bin_{crate_name}"
    src_path.write_text(src_code + "\n")
    drv_path.write_text(f"#![dialect(Rust)]\nuse {crate_name}::*;\nfn main() {{}}\n")
    cmd = [
        str(RATTLE_BIN), "build", "--unproved",
        "--crate-name", f"drv_{crate_name}",
        "--output", str(out_bin),
        "--library-crates", "core,os,access,heap,global,alloc,std",
        f"core={STDLIB}/core/src/lib.rt",
        f"os={STDLIB}/os/src/lib.rt,core",
        f"access={STDLIB}/access/src/lib.rt,core,os",
        f"heap={STDLIB}/heap/src/lib.rt,core,os",
        f"global={STDLIB}/global/src/lib.rt,core,os,heap",
        f"alloc={STDLIB}/alloc/src/lib.rt,core,global",
        f"std={STDLIB}/std/src/lib.rt,core,os,access,heap,global,alloc",
        f"studio_engine={ENGINE},core,std",
        f"{crate_name}={src_path},studio_engine,core,std",
        f"drv_{crate_name}={drv_path},studio_engine,{crate_name},core,std",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if out_bin.exists():
        out_bin.unlink()
    return res.returncode == 0, (res.stderr + "\n" + res.stdout).strip()


def run_micro(crate, fn_name, prompt):
    t0 = time.time()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]
    for attempt in range(1, 5):
        try:
            reply = call_qwen4(messages)
        except Exception as e:
            print(f"[{fn_name}] API err: {e}", flush=True)
            time.sleep(2)
            continue
        code = extract_code(reply)
        ok, diag = compile_source(f"m_{fn_name}", HEADER + "\n" + code)
        if ok:
            print(f"[PASS] {crate}::{fn_name} (attempt {attempt}, {len(code.splitlines())}L, {time.time()-t0:.1f}s)", flush=True)
            return crate, fn_name, code
        short = "\n".join(diag.splitlines()[:20])
        print(f"[RETRY {attempt}] {fn_name}: {short[:180]}", flush=True)
        messages.append({"role": "assistant", "content": f"```rattle\n{code}\n```"})
        messages.append({"role": "user", "content": f"Fix this Rattle compiler error and return the complete function:\n```\n{short}\n```"})
    print(f"[FAIL] {crate}::{fn_name}", flush=True)
    return crate, fn_name, None


def main():
    if not API_KEY:
        raise SystemExit("QWEN4_API_KEY not set")
    print(f"Starting Qwen4 Micro-Task Swarm (14 tasks, 4 workers) -> {BASE_URL}", flush=True)
    by_crate = {"vfx_v3": [], "geo_kitbash3d": []}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_micro, c, fn, p) for (c, fn, p) in MICRO_TASKS]
        for f in concurrent.futures.as_completed(futs):
            c, fn, code = f.result()
            if code:
                by_crate[c].append((fn, code))

    all_ok = True
    for crate, items in by_crate.items():
        items.sort(key=lambda x: x[0])
        full_src = HEADER + "\n\n" + "\n\n".join(code for _, code in items) + "\n"
        ok, diag = compile_source(crate, full_src)
        if ok:
            out_path = LIB_DIR / f"{crate}.rt"
            out_path.write_text(full_src)
            print(f"=== ASSEMBLED {crate}.rt: PASS ({len(items)}/7 fns, {len(full_src.splitlines())} lines) ===", flush=True)
        else:
            all_ok = False
            print(f"=== ASSEMBLED {crate}.rt: FAIL ===\n{diag[:500]}", flush=True)
    raise SystemExit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
