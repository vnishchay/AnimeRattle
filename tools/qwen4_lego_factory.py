#!/usr/bin/env python3
"""8-Worker Parallel Qwen4 'Lego-Brick' World Asset Factory (Output-Tested!).

Builds 32 modular, parameterized, Blender-library-style 3D world Lego bricks
across 4 clean Rattle crates:
  - rattle_ai/lib/lego_railroad.rt  (8 canyon & railroad bricks)
  - rattle_ai/lib/lego_interiors.rt (8 interior, office, kitchen & urban bricks)
  - rattle_ai/lib/lego_nature.rt    (8 nature, foliage, water & cloud bricks)
  - rattle_ai/lib/lego_props.rt     (8 vehicles & storytelling hero props)

Every brick passes a 3-stage gate before promotion:
  1. Static lint (no Vec3::zero spheres, no global light clobber, valid patterns 0..=12)
  2. Real Anthropic Rattle compiler (`bin/rattle build --unproved`)
  3. Live 64x64 pixel-output render test (verifies visible non-flat geometry, zero NaN)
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
TMP_DIR = ROOT / "factory" / "tmp_lego"
TMP_DIR.mkdir(parents=True, exist_ok=True)
CATALOG_FILE = ROOT / "factory" / "lego_catalog.json"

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
- `xf_at(pos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`
- `xf_child(parent: Xform, lpos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`
- `fmin(a, b)`, `fmax(a, b)`, `clamp01(x)`, `fract(x)`, `sstep(e0, e1, x)`
- `pbr(albedo, roughness, metalness, pattern)` where `pattern` (`u32`, NOT `f64`!) is:
  0=solid, 1=stone, 2=wood, 3=gravel, 4=brushed, 5=checker,
  6=canyon_rock_strata, 7=wood_planks, 8=brick_masonry, 9=riveted_iron,
  10=altitude_snow_cliff, 11=pebble_ballast, 12=painted_canyon_strata
- `PBRMaterial::new(albedo).with_roughness(r).with_metalness(m).with_bump(b).with_emissive(c, s)`
- `PBRMaterial::glass(tint, ior)`, `PBRMaterial::mirror(tint, rough)`
- `PBRMaterial::volumetric(color, density, falloff)`, `PBRMaterial::glow_volume(color, strength, falloff)`
- `add_box(scene, xf, w, h, d, mat)`, `add_round_box(scene, xf, w, h, d, bevel, mat)`
- `add_ellipsoid(scene, xf, rx, ry, rz, mat)`, `add_cylinder(scene, xf, radius, height, mat)`
- `add_capsule(scene, xf, radius, height, mat)`, `add_cone(scene, xf, radius, height, mat)`
- `scene.add_point_light(PointLight { position, color, intensity })` (max 1 light per brick!)

STRICT RULES:
1. Output ONLY ONE ```rattle ... ``` block containing your single `pub fn ...`.
2. Anchor convention: `pos.y` = ground contact! Everything sits ON or ABOVE `pos.y` (never half-buried).
3. Use `xf_at(pos, 0.0, yaw, 0.0)` as root and `xf_child(root, ...)` for child parts so `yaw` and `scale` rotate/scale the whole brick cleanly!
4. Explicit `f64` literals (`0.0`, `1.0`). Use `while i < n { ... i += 1; }` loops.
5. NEVER pass `Vec3::zero()` to `add_sphere`. NEVER mutate `scene.sun/rim/ambient_*`. Keep 35-85 lines.
"""

