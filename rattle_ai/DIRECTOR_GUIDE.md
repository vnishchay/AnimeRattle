# AnimeRattle Agent Director's Guide — Making Characters & Worlds Feel Alive

> **Read this BEFORE writing any `.rt` scene.** Most bad outputs are NOT compiler bugs—they are **staging, motion, and asset-craft failures**. Follow these 6 non-negotiable production rules so every character lives inside the 3D world like a real human and every frame matches `@ricksclips3000` clarity.

---

## 1. Asset Quality Hierarchy (Never Ship Melted Blobs or Blank Boxes)

1. **Hero 3D Props (Cars, Interiors, Furniture, Landmarks):**
   - **ALWAYS** use **multi-material `.OBJ + .MTL`** via `scene.load_obj_mtl(path, scale, offset, yaw)` so car paint, dark reflective glass, matte rubber tires, chrome rims, and glowing LEDs have **separate physically accurate materials**.
   - **NEVER** pass a single `PBRMaterial` to a complex `.OBJ` (that turns a car into a melted single-color wax blob).
2. **Surfaces, Signs, Monitors & Decals:**
   - **ALWAYS** use **high-res `.arx` RGBA8 textures** (`scene.load_texture("assets/tex/....arx")` + `.with_texture(tex_id)`) generated at `512×512`–`1024×1024` via Pillow/TrueType (brick mortar, asphalt grain, concrete sidewalk seams, octagonal `STOP` signs, glowing `OFF COURSE` monitors, `No GPS Signal` smartphone UI).
   - **NEVER** leave story-carrying signs as blank colored rectangles or 8-bit pixel grids when a crisp `.arx` TrueType decal can be mapped in 1 line.
3. **2D Characters (`Sprite2D` Vector Rigs & `Char2D`):**
   - For hero close-ups and signature `@ricksclips3000` polish, prefer **high-res RGBA vector `Sprite2D` rigs** (`768×1024` `.arx` with thin ink outlines, 2-tone crescent cel-shading, expressive asymmetric faces, and custom outfits/props) placed via `scene.add_sprite2d(anchor, w, h, tex_id, yaw, true)`.
   - Every `Sprite2D` automatically **depth-sorts inside 3D geometry** (behind car doors, windshields, desks, bars) AND **casts a real directional silhouette shadow** onto 3D floors and walls.

---

## 2. Making Characters Live in the World (Kill Stiff, Stupid Poses!)

**Every character in every shot MUST have a physical verb and a physical contact point:**

| Bad (Amateur / Stiff) | Good (Living / Grounded) |
| :--- | :--- |
| Standing stiffly upright in empty space staring dead-center at camera | Leaning against a red car fender, arms crossed or on hips, glancing toward the street |
| Floating 15cm above a chair seat in an upright T-pose | Seated at exact `seat_y = chair.y + 0.52`, torso tilted back (`-0.22 rad`), feet propped on desk |
| Sliding sideways across X while facing `-Z` (crab-walking!) | Moving **along the camera's 3/4 depth axis** (`z` + `x` diagonal) with stride-synced vertical bounce |
| Holding nothing / floating prop 20cm away from hand | Prop explicitly parented to exact hand coordinates (`hand_pos = char.anchor + offset`) |
| Dead frozen posture for 3 seconds | Continuous micro-life: subtle breathing bob (`0.015 * sin(t*3.2)`), auto-blink, eye gaze shift, head-tilt reaction on beat words |

### Exact Contact Grounding Rule
Never eyeball `y` or `z` positions! Always derive character coordinates from the surface they touch:
- **Standing on ground/sidewalk:** `anchor.y = surface_top_y` (e.g., `0.0` on road, `0.14` on raised curb sidewalk).
- **Sitting in a car cabin:** Place `anchor` at `(car.x, car.y + 0.44, car.z - 0.15)` **strictly between** the far door (`-0.86`) and near door (`+0.86`) so the near door cleanly occludes the waist/legs.
- **Sitting in an office chair:** `anchor.y = chair_pos.y + 0.48`, `z` aligned to seat center, backrest behind `anchor.z - 0.22`.

---

## 3. Real Motion Curves (NEVER Use Linear `u * dist`!)

Linear motion (`pos = a + u * (b - a)`) looks robotic and cheap. Always apply **Animation Physics**:
- **Ease-Out Arrival (cars braking, camera push-ins):** `eu = 1.0 - (1.0 - u) * (1.0 - u) * (1.0 - u)`
- **Anticipation + Overshoot Pop (character reactions, head snaps, prop reveals):**
  - Brief `0.12s` dip (`squash_y = 0.90, squash_x = 1.08`) → fast snap up (`1.06`) → settle to `1.0`.
- **Stride-Locked Foot Contact (walking/jogging):**
  - Sync vertical bounce `abs(sin(t * 7.5)) * 0.06` directly to forward travel speed so feet feel planted on the ground, never ice-skating.
- **Car Suspension & Brake Pitch:**
  - Add subtle road rumble (`0.015 * sin(t * 18.0)`) while driving, and a forward nose-dip (`pitch = +0.04`) when braking to a stop.

---

## 4. 3-Layer Environmental Depth & Lived-In World Dressing

