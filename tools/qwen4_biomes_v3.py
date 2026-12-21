#!/usr/bin/env python3
"""Qwen4 Micro-Task Swarm Batch 2 -> rattle_ai/lib/biomes_v3.rt (4 cinema-grade v3.0 worlds)."""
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
TMP_DIR = ROOT / "factory" / "tmp_biomes_v3"
TMP_DIR.mkdir(parents=True, exist_ok=True)

HEADER = """#![dialect(Rust)]
use std::f64::consts::PI;
use studio_engine::{
    Color, DirectionalLight, PBRMaterial, PointLight, Scene, Vec3, Xform,
    SKY_ALPINE_NOON, SKY_NEON_CYBER, SKY_NIGHT_AURORA, SKY_SUNSET,
    add_box, add_capsule, add_cone, add_cylinder, add_ellipsoid, add_round_box,
    clamp01, fmax, fmin, fract, pbr, sstep, xf_at, xf_child,
};
"""

SYSTEM_PROMPT = """You write ONE cinema-grade Anthropic Rattle (`#![dialect(Rust)]`) world-builder function (45-85 lines).
DO NOT write `#![dialect(Rust)]`, `use ...;`, or `fn main()`.
Already imported above:
- `PI`, `Vec3`, `Color`, `DirectionalLight`, `PointLight`, `PBRMaterial`, `Scene`, `Xform`
- `SKY_SUNSET`, `SKY_ALPINE_NOON`, `SKY_NIGHT_AURORA`, `SKY_NEON_CYBER`
- `xf_at(pos, rx, ry, rz)`, `xf_child(parent, lpos, rx, ry, rz)`
- `pbr(albedo, roughness, metalness, pattern)` where patterns are:
  0=solid, 1=stone, 2=wood, 3=gravel, 4=brushed, 5=checker,
  6=canyon_rock_strata, 7=wood_planks, 8=brick_masonry, 9=riveted_iron, 10=altitude_snow_cliff_terrain
- `PBRMaterial::mirror(tint, rough)`, `PBRMaterial::glass(tint, ior)`, `PBRMaterial::water(tint)`
- `PBRMaterial::volumetric(color, density, falloff)`, `PBRMaterial::glow_volume(color, strength, falloff)`
- `scene.set_sky_preset(SKY_*)`, `scene.set_water(y, w, d, z_center, tint, amp)`, `scene.add_terrain(cols, rows, w, d, height_scale, mat)`
- `add_box`, `add_round_box(scene, xf, w, h, d, bevel, mat)`, `add_ellipsoid`, `add_cylinder`, `add_capsule`, `add_cone`
- `scene.add_point_light(PointLight { position, color, intensity })`

Rules:
1. Output ONLY ONE ```rattle ... ``` block containing your single `pub fn ...`.
2. Explicit `f64` literals (`0.0`, `1.0`). Use `while i < n { ... i += 1; }` loops.
3. Always ensure `sun.direction.y > 0.0` (sun ABOVE horizon!). Max 3 point lights per world.
4. Keep 45-85 lines, clean and deterministic.
"""