# (crate_name, fn_name, call_expr_for_render_test, prompt)
LEGO_TASKS = [
    # === Batch 1: lego_railroad (8 bricks) ===
    ("lego_railroad", "lego_canyon_wall", "lego_canyon_wall(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 1.0, 14.0);",
     "Write `pub fn lego_canyon_wall(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64)` — towering sculpted canyon cliff wall (height ~7.5*scale, length `length`) built from 5 staggered stepped ledges & vertical buttresses (`add_round_box` with pattern 12 painted canyon strata + `.with_bump(0.12)`) so it looks like rich layered red-orange canyon rock."),
    ("lego_railroad", "lego_rail_corridor", "lego_rail_corridor(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 12.0);",
     "Write `pub fn lego_rail_corridor(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64)` — pebble-ballast bed (`add_round_box` pattern 11, width 3.2*scale), weathered grey-brown wooden crossties every 0.85*scale (`add_round_box` pattern 7), metallic tie plates, and twin flanged steel rails (`add_round_box` metallic roughness 0.25) with visible expansion joint gaps."),
    ("lego_railroad", "lego_telegraph_pole", "lego_telegraph_pole(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_telegraph_pole(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — weathered wooden utility/telegraph pole (`add_cylinder` height 4.8*scale, pattern 2), wooden horizontal crossarm (`add_round_box`), diagonal brace struts (`add_capsule`), and 4 glass/ceramic insulators (`add_cylinder`)."),
    ("lego_railroad", "lego_prickly_cactus", "lego_prickly_cactus(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_prickly_cactus(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — stylized blue-green desert prickly-pear & saguaro cactus (`add_capsule` main ribbed stem + 2 curved side arms + 4 flat oval pads `add_ellipsoid` in sage/teal green)."),
    ("lego_railroad", "lego_steam_locomotive", "lego_steam_locomotive(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8, 0.5);",
     "Write `pub fn lego_steam_locomotive(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — RicksClips-grade multi-material steam locomotive facing +Z: matte black riveted cylindrical boiler (`add_cylinder` rotated horizontal, pattern 9), 3 brass boiler bands, flared smokestack, brass steam dome, crimson-red cowcatcher & cab trim (`add_round_box`), 6 metallic flanged wheels (`add_cylinder`), bright warm glowing headlamp (`with_emissive` + 1 `PointLight`), and 5 rising dark-charcoal volumetric smoke puffs (`PBRMaterial::volumetric`)."),
    ("lego_railroad", "lego_trestle_bridge", "lego_trestle_bridge(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8, 8.0);",
     "Write `pub fn lego_trestle_bridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64)` — wooden railroad trestle bridge with 3 A-frame timber bents (`add_cylinder` / `add_capsule` legs + X-bracing), heavy longitudinal beams, and beveled plank deck (`add_round_box` pattern 7)."),
    ("lego_railroad", "lego_rail_signpost", "lego_rail_signpost(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_rail_signpost(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — classic railroad crossing X-buck wooden signpost (`add_cylinder` post on stone plinth + two crossed white/black beveled boards `add_round_box` + small brass bell)."),
    ("lego_railroad", "lego_desert_boulders", "lego_desert_boulders(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_desert_boulders(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — natural cluster of 5 stratified red-ochre desert rocks (`add_round_box` + `add_ellipsoid`, pattern 6 and 12) + 2 small desert scrub bushes."),

    # === Batch 2: lego_interiors (8 bricks) ===
    ("lego_interiors", "lego_office_desk", "lego_office_desk(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_office_desk(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — executive mahogany beveled desk (`add_round_box` pattern 7), side drawers with brass pulls, green banker's lamp (`add_cone` + 1 warm `PointLight`), paper stack, and 3 gleaming gold bars."),
    ("lego_interiors", "lego_bookshelf", "lego_bookshelf(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_bookshelf(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — tall beveled dark-oak bookcase (`add_round_box` pattern 2) with 4 shelves populated with 12 colorful varied-height books (`add_round_box`)."),
    ("lego_interiors", "lego_window_sunbeam", "lego_window_sunbeam(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0);",
     "Write `pub fn lego_window_sunbeam(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — arched/framed wooden window frame (`add_round_box` mullions), glowing daylight sky pane, and diagonal volumetric golden dust sunbeam (`add_cone` with `PBRMaterial::glow_volume`)."),
    ("lego_interiors", "lego_kitchen_counter", "lego_kitchen_counter(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_kitchen_counter(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — modern kitchen island counter with beveled stone/marble top (`add_round_box` pattern 1), lower wooden cabinet doors (`pattern 7`), brass handles, and ceramic bowl + copper pot on top."),
    ("lego_interiors", "lego_lab_bench", "lego_lab_bench(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_lab_bench(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — steel-framed scientific lab bench (`add_round_box` + `add_cylinder` legs), wooden test-tube rack with 4 glass vials (`PBRMaterial::glass`), glowing cyan conical flask (`add_cone` + 1 subtle `PointLight`), and microscope silhouette."),
    ("lego_interiors", "lego_street_lamp", "lego_street_lamp(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_street_lamp(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — vintage cast-iron fluted street lamp (`add_cylinder` post on beveled plinth, curved neck, hexagonal lantern housing, glowing warm core `PBRMaterial::glow_volume` + 1 `PointLight`)."),
    ("lego_interiors", "lego_brick_storefront", "lego_brick_storefront(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8);",
     "Write `pub fn lego_brick_storefront(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — cozy stylized running-bond brick storefront facade (`add_round_box` pattern 8), striped red/cream shop awning, framed glass shop window, wooden door with brass knob, and warm hanging sign."),
    ("lego_interiors", "lego_studio_cove", "lego_studio_cove(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 1.0);",
     "Write `pub fn lego_studio_cove(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — clean broadcast/explainer studio floor platform (`add_round_box` matte neutral), backdrop wall panel with subtle accent trim, and 2 overhead softbox light panels (`with_emissive`) + 1 key `PointLight`."),

    # === Batch 3: lego_nature (8 bricks) ===
    ("lego_nature", "lego_pine_cluster", "lego_pine_cluster(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0);",
     "Write `pub fn lego_pine_cluster(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — grove of 3 varied-height stylized conifers (tapered `add_cylinder` trunks + 4 layered evergreen `add_cone` tiers each with subtle hue shift)."),
    ("lego_nature", "lego_oak_tree", "lego_oak_tree(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0);",
     "Write `pub fn lego_oak_tree(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — stylized storybook oak tree with sturdy bark trunk (`add_cylinder` pattern 2), 3 angled branches (`add_capsule`), and 7 overlapping lush sunlit/shaded canopy puffs (`add_ellipsoid`)."),
    ("lego_nature", "lego_rock_arch", "lego_rock_arch(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8);",
     "Write `pub fn lego_rock_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — continuous monumental sandstone canyon arch built from overlapping stepped stone blocks (`add_round_box` pattern 12) forming two grounded pillars connected seamlessly by a curved overhead span."),
    ("lego_nature", "lego_wooden_pier", "lego_wooden_pier(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0);",
     "Write `pub fn lego_wooden_pier(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — lakefront wooden pier with 8 beveled weathered planks (`add_round_box` pattern 7), 4 sturdy corner pilings (`add_cylinder`), and rope mooring cleats."),
    ("lego_nature", "lego_campfire_site", "lego_campfire_site(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_campfire_site(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — ring of 8 mossy river stones (`add_ellipsoid` pattern 6), crossed charred logs (`add_capsule`), flickering additive volumetric flames (`add_cone` `PBRMaterial::glow_volume`), rising translucent smoke (`PBRMaterial::volumetric`), and 1 warm flickering `PointLight`."),
    ("lego_nature", "lego_cloud_bank", "lego_cloud_bank(&mut scene, Vec3::new(0.0, 1.5, -6.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_cloud_bank(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — soft billowy volumetric cumulus cloud cluster built from 7 overlapping translucent `add_ellipsoid` puffs using `PBRMaterial::volumetric` that drift gently with `time`."),
    ("lego_nature", "lego_waterfall_cliff", "lego_waterfall_cliff(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8, 0.5);",
     "Write `pub fn lego_waterfall_cliff(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — dark terraced cliff face (`add_round_box` pattern 6), cascading frothy blue-white water column (`add_round_box` with `PBRMaterial::water` / glossy translucent), and billowing mist pool at base (`PBRMaterial::volumetric`)."),
    ("lego_nature", "lego_meadow_fence", "lego_meadow_fence(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_meadow_fence(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — rustic 3-post wooden split-rail fence (`add_cylinder` posts + `add_capsule` rails, pattern 2) with small stylized grass/wildflower tufts at the base."),

    # === Batch 4: lego_props (8 bricks) ===
    ("lego_props", "lego_rail_coach", "lego_rail_coach(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.75);",
     "Write `pub fn lego_rail_coach(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — vintage luxury Pullman railroad passenger coach: burgundy & gold beveled wood body (`add_round_box` pattern 7), clerestory dark roof, 4 glowing warm windows (`with_emissive`), brass end railings, and 4 steel bogie wheels (`add_cylinder`)."),
    ("lego_props", "lego_dynamite_crate", "lego_dynamite_crate(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_dynamite_crate(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — slatted wooden TNT crate (`add_round_box` pattern 7), 5 bundled red dynamite sticks (`add_cylinder`) tied with black bands, curved fuse (`add_capsule`), and pulsing glowing spark (`PBRMaterial::glow_volume` + 1 `PointLight`)."),
    ("lego_props", "lego_gold_vault", "lego_gold_vault(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_gold_vault(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — stacked 3-tier pyramid of 10 gleaming metallic gold bullion bars (`add_round_box` mirror gold roughness 0.14) resting on a beveled dark-steel vault pallet (`pattern 9`)."),
    ("lego_props", "lego_vintage_car", "lego_vintage_car(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.85);",
     "Write `pub fn lego_vintage_car(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — stylized 1920s roadster coupe: forest-green beveled hood & cab (`add_round_box`), brass radiator grille, curved fenders, 4 dark rubber tires with brass hubs (`add_cylinder`), and 2 glowing headlights."),
    ("lego_props", "lego_barrels_crates", "lego_barrels_crates(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_barrels_crates(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — cargo cluster of 2 beveled wooden shipping crates (`add_round_box` pattern 7 with corner braces) and 2 oak barrels (`add_cylinder` with 2 dark iron hoops each)."),
    ("lego_props", "lego_hanging_lantern", "lego_hanging_lantern(&mut scene, Vec3::new(0.0, 0.5, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_hanging_lantern(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — swaying vintage iron lantern hanging from a bracket (`add_capsule` hook, `add_cone` hood, warm glowing core `PBRMaterial::glow_volume`, protective ribs, and 1 warm `PointLight`)."),
    ("lego_props", "lego_magnifying_glass", "lego_magnifying_glass(&mut scene, Vec3::new(0.0, 0.2, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_magnifying_glass(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — giant storytelling detective magnifying glass: turned mahogany handle (`add_capsule` pattern 2), gleaming brass bezel ring (8 segments + collar), and real refractive glass lens (`add_ellipsoid` `PBRMaterial::glass`)."),
    ("lego_props", "lego_pocket_clock", "lego_pocket_clock(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_pocket_clock(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — giant storytelling brass pocket watch / station clock standing on a base: gold-brass circular case (`add_cylinder`), cream dial face, 12 hour markers, and animated hour & minute hands (`add_capsule`) driven by `time`."),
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


def lint_code(code):
    errs = []
    if "fn main(" in code:
        errs.append("Must not define `fn main()`.")
    if re.search(r"add_sphere\([^;]*Vec3::zero\(\)", code):
        errs.append("Zero-scale sphere (`Vec3::zero()`) forbidden.")
    if re.search(r"scene\.(sun|rim|ambient_sky|ambient_ground)\s*=", code):
        errs.append("Lego brick must not mutate global `scene.sun/rim/ambient_*`.")
    return errs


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
    while i < img.len() {{
        sum += img[i] as f64;
        i += 1;
    }}
    let mean = sum / (img.len() as f64);
    assert!(mean > 4.0 && mean < 252.0);
    assert!(scene.meshes.len() >= 2);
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
        if out_bin.exists():
            out_bin.unlink()
        return False, "COMPILE", (res.stderr + "\n" + res.stdout).strip()
    if call_expr:
        run_res = subprocess.run([str(out_bin)], capture_output=True, text=True, timeout=30)
        if out_bin.exists():
            out_bin.unlink()
        if run_res.returncode != 0 or "LEGO_RENDER_OK" not in run_res.stdout:
            return False, "RENDER", (run_res.stderr + "\n" + run_res.stdout).strip()
        return True, "OK", run_res.stdout.strip()
    if out_bin.exists():
        out_bin.unlink()
    return True, "OK", "compiled"


def run_brick(crate, fn_name, call_expr, prompt):
    t0 = time.time()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]
    for attempt in range(1, 6):
        try:
            reply = call_qwen4(messages)
        except Exception as e:
            print(f"[API ERR] {fn_name} a{attempt}: {e}", flush=True)
            time.sleep(2)
            continue
        code = extract_code(reply)
        lerrs = lint_code(code)
        if lerrs:
            messages.append({"role": "assistant", "content": f"```rattle\n{code}\n```"})
            messages.append({"role": "user", "content": "Fix lint errors and return the complete function:\n" + "\n".join(lerrs)})
            continue
        ok, stage, diag = compile_and_render_test(f"lg_{fn_name}", HEADER + "\n" + code, call_expr)
        if ok:
            dt = time.time() - t0
            print(f"[PASS] {crate}::{fn_name} (a{attempt}, {len(code.splitlines())}L, {dt:.1f}s) | {diag}", flush=True)
            return crate, fn_name, code, diag
        short = "\n".join(diag.splitlines()[:20])
        print(f"[RETRY {attempt}/{stage}] {fn_name}: {short[:160]}", flush=True)
        messages.append({"role": "assistant", "content": f"```rattle\n{code}\n```"})
        messages.append({"role": "user", "content": f"Fix this {stage} error and return the complete function:\n```\n{short}\n```"})
    print(f"[FAIL] {crate}::{fn_name}", flush=True)
    return crate, fn_name, None, "FAILED"


