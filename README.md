# AnimeRattle v4.5 — Pure-Rattle 3D Animation, Ray-Tracing & Fluid Physics Library

[![CI](https://github.com/vnishchay/AnimeRattle/actions/workflows/ci.yml/badge.svg)](https://github.com/vnishchay/AnimeRattle/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-205%20passing-brightgreen.svg)](tests/run_all_tests.py)

**AnimeRattle** is a fast, self-contained, CPU ray-traced **3D animation, rendering, and fluid physics library** written in pure **Rattle** (`#![dialect(Rust)]`), designed for developers and AI coding agents to compile code or declarative scene manifests directly into deterministic 3D animated videos—with **zero Blender, zero GPU/CUDA, and zero external 3D engine dependencies**.

### First Light — Native 1080×1920 Pure-CPU AnimeRattle Render

> **[Watch First Light (`First-Light.mp4`, 1080×1920 @ 24fps)](https://github.com/vnishchay/AnimeRattle/blob/main/monsoon/First-Light.mp4)** · **[Before vs. After](monsoon/Comparison.jpg)** · **[Full-resolution 8-SPP still](monsoon/First-Light.png)** · **[Editable source (`first_light.rt`)](monsoon/first_light.rt)**

![First Light — Before vs. After](monsoon/Comparison.jpg)

*(5-second uninterrupted camera move rendered natively at 1080×1920 on CPU with sculpted `.OBJ` geometry, ARX texture-derived scale bump, `FluidGrid` shallow-water ripples + reflections, glowing oil lamp, snow-capped procedural highlands, and synthesized audio — see [monsoon/README.md](monsoon/README.md) to reproduce.)*
---

## Key Capabilities

- **CPU PBR Ray-Tracer & Deep-3D Engine (`rattle_ai/studio_engine.rt`):**
  - Analytically bounded primitives (`RoundBox`, `Cylinder`, `Capsule`, `Cone`, `Sphere`, `Box`), BVH-accelerated `.OBJ` triangle meshes, ridged-fBM procedural terrain, and **Top-Level Instance BVH** (`MeshInstance` + `Prefab` instancing so any of the 2,992 reusable assets can be instanced dozens or hundreds of times in `O(log N)`).
  - **Parent-Child Transform Hierarchy:** `Xform::compose` + `Scene::push_transform` / `push_transform_scaled` / `pop_transform` applied automatically across meshes, trimeshes, instances, and attached point lights.
  - **Physically Based Materials & Image Textures:** GGX metallic/roughness specular, Snell glass refraction (`PBRMaterial::glass`), reflective water (`PBRMaterial::water`), volumetric clouds/fog, additive glow volumes, 15 procedural surface patterns, plus a zero-dependency **`.ppm` (P6/P3) texture loader**, tangent-space **normal maps**, and **world-space triplanar mapping**.
  - **Atmospheric Depth & Post-FX:** Analytical height + distance exponential aerial-perspective fog (`scene.set_fog`), jittered raymarched **volumetric sun god-rays** (`scene.set_god_rays`), 6 sky presets, thin-lens depth-of-field, 3-pass edge-preserving A-Trous denoiser, **3-mip separable Gaussian bloom** (`scene.set_bloom`), and ACES RRT+ODT tonemapping.
- **3D Fluid Physics (`rattle_ai/lib/fluid_v4.rt`):**
  - **`FluidSPH`:** 3D Smoothed Particle Hydrodynamics (Poly6 density, linear Tait pressure, Spiky pressure gradient, viscosity, gravity, tank + spherical obstacle collisions, dam-break blocks, pouring streams) rendered as a continuous **smooth-union (`smin`) raymarched refractive metaball liquid surface** with splash foam droplets.
  - **`FluidGrid`:** 2D Shallow-Water Wave PDE (Verlet heightfield with reflecting Neumann walls, Gaussian splash impulses, intersecting ripples, and smooth-normaled `TriMesh` export).
- **Articulated 3D & 2D-in-3D Characters:**
  - **`Char3D` (`rattle_ai/lib/char3d_rig.rt`):** 16-joint hierarchical, 360°-orbitable 3D character rig built on `push_transform`/`pop_transform` with 7 archetypes, 8 animated poses + smooth pose blending, 3D facial expressions/visemes, and 6 hand-socket props (including a live flashlight `PointLight`).
  - **`Char2D`:** Stylized 2D-in-3D characters with 10 poses, smooth pose blending, 3/4 views, auto-blink, and lip-sync visemes.
- **Mega Reusable 3D World Library (38 Crates · 304 Builders · 2,992 Presets):**
  - Dynamically auto-linked modular libraries (`rattle_ai/lib/lego_*.rt`) covering vehicles, aircraft, ships, houses, villas, forts, palaces, skies, waterfalls, fountains, wave ponds, temples, bridges, trees, wildlife, sci-fi/cyberpunk, and more—searchable via `tools/asset_browser.py`.
- **Zero-Failure Developer & Agent Tooling (`tools/`):**
  - `tools/scene_compiler.py`: Declarative JSON → pure-Rattle `.rt` compiler (supports easing curves, orbit/handheld camera, biomes, VFX, fluids, instanced prefabs, `Char3D`/`Char2D`, and automatic PNG→PPM texture conversion).
  - `tools/rattle_autofix.py` & `tools/lint_rattle_module.py`: Auto-rewrites common Rust-isms (`for..in` → `while`, int→`f64`, missing imports) before compilation.
  - `tools/import_asset.py`: Pure-Python `.stl` / `.glb` / `.obj` → normalized AnimeRattle `.obj` importer.
  - `tools/frame_qa.py`: Automated visual/audio QA + `--storyboard <N>` contact-sheet generator.

---

## Prerequisites

- **Rattle compiler binary** at `bin/rattle` (and Rattle `stdlib/` in the repo root; can be overridden via `RATTLE_BIN` and `RATTLE_STDLIB` env vars).
- **FFmpeg** (`ffmpeg` / `ffprobe`) in `PATH`.
- **Python 3** with **Pillow** (`PIL`) for `tools/native_1080p_overlay.py` and `tools/asset_browser.py` (optional: `uvx edge-tts` for neural voiceover generation).

---

## Quickstart: Build & Render in One Command

`rattle_ai/build_and_render.sh` automatically scans your `.rt` scene for `use lego_*` / `use fluid_v4` / `use director_v3` imports, links all required crates, caches compiled binaries by SHA-256 hash in `.rattle_cache/`, streams raw frames directly into FFmpeg, and outputs aspect-aware H.264 MP4 or single PNG stills.

```bash
# 1. Render a single keyframe still in ~2-3 seconds (great for fast look-dev!)
./rattle_ai/build_and_render.sh rattle_ai/examples/v41_fluid_physics_demo.rt /tmp/still.png 540 960 24 --still 54 --spp 2 --no-scale

# 2. Fast draft preview (180x320, 1 SPP, every 2nd frame)
./rattle_ai/build_and_render.sh rattle_ai/examples/v41_world_entities_showcase.rt /tmp/preview.mp4 --preview

# 3. Full HD 1080x1920 render (540x960 -> Lanczos 1080x1920 @ 24fps, 2 SPP, 8 CPU threads)
./rattle_ai/build_and_render.sh rattle_ai/examples/v41_fluid_physics_demo.rt renders/fluid_demo.mp4 540 960 24 --spp 2 --threads 8

# 4. Full voiced Short with audio muxing + native 1080p TrueType captions/overlays
./rattle_ai/build_and_render.sh rattle_ai/examples/v40_railroad_gaps_movie.rt renders/short.mp4 720 1280 24 \
  --spp 2 --threads 8 \
  --audio path/to/mix.wav \
  --overlay-spec path/to/cues.json
```

### First Light production workflow

[Shot direction, material setup and reproducible examples](rattle_ai/FIRST_LIGHT.md)

```bash
bash monsoon/assets.sh
python3 tools/produce_short.py --manifest monsoon/lighting.json --out-dir renders/study --lookdev --hero-frame 23
python3 tools/produce_short.py --manifest monsoon/lighting.json --out-dir renders/study --first-light
```

### All `build_and_render.sh` Flags

| Flag | Description |
| :--- | :--- |
| `[width] [height] [fps]` | Render resolution & framerate (defaults: `360 640 24`; auto-upscaled to `1080×1920` for 9:16, `1920×1080` for 16:9) |
| `--lookdev` | Review each shot with a JPG sheet and JSON checks for assets, center detail, lighting and motion |
| `--hero-frame N` | Add a full-size 8-SPP still to look development. Repeat for additional action poses. |
| `--first-light` | Native 1080×1920 by default, resumable 4-SPP movie or 8-SPP still, no upscale, delivery checks |
| `--still <N>` | Render only frame `N` to a `.png` file |
| `--preview` | Fast draft mode (`180×320`, `1 SPP`, `--stride 2`) |
| `--spp <N>` | Samples per pixel (default `4`; `2` with A-Trous denoiser is fast & clean) |
| `--threads <N>` | CPU worker threads (default `8`) |
| `--stride <N>` | Render every `N`th frame |
| `--audio <file>` | Mux voiceover/SFX/music track into the final MP4 |
| `--overlay-spec <cues.json>` | Composite native 1080p TrueType titles, captions & badges via `tools/native_1080p_overlay.py` |
| `--no-scale` | Keep native render resolution without Lanczos upscaling |

---

## Using the 2,992-Preset Reusable Asset Library

Browse all **38 crates / 304 builders / 2,992 named presets** from the terminal or from an AI agent:

```bash
# Show total crates, builders, and preset counts across all 34 categories
python3 tools/asset_browser.py --stats

# Search by keyword (e.g. palace, car, bike, moon, fountain, dragon, tree)
python3 tools/asset_browser.py --search "palace" --limit 10
python3 tools/asset_browser.py --search "car crimson" --limit 10

# Filter by category
python3 tools/asset_browser.py --category fluid_water
python3 tools/asset_browser.py --category vehicles --limit 15

# Print copy-paste Rattle import + call for an exact preset ID
python3 tools/asset_browser.py --get car.sports_coupe.crimson
```

To rebuild `rattle_ai/assets_registry.json` and `rattle_ai/LEGO_CATALOG.md` after adding new `rattle_ai/lib/lego_*.rt` crates:

```bash
python3 tools/build_asset_registry.py
```

See the full auto-generated reference in [rattle_ai/LEGO_CATALOG.md](rattle_ai/LEGO_CATALOG.md).

---

## Writing a Scene in Pure Rattle

Every animation scene defines `build_frame(t: f64) -> (Scene, Camera)` and calls `render_movie(TOTAL_FRAMES, THREADS, build_frame)`:

```rust
#![dialect(Rust)]

use studio_engine::{
    Camera, Char2D, Color, PBRMaterial, Scene, Vec3,
    HEIGHT, MOOD_HAPPY, POSE_CELEBRATE, SKY_SUNSET, WIDTH,
    add_box, auto_blink, pbr, render_movie, viseme_from_text_time, xf_at,
};
use lego_forts_palaces::lego_palace_hero;
use lego_cars_bikes::lego_car_hero;
use lego_sky_celestial::{lego_cloud_hero, lego_sun_hero};
use lego_fluid_worlds::lego_palace_fountain_sph;

const MOVIE_FRAMES: usize = 96; // 4.0s @ 24 fps

fn build_frame(t: f64) -> (Scene, Camera) {
    let mut scene = Scene::new();
    scene.time = t;
    scene.set_sky_preset(SKY_SUNSET);

    // Courtyard floor
    add_box(&mut scene, xf_at(Vec3::new(0.0, -0.2, -8.0), 0.0, 0.0, 0.0), 40.0, 0.4, 40.0,
        pbr(Color::new(0.84, 0.74, 0.60), 0.45, 0.0, 1));

    // Drop in reusable world entities (auto-linked by build_and_render.sh!)
    lego_palace_hero(&mut scene, Vec3::new(0.0, 0.0, -14.0), 0.0, 0.9, 0);
    lego_palace_fountain_sph(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.85, t + 0.5);
    lego_car_hero(&mut scene, Vec3::new(-3.2, 0.0, -2.5), 0.4, 0.8, 1, Color::new(0.88, 0.14, 0.16));
    lego_sun_hero(&mut scene, Vec3::new(5.0, 11.0, -24.0), 1.3, 1, t);
    lego_cloud_hero(&mut scene, Vec3::new(-5.0, 10.5, -20.0), 1.5, 1, t);

    // Articulated 2D-in-3D host character
    let host = Char2D::scientist(Vec3::new(2.2, 0.0, -3.0), 0.0, MOOD_HAPPY, t)
        .with_pose(POSE_CELEBRATE)
        .with_blink(auto_blink(t))
        .with_viseme(viseme_from_text_time(t, 2.6));
    scene.add_char(host);

    let aspect = (WIDTH as f64) / (HEIGHT as f64);
    let cam = Camera::perspective(48.0, aspect)
        .with_position(Vec3::new(-1.0 + t * 0.5, 3.2, 6.0 - t * 0.3))
        .with_target(Vec3::new(0.0, 2.4, -9.0));
    (scene, cam)
}

fn main() {
    render_movie(MOVIE_FRAMES, 8, build_frame);
}
```

---

## Using 3D Fluid Physics (`fluid_v4`)

### 1. 3D SPH Refractive Metaball Liquid (`FluidSPH`)

```rust
use fluid_v4::FluidSPH;
use studio_engine::{Color, PBRMaterial, Vec3};

let mut sph = FluidSPH::new(
    Vec3::new(-1.12, 0.59, -0.70), // tank min corner
    Vec3::new(1.12, 2.60, 0.70),   // tank max corner
    0.38,                          // smoothing radius h
)
.with_blob_radius(0.155)
.with_viscosity(0.14);

sph.add_obstacle(Vec3::new(0.12, 0.96, 0.0), 0.34); // spherical obstacle
sph.add_block(Vec3::new(-0.62, 1.20, 0.0), 3, 2, 2, 0.21); // dam-break cluster

// Deterministic simulation from t=0 to t (stateless per frame)
let dt = 0.015;
let steps = ((t / dt) as usize) + 1;
let mut s: usize = 0;
while s < steps {
    if s % 3 == 0 && sph.particles.len() < 64 {
        sph.emit_stream_at(Vec3::new(-0.66, 2.12, 0.0), Vec3::new(2.05, -1.65, 0.0), 0.06, s);
    }
    sph.step(dt);
    s += 1;
}

// Render as a smooth-union (smin) refractive liquid surface + foam droplets
let water = PBRMaterial::glass(Color::new(0.45, 0.90, 1.0), 1.333).with_roughness(0.01);
sph.emit_to_scene(&mut scene, water, 0.17);
sph.emit_foam_droplets(&mut scene, 3.0, PBRMaterial::new(Color::new(0.95, 0.98, 1.0)));
```

### 2. 2D Shallow-Water Wave Pool (`FluidGrid`)

```rust
use fluid_v4::FluidGrid;
use studio_engine::{Color, PBRMaterial, Vec3};

let mut grid = FluidGrid::new(34, 34, 4.35, 4.35).with_wave_speed(2.4, 0.991);
let steps = ((t / 0.02) as usize) + 1;
let mut s: usize = 0;
while s < steps {
    if s == 8  { grid.splash(0.0, 0.0, 0.25, -0.11); }
    if s == 36 { grid.splash(-0.95, -0.55, 0.22, -0.095); }
    grid.step(0.02);
    s += 1;
}
grid.emit_to_scene(&mut scene, Vec3::new(0.0, 0.44, 0.0), PBRMaterial::water(Color::new(0.08, 0.36, 0.56)));
```

---

## Rattle Compiler Rules (For AI Agents & Contributors)

When writing `.rt` scenes or new `lego_*.rt` libraries:
1. Always start every crate with `#![dialect(Rust)]`.
2. Use explicit `f64` literals (`0.0`, `1.0`, not `0` or `1` in float expressions) and explicit casts (`i as f64`, `x as usize`).
3. Use `while` loops with explicit increments (`i += 1;`) — avoid `for i in 0..n` ranges and iterator closures.
4. `Camera` is not `Copy`; build it via chained builder methods (`Camera::perspective(...).with_position(...).with_target(...)`).
5. Scene geometry free functions (`add_box`, `add_round_box`, `add_sphere`, `add_cylinder`, `add_cone`, `add_capsule`) take `(&mut Scene, Xform, ...)`, where `xf_at(pos, rx, ry, rz)` builds the transform.

---

## Running Tests

```bash
# Unified test suite (198 tests across native core, pathtracer, Python SDK, Rattle syntax)
python3 tests/run_all_tests.py

# Fluid physics unit tests (3D SPH + metaball render + 2D wave PDE)
./rattle_ai/build_and_render.sh rattle_ai/examples/v41_fluid_physics_demo.rt /tmp/fluid_check.png 360 640 24 --still 24 --spp 1 --no-scale
```

---

## Repository Structure

```text
AnimeRattle/
├── rattle_ai/
│   ├── studio_engine.rt         # Core pure-Rattle CPU PBR + metaball fluid ray-tracer
│   ├── build_and_render.sh      # One-command auto-linking build, cache & FFmpeg render pipeline
│   ├── AGENTS.md                # Compact quickstart reference for AI agents
│   ├── LEGO_CATALOG.md          # Complete catalog of 38 crates / 304 builders / 2,992 presets
│   ├── assets_registry.json     # Machine-readable 2,992-preset asset registry
│   ├── lib/
│   │   ├── fluid_v4.rt          # 3D SPH & 2D Shallow-Water Wave PDE fluid physics
│   │   ├── director_v3.rt       # Camera choreography, handheld juice & WorldMood presets
│   │   ├── lego_*.rt            # 38 modular Blender-style Lego-Brick world-entity libraries
│   │   └── ...                  # biomes, vfx, mograph, sdf2d, math, geo_kitbash3d
│   ├── examples/                # Full showcase films (v40 flagship, v41 fluid & world entities)
│   └── tests/                   # Pure-Rattle engine, fluid, and mega-lego unit tests
├── tools/
│   ├── asset_browser.py         # CLI search & snippet generator for 2,992 presets
│   ├── build_asset_registry.py  # Scans lego_*.rt and regenerates registry + catalog
│   ├── native_1080p_overlay.py  # Native 1080x1920 TrueType caption/badge compositor
│   └── transcript_to_short.py   # Voiceover + foley SFX + music + word-sync pipeline
├── assets/obj/                  # Sculpted watertight .OBJ hero meshes
├── renders/                     # Contact sheet previews (MP4s excluded from git)
└── tests/                       # Unified C/Python/Rattle test runner (198 tests)
```
