# AnimeRattle `rattle_ai` Module Index

Standalone reference index for AI agents working in `/home/alfred/AnimeRattle/rattle_ai/`.

## Summary

- **Core libs (`lib/`)**: 8 clean `.rt` crates
- **Examples (`examples/`)**: 8 `.rt` files
- **Tests (`tests/`)**: 8 `.rt` files
- **Domain modules**: 13 directories, **280/280** compiled factory modules (0 failed)

| Directory | Files | Focus |
| --- | ---: | --- |
| `math/` | 20 | Easing, curves, noise, palettes, keyframes, beat clock, bounds |
| `char2d/` | 25 | 2D ink style, expressions, hats, outfits, limbs, props, full rigs |
| `worlds/` | 25 | Canyon/railroad world props, kitchen/foodtech macro scenes, studio cove |
| `fx/` | 20 | Skies, fog, lighting rigs, vignette, grain, grading, bloom, DOF, ACES |
| `shots/` | 15 | Camera moves and precomposed hero shots |
| `sdf2d/` | 20 | 2D SDF primitives, icons, callouts, smooth unions, ink compositing |
| `foodtech/` | 20 | Rice, starch, microbes, curd, oils, cookware, refraction, labels |
| `cinematic/` | 20 | Atmosphere, particles, structures, dolly zoom, letterbox, wipes |
| `story/` | 20 | Zoom punch, halos, A/B dividers, 3D bars/badges, clocks, loop seams |
| `interiors/` | 20 | Kitchen/lab/cafe furniture, cookware, props, walls, softbox rig |
| `fx_pro/` | 25 | Godrays, plumes, shimmer, atoms, lab/rail props, pro cameras/palettes |
| `director/` | 20 | Framing guides, character action poses, Kelvin/moods, food props |
| `biomes/` | 30 | Alpine, ocean, forest, city, sci-fi, ancient, vehicles, abstract FX |

---

## Core Libraries (`lib/`)

| File | Lines | Key Exported Functions & Types |
| --- | ---: | --- |
| `assets_clean.rt` | 905 | `ac_rand`, `ac_temp_color`, `add_clean_rice_macro`, `add_clean_bacillus_spores`, `add_clean_prebiotic_fibers`, `add_clean_oil_droplets`, `add_clean_label_flip_pack`, `add_clean_temp_gauge_3d`, `add_clean_sparkle_burst`, `add_clean_dining_table`, `add_clean_chalkboard`, `add_clean_rail_lantern`, `add_point_light_clean`, `add_clean_wooden_crate`, `add_clean_cloud_deck` |
| `biomes_clean.rt` | — | 6 world builders: `build_alpine_lake`, `build_torii_sunset`, `build_cyberpunk_street`, `build_scifi_corridor`, `build_tropical_ocean`, `build_snowy_cabin` |
| `char2d_rig.rt` | 783 | Consts: `VISEME_CLOSED`, `VISEME_AA`, `VISEME_EE`, `VISEME_OH`, `VISEME_OO`, `VISEME_SMILE`. Structs: `RigPose2D`, `CharStyle2D`. Functions: `cr_blink_wave`, `idle`, `walk`, `talk`, `point_right`, `celebrate`, `shocked`, `viseme_from_text_time`, `cr_sstep`, `cr_paint`, `cr_fill`, `cr_ellipse`, `cr_box`, `eval_rigged_char2d` |
| `math_clean.rt` | 1402 | 173 declarations covering easing (`ease_in/out/in_out_{quad,cubic,quint,back,elastic,bounce}`, `smoothstep`, `smootherstep`, `smoothstep_range`, `BACK_OVERSHOOT`), springs & secondary motion (`smooth_damp`, `spring_step`, `damped_spring`, `spring_pop`, `character_squash_stretch`, `landing_squash`, `bounce_height`, `bounce_position_y`, `multi_bounce_offset`, `wobble`), waves & remapping (`triangle_wave`, `sawtooth`, `ease_cubic_remap`, `smooth_mix`, `smoother_mix`, `overshoot_lerp`), and related helpers |
| `mesh_obj.rt` | 676 | Structs: `Tri`, `TriMesh`, `TriBvhNode`, `TriBvh`, `RawTri`. Mesh/BVH: `hit_tri`, `tri_bounds`, `tri_centroid`, `tri_centroid_axis`, `build_tri_bvh_node`, `build_tri_bvh`, `bvh_slab_axis`, `trace_tri_bvh`. OBJ parser: `parse_obj_str`, `load_obj_file` (plus `obj_*` helpers). Terrain: `terrain_hash`, `terrain_noise2`, `terrain_ridged_fbm`, `terrain_height`, `build_terrain_mesh` |
| `mograph2d.rt` | 585 | `draw_text_overlay`, `draw_callout_pill`, `draw_ring_gauge_2d`, `project_3d_to_screen`, `draw_arrow_2d`, `glyph_row` (plus `mg_sstep`, `mg_to_u8`, `mg_put_px`, `mg_blend_px`, `mg_seg_dist`, `mg_text_cell_bit`) |
| `sdf2d_clean.rt` | 310 | Primitives: `sd2_circle`, `sd2_ellipse`, `sd2_round_box`, `sd2_capsule`, `sd2_triangle`, `sd2_star5`, `sd2_arc`, `sd2_ring`, `sd2_bezier_quad`. Icons/UI: `sd2_speech_bubble`, `sd2_check`, `sd2_cross`, `sd2_warning_icon`. Ops/helpers: `op_smooth_union`, `ink_layer`, `sd2_sstep`, `sd2_seg_dist` |
| `vfx_clean.rt` | 761 | `add_aurora_borealis`, `add_swirling_portal`, `add_cherry_blossoms`, `add_fireflies`, `add_snowfall`, `add_floating_lanterns`, `add_campfire`, `add_magic_rune_ring`, `add_crystal_cluster`, `add_shockwave_ring` (plus `vfx_hash`, `vfx_glow_mat`, `vfx_aurora_color`, `vfx_portal_color`, `vfx_clamped_color`) |