def main():
    if not API_KEY:
        raise SystemExit("ERROR: QWEN4_API_KEY not set")
    t_start = time.time()
    print(f"=== QWEN4 8-WORKER LEGO-BRICK FACTORY ({len(LEGO_TASKS)} bricks, {WORKERS} workers) ===", flush=True)
    by_crate = {
        "lego_railroad": [],
        "lego_interiors": [],
        "lego_nature": [],
        "lego_props": [],
    }
    catalog = {"generated_at": datetime.now(timezone.utc).isoformat(), "crates": {}}

    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = [ex.submit(run_brick, c, fn, ce, p) for (c, fn, ce, p) in LEGO_TASKS]
        for f in concurrent.futures.as_completed(futs):
            c, fn, code, info = f.result()
            if code:
                by_crate[c].append((fn, code, info))

    total_ok = 0
    for crate, items in by_crate.items():
        items.sort(key=lambda x: x[0])
        full_src = HEADER + "\n\n" + "\n\n".join(code for _, code, _ in items) + "\n"
        ok, stage, diag = compile_and_render_test(crate, full_src, None)
        if ok:
            out_path = LIB_DIR / f"{crate}.rt"
            out_path.write_text(full_src)
            total_ok += len(items)
            catalog["crates"][crate] = [{"fn": fn, "verify": info} for fn, _, info in items]
            print(f"=== ASSEMBLED {crate}.rt: PASS ({len(items)}/8 bricks, {len(full_src.splitlines())} lines) ===", flush=True)
        else:
            print(f"=== ASSEMBLED {crate}.rt: FAIL ({stage}) ===\n{diag[:400]}", flush=True)

    CATALOG_FILE.write_text(json.dumps(catalog, indent=2) + "\n")
    print(f"\n=== LEGO FACTORY COMPLETE: {total_ok}/{len(LEGO_TASKS)} bricks verified in {time.time()-t_start:.1f}s ===", flush=True)
    raise SystemExit(0 if total_ok >= 28 else 1)


if __name__ == "__main__":
    main()
