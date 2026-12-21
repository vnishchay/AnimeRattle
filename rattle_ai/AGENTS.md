# AnimeRattle v2.1 agent quickstart
Run from the repository root with bin/rattle, stdlib and FFmpeg available.
```bash
./rattle_ai/build_and_render.sh <example.rt> <out.mp4>
./rattle_ai/build_and_render.sh rattle_ai/examples/v21_dual_world_showcase.rt /tmp/dual.mp4
```
Optional trailing arguments set render width, height and fps (360 640 24).
FFmpeg scales to 1080×1920 H.264 and overwrites the destination.
The script always links studio_engine. It scans the example for imports or crate:: paths
for mograph2d, math_clean, sdf2d_clean, assets_clean, vfx_clean and biomes_clean.
mograph2d pulls in sdf2d_clean. Import engine symbols explicitly as in the demo.
## 1. Procedural worlds and PBR
Use scene.set_water(...) for a surface and PBRMaterial::water(...) for a material.
```rust
// PBRMaterial
pub fn glass(tint: Color, ior: f64) -> PBRMaterial
pub fn mirror(tint: Color, roughness: f64) -> PBRMaterial
pub fn water(tint: Color) -> PBRMaterial
// Scene
pub fn set_water(&mut self, surface_y: f64, width: f64, depth: f64, z_center: f64, tint: Color, amp: f64)
// biomes_clean::build_* — choose one backdrop per frame
pub fn build_alpine_lake(scene: &mut Scene, time: f64)
pub fn build_torii_sunset(scene: &mut Scene, time: f64)
pub fn build_cyberpunk_street(scene: &mut Scene, time: f64)
pub fn build_scifi_corridor(scene: &mut Scene, time: f64)
pub fn build_tropical_ocean(scene: &mut Scene, time: f64)
pub fn build_snowy_cabin(scene: &mut Scene, time: f64)
// vfx_clean::add_* — layer effects after the backdrop
pub fn add_aurora_borealis(scene: &mut Scene, y_base: f64, z_pos: f64, time: f64)
pub fn add_swirling_portal(scene: &mut Scene, center: Vec3, radius: f64, time: f64)
pub fn add_cherry_blossoms(scene: &mut Scene, center: Vec3, spread: f64, count: i32, time: f64)
pub fn add_fireflies(scene: &mut Scene, center: Vec3, spread: f64, count: i32, time: f64)
pub fn add_snowfall(scene: &mut Scene, center: Vec3, spread: f64, count: i32, time: f64)
pub fn add_floating_lanterns(scene: &mut Scene, center: Vec3, spread: f64, count: i32, time: f64)
pub fn add_campfire(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)
pub fn add_magic_rune_ring(scene: &mut Scene, center: Vec3, radius: f64, time: f64)
pub fn add_crystal_cluster(scene: &mut Scene, pos: Vec3, scale: f64, color: Color)
pub fn add_shockwave_ring(scene: &mut Scene, center: Vec3, radius: f64, progress: f64, color: Color)
```
## 2. Triangle meshes, OBJ and ridged-fBM terrain
Import the loaders from studio_engine. Both return a TriMesh for scene.add_trimesh.
```rust
pub fn parse_obj_str(src: &str, scale: f64, offset: Vec3, mat: PBRMaterial) -> TriMesh
pub fn load_obj_file(path: &str, scale: f64, offset: Vec3, mat: PBRMaterial) -> TriMesh
// Scene
pub fn add_trimesh(&mut self, tm: TriMesh)
pub fn add_terrain(&mut self, cols: usize, rows: usize, width: f64, depth: f64, height_scale: f64, mat: PBRMaterial)
scene.add_terrain(32, 32, 20.0, 20.0, 2.0, PBRMaterial::mirror(blue, 0.3));
scene.add_trimesh(load_obj_file("model.obj", 1.0, p, PBRMaterial::glass(blue, 1.5)));
```
## 3. Articulated 2D characters in 3D and lip-sync
Use studio_engine::viseme_from_text_time for the i32 expected by Char2D.
Choose a hat ID from 0 through 5. Pose constants use POSE_ followed by
IDLE, WALK, WAVE, POINT, EXPLAIN or CELEBRATE.
```rust
pub fn viseme_from_text_time(t: f64, words_per_sec: f64) -> i32
// Char2D
pub fn worker(anchor: Vec3, lean: f64, mood: u32, t: f64) -> Char2D
pub fn boss(anchor: Vec3, lean: f64, purple: f64, t: f64) -> Char2D
pub fn mogul(anchor: Vec3, lean: f64, t: f64) -> Char2D
pub fn scientist(anchor: Vec3, lean: f64, mood: u32, t: f64) -> Char2D
pub fn with_pose(self, pose: i32) -> Char2D
pub fn with_viseme(self, viseme: i32) -> Char2D
pub fn with_hat(self, hat: i32) -> Char2D
pub fn with_glasses(self, g: bool) -> Char2D
pub fn with_blink(self, b: f64) -> Char2D
scene.add_char(Char2D::mogul(p, 0.0, t).with_pose(POSE_POINT)
    .with_viseme(viseme_from_text_time(t, 2.5)).with_hat(3).with_glasses(true).with_blink(0.0));
```
## 4. Motion graphics and 3D projection
Replace render_movie with render_movie_with_overlay in main. In the overlay callback,
project the anchor and draw at (cx, cy) only when the returned bool is true.
The exported name for draw_ring_gauge is draw_ring_gauge_2d.
```rust
// studio_engine
pub fn render_movie_with_overlay(frames: usize, threads: usize, build_frame: fn(f64) -> (Scene, Camera), overlay: fn(&mut Vec<u8>, usize, usize, f64, &Camera))
// mograph2d
pub fn draw_text_overlay(rgb: &mut Vec<u8>, w: usize, h: usize, text: &str, cx: i32, cy: i32, scale: i32, fill: Color, outline: Color)
pub fn draw_callout_pill(rgb: &mut Vec<u8>, w: usize, h: usize, text: &str, cx: i32, cy: i32, scale: i32, bg: Color, border: Color, fg: Color)
pub fn draw_ring_gauge_2d(rgb: &mut Vec<u8>, w: usize, h: usize, cx: f64, cy: f64, radius: f64, thick: f64, progress: f64, col: Color)
pub fn project_3d_to_screen(p: Vec3, cam: &Camera, w: usize, h: usize) -> (bool, i32, i32)
```
## 5. Rattle compiler rules
Start with `#![dialect(Rust)]`. Write f64 literals as 0.0 and 1.0. Use while loops
with explicit increments. Import these free functions from studio_engine.
```rust
pub fn fmin(a: f64, b: f64) -> f64
pub fn fmax(a: f64, b: f64) -> f64
pub fn clamp01(x: f64) -> f64
pub fn fract(x: f64) -> f64
```
Use Color::new(r, g, b) with f64 channels and the camera chain below.
## Two shots in one file
Save as demo.rt. The camera cuts at 1.25 seconds while the host keeps speaking.
```rust
#![dialect(Rust)]
use studio_engine::{
    Camera, Char2D, Color, Scene, Vec3, FRAMES, WIDTH, HEIGHT,
    MOOD_HAPPY, POSE_WAVE, render_movie, viseme_from_text_time,
};
fn build_frame(t: f64) -> (Scene, Camera) {
    let mut scene = Scene::new();
    let blue = Color::new(0.1, 0.4, 0.6);
    scene.set_water(-0.2, 30.0, 30.0, -6.0, blue, 0.04);
    let p = Vec3::new(0.0, 0.0, -2.0);
    let host = Char2D::scientist(p, 0.04, MOOD_HAPPY, t)
        .with_pose(POSE_WAVE)
        .with_glasses(true)
        .with_viseme(viseme_from_text_time(t, 2.5));
    scene.add_char(host);
    // Cut from a wide shot to a closer angle.
    let eye = if t < 1.25 {
        Vec3::new(0.0, 1.5, 5.5)
    } else {
        Vec3::new(0.6, 1.3, 1.8)
    };
    let aspect = (WIDTH as f64) / (HEIGHT as f64);
    let cam = Camera::perspective(50.0, aspect)
        .with_position(eye)
        .with_target(Vec3::new(0.0, 0.9, -2.0));
    (scene, cam)
}
fn main() {
    render_movie(FRAMES, 8, build_frame);
}
```
## Flagships in rattle_ai/examples/
- `v30_cinema_showcase.rt` — v3.0 flagship: sculpted `.OBJ` hero pack (`assets/obj/`), volumetric aurora/smoke/portal/godrays, 3/4 `Char2D` acting + smooth pose blending, triplanar patterns `6..10`, thin-lens DOF, A-Trous denoiser, ACES RRT+ODT, and native 1080p TrueType overlay cues (`v30_cinema_cues.json`)
- `v21_dual_world_showcase.rt` — world transitions and effects
- `v21_terrain_obj_lipsync.rt` — meshes, dialogue and projected graphics
- `v2_master_showcase.rt` — integrated showcase
- `minimal_35line_demo.rt` — compact timeline and camera setup