---

## Examples (`examples/`, 8 files)

- `canyon_2d_hero.rt`
- `foodtech_2d_hero.rt`
- `minimal_35line_demo.rt`
- `pbr_glass_water_demo.rt`
- `railroad_2d_directors_cut.rt`
- `v2_master_showcase.rt`
- `v21_dual_world_showcase.rt`
- `v21_terrain_obj_lipsync.rt`

## Tests (`tests/`, 8 files)

- `test_biomes_clean.rt`
- `test_char2d_rig.rt`
- `test_math_clean.rt`
- `test_mesh_obj.rt`
- `test_mograph2d.rt`
- `test_studio_lib.rt`
- `test_v21_engine.rt`
- `test_vfx_clean.rt`

---

## Domain Directories

### `math/` (20 files)
- **Easing**: `m01_ease_quad`, `m02_ease_cubic`, `m03_ease_back`, `m04_ease_elastic`, `m05_ease_bounce`
- **Curves & camera math**: `m06_lerp_vec3`, `m07_catmull_rom`, `m08_bezier_cubic`, `m09_orbit_math`, `m10_shake_noise`
- **Noise**: `m11_hash_noise2d`, `m12_hash_noise3d`
- **Color & palettes**: `m13_palette_canyon`, `m14_palette_kitchen`, `m15_palette_studio`, `m16_hsv_color`
- **Timing & geometry**: `m17_keyframe_scalar`, `m18_keyframe_vec3`, `m19_beat_clock`, `m20_bbox_helpers`

### `char2d/` (25 files)
- **Base style**: `c01_ink_outline`, `c02_ink_pill`, `c03_contact_shadow`
- **Faces**: `c04_face_calm`, `c05_face_angry`, `c06_face_surprised`, `c07_face_smug`, `c08_face_happy`
- **Hats**: `c09_hat_engineer`, `c10_hat_bowler`, `c11_hat_tophat`, `c12_hat_chef`
- **Outfits & limbs**: `c13_outfit_worker`, `c14_outfit_boss`, `c15_outfit_scientist`, `c16_limbs_2d`
- **Props**: `c17_prop_crowbar`, `c18_prop_cane`, `c19_prop_magnifier`, `c20_prop_spoon`
- **FX & full characters**: `c21_fx_ear_steam`, `c22_fx_sweat_drop`, `c23_fx_lightbulb`, `c24_char_worker_full`, `c25_char_boss_full`

