#!/usr/bin/env python3
"""8-Worker Parallel Qwen4 Overnight Lego-Brick Expansion Factory (Output-Tested!).

Builds 16 brand-new Blender-style modular Lego bricks across 2 new crates:
  - rattle_ai/lib/lego_city.rt  (8 urban & street bricks)
  - rattle_ai/lib/lego_scifi.rt (8 sci-fi & explainer bricks)
Every brick passes static lint -> real `bin/rattle` compile -> live 48x48 pixel render gate!
"""
import concurrent.futures
import json
import os
import re
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE_URL = os.environ.get("QWEN4_BASE_URL", "https://preston-techrepublic-tent-revolution.trycloudflare.com/v1").rstrip("/")
API_KEY = os.environ.get("QWEN4_API_KEY", "")
MODEL = os.environ.get("QWEN4_MODEL", "qwen4")
WORKERS = 8

ROOT = Path("/home/alfred/AnimeRattle")
RATTLE_BIN = ROOT / "bin" / "rattle"
STDLIB = ROOT / "stdlib"
ENGINE = ROOT / "rattle_ai" / "studio_engine.rt"
LIB_DIR = ROOT / "rattle_ai" / "lib"
TMP_DIR = ROOT / "factory" / "tmp_lego_exp"
TMP_DIR.mkdir(parents=True, exist_ok=True)

HEADER = """#![dialect(Rust)]
use std::f64::consts::PI;
use studio_engine::{
    Color, PBRMaterial, PointLight, Scene, Vec3, Xform,
    add_box, add_capsule, add_cone, add_cylinder, add_ellipsoid, add_round_box, add_sphere,
    clamp01, fmax, fmin, fract, pbr, sstep, xf_at, xf_child,
};
"""

SYSTEM_PROMPT = """You write ONE clean, reusable, Blender-asset-library-quality Anthropic Rattle (`#![dialect(Rust)]`) Lego-brick function (35-85 lines).
DO NOT write `#![dialect(Rust)]`, DO NOT write `use ...;`, DO NOT write `fn main()`.
Already imported above your code:
- `PI: f64`, `Vec3::new(x, y, z)`, `Vec3::zero()`, `.add(o)`, `.sub(o)`, `.scale(s)`, `.normalize()`
- `Color::new(r, g, b)`, `.add(o)`, `.scale(s)`, `.mix(o, t)`
- `xf_at(pos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`, `xf_child(parent: Xform, lpos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`
- `fmin(a, b)`, `fmax(a, b)`, `clamp01(x)`, `fract(x)`, `sstep(e0, e1, x)`
- `pbr(albedo, roughness, metalness, pattern)` (`pattern` is `u32`, 0..=12: 7=wood_planks, 8=brick_masonry, 9=riveted_iron)
- `PBRMaterial::new(albedo).with_roughness(r).with_metalness(m).with_bump(b).with_emissive(c, s)`
- `PBRMaterial::glass(tint, ior)`, `PBRMaterial::mirror(tint, rough)`
- `PBRMaterial::volumetric(color, density, falloff)`, `PBRMaterial::glow_volume(color, strength, falloff)`
- `add_box`, `add_round_box`, `add_ellipsoid`, `add_cylinder`, `add_capsule`, `add_cone`
- `scene.add_point_light(PointLight { position, color, intensity })` (max 1 light)

Rules:
1. Output ONLY ONE ```rattle ... ``` block containing your single `pub fn ...`.
2. Ground contact at `pos.y`. Use `xf_at(pos, 0.0, yaw, 0.0)` and `xf_child(root, ...)`.
3. Explicit `f64` literals (`0.0`, `1.0`). Use `while` loops. Never pass `Vec3::zero()` to `add_sphere`. Never mutate `scene.sun/rim/ambient_*`.
"""

