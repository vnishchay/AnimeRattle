#!/usr/bin/env python3
"""Parallel Qwen4 v3.0 Library Builder -> Real Anthropic Rattle Compiler + Lint Gate.

Generates, lints, and compiles the 4 AnimeRattle v3.0 library crates in parallel:
  1. rattle_ai/lib/vfx_v3.rt        (volumetric/additive/alpha VFX)
  2. rattle_ai/lib/geo_kitbash3d.rt (RoundBox/Cylinder/Capsule/Cone hero builders)
  3. rattle_ai/lib/director_v3.rt   (Shot/Timeline + cinematic DOF/roll camera rigs)
  4. rattle_ai/lib/mograph_v3.rt    (smooth anti-aliased SDF stroke font & normalized UI)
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
TMP_DIR = ROOT / "factory" / "tmp_v3_build"
TMP_DIR.mkdir(parents=True, exist_ok=True)

STUDIO_V3_API = """
You are writing a production Anthropic Rattle (`#![dialect(Rust)]`) library crate that imports `studio_engine`.
Begin the file with `#![dialect(Rust)]` and `use std::f64::consts::PI;` (if needed) and `use studio_engine::{...};` importing ONLY the exact symbols you use from `studio_engine`:

EXACT `studio_engine` v3.0 public API:
- Types: `Vec3`, `Color`, `Mat3`, `Xform`, `PBRMaterial`, `Mesh`, `Scene`, `Camera`, `PointLight`, `DirectionalLight`
- Constants: `BLEND_OPAQUE`, `BLEND_ALPHA`, `BLEND_ADDITIVE`, `BLEND_VOLUMETRIC`, `SKY_SUNSET`, `SKY_ALPINE_NOON`, `SKY_NIGHT_AURORA`, `SKY_NEON_CYBER`, `SKY_STUDIO_COVE`, `SKY_CUSTOM`, `WIDTH`, `HEIGHT`, `FPS`, `FRAMES`
- Math helpers: `fmin(a: f64, b: f64) -> f64`, `fmax(a: f64, b: f64) -> f64`, `clamp01(x: f64) -> f64`, `fract(x: f64) -> f64`, `sstep(e0: f64, e1: f64, x: f64) -> f64`, `shot_u(t: f64, start: f64, end: f64) -> f64`, `ease_in_out(t: f64) -> f64`, `ease_out_cubic(t: f64) -> f64`, `lerp_f64(a: f64, b: f64, t: f64) -> f64`, `lerp_vec3(a: Vec3, b: Vec3, t: f64) -> Vec3`
- `Vec3::new(x, y, z)`, `Vec3::zero()`, `.add(o)`, `.sub(o)`, `.scale(s)`, `.dot(o)`, `.cross(o)`, `.length()`, `.normalize()`
- `Color::new(r, g, b)`, `Color::zero()`, `.add(o)`, `.scale(s)`, `.mul(o)`, `.mix(o, t)`
- `xf_at(pos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`
- `xf_child(parent: Xform, lpos: Vec3, rx: f64, ry: f64, rz: f64) -> Xform`
- `PBRMaterial::new(albedo)`, `.with_roughness(r)`, `.with_metalness(m)`, `.with_emissive(color, strength)`, `.with_pattern(p)` (0..=5), `.with_bump(s)`, `.with_transmission(t, ior)`, `.with_water(amp)`, `.with_alpha(alpha)`, `.with_additive(strength, falloff)`, `.with_volumetric(density, falloff)`
- `PBRMaterial::glass(tint, ior)`, `PBRMaterial::mirror(tint, roughness)`, `PBRMaterial::water(tint)`, `PBRMaterial::volumetric(color, density, falloff)`, `PBRMaterial::glow_volume(color, strength, falloff)`, `PBRMaterial::translucent(albedo, opacity)`, `pbr(albedo, roughness, metalness, pattern)`
- Primitives (all take `scene: &mut Scene, xf: Xform, ..., mat: PBRMaterial`):
  - `add_box(scene, xf, w, h, d, mat)`
  - `add_round_box(scene, xf, w, h, d, bevel, mat)`
  - `add_sphere(scene, xf, radius, scale: Vec3, mat)`  (NEVER pass `Vec3::zero()` for scale!)
  - `add_ellipsoid(scene, xf, rx, ry, rz, mat)`
  - `add_cylinder(scene, xf, radius, height, mat)`
  - `add_capsule(scene, xf, radius, height, mat)`
  - `add_cone(scene, xf, radius, height, mat)`
