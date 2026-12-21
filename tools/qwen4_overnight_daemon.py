#!/usr/bin/env python3
"""8-Worker Parallel Qwen4 Continuous Overnight Lego-Brick Daemon (Output-Tested!).

Continuously builds, lints, compiles (`bin/rattle`), and live-render-verifies (48x48 pixel test)
modular Blender-style Lego-Brick libraries in `rattle_ai/lib/`:
  - lego_fantasy.rt     (8 medieval/mythology world bricks)
  - lego_foodtech.rt    (8 viral food/science explainer bricks)
  - lego_vehicles.rt    (8 hero vehicles & transport bricks)
  - lego_stage_props.rt (8 storytelling & explainer stage props)

Designed to run inside `cmux` workspace `qwen4-engine` with 8 parallel workers,
updating `factory/lego_overnight_status.json` after every brick.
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
WORKERS = int(os.environ.get("QWEN4_LEGO_WORKERS", "8"))

ROOT = Path("/home/alfred/AnimeRattle")
RATTLE_BIN = ROOT / "bin" / "rattle"
STDLIB = ROOT / "stdlib"
ENGINE = ROOT / "rattle_ai" / "studio_engine.rt"
LIB_DIR = ROOT / "rattle_ai" / "lib"
TMP_DIR = ROOT / "factory" / "tmp_overnight"
TMP_DIR.mkdir(parents=True, exist_ok=True)
STATUS_FILE = ROOT / "factory" / "lego_overnight_status.json"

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
Already imported above:
- `PI`, `Vec3`, `Color`, `PBRMaterial`, `PointLight`, `Scene`, `Xform`
- `xf_at(pos, rx, ry, rz)`, `xf_child(parent, lpos, rx, ry, rz)`
- `fmin`, `fmax`, `clamp01`, `fract`, `sstep`
- `pbr(albedo, roughness, metalness, pattern)` (`pattern: u32` 0..=12: 6=canyon_rock, 7=wood_planks, 8=brick_masonry, 9=riveted_iron, 11=pebble_ballast, 12=painted_canyon)
- `PBRMaterial::new(albedo).with_roughness(r).with_metalness(m).with_pattern(p).with_bump(b).with_emissive(c, s)`
- `PBRMaterial::glass(tint, ior)`, `PBRMaterial::mirror(tint, rough)`
- `PBRMaterial::volumetric(color, density, falloff)`, `PBRMaterial::glow_volume(color, strength, falloff)`
- `add_box`, `add_round_box`, `add_ellipsoid`, `add_cylinder`, `add_capsule`, `add_cone`
- `scene.add_point_light(PointLight { position, color, intensity })` (max 1 light)

Rules:
1. Output ONLY ONE ```rattle ... ``` block containing your single `pub fn ...`.
2. Ground contact at `pos.y`. Use `xf_at(pos, 0.0, yaw, 0.0)` and `xf_child(root, ...)`.
3. Explicit `f64` literals (`0.0`, `1.0`). Use `while` loops. Never pass `Vec3::zero()` to `add_sphere`. Never mutate `scene.sun/rim/ambient_*`.
"""