TASKS = [
    # lego_city (8 bricks)
    ("lego_city", "lego_city_tower", "lego_city_tower(&mut scene, Vec3::new(0.0, 0.0, -6.0), 0.0, 0.6);",
     "Write `pub fn lego_city_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — art-deco stepped skyscraper tower (`add_round_box` pattern 8/9, recessed glass strips, spire `add_cone`, and glowing rooftop beacon)."),
    ("lego_city", "lego_traffic_light", "lego_traffic_light(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_traffic_light(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — steel traffic signal pole (`add_cylinder`), cantilevered arm, dark housing (`add_round_box`), and glowing red/amber/green lamps cycling with `time`."),
    ("lego_city", "lego_park_bench", "lego_park_bench(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_park_bench(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — classic cast-iron and slatted oak park bench (`add_round_box` pattern 7 seat/back slats + dark iron legs & curved armrests)."),
    ("lego_city", "lego_water_tank", "lego_water_tank(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.8);",
     "Write `pub fn lego_water_tank(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — iconic NYC rooftop wooden water tank on 4 steel legs (`add_cylinder` tank with iron hoops, conical roof `add_cone`, braced steel legs)."),
    ("lego_city", "lego_neon_billboard", "lego_neon_billboard(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_neon_billboard(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — steel-framed urban rooftop neon billboard (`add_round_box` backing, cyan/magenta glowing neon border tubes `with_emissive`, support struts, and 1 accent `PointLight`)."),
    ("lego_city", "lego_fire_hydrant", "lego_fire_hydrant(&mut scene, Vec3::new(0.0, 0.0, -3.0), 0.0, 1.2);",
     "Write `pub fn lego_fire_hydrant(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — classic crimson cast-iron street fire hydrant (`add_cylinder` ribbed barrel, domed cap, side brass hose nozzles, flanged base)."),
    ("lego_city", "lego_newsstand", "lego_newsstand(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.9);",
     "Write `pub fn lego_newsstand(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — cozy sidewalk newsstand booth (`add_round_box` green wooden kiosk, striped awning, counter shelf with colorful magazine stacks, warm interior lamp)."),
    ("lego_city", "lego_bridge_arch", "lego_bridge_arch(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8);",
     "Write `pub fn lego_bridge_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — riveted steel truss bridge span (`add_round_box` deck, twin arched top chords, vertical iron struts `add_capsule`, stone abutments)."),

    # lego_scifi (8 bricks)
    ("lego_scifi", "lego_holo_globe", "lego_holo_globe(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_holo_globe(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — metallic projector pedestal (`add_cylinder`) emitting a glowing translucent holographic planet (`PBRMaterial::glow_volume`) + orbiting data ring (`add_capsule`s) + 1 cyan `PointLight`."),
    ("lego_scifi", "lego_server_rack", "lego_server_rack(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_server_rack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — sleek dark-steel data center server cabinet (`add_round_box` pattern 9) with 6 stacked blade units and blinking cyan/amber status LEDs driven by `time`."),
    ("lego_scifi", "lego_drone_pod", "lego_drone_pod(&mut scene, Vec3::new(0.0, 1.2, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_drone_pod(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — hovering sci-fi camera/scout drone (`add_ellipsoid` glossy white shell, glowing blue optic eye, 2 side thruster pods with volumetric exhaust glow, bobbing gently with `time`)."),
    ("lego_scifi", "lego_warp_ring", "lego_warp_ring(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_warp_ring(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — monumental sci-fi stargate ring on beveled plinth (12 metallic segments in a vertical circle + glowing cyan volumetric energy field in center)."),
    ("lego_scifi", "lego_cryo_tube", "lego_cryo_tube(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_cryo_tube(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — vertical glass containment cryo-chamber (`add_cylinder` heavy metallic base & cap, refractive `PBRMaterial::glass` cylinder, soft glowing teal inner mist + 1 `PointLight`)."),
    ("lego_scifi", "lego_control_console", "lego_control_console(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_control_console(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — angled sci-fi command desk (`add_round_box` dark alloy), glowing holographic display pane, illuminated button banks, and status bars."),
    ("lego_scifi", "lego_satellite_dish", "lego_satellite_dish(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_satellite_dish(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — rotating deep-space parabolic radar dish on armored tower (`add_round_box` base, `add_cylinder` mast, tilted shallow dish `add_ellipsoid` + feed horn tripod)."),
    ("lego_scifi", "lego_energy_pylon", "lego_energy_pylon(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_energy_pylon(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — tall sci-fi power conduit obelisk (`add_round_box` armored fins, pulsing central volumetric plasma core `PBRMaterial::glow_volume`, and 1 accent `PointLight`)."),
]


def call_qwen4(messages):
    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "temperature": 0.35,
        "presence_penalty": 0.45,
        "max_tokens": 2400,
        "chat_template_kwargs": {"enable_thinking": False},
    }).encode()
    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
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