Every shot must have **3 readable depth layers**:
1. **Foreground Frame Anchor:** Curb, `STOP` sign pole, car fender, steering wheel, doorway frame, or finish tape giving instant 3D parallax as the camera moves.
2. **Hero Midground:** Character interacting physically with the hero prop (multi-material car, desk, vault, water table) with crisp directional cast shadows.
3. **Atmospheric Background:** Textured buildings with recessed windows & cornices, distant skyline/hills, open sunlit sky with soft clouds—**NEVER** a giant blank sphere or flat untextured wall blocking the horizon.

---

## 5. Crisp Studio Lighting & Zero-Smear Rendering

- Use `scene.denoise_passes = 0` (at `4 SPP` for hero stills / `2–4 SPP` for sharp renders) whenever rendering crisp 2D vector sprites and sharp TrueType signage—aggressive multi-pass denoising smears thin ink lines and brick seams.
- Keep `scene.bloom_strength` subtle (`0.18–0.30`) so bright surfaces never blow out into white fog.
- Keep `scene.fog_density` low (`0.002–0.006`) for crisp daylight clarity; raise only for intentional night/storm mood.
- Always use `cam.with_dof_at_target(aperture)` instead of hardcoded focal distances so hero subjects are **never** accidentally blurred.

---

## 6. Mandatory Pre-Render Verification Gate

For cinematic 3D, follow the [First Light pose review](FIRST_LIGHT.md#pick-the-critical-poses). Choose proof times from the action, including the fastest motion and any overlap between a face and the background. Render the hardest close-up at native resolution with `--lookdev --hero-frame N`. Inspect the clean still at 100% and the labeled sequence with captions. Compare the result with the shot's intended action and fix the mesh, lighting, camera or rig before adding samples. Review the exported MP4 after caption compositing.

Before rendering any full multi-second MP4:
1. Run `python3 tools/scene_lint.py <scene.rt>` — must pass with `0 errors`.
2. Render **1 still per shot** (`--still <frame>`) and visually inspect **EVERY single shot** in a contact sheet.
3. Check: (a) zero clipping into cars/fences/chairs, (b) every sign/text is razor-sharp and readable, (c) characters are physically grounded with cast shadows, (d) zero horizontal caption edge clipping.
4. Only launch the full MP4 render after every single still passes visual review.


## 8. Mandatory Spatial World Layout (`world_layout::RoadFrame` — Zero Magic-Number Guessing!)

**NEVER guess raw world `(x, z, yaw)` radians for streets, curbs, cars, signs, traffic lights, potholes, buildings, or characters.** That is the #1 cause of sideways cars, curb-clipping tires, floating poles, and occluded characters.

Always import `use world_layout::{RoadFrame, yaw_from_dir, look_yaw};` from `rattle_ai/lib/world_layout.rt`:
- Define one `RoadFrame::new(origin, dir_x, dir_z, road_width, sw_width, curb_h)` as the single source of truth for the street corridor.
- Place vehicles via `road.on_lane(s, from_left_curb)` + `road.yaw_forward()` (mathematically 100% parallel to the curb, zero clipping).
- Place sidewalk props (poles, cones, hydrants, pedestrians) via `road.on_left_sidewalk(s, from_curb)` (exact `y = curb_h`).
- Place crosswalks, overhead traffic gantries, streetlamps, trees, and potholes via `road.add_crosswalk(...)`, `road.add_traffic_gantry(...)`, `road.add_streetlamp(...)`, `road.add_street_tree(...)`, `road.add_pothole(...)`.
- For any object facing a direction `(dx, dz)` or target `to`, ALWAYS use `yaw_from_dir(dx, dz)` or `look_yaw(from, to)` — guaranteed to match `Mat3::rot_y(yaw)`.


## 9. Mandatory Detail & Action Choreography Standards (Phase 2)

Now that `studio_engine.rt` automatically BLAS-instances `.OBJ/.MTL` assets (`register_obj_mtl`) and supports native 2.5D `@ricksclips3000` characters (`ricks_char25d.rt`), **NO scene may ship with bare roads or simple 4-shape characters**:
1. **Rich Character Details (`ricks_char25d.rt`):** Every hero/villain/civilian must carry real costume layers & accessories (swept hair/caps/cyber helmets, utility belts & pouches, multi-segment billowing capes/trench coats, gauntlets & cuffed boots, ties/sunglasses/backpacks/filming phones, and glowing fist/visor accents).
2. **Deep 3D Street Dressing (`world_layout.rt`):** Every urban street must populate BOTH sidewalks with instanced parked cars, street trees, fire hydrants (`add_fire_hydrant`), trash cans (`add_trash_can`), bus shelters (`add_bus_shelter`), crosswalks, traffic gantries, and layered skyscrapers.
3. **High-Detail Action Juice:** Every physical impact must spawn real 3D secondary physics — asphalt landing craters + flying concrete debris (`add_impact_crater`), ejecting brass shell casings, bullet-time air-ripple rings, and glowing speed after-image trails!
4. **Organic, Physically Reacting Crowds & Human Audio:** NEVER place crowds on a rigid marching-band grid or leave them standing still during danger/gunfire! Cluster pedestrians organically on sidewalks, crosswalks, and behind cover with varied heights (`0.88–1.12`) and facing yaws; when danger strikes, animate them actually **turning away and sprinting** (`RICKS_SPRINT_FLEE`), **diving & ducking for cover** (`RICKS_DUCK_COVER`), and **stumbling/falling** (`RICKS_HIT_FALL`) on near-misses — backed by matching panic screams, pain cries, and running footsteps in the audio mix.