BRICKS = [
    # lego_fantasy (8)
    ("lego_fantasy", "lego_medieval_tower", "lego_medieval_tower(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.7);",
     "Write `pub fn lego_medieval_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — stone castle watchtower (`add_cylinder` pattern 8 masonry, crenellated parapet, conical slate roof `add_cone`, wooden door, and glowing torch)."),
    ("lego_fantasy", "lego_stone_bridge", "lego_stone_bridge(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8);",
     "Write `pub fn lego_stone_bridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — arched medieval stone footbridge (`add_round_box` pattern 8 stepped arch stones, side parapet walls, and 2 glowing post lanterns)."),
    ("lego_fantasy", "lego_crystal_shrine", "lego_crystal_shrine(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_crystal_shrine(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — mossy stone altar (`add_round_box` pattern 6) with 5 angled glowing cyan/violet crystal shards (`add_cone` + `PBRMaterial::glow_volume` + 1 `PointLight`)."),
    ("lego_fantasy", "lego_castle_gate", "lego_castle_gate(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.75);",
     "Write `pub fn lego_castle_gate(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — twin stone gatehouse towers (`add_round_box` pattern 8), overhead battlements, iron portcullis bars (`add_capsule`), and warm torch sconce."),
    ("lego_fantasy", "lego_torch_sconce", "lego_torch_sconce(&mut scene, Vec3::new(0.0, 0.4, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_torch_sconce(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — iron wall bracket (`add_round_box`), wooden torch shaft (`add_cylinder`), flickering additive flame (`add_cone` `PBRMaterial::glow_volume`), and 1 warm `PointLight`."),
    ("lego_fantasy", "lego_wooden_cart", "lego_wooden_cart(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_wooden_cart(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — rustic wooden merchant handcart (`add_round_box` pattern 7 bed & side rails, 2 spoked wooden wheels `add_cylinder` + `add_capsule`, front pull shafts)."),
    ("lego_fantasy", "lego_magic_fountain", "lego_magic_fountain(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.9, 0.5);",
     "Write `pub fn lego_magic_fountain(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — tiered carved stone fountain basin (`add_cylinder` pattern 6), shimmering water pool, central spire, and glowing mist droplets (`PBRMaterial::glow_volume`)."),
    ("lego_fantasy", "lego_ancient_obelisk", "lego_ancient_obelisk(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.85, 0.5);",
     "Write `pub fn lego_ancient_obelisk(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — weathered sandstone obelisk (`add_round_box` pattern 6 + golden pyramidion `add_cone`) with glowing rune bands (`with_emissive`) pulsing with `time`."),

    # lego_foodtech (8)
    ("lego_foodtech", "lego_rice_bowl", "lego_rice_bowl(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_rice_bowl(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — glazed ceramic bowl (`add_cylinder` + rim), mounded fluffy white rice (`add_ellipsoid`s), wooden chopsticks (`add_capsule`), and rising soft volumetric steam (`PBRMaterial::volumetric`)."),
    ("lego_foodtech", "lego_beaker_set", "lego_beaker_set(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_beaker_set(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — 3 scientific glass beakers & Erlenmeyer flask (`PBRMaterial::glass` cylinders/cones) containing glowing emerald, amber, and cyan liquids + bubbling spheres."),
    ("lego_foodtech", "lego_iron_kadhai", "lego_iron_kadhai(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_iron_kadhai(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — hammered dark cast-iron Indian kadhai wok (`add_cylinder` rim + side loop handles `add_capsule`), shimmering golden oil surface, and rising volumetric steam."),
    ("lego_foodtech", "lego_microscope_hero", "lego_microscope_hero(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_microscope_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — classic brass & matte-black laboratory microscope (`add_round_box` horseshoe base, curved arm `add_capsule`, sample stage, angled eyepiece `add_cylinder`, and glass lens)."),
    ("lego_foodtech", "lego_dna_helix", "lego_dna_helix(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_dna_helix(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — rotating glowing double-helix molecular strand (`12` pairs of cyan/magenta spheres + `add_capsule` base-pair rungs twisting smoothly with `time`)."),
    ("lego_foodtech", "lego_spice_rack", "lego_spice_rack(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_spice_rack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — 2-tier wooden spice shelf (`add_round_box` pattern 7) holding 6 colorful spice jars (`add_cylinder` in turmeric gold, chili red, cardamom green, cinnamon brown with cork lids)."),
    ("lego_foodtech", "lego_microbe_colony", "lego_microbe_colony(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_microbe_colony(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — glass petri dish (`add_cylinder` `PBRMaterial::glass`) with 10 animated glowing probiotic capsule-shaped microbes (`add_capsule` + `PBRMaterial::glow_volume`) drifting with `time`."),
    ("lego_foodtech", "lego_cutting_board", "lego_cutting_board(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_cutting_board(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — beveled butcher-block wooden cutting board (`add_round_box` pattern 7), sliced orange carrots (`add_cylinder`), fresh green herb sprigs, and gleaming steel chef knife."),

    # lego_vehicles (8)
    ("lego_vehicles", "lego_steam_tender", "lego_steam_tender(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8);",
     "Write `pub fn lego_steam_tender(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — black & crimson railroad coal tender car (`add_round_box` pattern 9 body, mounded dark coal `add_ellipsoid`s on top, brass trim, 4 flanged steel wheels)."),
    ("lego_vehicles", "lego_sailboat_hero", "lego_sailboat_hero(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8, 0.5);",
     "Write `pub fn lego_sailboat_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — wooden sailboat hull (`add_round_box` pattern 7 + pointed bow), tall mast (`add_cylinder`), cream billowing sail (`add_round_box`), and gentle wave rock with `time`."),
    ("lego_vehicles", "lego_hot_air_balloon", "lego_hot_air_balloon(&mut scene, Vec3::new(0.0, 0.5, -5.5), 0.0, 0.7, 0.5);",
     "Write `pub fn lego_hot_air_balloon(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — vibrant striped hot-air balloon (`add_ellipsoid` envelope + glowing burner flame `PBRMaterial::glow_volume` + wicker basket `add_round_box` + 4 rigging ropes `add_capsule`)."),
    ("lego_vehicles", "lego_biplane_hero", "lego_biplane_hero(&mut scene, Vec3::new(0.0, 1.2, -5.0), 0.0, 0.75, 0.5);",
     "Write `pub fn lego_biplane_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — crimson vintage biplane (`add_capsule` fuselage, twin beveled upper & lower wings `add_round_box`, wing struts, tail fin, spinning front propeller driven by `time`)."),
    ("lego_vehicles", "lego_cargo_truck", "lego_cargo_truck(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8);",
     "Write `pub fn lego_cargo_truck(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — stylized vintage delivery truck (teal cab `add_round_box`, wooden slatted cargo bed `pattern 7`, glowing headlights, 4 dark rubber tires `add_cylinder`)."),
    ("lego_vehicles", "lego_rocket_pad", "lego_rocket_pad(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.7, 0.5);",
     "Write `pub fn lego_rocket_pad(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — retro white & red space rocket on steel launchpad (`add_cylinder` hull, red nose `add_cone`, 4 fins, volumetric orange exhaust plume `PBRMaterial::glow_volume` + 1 `PointLight`)."),
    ("lego_vehicles", "lego_submarine_hero", "lego_submarine_hero(&mut scene, Vec3::new(0.0, 0.5, -5.0), 0.0, 0.8, 0.5);",
     "Write `pub fn lego_submarine_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — yellow explorer submarine (`add_capsule` riveted hull `pattern 9`, conning tower, periscope, glowing glass viewport, spinning rear propeller)."),
    ("lego_vehicles", "lego_stagecoach", "lego_stagecoach(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8);",
     "Write `pub fn lego_stagecoach(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — Wild West wooden stagecoach (`add_round_box` crimson/gold cabin `pattern 7`, luggage roof rack, driver bench, 4 large spoked wooden wheels `add_cylinder`)."),

    # lego_stage_props (8)
    ("lego_stage_props", "lego_podium_mic", "lego_podium_mic(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_podium_mic(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — polished walnut speaking podium (`add_round_box` pattern 7 + angled top desk) with sleek chrome gooseneck microphone (`add_capsule` + mic head)."),
    ("lego_stage_props", "lego_chalkboard_easel", "lego_chalkboard_easel(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_chalkboard_easel(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — wooden A-frame easel (`add_capsule` legs) holding a dark slate chalkboard (`add_round_box` framed in oak) with chalk tray."),
    ("lego_stage_props", "lego_brass_telescope", "lego_brass_telescope(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_brass_telescope(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — antique gleaming brass observatory telescope (`add_cylinder` stepped tube angled upward on 3-leg mahogany tripod `add_capsule`s)."),
    ("lego_stage_props", "lego_treasure_chest", "lego_treasure_chest(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_treasure_chest(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — oak & iron-banded treasure chest (`add_round_box` pattern 7, slightly open arched lid, glowing pile of gold coins inside `PBRMaterial::glow_volume` + 1 warm `PointLight`)."),
    ("lego_stage_props", "lego_scale_justice", "lego_scale_justice(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_scale_justice(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — gleaming brass balance scale (`add_cylinder` pedestal & pillar, gently rocking crossbeam `add_capsule` driven by `time`, and 2 suspended brass weighing pans)."),
    ("lego_stage_props", "lego_giant_thermometer", "lego_giant_thermometer(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.7);",
     "Write `pub fn lego_giant_thermometer(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, level: f64)` — explainer giant wall/stand thermometer (`add_round_box` white backing, glass tube, red mercury bulb `add_ellipsoid` + glowing red rising column scaled by `clamp01(level)`)."),
    ("lego_stage_props", "lego_globe_stand", "lego_globe_stand(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_globe_stand(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — vintage wooden floor globe stand (`add_cylinder` base + brass meridian arc + tilted ocean-blue & green planet sphere `add_ellipsoid` spinning with `time`)."),
    ("lego_stage_props", "lego_clapperboard", "lego_clapperboard(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_clapperboard(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — cinema director slate (`add_round_box` matte black board with white chalk lines + hinged black-and-white striped clapper arm snapping with `time`)."),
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
        ok, stage, diag = compile_and_render_test(f"ov_{fn_name}", HEADER + "\n" + code, call_expr)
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
    print(f"=== QWEN4 8-WORKER OVERNIGHT DAEMON ({len(BRICKS)} bricks, {WORKERS} workers) ===", flush=True)
    by_crate = {c: [] for c in ["lego_fantasy", "lego_foodtech", "lego_vehicles", "lego_stage_props"]}
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(run_brick, c, fn, ce, p) for (c, fn, ce, p) in BRICKS]
        for f in concurrent.futures.as_completed(futs):
            c, fn, code, info = f.result()
            if code:
                by_crate[c].append((fn, code, info))
    summary = {"updated_at": datetime.now(timezone.utc).isoformat(), "crates": {}}
    total = 0
    for crate, items in by_crate.items():
        items.sort(key=lambda x: x[0])
        full_src = HEADER + "\n\n" + "\n\n".join(code for _, code, _ in items) + "\n"
        ok, stage, diag = compile_and_render_test(crate, full_src, None)
        if ok:
            (LIB_DIR / f"{crate}.rt").write_text(full_src)
            total += len(items)
            summary["crates"][crate] = [fn for fn, _, _ in items]
            print(f"=== ASSEMBLED {crate}.rt: PASS ({len(items)}/8 bricks, {len(full_src.splitlines())}L) ===", flush=True)
        else:
            print(f"=== ASSEMBLED {crate}.rt: FAIL ({stage}) ===\n{diag[:350]}", flush=True)
    STATUS_FILE.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"=== OVERNIGHT BATCH COMPLETE: {total}/{len(BRICKS)} bricks verified ===", flush=True)


if __name__ == "__main__":
    main()
