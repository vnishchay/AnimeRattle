# Side-by-Side Visual Comparison Critic Report (Wave 1: Shorts #01, #03, #04)

## Parity Scores vs Real `@ricksclips3000`
- **Short #01 (The Spike Effect):** `2.0 / 10` — Missing all diegetic signage (`LAST CRASH / 0`, `STOP`, `TAXI 2217`), cop rendered in straw boater hat instead of police peaked cap + hi-vis vest, driver wearing marathon `"20"` bib instead of civilian shirt + hair, taxi over-zoomed.
- **Short #03 (Why Astronauts Can't Flush in Space):** `2.5 / 10` — Blank glowing rectangles instead of `OFF COURSE` / `NO FLUSHING TONIGHT` / `LODESTAR` / `No GPS Signal`, crew wearing striped engineer hats + bandanas, pink/cyan bloom flare artifacts, missing directional character shadows.
- **Short #04 (The Prisoner Who Tunneled Into a Bank):** `3.0 / 10` — Strongest composition (cutaway strata, geared vault door, door light beam), but guards wear boater hats instead of peaked caps, prisoner wears engineer vest + cane instead of clean orange jumpsuit + sitting/crawling pose, blown-out bloom on door floor, missing `STAFF EXIT` signs.

## Top Engine Upgrades Queued for AnimeRattle v4.2
1. **In-World 3D Diegetic Signage (`Scene::add_sign3d`)**: Raytraced 3D textured text plaques/monitors directly in `studio_engine.rt` (perspective-correct, optional emissive glow, crisp 5×7 font).
2. **Modular `Char2D::civilian` + Police Peaked Cap (`hat=7`) + Hair (`hat=8/9`) + Sunglasses + Mustache + `POSE_SIT` / `POSE_GRIP_WHEEL` / `POSE_CRAWL`**.
3. **Directional `Char2D` Cast Shadows in `occluded()` + Tamed Default Bloom (`0.32` instead of `0.85`) + `Camera::with_dof_at_target(aperture)`**.