### `worlds/` (25 files)
- **Canyon & railroad**: `w01_canyon_strata`, `w02_canyon_floor`, `w03_rail_ties`, `w04_rails_gapped`, `w05_rails_buckled`, `w06_trestle_bridge`, `w07_locomotive_body`, `w08_locomotive_smoke`, `w09_vandergold_coach`, `w10_desert_props`, `w11_station_platform`, `w12_thermometer_prop`, `w13_beach_umbrella`, `w14_explosion_fx`
- **Kitchen & foodtech**: `w15_kitchen_counter`, `w16_rice_bowl_steaming`, `w17_fridge_shelf`, `w18_curd_bowl`, `w19_glass_jar_kanji`, `w20_microbe_cluster`, `w21_starch_lattice`, `w22_iron_kadhai`, `w23_snack_packets`, `w24_studio_cove`, `w25_prebiotic_board`

### `fx/` (19 files)
- **Skies & fog**: `fx01_sky_canyon`, `fx02_sky_golden`, `fx03_sky_studio`, `fx04_sky_fridge`, `fx05_aerial_fog`, `fx06_height_fog`
- **Lighting rigs**: `fx07_rim_light`, `fx08_three_point_rig`, `fx09_canyon_sun_rig`, `fx10_kitchen_sun_rig`, `fx11_heat_glow_rig`
- **Post-processing**: `fx12_vignette`, `fx13_film_grain`, `fx14_color_grade_warm`, `fx15_color_grade_cool`, `fx16_bloom_threshold`, `fx17_dof_jitter`, `fx19_shadow_tint`, `fx20_exposure_aces`

### `shots/` (15 files)
- **Camera rigs**: `s01_cam_push_in`, `s02_cam_orbit`, `s03_cam_dolly_lat`, `s04_cam_crane_reveal`, `s05_cam_impact_shake`, `s06_cam_whip_pan`, `s07_cam_low_hero`, `s08_cam_macro_gap`
- **Hero shots**: `s09_shot_canyon_2d`, `s10_shot_boss_purple`, `s11_shot_bridge_swoop`, `s12_shot_heat_macro`, `s13_shot_buckle_climax`, `s14_shot_foodtech_rice`, `s15_shot_foodtech_gut`

### `sdf2d/` (20 files)
- **Shapes**: `sdf01_circle`, `sdf02_ellipse`, `sdf03_round_box`, `sdf04_capsule`, `sdf05_triangle`, `sdf06_star5`, `sdf07_arc_smile`, `sdf08_ring`, `sdf09_quad_bezier`
- **UI & icons**: `sdf10_arrow`, `sdf11_speech_bubble`, `sdf12_thought_cloud`, `sdf13_burst_badge`, `sdf14_checkmark`, `sdf15_cross_x`, `sdf16_warning_tri`, `sdf17_thermometer_2d`
- **Compositing**: `sdf18_smooth_union`, `sdf19_ink_composite`, `sdf20_stripe_fill`

### `foodtech/` (20 files)
- **Micro & biology**: `ft01_rice_grain_macro`, `ft02_resistant_starch_helix`, `ft03_bacillus_spore_cell`, `ft04_curd_swirl_hero`, `ft05_probiotic_colony`, `ft06_prebiotic_fiber_strand`, `ft07_gut_villi_landscape`
- **Ingredients & props**: `ft08_olive_oil_droplets`, `ft09_carrot_slice_hero`, `ft10_vitamin_a_orb`, `ft11_nonstick_pan_hero`, `ft12_iron_kadhai_shimmer`, `ft13_lemon_squeeze_drops`, `ft14_green_packet_halo`, `ft15_label_flip_card`, `ft16_chia_seed_gel`, `ft17_water_glass_refract`, `ft18_coffee_bean_roast`, `ft19_bread_slice_crumb`, `ft20_microscope_lens_ring`

### `cinematic/` (20 files)
- **Atmosphere & particles**: `cin01_layered_clouds`, `cin02_distant_mesas`, `cin03_pine_tree_layered`, `cin04_desert_cacti_detailed`, `cin05_wooden_fence`, `cin06_lantern_glow`, `cin07_steam_wisps`, `cin08_rain_streaks`, `cin09_dust_motes`, `cin10_spark_particles`, `cin11_water_ripples`
- **Structures & props**: `cin12_cobblestone_path`, `cin13_wooden_crate`, `cin14_metal_barrel`, `cin15_arch_bridge_stone`, `cin16_clock_tower`
- **Camera & framing**: `cin17_spotlight_cone`, `cin18_dramatic_dolly_zoom`, `cin19_letterbox_bars`, `cin20_scene_transition_wipe`

