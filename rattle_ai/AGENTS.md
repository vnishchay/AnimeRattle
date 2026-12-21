# AnimeRattle — AI Agent Quickstart

> **MANDATORY BEFORE WRITING ANY SCENE:** Read [`rattle_ai/DIRECTOR_GUIDE.md`](DIRECTOR_GUIDE.md) first. It defines the non-negotiable rules for multi-material `.OBJ/.MTL` + `.arx` PBR textures, `Sprite2D` vector characters, exact contact grounding (`y = 0.0` + `ContactAO`), 3-layer 3D world composition, eased physics motion curves, zero-smear rendering (`denoise_passes = 0` @ 4 SPP), and visual-inspection sign-off.

Run from the repository root with `bin/rattle`, `stdlib/`, `ffmpeg`, and Python 3 + Pillow available.

## First Light for finished cinematic 3D shots

For detailed 3D work, use [First Light](FIRST_LIGHT.md) as the default production workflow. Run `--lookdev` first, inspect each shot and a native hero still, then use `--first-light` for delivery. For raw Rattle, apply the lighting helper or author a scene-specific rig. Check silhouettes, material separation, contact and action poses visually. Technical QA alone cannot approve art direction. Preserve explicit user settings for drafts and other styles.

## 1. Recommended Agent Workflow (Zero Syntax Errors)

For 90% of Shorts and animations, author a declarative JSON manifest and let `tools/produce_short.py` or `tools/scene_compiler.py` generate valid Rattle code, link crates, render, and run automated QA:

```bash
# 1. Browse the 2,992 reusable world presets (38 crates / 304 builders)
python3 tools/asset_browser.py --search "palace" --limit 10
python3 tools/asset_browser.py --category fluid_water

# 2. Inspect the JSON manifest schema (shots, easing, orbit/handheld, biomes, VFX, fluids, OBJ, Char2D)
python3 tools/scene_compiler.py --schema

# 3. Check every shot plus one full-size action pose. Choose the frame for your scene.
python3 tools/produce_short.py --manifest scene.json --out-dir renders/my_short --lookdev --hero-frame 0

# 4. Full production Short (TTS + SFX + lip-sync + 1080x1920 MP4 + TrueType captions + QA)
python3 tools/produce_short.py --manifest scene.json --script script.json --out-dir renders/my_short --first-light
```

## 2. Writing Raw `.rt` Scenes Directly

`rattle_ai/build_and_render.sh` dynamically discovers and auto-links every crate in `rattle_ai/lib/*.rt`, caches compiled binaries by SHA-256 in `.rattle_cache/`, and supports `--autofix`, `--lint`, `--storyboard`, and `--qa`:

```bash
# Single keyframe still with auto-fix + linter + frame QA
./rattle_ai/build_and_render.sh my_scene.rt /tmp/still.png 540 960 24 --still 24 --spp 2 --no-scale --autofix --lint --qa

# Inspect the opening pose and the marked beats in each shot
./rattle_ai/build_and_render.sh my_scene.rt /tmp/board.jpg --lookdev --hero-frame 0

# Full HD 1080x1920 render with audio & 1080p TrueType caption overlay
./rattle_ai/build_and_render.sh my_scene.rt renders/out.mp4 --first-light --threads 8 --audio mix.wav --overlay-spec cues.json --qa
```

### Rattle Compiler Rules (or pass `--autofix`)
1. Start every file with `#![dialect(Rust)]`.
2. Write explicit `f64` literals (`0.0`, `1.0`, not `0` or `1` in float expressions) and explicit casts (`i as f64`).
3. Use `while` loops with explicit increments (`i += 1;`) — avoid `for i in 0..n` ranges and iterator closures.
4. `Camera` is not `Copy`; chain `Camera::perspective(fov, aspect).with_position(...).with_target(...)`.
5. Geometry free functions (`add_box`, `add_round_box`, `add_sphere`, `add_cylinder`, `add_capsule`, `add_cone`) take `(&mut Scene, xf_at(pos, rx, ry, rz), ..., mat)`.

## 3. Core Engine & Library Cheatsheet

- **Skies:** `SKY_SUNSET`, `SKY_ALPINE_NOON`, `SKY_NIGHT_AURORA`, `SKY_NEON_CYBER`, `SKY_STUDIO_COVE`, `SKY_CUSTOM`
- **Materials:** `pbr(color, rough, metal, pattern)` (`pattern` `0..=15`), `PBRMaterial::glass(tint, ior)`, `PBRMaterial::mirror(tint, rough)`, `PBRMaterial::water(tint)`, `PBRMaterial::volumetric(...)`, `PBRMaterial::glow_volume(...)`
- **Characters (`Char2D`):** `worker`, `boss`, `mogul`, `scientist`
  - Moods: `MOOD_CALM`, `MOOD_ANGRY`, `MOOD_SURPRISED`, `MOOD_SMUG`, `MOOD_HAPPY`
  - Poses: `POSE_IDLE`, `POSE_WALK`, `POSE_WAVE`, `POSE_POINT`, `POSE_EXPLAIN`, `POSE_CELEBRATE`, `POSE_CROUCH_PRY`, `POSE_LEAN_INSPECT`, `POSE_SHOCKED_JUMP`, `POSE_HANDS_ON_HIPS`
  - Acting: `.with_pose_blend(prev, next, alpha)`, `.with_view(angle)`, `.with_torso_tilt(rad)`, `.with_gaze(gx, gy)`, `.with_brow(tilt)`, `.with_blink(auto_blink(t))`, `.with_viseme(viseme_from_text_time(t, 2.6))`
- **3D Fluid Physics (`fluid_v4`):** `FluidSPH` (3D SPH refractive metaball liquid + foam) and `FluidGrid` (2D shallow-water wave pool).
- **Biomes (`biomes_clean`):** `build_alpine_lake`, `build_torii_sunset`, `build_cyberpunk_street`, `build_scifi_corridor`, `build_tropical_ocean`, `build_snowy_cabin`
- **VFX (`vfx_clean`):** `add_aurora_borealis`, `add_swirling_portal`, `add_cherry_blossoms`, `add_fireflies`, `add_snowfall`, `add_floating_lanterns`, `add_campfire`, `add_magic_rune_ring`, `add_crystal_cluster`, `add_shockwave_ring`
- **External 3D Asset Importer:** Convert external `.stl` / `.glb` / `.obj` to normalized AnimeRattle `.obj`:
  ```bash
  python3 tools/import_asset.py model.glb -o assets/obj/hero_prop.obj --height 1.8
  ```

## 4. Automated QA & Tests

```bash
# Check any rendered PNG or MP4 for black/flat frames or silent audio
python3 tools/frame_qa.py --check renders/out.mp4 --report renders/qa.json

# Run full unified test suite (native core, pathtracer, Python SDK, Rattle syntax, agent tools)
python3 tests/run_all_tests.py
```
