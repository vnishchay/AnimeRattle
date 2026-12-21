#!/usr/bin/env python3
"""8-Worker Parallel Qwen4 Wave 3 Lego-Brick Expansion (40 New Bricks -> 160 Total!).

Builds 5 more Blender-style modular world crates (8 bricks each, 3-stage output-verified):
  - rattle_ai/lib/lego_medical.rt      (health, anatomy & bio explainer)
  - rattle_ai/lib/lego_sports.rt       (stadium & physics explainer)
  - rattle_ai/lib/lego_music.rt        (concert & studio)
  - rattle_ai/lib/lego_tech.rt         (AI, chips, robotics & modern tech)
  - rattle_ai/lib/lego_biomes_extra.rt (volcano, bamboo, oasis, glacier, pagoda, sky island)
"""
import concurrent.futures
import sys
import time
from pathlib import Path

ROOT = Path("/home/alfred/AnimeRattle")
LIB_DIR = ROOT / "rattle_ai" / "lib"
sys.path.insert(0, str(ROOT / "tools"))
import qwen4_lego_factory as f1

WAVE3_BRICKS = [
    # lego_medical (8)
    ("lego_medical", "lego_heart_model", "lego_heart_model(&mut scene, Vec3::new(0.0, 0.4, -3.8), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_heart_model(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — stylized pulsing anatomical crimson heart on brass stand (`add_ellipsoid` chambers, blue/red aorta vessels `add_capsule`, pulsing subtly with `time`)."),
    ("lego_medical", "lego_pill_capsule", "lego_pill_capsule(&mut scene, Vec3::new(0.0, 0.4, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_pill_capsule(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — giant glossy red-and-white floating medicine capsule (`add_capsule` halves + rotating micro-granule spheres around it)."),
    ("lego_medical", "lego_brain_holo", "lego_brain_holo(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_brain_holo(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — sleek lab projector base (`add_cylinder`) emitting a glowing translucent pink-cyan twin-hemisphere brain hologram (`PBRMaterial::glow_volume` + 1 `PointLight`)."),
    ("lego_medical", "lego_blood_vessel", "lego_blood_vessel(&mut scene, Vec3::new(0.0, 0.6, -4.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_blood_vessel(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — cutaway translucent artery tunnel (`add_cylinder` rings) with 8 flowing crimson biconcave red blood cells (`add_ellipsoid`s drifting along Z with `time`)."),
    ("lego_medical", "lego_stethoscope", "lego_stethoscope(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_stethoscope(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — giant stylized medical stethoscope on stand (`add_cylinder` chrome chestpiece, flexible dark-teal tubing `add_capsule`s, twin earpieces)."),
    ("lego_medical", "lego_hospital_bed", "lego_hospital_bed(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.85);",
     "Write `pub fn lego_hospital_bed(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — clean clinic hospital bed (`add_round_box` white mattress & teal blanket, chrome guard rails `add_capsule`, IV drip stand with glass bottle)."),
    ("lego_medical", "lego_syringe_prop", "lego_syringe_prop(&mut scene, Vec3::new(0.0, 0.3, -3.8), 0.0, 1.0, 0.6);",
     "Write `pub fn lego_syringe_prop(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, level: f64)` — giant explainer glass medical syringe (`PBRMaterial::glass` barrel, glowing blue serum cylinder scaled by `clamp01(level)`, chrome plunger & needle)."),
    ("lego_medical", "lego_virus_cell", "lego_virus_cell(&mut scene, Vec3::new(0.0, 1.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_virus_cell(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — stylized spiky glowing green-violet virus sphere (`add_ellipsoid` core + 12 radial spike proteins `add_capsule` + `add_ellipsoid` rotating with `time`)."),

    # lego_sports (8)
    ("lego_sports", "lego_basketball_hoop", "lego_basketball_hoop(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.85);",
     "Write `pub fn lego_basketball_hoop(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — arena basketball stanchion (`add_cylinder` steel pole, translucent glass backboard `PBRMaterial::glass` with red square trim, orange steel rim & white net bars)."),
    ("lego_sports", "lego_boxing_ring", "lego_boxing_ring(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.7);",
     "Write `pub fn lego_boxing_ring(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — raised championship boxing ring (`add_round_box` canvas mat, 4 red/blue corner turnbuckle posts `add_cylinder`, 3 tiers of perimeter ropes `add_capsule`)."),
    ("lego_sports", "lego_trophy_pedestal", "lego_trophy_pedestal(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_trophy_pedestal(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — marble winner's plinth (`add_round_box`) topped with a gleaming gold championship cup (`add_cylinder`, `add_cone`, twin handles `add_capsule`, subtle golden glow)."),
    ("lego_sports", "lego_scoreboard", "lego_scoreboard(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.85, 0.5);",
     "Write `pub fn lego_scoreboard(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — giant stadium electronic scoreboard on twin steel legs (`add_round_box` dark frame, glowing amber/red LED score panels `with_emissive`)."),
    ("lego_sports", "lego_soccer_goal", "lego_soccer_goal(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.8);",
     "Write `pub fn lego_soccer_goal(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — white stadium soccer goal frame (`add_cylinder` posts & crossbar, angled rear net supports `add_capsule`, and a classic black-and-white soccer ball `add_ellipsoid`)."),
    ("lego_sports", "lego_dumbbell_rack", "lego_dumbbell_rack(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_dumbbell_rack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — matte-black gym weight rack (`add_round_box` frame) holding 3 pairs of chrome-and-iron hex dumbbells (`add_cylinder` handles + heavy iron end plates)."),
    ("lego_sports", "lego_race_barrier", "lego_race_barrier(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0);",
     "Write `pub fn lego_race_barrier(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — F1 red-and-white alternating trackside tire/curb barrier (`add_round_box` segments + stacked rubber tires `add_cylinder` + checkered flag post)."),
    ("lego_sports", "lego_bowling_lane", "lego_bowling_lane(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.9);",
     "Write `pub fn lego_bowling_lane(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — polished maple wood bowling lane (`add_round_box` pattern 7), 6 white bowling pins with red neck stripes (`add_capsule` + `add_ellipsoid`), and a glossy cobalt bowling ball."),

    # lego_music (8)
    ("lego_music", "lego_grand_piano", "lego_grand_piano(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.85);",
     "Write `pub fn lego_grand_piano(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — glossy black concert grand piano (`add_round_box` body, propped open lid with brass prop stick, 3 tapered legs `add_cylinder`, ivory & ebony keyboard bed)."),
    ("lego_music", "lego_vintage_mic", "lego_vintage_mic(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_vintage_mic(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — classic chrome 1950s radio broadcast microphone on tall weighted floor stand (`add_cylinder` base & pole, chrome ribbed capsule head `add_ellipsoid` + brass collar)."),
    ("lego_music", "lego_mixing_console", "lego_mixing_console(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 0.9, 0.5);",
     "Write `pub fn lego_mixing_console(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — pro audio studio mixing desk (`add_round_box` slanted walnut/steel console, 8 fader sliders, glowing VU meter bars pulsing with `time`)."),
    ("lego_music", "lego_speaker_stack", "lego_speaker_stack(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.85, 0.5);",
     "Write `pub fn lego_speaker_stack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — concert Marshall-style twin amplifier stack (`add_round_box` textured black cabinets, brass control strip, 4 circular woofer cones `add_cylinder` pulsing slightly with `time`)."),
    ("lego_music", "lego_vinyl_turntable", "lego_vinyl_turntable(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_vinyl_turntable(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — retro wood-plinth vinyl record player (`add_round_box` pattern 7, glossy black spinning vinyl disc `add_cylinder` with red center label, chrome tonearm `add_capsule`)."),
    ("lego_music", "lego_electric_guitar", "lego_electric_guitar(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0);",
     "Write `pub fn lego_electric_guitar(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — cherry-red electric guitar resting on an A-frame stand (`add_round_box` contoured body, white pickguard, maple neck `add_round_box`, headstock & chrome pickups)."),
    ("lego_music", "lego_drum_kit", "lego_drum_kit(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 0.85);",
     "Write `pub fn lego_drum_kit(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — crimson rock drum kit: large horizontal bass drum (`add_cylinder`), snare drum, 2 rack toms, and 2 gleaming brass cymbals on chrome stands."),
    ("lego_music", "lego_stage_truss", "lego_stage_truss(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.75, 0.5);",
     "Write `pub fn lego_stage_truss(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — concert aluminum lighting truss arch (`add_cylinder` towers & overhead beam) with 3 volumetric stage spotlight cones (`add_cone` `PBRMaterial::glow_volume` + 1 `PointLight`)."),

    # lego_tech (8)
    ("lego_tech", "lego_gpu_chip", "lego_gpu_chip(&mut scene, Vec3::new(0.0, 0.2, -3.8), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_gpu_chip(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — giant heroic AI silicon processor chip (`add_round_box` emerald PCB substrate, gleaming mirror silicon die center, gold perimeter pins, glowing cyan data trace lines)."),
    ("lego_tech", "lego_robotic_arm", "lego_robotic_arm(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 0.9, 0.5);",
     "Write `pub fn lego_robotic_arm(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — industrial orange-and-steel articulated robot arm (`add_cylinder` rotating base, 2 articulated `add_capsule` boom segments animated by `time`, twin pincer claw)."),
    ("lego_tech", "lego_quantum_fridge", "lego_quantum_fridge(&mut scene, Vec3::new(0.0, 0.0, -4.2), 0.0, 0.9, 0.5);",
     "Write `pub fn lego_quantum_fridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — iconic gleaming gold quantum computer chandelier (4 suspended mirror-gold circular stages `add_cylinder` joined by thin brass coaxial rods `add_capsule` + cyan quantum core glow)."),
    ("lego_tech", "lego_smartphone_kiosk", "lego_smartphone_kiosk(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_smartphone_kiosk(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — giant vertical glass-and-titanium smartphone display (`add_round_box` sleek dark bezel, glowing cyan/blue app screen tiles `with_emissive`, metallic pedestal)."),
    ("lego_tech", "lego_fiber_bundle", "lego_fiber_bundle(&mut scene, Vec3::new(0.0, 0.0, -4.0), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_fiber_bundle(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — glowing fiber-optic data cable bundle (8 curved translucent cyan/magenta `add_capsule` strands with pulsing light packets moving along them with `time`)."),
    ("lego_tech", "lego_ev_charger", "lego_ev_charger(&mut scene, Vec3::new(0.0, 0.0, -3.8), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_ev_charger(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — sleek futuristic white EV supercharger pillar (`add_round_box` white shell, glowing emerald charge status bar `with_emissive`, coiled dark charging cable)."),
    ("lego_tech", "lego_vr_stand", "lego_vr_stand(&mut scene, Vec3::new(0.0, 0.0, -3.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_vr_stand(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — sleek glowing VR headset resting on a dark display pedestal (`add_round_box` glossy curved visor with cyan LED strip + padded headstrap)."),
    ("lego_tech", "lego_circuit_tower", "lego_circuit_tower(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.85, 0.5);",
     "Write `pub fn lego_circuit_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — stylized data-city microchip skyscraper (`add_round_box` dark silicon pattern 13 + glowing gold circuit traces & cyan status rings)."),

    # lego_biomes_extra (8)
    ("lego_biomes_extra", "lego_volcano_crater", "lego_volcano_crater(&mut scene, Vec3::new(0.0, 0.0, -6.5), 0.0, 0.75, 0.5);",
     "Write `pub fn lego_volcano_crater(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — dark basalt volcanic peak (`add_cone` pattern 6) with glowing molten lava caldera (`with_emissive`), rising volumetric ash plume (`PBRMaterial::volumetric`), and 1 fiery `PointLight`."),
    ("lego_biomes_extra", "lego_bamboo_grove", "lego_bamboo_grove(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0, 0.5);",
     "Write `pub fn lego_bamboo_grove(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — serene cluster of 7 segmented jade-green bamboo stalks (`add_cylinder`s with node rings & gentle wind sway with `time` + soft leaf canopies)."),
    ("lego_biomes_extra", "lego_desert_oasis", "lego_desert_oasis(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.85);",
     "Write `pub fn lego_desert_oasis(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — golden sand dune ring (`add_ellipsoid`s) surrounding a shimmering turquoise water pool (`add_cylinder` `PBRMaterial::water`) with 2 curved palm trees (`add_capsule` trunks + fan fronds)."),
    ("lego_biomes_extra", "lego_glacier_arch", "lego_glacier_arch(&mut scene, Vec3::new(0.0, 0.0, -5.5), 0.0, 0.8);",
     "Write `pub fn lego_glacier_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — crystalline glacial ice cave arch built from sculpted translucent cyan-white ice blocks (`add_round_box` + `PBRMaterial::glass` icicles)."),
    ("lego_biomes_extra", "lego_neon_pagoda", "lego_neon_pagoda(&mut scene, Vec3::new(0.0, 0.0, -6.0), 0.0, 0.75, 0.5);",
     "Write `pub fn lego_neon_pagoda(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — 3-tier cyberpunk Japanese pagoda (`add_round_box` dark wood tiers + upturned eaves trimmed with glowing magenta & cyan neon strips + 1 `PointLight`)."),
    ("lego_biomes_extra", "lego_sky_island", "lego_sky_island(&mut scene, Vec3::new(0.0, 1.2, -5.5), 0.0, 0.85, 0.5);",
     "Write `pub fn lego_sky_island(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)` — floating fantasy sky island (`add_cone` inverted rocky underside pattern 6, lush emerald grass top `pattern 14`, miniature tree & hanging glowing crystal, bobbing gently with `time`)."),
    ("lego_biomes_extra", "lego_autumn_maple", "lego_autumn_maple(&mut scene, Vec3::new(0.0, 0.0, -4.5), 0.0, 1.0);",
     "Write `pub fn lego_autumn_maple(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — vibrant Japanese crimson-and-gold autumn maple tree (`add_cylinder` dark bark trunk, angled branches `add_capsule`, and 7 fiery red/orange/gold canopy puffs `add_ellipsoid` pattern 14)."),
    ("lego_biomes_extra", "lego_sunken_ruins", "lego_sunken_ruins(&mut scene, Vec3::new(0.0, 0.0, -5.0), 0.0, 0.9);",
     "Write `pub fn lego_sunken_ruins(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)` — weathered mossy ancient temple ruins: 2 standing broken marble columns (`add_cylinder` pattern 6), 1 fallen column drum on the ground, and a carved stone lintel slab."),
]


def main():
    if not f1.API_KEY:
        raise SystemExit("QWEN4_API_KEY not set")
    t0 = time.time()
    print(f"=== QWEN4 WAVE 3 LEGO FACTORY ({len(WAVE3_BRICKS)} bricks, 8 workers) ===", flush=True)
    by_crate = {c: [] for c in ["lego_medical", "lego_sports", "lego_music", "lego_tech", "lego_biomes_extra"]}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(f1.run_brick, c, fn, ce, p) for (c, fn, ce, p) in WAVE3_BRICKS]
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
    print(f"=== WAVE 3 COMPLETE: {total}/{len(WAVE3_BRICKS)} bricks verified in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()