### `story/` (19 files)
- **Impacts & halos**: `st01_zoom_punch`, `st02_freeze_flash`, `st03_spotlight_ring`, `st04_danger_halo`, `st05_safe_halo`
- **Diagrams & gauges**: `st06_ab_divider`, `st07_pedestal_pair`, `st09_temp_bar_3d`, `st10_timer_bar_3d`, `st11_check_badge_3d`, `st12_cross_badge_3d`, `st13_step_pillars`, `st14_scale_balance`, `st15_clock_dial_3d`, `st16_magnify_zone`
- **Transitions & FX**: `st17_particle_burst`, `st18_smoke_warning`, `st19_frost_crystals`, `st20_loop_seam`

### `interiors/` (19 files)
- **Kitchen & lab**: `in01_kitchen_window`, `in02_spice_shelf`, `in03_lab_bench`, `in04_test_tube_rack`, `in05_beaker_flask`, `in06_dining_table`, `in07_cafe_espresso`, `in08_market_aisle`, `in09_fridge_door`, `in11_pendant_lamp`, `in12_ceramic_pitcher`, `in13_cutting_knife`, `in14_gas_stove`, `in15_pot_steaming`, `in16_wooden_chair`, `in17_potted_herb`
- **Walls & studio**: `in18_chalkboard_wall`, `in19_brick_wall`, `in20_studio_softbox_rig`

### `fx_pro/` (24 files)
- **Volumetrics & particles**: `pro01_godray_shafts`, `pro02_steam_plume_soft`, `pro03_bubble_effervesce`, `pro04_heat_shimmer_rings`, `pro05_cold_mist_pool`, `pro06_orbiting_atoms`, `pro07_enzyme_scissors`
- **Kitchen & lab props**: `pro08_sugar_cubes_stack`, `pro10_salt_shaker`, `pro11_mortar_pestle`, `pro12_wooden_spoon_rest`, `pro13_fridge_thermostat`, `pro14_microscope_slide`, `pro15_petri_dish_colony`
- **Rail & outdoor**: `pro16_rail_switch_lever`, `pro17_water_tower`, `pro18_signal_semaphore`, `pro19_canyon_arch`, `pro20_campfire_glow`
- **Cameras & palettes**: `pro21_cam_arc_swoop`, `pro22_cam_reveal_pullback`, `pro23_cam_hero_tilt`, `pro24_palette_desert_sunset`, `pro25_palette_food_lab`

### `director/` (20 files)
- **Composition**: `dir01_shot_cut_helper`, `dir02_title_safe_frame`, `dir03_rule_of_thirds`, `dir04_eyeline_target`
- **Action poses**: `dir05_walk_cycle_pose`, `dir06_talk_bob_pose`, `dir07_react_jump_pose`, `dir08_anger_tremble`
- **Moods & lighting**: `dir09_color_temp_kelvin`, `dir10_depth_tint`, `dir11_mood_warm_kitchen`, `dir12_mood_cold_fridge`, `dir13_mood_danger_alert`, `dir14_mood_desert_noon`, `dir15_mood_golden_sunset`
- **Food props**: `dir16_prop_milk_bottle`, `dir17_prop_avocado_half`, `dir18_prop_tomato_cluster`, `dir19_prop_honey_dipper`, `dir20_prop_bread_loaf`

### `biomes/` (29 files)
- **Nature**: `bio01_alpine_peaks`, `bio02_ocean_waves`, `bio03_island_palm`, `bio04_forest_grove`, `bio05_snowy_cabin`, `bio21_waterfall_cliff`, `bio26_floating_islands`
- **Urban & architecture**: `bio06_city_skyline`, `bio07_street_lamp`, `bio13_ancient_columns`, `bio14_japanese_torii`, `bio15_lighthouse_beam`, `bio20_neon_archway`, `bio27_stage_spotlight`
- **Sci-fi & space**: `bio08_sci_fi_corridor`, `bio09_hologram_pedestal`, `bio10_rocket_launch`, `bio11_planet_rings`, `bio30_portal_vortex`
- **Vehicles & props**: `bio16_hot_air_balloon`, `bio17_sailboat_hull`, `bio18_vintage_car`, `bio19_wind_turbine`, `bio28_chess_board`, `bio29_gears_mechanism`
- **FX & abstract**: `bio22_snowfall_fx`, `bio23_lightning_bolt`, `bio24_fireflies_swirl`, `bio25_abstract_helix`