- `Camera::perspective(fov_deg, aspect).with_position(eye).with_target(target).with_roll(rad).with_dof(aperture, focus_dist)`
- `scene.add_point_light(PointLight { position, color, intensity })`

STRICT RATTLE COMPILER RULES:
1. Output ONLY pure Rattle code inside ONE ```rattle ... ``` block (no prose outside).
2. Always use explicit `f64` literals (`0.0`, `1.0`, `2.0`). Never mix `i32`/`usize`/`f64` without explicit `as f64` / `as i32` / `as usize`.
3. Use simple `while` loops with explicit `i += 1;` (no `for x in 0..n` ranges, no iterator closures, no `format!`, no `println!`).
4. Do NOT write `fn main()`. All exported functions must be `pub fn`.
5. Keep code clean, modular, deterministic, and 150-320 lines.
6. NEVER mutate `scene.sun`, `scene.rim`, `scene.ambient_sky`, or `scene.ambient_ground` inside prop/VFX functions.
7. NEVER pass `Vec3::zero()` to `add_sphere` scale.
"""

TASKS = [
    {
        "name": "vfx_v3",
        "path": LIB_DIR / "vfx_v3.rt",
        "prompt": """Write `rattle_ai/lib/vfx_v3.rt` — AnimeRattle v3.0 Volumetric & Translucent VFX Library.
Use `PBRMaterial::glow_volume`, `PBRMaterial::volumetric`, `PBRMaterial::translucent`, `add_cone`, `add_capsule`, `add_ellipsoid`, `add_cylinder` so every effect is silky, glowing, and translucent (ZERO opaque solid blobs!).
Export these exact public functions:
1. `pub fn add_aurora_volumetric(scene: &mut Scene, y_base: f64, z_pos: f64, time: f64)` — flowing emerald/cyan/violet additive volumetric sky curtains (18-24 soft capsules/ellipsoids, undulating in `time`).
2. `pub fn add_portal_volumetric(scene: &mut Scene, center: Vec3, radius: f64, time: f64)` — concentric additive energy core + orbiting rune sparks + subtle cyan/magenta point light (1 light max).
3. `pub fn add_campfire_volumetric(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)` — crossed charred logs (`add_capsule`), flickering additive flame tongues (`add_cone`/`add_ellipsoid`), rising volumetric grey-warm smoke puffs (`PBRMaterial::volumetric`), and 1 warm flickering point light.
4. `pub fn add_godray_cone(scene: &mut Scene, origin: Vec3, rx: f64, rz: f64, radius: f64, length: f64, color: Color, strength: f64)` — soft translucent volumetric light shaft using `add_cone` with `PBRMaterial::glow_volume`.
5. `pub fn add_smoke_plume(scene: &mut Scene, origin: Vec3, wind: Vec3, scale: f64, count: i32, time: f64)` — billowing rising soft volumetric smoke puffs that expand and fade with height.
6. `pub fn add_mist_pool(scene: &mut Scene, center: Vec3, radius: f64, color: Color, time: f64)` — low ground-hugging translucent mist layer using `PBRMaterial::volumetric`.
7. `pub fn add_energy_ring(scene: &mut Scene, center: Vec3, radius: f64, color: Color, time: f64)` — glowing additive shockwave/rune ring of capsules around `center`.
""",
    },
    {
        "name": "geo_kitbash3d",
        "path": LIB_DIR / "geo_kitbash3d.rt",
        "prompt": """Write `rattle_ai/lib/geo_kitbash3d.rt` — AnimeRattle v3.0 Parametric 3D Hero Architecture & Prop Kitbash Library.
