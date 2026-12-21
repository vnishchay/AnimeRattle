#!/usr/bin/env python3
"""8-Worker Parallel Qwen4 Wave 2 Lego-Brick Expansion (40 New Bricks -> 120 Total!).

Builds 5 new Blender-style modular world crates (8 bricks each, 3-stage output-verified):
  - rattle_ai/lib/lego_ancient.rt  (ancient history & mythology)
  - rattle_ai/lib/lego_ocean.rt    (maritime & deep sea)
  - rattle_ai/lib/lego_space.rt    (cosmos & aerospace)
  - rattle_ai/lib/lego_wildwest.rt (frontier & western)
  - rattle_ai/lib/lego_fx_comic.rt (3D diagrams, buckled tracks, explosions & storytelling FX)
"""
import concurrent.futures
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path("/home/alfred/AnimeRattle")
LIB_DIR = ROOT / "rattle_ai" / "lib"
sys.path.insert(0, str(ROOT / "tools"))
import qwen4_lego_factory as f1

WAVE2_BRICKS = [
    # lego_ancient (8)
    ("lego_ancient", "lego_egyptian_pyramid", "lego_egyptian_pyramid(&mut scene, Vec3::new(0.0, 0.0, -6.5), 0.0, 0.8);",
     "Write `pub fn lego_egyptian_pyramid(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — stepped golden limestone pyramid (7 stacked beveled `add_round_box` tiers pattern 6 + gleaming gold capstone `add_cone`)."),
    ("lego_ancient", "lego_greek_temple", "lego_greek_temple(&mut scene, Vec3::new(0.0, 0.0, -6.0), 0.0, 0.75);",
     "Write `pub fn lego_greek_temple(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — marble Parthenon facade: 3-step stylobate (`add_round_box`), 6 fluted marble `add_cylinder` columns, architrave beam, and triangular pediment roof."),
    ("lego_ancient", "lego_roman_aqueduct", "lego_roman_aqueduct(&mut scene, Vec3::new(0.0, 0.0, -6.0), 0.0, 0.75);",
     "Write `pub fn lego_roman_aqueduct(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — monumental 2-tier travertine stone aqueduct (`add_round_box` piers pattern 8 + arched spans + top water channel)."),
    ("lego_ancient", "lego_mayan_pyramid", "lego_mayan_pyramid(&mut scene, Vec3::new(0.0, 0.0, -6.5), 0.0, 0.75);",
     "Write `pub fn lego_mayan_pyramid(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — El Castillo Mesoamerican step pyramid (5 mossy stone tiers `add_round_box` pattern 6 + central grand staircase + summit temple)."),
    ("lego_ancient", "lego_viking_longship", "lego_viking_longship(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.8);",
     "Write `pub fn lego_viking_longship(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — carved dark-oak Viking hull (`add_round_box` pattern 7 + curved dragon prow), 6 round painted shields along gunwale (`add_cylinder`), mast, and red/white striped sail."),
    ("lego_ancient", "lego_stone_sphinx", "lego_stone_sphinx(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.85);",
     "Write `pub fn lego_stone_sphinx(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — stylized sandstone sphinx monument (`add_round_box` pattern 6 reclining lion body, extended front paws, striped nemes headdress, sculpted head)."),
    ("lego_ancient", "lego_brazier_fire", "lego_brazier_fire(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_brazier_fire(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — ornate bronze tripod temple fire brazier (`add_cylinder` bowl, 3 `add_capsule` legs, flickering additive flame `PBRMaterial::glow_volume` + 1 warm `PointLight`)."),
    ("lego_ancient", "lego_stone_statue_plinth", "lego_stone_statue_plinth(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_stone_statue_plinth(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — classical carved marble plinth (`add_round_box` pattern 1) topped with a stylized bronze bust/monolith and gold laurel plaque."),

    # lego_ocean (8)
    ("lego_ocean", "lego_lighthouse_tower", "lego_lighthouse_tower(&mut scene, Vec3::new(0.0, 0.0, -6.0), 0.0, 0.75, 0.5);",
     "Write `pub fn lego_lighthouse_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — red-and-white striped coastal lighthouse (`add_cylinder` tiers on rocky base, glass lantern room, rotating volumetric light beam `add_cone` `PBRMaterial::glow_volume` + 1 `PointLight`)."),
    ("lego_ocean", "lego_coral_reef", "lego_coral_reef(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_coral_reef(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — vibrant underwater coral cluster: rocky reef base (`pattern 6`) + branching magenta/orange/teal coral tubes (`add_capsule` & `add_ellipsoid`)."),
    ("lego_ocean", "lego_sunken_anchor", "lego_sunken_anchor(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_sunken_anchor(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — heavy rusted cast-iron ship anchor (`add_cylinder` shank, wooden stock crossbeam, curved iron flukes `add_capsule`, top mooring ring)."),
    ("lego_ocean", "lego_iceberg_spire", "lego_iceberg_spire(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.85);",
     "Write `pub fn lego_iceberg_spire(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — faceted glacial blue-white iceberg (`5` tilted `add_round_box` & `add_cone` ice spires with subtle cyan glass/mirror sheen)."),
    ("lego_ocean", "lego_buoy_beacon", "lego_buoy_beacon(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_buoy_beacon(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — bobbing crimson steel ocean navigation buoy (`add_cylinder` float, lattice mast `add_capsule`, blinking amber beacon `PBRMaterial::glow_volume`)."),
    ("lego_ocean", "lego_pirate_hull", "lego_pirate_hull(&mut scene, Vec3::new(0.0, 0.0, -6.0), 0.0, 0.7);",
     "Write `pub fn lego_pirate_hull(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — wooden galleon ship deck & stern cabin (`add_round_box` pattern 7, brass cannon barrels `add_cylinder`, tall wooden mast, billowing cream sails)."),
    ("lego_ocean", "lego_dock_crane", "lego_dock_crane(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8);",
     "Write `pub fn lego_dock_crane(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — harbor wooden cargo crane (`add_round_box` base, angled timber boom `add_capsule`, hanging cable, suspended wooden cargo crate)."),
    ("lego_ocean", "lego_hydro_vent", "lego_hydro_vent(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_hydro_vent(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — deep-sea black-smoker hydrothermal chimney (`add_cone` dark basalt pattern 6 + glowing magma crack + rising dark volumetric mineral plume `PBRMaterial::volumetric`)."),

    # lego_space (8)
    ("lego_space", "lego_ringed_planet", "lego_ringed_planet(&mut scene, Vec3::new(0.0, 1.8, -6.0), 0.0, 0.9, 0.5);",
     "Write `pub fn lego_ringed_planet(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — stylized Saturn-like gas giant (`add_ellipsoid` banded ochre/amber sphere + 16 tilted concentric translucent ring segments `add_round_box`)."),
    ("lego_space", "lego_lunar_lander", "lego_lunar_lander(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.9);",
     "Write `pub fn lego_lunar_lander(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — gold-foil Apollo-style lunar module (`add_round_box` gold mirror descent stage, dark ascent cabin, 4 splayed landing legs `add_capsule` with circular footpads)."),
    ("lego_space", "lego_asteroid_cluster", "lego_asteroid_cluster(&mut scene, Vec3::new(0.0, 1.2, -5.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_asteroid_cluster(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — 6 tumbling cratered space rocks (`add_round_box` & `add_ellipsoid` dark slate pattern 6 slowly rotating with `time`)."),
    ("lego_space", "lego_space_station", "lego_space_station(&mut scene, Vec3::new(0.0, 1.6, -6.0), 0.0, 0.75, 0.5);",
     "Write `pub fn lego_space_station(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — orbital modular station (`add_cylinder` white pressurized modules `pattern 13`, docking hub, 4 gleaming deep-blue solar wing panels `add_round_box`)."),
    ("lego_space", "lego_mars_rover", "lego_mars_rover(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_mars_rover(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — 6-wheeled Mars exploration rover (`add_round_box` white chassis, 6 metallic rocker-bogie wheels `add_cylinder`, camera mast with glowing blue optic eye, gold solar deck)."),
    ("lego_space", "lego_launch_gantry", "lego_launch_gantry(&mut scene, Vec3::new(0.0, 0.0, -6.0), 0.0, 0.75);",
     "Write `pub fn lego_launch_gantry(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — crimson steel rocket launch umbilical tower (`4` vertical corner columns `add_cylinder`, horizontal deck platforms, swing access arm `add_round_box`)."),
    ("lego_space", "lego_nebula_cloud", "lego_nebula_cloud(&mut scene, Vec3::new(0.0, 2.0, -6.5), 0.0, 1.2, 0.5);",
     "Write `pub fn lego_nebula_cloud(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — cosmic magenta/cyan/gold volumetric nebula cluster (8 overlapping `add_ellipsoid`s using `PBRMaterial::glow_volume` + bright star cores)."),
    ("lego_space", "lego_solar_array", "lego_solar_array(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_solar_array(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — ground-mounted tracking solar panel array (`add_cylinder` pedestal + tilted metallic deep-blue photovoltaic panel `add_round_box` with grid trim)."),

    # lego_wildwest (8)
    ("lego_wildwest", "lego_saloon_facade", "lego_saloon_facade(&mut scene, Vec3::new(0.0, 0.0, -6.0), 0.0, 0.75);",
     "Write `pub fn lego_saloon_facade(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — Wild West wooden saloon building (`add_round_box` pattern 7 false-front parapet, covered boardwalk porch with 4 posts, swinging batwing doors, warm glowing windows)."),
    ("lego_wildwest", "lego_rail_water_tower", "lego_rail_water_tower(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.8);",
     "Write `pub fn lego_rail_water_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — wooden railroad steam water tower: 4 braced timber legs (`add_cylinder`), slatted cylindrical tank (`pattern 7`) with 3 iron hoops, conical shingle roof (`add_cone`), and spout pipe."),
    ("lego_wildwest", "lego_covered_wagon", "lego_covered_wagon(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.85);",
     "Write `pub fn lego_covered_wagon(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — pioneer Conestoga covered wagon (`add_round_box` wooden bed pattern 7, arched cream canvas canopy `add_cylinder` horizontal, 4 large wooden spoked wheels)."),
    ("lego_wildwest", "lego_mine_entrance", "lego_mine_entrance(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.85);",
     "Write `pub fn lego_mine_entrance(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — timber-framed gold mine shaft portal (`add_round_box` heavy timber posts & lintel pattern 7 set into dark red rock `pattern 12`, recessed black tunnel mouth, hanging warm lantern + 1 `PointLight`)."),
    ("lego_wildwest", "lego_windmill_tower", "lego_windmill_tower(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.8, 0.5);",
     "Write `pub fn lego_windmill_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — frontier ranch farm windmill (4 angled wooden tower legs `add_capsule`, tail vane, and 8 rotating metallic rotor blades spinning with `time`)."),
    ("lego_wildwest", "lego_sheriff_office", "lego_sheriff_office(&mut scene, Vec3::new(0.0, 0.0, -6.0), 0.0, 0.75);",
     "Write `pub fn lego_sheriff_office(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — wooden frontier sheriff jailhouse (`add_round_box` pattern 7, barred jail window with iron bars `add_capsule`, wooden porch, golden sheriff star badge on roof fascia)."),
    ("lego_wildwest", "lego_mesa_arch", "lego_mesa_arch(&mut scene, Vec3::new(0.0, 0.0, -6.5), 0.0, 0.75);",
     "Write `pub fn lego_mesa_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — Monument Valley red-sandstone natural arch (`add_round_box` pattern 12 stacked stratified towers joined by thick sandstone bridge)."),
    ("lego_wildwest", "lego_desert_sign", "lego_desert_sign(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_desert_sign(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — weathered wooden trail signpost (`add_cylinder` post with 2 angled arrow signboards `add_round_box` pattern 7 and desert stones at base)."),

    # lego_fx_comic (8)
    ("lego_fx_comic", "lego_buckled_rails", "lego_buckled_rails(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 1.0, 12.0, 1.0);",
     "Write `pub fn lego_buckled_rails(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64, severity: f64)` — dramatic heat-warped sun-kink railroad track: pebble ballast (`pattern 11`), wooden ties, and 16 articulated steel rail segments snaking sideways in a violent S-curve proportional to `severity`!"),
    ("lego_fx_comic", "lego_3d_arrow", "lego_3d_arrow(&mut scene, Vec3::new(0.0, 1.0, -3.5), 0.0, 1.0, Color::new(1.0, 0.8, 0.1), 0.5);",
     "Write `pub fn lego_3d_arrow(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, color: Color, time: f64)` — bold bobbing 3D explainer arrow pointer (`add_cylinder` shaft + `add_cone` head with subtle emissive glow bobbing with `time`)."),
    ("lego_fx_comic", "lego_bar_chart_3d", "lego_bar_chart_3d(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.8);",
     "Write `pub fn lego_bar_chart_3d(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, progress: f64)` — sleek 3D explainer bar chart: dark beveled base plate + 4 rising glowing colored pillars (`add_round_box`) smoothly animated by `clamp01(progress)`."),
    ("lego_fx_comic", "lego_fireball_blast", "lego_fireball_blast(&mut scene, Vec3::new(0.0, 1.0, -4.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_fireball_blast(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, progress: f64)` — cinematic volumetric explosion fireball: expanding incandescent white-gold core + orange flame puffs (`PBRMaterial::glow_volume`) + outer dark smoke cloud (`PBRMaterial::volumetric`) + 1 bright `PointLight`."),
    ("lego_fx_comic", "lego_heat_shimmer", "lego_heat_shimmer(&mut scene, Vec3::new(0.0, 0.6, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_heat_shimmer(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — rising glowing orange-gold thermal heat waves (6 undulating translucent `add_capsule` / `add_ellipsoid` ribbons using `PBRMaterial::glow_volume`)."),
    ("lego_fx_comic", "lego_check_cross_3d", "lego_check_cross_3d(&mut scene, Vec3::new(0.0, 1.0, -3.5), 0.0, 1.0, true);",
     "Write `pub fn lego_check_cross_3d(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, is_check: bool)` — bold floating 3D green checkmark (when `is_check` is true) or crimson X-cross (when false) built from glowing beveled `add_capsule`s."),
    ("lego_fx_comic", "lego_money_stack", "lego_money_stack(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_money_stack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — crisp cartoon pile of 8 green cash bill bundles (`add_round_box` emerald green with cream paper bands) + 4 gleaming gold coins (`add_cylinder`)."),
    ("lego_fx_comic", "lego_lightning_arc", "lego_lightning_arc(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_lightning_arc(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — crackling jagged volumetric electric lightning bolt (6 connected glowing cyan-white `add_capsule` segments using `PBRMaterial::glow_volume` + 1 electric `PointLight`)."),
]