## 6. AnimeRattle v3.0 Upgrades
- **Fast iteration (`build_and_render.sh`):** content-hashed binary cache in `.rattle_cache/`, runtime env flags (`AR_WIDTH`, `AR_HEIGHT`, `AR_FPS`, `AR_SPP`, `AR_THREADS`, `AR_PREVIEW`, `AR_FRAME`, `AR_STRIDE`), plus `--preview`, `--still <frame>`, `--spp <N>`, `--audio <path>`, and `--overlay-spec <cues.json>` (native 1080×1920 TrueType compositor via `tools/native_1080p_overlay.py`).
- **New analytic primitives:** `add_round_box`, `add_cylinder`, `add_capsule`, `add_cone` + `scene.add_trimesh_xf(&tm, xf, scale)`.
- **Volumetrics & sky presets:** `PBRMaterial::volumetric`, `PBRMaterial::glow_volume`, `PBRMaterial::translucent`, `scene.set_sky_preset(SKY_SUNSET | SKY_ALPINE_NOON | SKY_NIGHT_AURORA | SKY_NEON_CYBER | SKY_STUDIO_COVE | SKY_CUSTOM)`, `scene.denoise_passes = 3`, `scene.point_light_shadows = true`.
- **Triplanar materials & bump:** patterns `6` (canyon strata), `7` (wood planks), `8` (brick masonry), `9` (riveted iron), `10` (altitude snow/cliff terrain) + `.with_bump(strength)`.
- **3/4 & side-profile `Char2D` acting:** `.with_view(angle)` (`-1.0..1.0`), `.with_pose_blend(prev, next, alpha)`, `.with_gaze(gx, gy)`, `.with_brow(tilt)`.
- **v3.0 libraries (`rattle_ai/lib/`):** `vfx_v3`, `geo_kitbash3d`, `director_v3` (with `apply_world_mood` + 5 `WORLD_*` presets), `biomes_v3` + sculpted `.OBJ` pack in `assets/obj/` (`locomotive_hero.obj`, `canyon_boulder.obj`, `pine_tree_hero.obj`, `lantern_hero.obj`, `rail_track_section.obj`).
- **160/160 Output-Verified Blender-Style Lego-Brick Libraries ([LEGO_CATALOG.md](file:///home/alfred/AnimeRattle/rattle_ai/LEGO_CATALOG.md), auto-linked by `build_and_render.sh`):**
  - 20 modular crates (`lego_railroad`, `lego_nature`, `lego_interiors`, `lego_props`, `lego_city`, `lego_scifi`, `lego_fantasy`, `lego_foodtech`, `lego_vehicles`, `lego_stage_props`, `lego_ancient`, `lego_ocean`, `lego_space`, `lego_wildwest`, `lego_fx_comic`, `lego_medical`, `lego_sports`, `lego_music`, `lego_tech`, `lego_biomes_extra`) — every brick passed static lint → `bin/rattle` compile → live 48×48 pixel render test!
- **End-to-End Transcript-to-Video Pipeline (`tools/transcript_to_short.py`):** synthesizes neural voiceover (`uvx edge-tts`) + procedural foley SFX (`train_chug`, `steam_whistle`, `rail_clack`, `metal_bend`, `whoosh`, `pop`) + ducked score bed (`-14 LUFS` broadcast mix) + frame-accurate 1–2 word `ricks_caption` cues (`cues.json`).
- **v4.0 Flagship Movie:** `rattle_ai/examples/v40_railroad_gaps_movie.rt` + `v40_railroad_script.json` (`36.28s`, 8 shots, `1080×1920` H.264 + AAC).
- **RicksClips3000 Parity Features (`studio_engine.rt` v3.8):** `build_canyon_cliff_mesh`, `POSE_CROUCH_PRY` (hand-locked crowbar IK + forward torso tilt), `POSE_LEAN_INSPECT`, `.with_torso_tilt(rad)`, `scene.sun_softness`, organic 3×3 jittered Voronoi pebble ballast (`pattern=11`), high-contrast painted canyon strata (`pattern=12`), brushed sci-fi alloy (`pattern=13`), foliage leaf dapple (`pattern=14`), stucco/concrete (`pattern=15`), and clean `ricks_caption` preset in `tools/native_1080p_overlay.py`.

## 6. 3D Fluid Physics (`fluid_v4` + Metaball Liquid Surface)
Import `FluidSPH` (3D Smoothed Particle Hydrodynamics) or `FluidGrid` (2D Shallow-Water Wave PDE) from `fluid_v4`. `build_and_render.sh` auto-links `fluid_v4`.
```rust
use fluid_v4::{FluidSPH, FluidGrid};
// 3D SPH liquid rendered as a continuous smooth-union (smin) refractive metaball surface
let mut sph = FluidSPH::new(Vec3::new(-1.1, 0.5, -0.7), Vec3::new(1.1, 2.5, 0.7), 0.38)
    .with_blob_radius(0.155).with_viscosity(0.14);
sph.add_obstacle(Vec3::new(0.1, 0.9, 0.0), 0.34);
sph.add_block(Vec3::new(-0.6, 1.2, 0.0), 3, 2, 2, 0.21);
// Deterministically simulate from t=0 to t (supports emit_stream_at for pouring spouts)
sph.advance(steps, 0.015);
sph.emit_to_scene(&mut scene, PBRMaterial::glass(Color::new(0.45, 0.90, 1.0), 1.333), 0.17);
sph.emit_foam_droplets(&mut scene, 3.0, PBRMaterial::new(Color::new(0.95, 0.98, 1.0)));

// 2D Shallow-Water Wave PDE heightfield with reflecting boundaries & splashes
let mut grid = FluidGrid::new(34, 34, 4.4, 4.4).with_wave_speed(2.4, 0.991);
grid.splash(0.0, 0.0, 0.25, -0.11);
grid.advance(steps, 0.02);
grid.emit_to_scene(&mut scene, Vec3::new(0.0, 0.44, 0.0), PBRMaterial::water(Color::new(0.08, 0.36, 0.56)));
```