TASKS = [
    ("build_canyon_railroad_v3",
     "Write `pub fn build_canyon_railroad_v3(scene: &mut Scene, time: f64)` — golden-hour canyon (`SKY_SUNSET`, `sun.direction = Vec3::new(-4.0, 5.2, 3.5).normalize()`), ground slab with pattern 6, terraced canyon rock mesas (`add_round_box` pattern 6), timber railroad ties (`add_round_box` pattern 7) + twin steel rails (`add_box` metallic), riveted iron water-tower/signpost (`pattern 9`), and soft drifting volumetric steam puffs (`PBRMaterial::volumetric`)."),
    ("build_alpine_aurora_v3",
     "Write `pub fn build_alpine_aurora_v3(scene: &mut Scene, time: f64)` — `SKY_NIGHT_AURORA`, cool moonlight (`sun.direction = Vec3::new(2.0, 6.0, 4.0).normalize()`), reflective alpine lake (`scene.set_water(-0.15, 34.0, 34.0, -8.0, Color::new(0.05, 0.16, 0.28), 0.035)`), 24x24 snow-capped mountain terrain (`scene.add_terrain(24, 24, 26.0, 22.0, 3.6, pbr(Color::new(0.24, 0.34, 0.22), 0.75, 0.0, 10))`), 6 pine trees (`add_cylinder` + `add_cone`), wooden dock (`pattern 7`), and 12 soft volumetric emerald/violet aurora curtains (`PBRMaterial::glow_volume`) + 1 warm dock lantern light."),
    ("build_cyber_rain_street_v3",
     "Write `pub fn build_cyber_rain_street_v3(scene: &mut Scene, time: f64)` — `SKY_NEON_CYBER`, wet reflective rain-slick street (`PBRMaterial::new(Color::new(0.08, 0.09, 0.12)).with_roughness(0.14).with_metalness(0.35)`), left & right beveled brick/iron cyberpunk buildings (`add_round_box` pattern 8 and 9), glowing cyan & magenta neon sign strips (`PBRMaterial::new(...).with_emissive(...)`), soft volumetric neon light cones (`add_cone` with `PBRMaterial::glow_volume`), and 2 neon point lights."),
    ("build_golden_torii_sanctuary_v3",
     "Write `pub fn build_golden_torii_sanctuary_v3(scene: &mut Scene, time: f64)` — `SKY_SUNSET`, calm reflective sanctuary pond (`scene.set_water(-0.1, 30.0, 30.0, -6.0, Color::new(0.08, 0.22, 0.28), 0.028)`), vermilion Torii gate (`add_cylinder` pillars + `add_round_box` beams), beveled stone stepping path (`pattern 6`), 2 glowing stone lanterns with warm point lights, low volumetric golden mist (`PBRMaterial::volumetric`), and 2 diagonal golden godray cones (`add_cone` with `PBRMaterial::glow_volume`)."),
]


def call_qwen4(messages):
    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "temperature": 0.35,
        "presence_penalty": 0.45,
        "max_tokens": 1600,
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


def run_one(fn_name, prompt):
    t0 = time.time()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}]
    for attempt in range(1, 5):
        reply = call_qwen4(messages)
        code = extract_code(reply)
        ok, diag = compile_source(f"b_{fn_name}", HEADER + "\n" + code)
        if ok:
            print(f"[PASS] biomes_v3::{fn_name} (attempt {attempt}, {len(code.splitlines())}L, {time.time()-t0:.1f}s)", flush=True)
            return fn_name, code
        short = "\n".join(diag.splitlines()[:20])
        print(f"[RETRY {attempt}] {fn_name}: {short[:180]}", flush=True)
        messages.append({"role": "assistant", "content": f"```rattle\n{code}\n```"})
        messages.append({"role": "user", "content": f"Fix this Rattle compiler error and return the complete function:\n```\n{short}\n```"})
    return fn_name, None


def main():
    if not API_KEY:
        raise SystemExit("QWEN4_API_KEY not set")
    print(f"Starting Qwen4 Biomes v3.0 Swarm (4 worlds, 4 workers) -> {BASE_URL}", flush=True)
    items = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(run_one, fn, p) for fn, p in TASKS]
        for f in concurrent.futures.as_completed(futs):
            fn, code = f.result()
            if code:
                items.append((fn, code))
    items.sort(key=lambda x: x[0])
    full_src = HEADER + "\n\n" + "\n\n".join(c for _, c in items) + "\n"
    ok, diag = compile_source("biomes_v3", full_src)
    if ok:
        (LIB_DIR / "biomes_v3.rt").write_text(full_src)
        print(f"=== ASSEMBLED biomes_v3.rt: PASS ({len(items)}/4 worlds, {len(full_src.splitlines())} lines) ===", flush=True)
    else:
        print(f"=== ASSEMBLED biomes_v3.rt: FAIL ===\n{diag[:500]}", flush=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