Leverage the new v3.0 primitives (`add_round_box`, `add_cylinder`, `add_capsule`, `add_cone`) + `.with_bump(...)` so every prop has beveled specular edges and sculpted silhouettes (anchor convention: `pos.y` = ground contact!).
Export these exact public functions:
1. `pub fn add_pine_tree_v3(scene: &mut Scene, pos: Vec3, height: f64, seed: f64)` — tapered cylinder trunk + 4 layered `add_cone` foliage tiers with slight organic sway/variation.
2. `pub fn add_torii_gate_v3(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — vermilion lacquered `add_cylinder` pillars on dark stone `add_round_box` plinths, curved kasagi top beam (`add_round_box`), nuki tie-beam, and central tablet.
3. `pub fn add_lantern_post_v3(scene: &mut Scene, pos: Vec3, height: f64, glow: Color)` — bevel-base stone/iron post (`add_round_box` + `add_cylinder`), lantern cage, warm glowing core (`PBRMaterial::glow_volume`), cone cap (`add_cone`), and 1 point light.
4. `pub fn add_stone_column_v3(scene: &mut Scene, pos: Vec3, radius: f64, height: f64)` — beveled plinth (`add_round_box`), bumped marble cylinder shaft (`add_cylinder` with `.with_bump(0.08)`), torus-like ring collars, and beveled capital.
5. `pub fn add_hero_pedestal_v3(scene: &mut Scene, pos: Vec3, radius: f64, height: f64, accent: Color)` — multi-tier museum/sci-fi showcase pedestal (`add_cylinder` + `add_round_box`) with glowing accent ring.
6. `pub fn add_locomotive_wheel_v3(scene: &mut Scene, pos: Vec3, yaw: f64, radius: f64, spin: f64)` — metallic flanged wheel (`add_cylinder`), hub, counterweight, and 8 radial spokes (`add_capsule`) rotated by `spin`.
7. `pub fn add_wooden_dock_v3(scene: &mut Scene, pos: Vec3, width: f64, length: f64, planks: i32)` — beveled timber planks (`add_round_box` with wood pattern 2 + bump) supported by weathered `add_cylinder` pilings.
""",
    },
    {
        "name": "director_v3",
        "path": LIB_DIR / "director_v3.rt",
        "prompt": """Write `rattle_ai/lib/director_v3.rt` — AnimeRattle v3.0 Cinematic Director, Shot Timeline & Camera Rig Library.
Leverage `Camera::perspective(fov, aspect).with_position(eye).with_target(target).with_roll(rad).with_dof(aperture, focus_dist)` and `studio_engine` easing helpers (`shot_u`, `ease_in_out`, `ease_out_cubic`, `lerp_f64`, `lerp_vec3`).
Export these exact public structs & functions:
1. `#[derive(Clone, Copy)] pub struct ShotEval { pub shot_id: i32, pub local_t: f64, pub u: f64, pub fade: f64 }`
2. `pub fn eval_timeline_4(t: f64, d0: f64, d1: f64, d2: f64, d3: f64) -> ShotEval` — evaluates a 4-shot sequence returning active `shot_id` (0..=3), `local_t`, normalized `u` in `0..1`, and smooth edge `fade` (`0..1`).
3. `pub fn cam_orbit(target: Vec3, radius: f64, height: f64, start_angle: f64, end_angle: f64, fov: f64, aspect: f64, u: f64) -> Camera` — smooth eased orbital arc around `target`.
4. `pub fn cam_push_in(eye_start: Vec3, eye_end: Vec3, target: Vec3, fov_start: f64, fov_end: f64, aspect: f64, u: f64) -> Camera` — eased push-in / pull-back with subtle FOV shift.
5. `pub fn cam_crane_reveal(target: Vec3, radius: f64, y_start: f64, y_end: f64, angle: f64, fov: f64, aspect: f64, u: f64) -> Camera` — vertical crane reveal rising from low hero to high establishing view.
6. `pub fn cam_dolly_zoom(target: Vec3, dist_start: f64, dist_end: f64, base_fov: f64, height: f64, aspect: f64, u: f64) -> Camera` — vertigo/Hitchcock dolly zoom keeping subject size constant while warping perspective.
7. `pub fn cam_with_handheld(cam: Camera, time: f64, amp: f64) -> Camera` — adds organic multi-frequency handheld position sway + subtle roll tremor.
8. `pub fn cam_with_rack_focus(cam: Camera, focus_start: f64, focus_end: f64, aperture: f64, u: f64) -> Camera` — smooth thin-lens rack focus transition using `.with_dof(aperture, focus)`.
""",
    },
    {
        "name": "mograph_v3",
        "path": LIB_DIR / "mograph_v3.rt",
        "prompt": """Write `rattle_ai/lib/mograph_v3.rt` — AnimeRattle v3.0 Clean Anti-Aliased Vector Motion Graphics & Normalized Typography Library.