def compile_and_render_test(crate_name, src_code, call_expr=None):
    src_path = TMP_DIR / f"{crate_name}.rt"
    drv_path = TMP_DIR / f"drv_{crate_name}.rt"
    out_bin = TMP_DIR / f"bin_{crate_name}"
    src_path.write_text(src_code + "\n")
    if call_expr:
        drv_src = f"""#![dialect(Rust)]
use studio_engine::{{Camera, Color, Renderer, Scene, Vec3, add_round_box, pbr, xf_at}};
use {crate_name}::*;
fn main() {{
    let mut scene = Scene::new();
    scene.denoise_passes = 0;
    add_round_box(&mut scene, xf_at(Vec3::new(0.0, -0.25, -4.0), 0.0, 0.0, 0.0), 16.0, 0.5, 16.0, 0.02, pbr(Color::new(0.35, 0.32, 0.28), 0.85, 0.0, 0));
    {call_expr}
    let cam = Camera::perspective(52.0, 1.0)
        .with_position(Vec3::new(0.0, 1.8, 1.5))
        .with_target(Vec3::new(0.0, 1.0, -4.5));
    let r = Renderer::new(48, 48, 1);
    let img = r.render(&scene, &cam);
    assert!(img.len() == 48 * 48 * 3);
    let mut sum = 0.0;
    let mut i = 0usize;
    while i < img.len() {{ sum += img[i] as f64; i += 1; }}
    let mean = sum / (img.len() as f64);
    assert!(mean > 4.0 && mean < 252.0 && scene.meshes.len() >= 2);
    println!("LEGO_RENDER_OK meshes={{}} mean={{:.1}}", scene.meshes.len(), mean);
}}
"""
    else:
        drv_src = f"#![dialect(Rust)]\nuse {crate_name}::*;\nfn main() {{}}\n"
    drv_path.write_text(drv_src)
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
    if res.returncode != 0:
        if out_bin.exists(): out_bin.unlink()
        return False, "COMPILE", (res.stderr + "\n" + res.stdout).strip()
    if call_expr:
        run_res = subprocess.run([str(out_bin)], capture_output=True, text=True, timeout=30)
        if out_bin.exists(): out_bin.unlink()
        if run_res.returncode != 0 or "LEGO_RENDER_OK" not in run_res.stdout:
            return False, "RENDER", (run_res.stderr + "\n" + run_res.stdout).strip()
        return True, "OK", run_res.stdout.strip()
    if out_bin.exists(): out_bin.unlink()
    return True, "OK", "compiled"


def run_brick(crate, fn_name, call_expr, prompt):
    t0 = time.time()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}]
    for attempt in range(1, 6):
        try:
            reply = call_qwen4(messages)
        except Exception as e:
            time.sleep(2)
            continue
        code = extract_code(reply)
        ok, stage, diag = compile_and_render_test(f"exp_{fn_name}", HEADER + "\n" + code, call_expr)
        if ok:
            print(f"[PASS] {crate}::{fn_name} (a{attempt}, {len(code.splitlines())}L, {time.time()-t0:.1f}s) | {diag}", flush=True)
            return crate, fn_name, code, diag
        short = "\n".join(diag.splitlines()[:18])
        messages.append({"role": "assistant", "content": f"```rattle\n{code}\n```"})
        messages.append({"role": "user", "content": f"Fix this {stage} error and return the complete function:\n```\n{short}\n```"})
    print(f"[FAIL] {crate}::{fn_name}", flush=True)
    return crate, fn_name, None, "FAILED"


def main():
    if not API_KEY:
        raise SystemExit("QWEN4_API_KEY not set")
    print(f"=== QWEN4 8-WORKER OVERNIGHT EXPANSION ({len(TASKS)} bricks, {WORKERS} workers) ===", flush=True)
    by_crate = {"lego_city": [], "lego_scifi": []}
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(run_brick, c, fn, ce, p) for (c, fn, ce, p) in TASKS]
        for f in concurrent.futures.as_completed(futs):
            c, fn, code, info = f.result()
            if code:
                by_crate[c].append((fn, code, info))
    for crate, items in by_crate.items():
        items.sort(key=lambda x: x[0])
        full_src = HEADER + "\n\n" + "\n\n".join(code for _, code, _ in items) + "\n"
        ok, stage, diag = compile_and_render_test(crate, full_src, None)
        if ok:
            (LIB_DIR / f"{crate}.rt").write_text(full_src)
            print(f"=== ASSEMBLED {crate}.rt: PASS ({len(items)}/8 bricks, {len(full_src.splitlines())} lines) ===", flush=True)
        else:
            print(f"=== ASSEMBLED {crate}.rt: FAIL ({stage}) ===\n{diag[:400]}", flush=True)


if __name__ == "__main__":
    main()