def main():
    if not f1.API_KEY:
        raise SystemExit("QWEN4_API_KEY not set")
    t0 = time.time()
    print(f"=== QWEN4 WAVE 2 LEGO FACTORY ({len(WAVE2_BRICKS)} bricks, 8 workers) ===", flush=True)
    by_crate = {c: [] for c in ["lego_ancient", "lego_ocean", "lego_space", "lego_wildwest", "lego_fx_comic"]}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(f1.run_brick, c, fn, ce, p) for (c, fn, ce, p) in WAVE2_BRICKS]
        for f in concurrent.futures.as_completed(futs):
            c, fn, code, info = f.result()
            if code:
                by_crate[c].append((fn, code, info))
    total = 0
    for crate, items in by_crate.items():
        items.sort(key=lambda x: x[0])
        full_src = f1.HEADER + "\n\n" + "\n\n".join(code for _, code, _ in items) + "\n"
        ok, stage, diag = f1.compile_and_render_test(crate, full_src, None)
        if ok:
            (LIB_DIR / f"{crate}.rt").write_text(full_src)
            total += len(items)
            print(f"=== ASSEMBLED {crate}.rt: PASS ({len(items)}/8 bricks, {len(full_src.splitlines())}L) ===", flush=True)
        else:
            print(f"=== ASSEMBLED {crate}.rt: FAIL ({stage}) ===\n{diag[:350]}", flush=True)
    print(f"=== WAVE 2 COMPLETE: {total}/{len(WAVE2_BRICKS)} bricks verified in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()