Instead of a blocky 5x7 pixel bitmap font, render crisp **anti-aliased SDF capsule-stroke vector letters** (`A`-`Z`, `0`-`9`, space, `.`, `:`, `-`, `!`, `/`, `%`, `+`) with smooth alpha edges and soft drop-shadow!
All screen-space helpers should also support resolution-independent normalized coordinates `(nx, ny)` in `0.0..1.0` so UI scales cleanly across 180x320, 360x640, and 1080x1920!
Export these exact public functions:
1. `pub fn draw_vector_text(rgb: &mut Vec<u8>, w: usize, h: usize, text: &str, nx: f64, ny: f64, size_frac: f64, fill: Color, shadow: Color)` — centered smooth SDF stroke text at normalized `(nx, ny)` with height `size_frac * (h as f64)` and soft drop shadow.
2. `pub fn draw_glass_pill(rgb: &mut Vec<u8>, w: usize, h: usize, text: &str, nx: f64, ny: f64, size_frac: f64, bg: Color, border: Color, fg: Color, bg_alpha: f64)` — anti-aliased rounded pill with semi-transparent glass background, crisp 1.5px border, and centered vector text.
3. `pub fn draw_lower_third(rgb: &mut Vec<u8>, w: usize, h: usize, title: &str, subtitle: &str, accent: Color, progress: f64)` — animated slide-in cinematic lower-third bar at the bottom-left with accent stripe + title + subtitle.
4. `pub fn draw_progress_bar(rgb: &mut Vec<u8>, w: usize, h: usize, progress: f64, accent: Color)` — sleek thin anti-aliased progress bar along the bottom edge.
5. `pub fn draw_letterbox(rgb: &mut Vec<u8>, w: usize, h: usize, bar_frac: f64)` — smooth cinema letterbox bars top & bottom.
Remember: `rgb` is RGB24 `u8` buffer of length `w * h * 3`. Clamp pixel bounds safely (`x >= 0 && x < w as i32`) and use `sstep` for smooth anti-aliasing!
""",
    },
]


def call_qwen4(messages):
    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 4500,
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
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode())
    msg = data["choices"][0]["message"]
    return (msg.get("content") or msg.get("reasoning_content") or "").strip()


def extract_code(text):
    m = re.search(r"```(?:rattle|rust)?\s*\n(.*?)```", text, re.S)
    code = (m.group(1) if m else text).strip()
    lines = [l for l in code.splitlines() if not l.strip().startswith("```")]
    return "\n".join(lines).strip()


def lint_code(name, code):
    errs = []
    if "#![dialect(Rust)]" not in code:
        errs.append("Missing `#![dialect(Rust)]` header.")
    if "fn main(" in code:
        errs.append("Library crate must not define `fn main()`.")
    if re.search(r"add_sphere\([^;]*Vec3::zero\(\)", code):
        errs.append("Zero-scale sphere detected (`Vec3::zero()` in `add_sphere`).")
    if re.search(r"scene\.(sun|rim|ambient_sky|ambient_ground)\s*=", code):
        errs.append("Library must not overwrite global `scene.sun/rim/ambient_*`.")
    return errs


def compile_check(name, code):
    src_path = TMP_DIR / f"{name}.rt"
    driver_path = TMP_DIR / f"check_{name}.rt"
    out_bin = TMP_DIR / f"check_{name}_bin"
    src_path.write_text(code + "\n")
    driver_path.write_text(f"#![dialect(Rust)]\nuse {name}::*;\nfn main() {{}}\n")
    cmd = [
        str(RATTLE_BIN), "build", "--unproved",
        "--crate-name", f"check_{name}",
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
        f"{name}={src_path},studio_engine,core,std",
        f"check_{name}={driver_path},studio_engine,{name},core,std",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if out_bin.exists():
        out_bin.unlink()
    return res.returncode == 0, (res.stderr + "\n" + res.stdout).strip()


def build_task(task):
    name = task["name"]
    t0 = time.time()
    messages = [
        {"role": "system", "content": STUDIO_V3_API},
        {"role": "user", "content": task["prompt"]},
    ]
    for attempt in range(1, 6):
        print(f"[{name}] attempt {attempt}/5 -> calling qwen4...", flush=True)
        try:
            reply = call_qwen4(messages)
        except Exception as e:
            print(f"[{name}] API error on attempt {attempt}: {e}", flush=True)
            time.sleep(3)
            continue
        code = extract_code(reply)
        lint_errs = lint_code(name, code)
        if lint_errs:
            err_msg = "LINT ERRORS:\n" + "\n".join(lint_errs)
            print(f"[{name}] attempt {attempt} lint failed: {lint_errs}", flush=True)
            messages.append({"role": "assistant", "content": f"```rattle\n{code}\n```"})
            messages.append({"role": "user", "content": f"Fix these lint errors and return the full corrected crate:\n{err_msg}"})
            continue
        ok, diag = compile_check(name, code)
        if ok:
            task["path"].write_text(code + "\n")
            dt = time.time() - t0
            lines = len(code.splitlines())
            print(f"[{name}] PASS in {dt:.1f}s (attempt {attempt}, {lines} lines) -> {task['path']}", flush=True)
            return name, True, f"PASS ({lines} lines, attempt {attempt}, {dt:.1f}s)"
        short_diag = "\n".join(diag.splitlines()[:35])
        print(f"[{name}] attempt {attempt} compile failed:\n{short_diag[:400]}", flush=True)
        messages.append({"role": "assistant", "content": f"```rattle\n{code}\n```"})
        messages.append({
            "role": "user",
            "content": f"The Rattle compiler failed with:\n```\n{short_diag}\n```\nFix EVERY compiler error and return the complete corrected crate inside one ```rattle ... ``` block.",
        })
    return name, False, "FAILED after 5 attempts"


def main():
    if not API_KEY:
        raise SystemExit("ERROR: QWEN4_API_KEY not set")
    print(f"Launching 4 parallel Qwen4 ({MODEL}) workers -> {BASE_URL}", flush=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(build_task, t) for t in TASKS]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())
    print("\n=== QWEN4 V3.0 LIBRARY BUILD SUMMARY ===", flush=True)
    all_ok = True
    for name, ok, msg in sorted(results):
        print(f"  {name:18s} : {msg}", flush=True)
        if not ok:
            all_ok = False
    raise SystemExit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
