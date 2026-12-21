# AnimeRattle v4.1 Mega World-Entity & Lego-Brick Asset Catalog

Every crate below is **compile-verified & render-verified** and **auto-linked** by `./rattle_ai/build_and_render.sh` whenever you `use lego_*::...;`.

- **Modular Crates:** **39** (`rattle_ai/lib/lego_*.rt`)
- **Core Parametric 3D Builders:** **310**
- **Named Reusable World-Entity Presets:** **3,007** (indexed in `rattle_ai/assets_registry.json`)
- **Interactive CLI Asset Browser:** `python3 tools/asset_browser.py --search <query>`

## Presets by Category

| Category | Named Presets |
| :--- | ---: |
| `houses_buildings` | 500 |
| `vehicles` | 477 |
| `aircraft_ships` | 156 |
| `wildlife_creatures` | 139 |
| `markets_shops` | 97 |
| `cyber_scifi` | 89 |
| `trees_flora` | 88 |
| `sky_celestial` | 81 |
| `forts_palaces` | 80 |
| `biomes_nature` | 80 |
| `props_misc` | 80 |
| `railroad_western` | 80 |
| `temples_monuments` | 79 |
| `carnival_civic` | 68 |
| `fluid_water` | 64 |
| `furniture_animals` | 61 |
| `farm_industrial` | 61 |
| `desert_arctic` | 54 |
| `asian_cultural` | 49 |
| `roads_bridges` | 47 |
| `medieval_props` | 47 |
| `ancient_history` | 40 |
| `city_urban` | 40 |
| `fantasy_magic` | 40 |
| `food_science` | 40 |
| `interiors` | 40 |
| `medical_bio` | 40 |
| `music_stage` | 40 |
| `ocean_marine` | 40 |
| `scifi_futuristic` | 40 |
| `space_astronomy` | 40 |
| `sports_recreation` | 40 |
| `tech_gadgets` | 40 |
| `vfx_comic` | 35 |
| `world_entities` | 15 |

## `lego_aircraft_ships` (8 builders — `lego_aircraft_ships.rt`)
- `pub fn lego_airplane_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, paint: Color,)`
- `pub fn lego_helicopter_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color, time: f64,)`
- `pub fn lego_hot_air_balloon(scene: &mut Scene, pos: Vec3, scale: f64, paint: Color, time: f64,)`
- `pub fn lego_blimp_airship(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color,)`
- `pub fn lego_sailboat_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, sail_col: Color,)`
- `pub fn lego_cargo_ship(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, hull_col: Color,)`
- `pub fn lego_submarine_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color,)`
- `pub fn lego_speedboat(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color,)`

## `lego_ancient` (8 builders — `lego_ancient.rt`)
- `pub fn lego_brazier_fire(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_egyptian_pyramid(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_greek_temple(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_mayan_pyramid(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_roman_aqueduct(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_stone_sphinx(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_stone_statue_plinth(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_viking_longship(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_asian_world` (8 builders — `lego_asian_world.rt`)
- `pub fn lego_torii_gate_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color)`
- `pub fn lego_pagoda_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, tiers: i32, roof_col: Color)`
- `pub fn lego_zen_stone_lantern(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_tea_house(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_arched_moon_bridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color)`
- `pub fn lego_bonsai_pedestal(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_diwali_diya_lamp(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_temple_bell_pavilion(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_biomes_extra` (8 builders — `lego_biomes_extra.rt`)
- `pub fn lego_autumn_maple(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_bamboo_grove(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_desert_oasis(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_glacier_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_neon_pagoda(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_sky_island(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_sunken_ruins(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_volcano_crater(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_cars_bikes` (8 builders — `lego_cars_bikes.rt`)
- `pub fn lego_car_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, paint: Color,)`
- `pub fn lego_bike_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, paint: Color,)`
- `pub fn lego_truck_bus(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, paint: Color,)`
- `pub fn lego_race_car(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color)`
- `pub fn lego_monster_truck(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color)`
- `pub fn lego_gas_pump(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color)`
- `pub fn lego_ev_charger(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_vintage_carriage(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color)`

## `lego_city` (8 builders — `lego_city.rt`)
- `pub fn lego_bridge_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_city_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_fire_hydrant(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_newsstand(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_park_bench(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_traffic_light(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_water_tank(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_neon_billboard(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_civic_fun` (8 builders — `lego_civic_fun.rt`)
- `pub fn lego_ferris_wheel(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_carousel_ride(scene: &mut Scene, pos: Vec3, scale: f64, tent_col: Color, time: f64)`
- `pub fn lego_circus_tent(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, stripe_col: Color)`
- `pub fn lego_school_classroom(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_stadium_bleachers(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, seat_col: Color)`
- `pub fn lego_playground_set(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_dining_banquet(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, cloth_col: Color)`
- `pub fn lego_fountain_plaza_bench(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_cyber_city` (8 builders — `lego_cyber_city.rt`)
- `pub fn lego_hover_car(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color, time: f64,)`
- `pub fn lego_mech_walker(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color,)`
- `pub fn lego_holo_kiosk(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, neon_col: Color, time: f64,)`
- `pub fn lego_sky_monorail(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color,)`
- `pub fn lego_cyber_skybridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, neon_col: Color,)`
- `pub fn lego_neon_tower_sign(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, neon_col: Color, time: f64,)`
- `pub fn lego_robot_helper(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color,)`
- `pub fn lego_drone_landing_pad(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64,)`

## `lego_desert_arctic` (8 builders — `lego_desert_arctic.rt`)
- `pub fn lego_bedouin_tent(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, fabric_col: Color)`
- `pub fn lego_oasis_well(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_sand_pyramid_gate(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_arctic_station(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_ice_palace(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_glacier_bridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_snow_sled(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color)`
- `pub fn lego_campfire_totem(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_fantasy` (8 builders — `lego_fantasy.rt`)
- `pub fn lego_crystal_shrine(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_magic_fountain(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_medieval_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_torch_sconce(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_stone_bridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_castle_gate(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_ancient_obelisk(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_wooden_cart(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_farm_industrial` (8 builders — `lego_farm_industrial.rt`)
- `pub fn lego_tractor_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color,)`
- `pub fn lego_hay_bale_stack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64,)`
- `pub fn lego_water_tower_farm(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64,)`
- `pub fn lego_factory_smokestack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64,)`
- `pub fn lego_construction_crane(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color,)`
- `pub fn lego_wind_turbine(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64,)`
- `pub fn lego_solar_panel_array(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64,)`
- `pub fn lego_shipping_container(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color,)`

## `lego_flora_world` (8 builders — `lego_flora_world.rt`)
- `pub fn lego_tree_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, species: i32)`
- `pub fn lego_flower_garden(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, bloom_col: Color)`
- `pub fn lego_hedge_row(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64)`
- `pub fn lego_wheat_patch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_giant_mushroom(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, cap_col: Color)`
- `pub fn lego_boulder_pack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, rock_col: Color)`
- `pub fn lego_vineyard_row(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_desert_flora(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_fluid_worlds` (8 builders — `lego_fluid_worlds.rt`)
- `pub fn lego_palace_fountain_sph(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_waterfall_sph(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_wave_pond_grid(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_swimming_pool_grid(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_pouring_tea_sph(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_geyser_sph(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_river_rapids_grid(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_lava_cascade_sph(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`

## `lego_foodtech` (8 builders — `lego_foodtech.rt`)
- `pub fn lego_dna_helix(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_microbe_colony(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_microscope_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_spice_rack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_iron_kadhai(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_cutting_board(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_rice_bowl(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_beaker_set(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_forts_palaces` (8 builders — `lego_forts_palaces.rt`)
- `pub fn lego_palace_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32,)`
- `pub fn lego_fort_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32,)`
- `pub fn lego_chhatri_pavilion(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_royal_throne(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_watchtower_keep(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_palace_colonnade(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, stone_col: Color)`
- `pub fn lego_moat_drawbridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_fort_wall_segment(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, stone_col: Color)`

## `lego_fx_comic` (8 builders — `lego_fx_comic.rt`)
- `pub fn lego_3d_arrow(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, color: Color, time: f64)`
- `pub fn lego_bar_chart_3d(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, progress: f64)`
- `pub fn lego_buckled_rails(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64, severity: f64)`
- `pub fn lego_check_cross_3d(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, is_check: bool)`
- `pub fn lego_fireball_blast(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, progress: f64)`
- `pub fn lego_heat_shimmer(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_lightning_arc(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_money_stack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_hero_meshes` (6 builders — `lego_hero_meshes.rt`)
- `pub fn lego_obj_sedan(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color)`
- `pub fn lego_obj_taxi(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_obj_spacecraft(scene: &mut Scene, pos: Vec3, rx: f64, ry: f64, rz: f64, scale: f64, hull_col: Color)`
- `pub fn lego_obj_vault_door(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_obj_office_chair(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, col: Color)`
- `pub fn lego_obj_curved_highway(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_houses` (8 builders — `lego_houses.rt`)
- `pub fn lego_house_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, wall_col: Color, roof_col: Color,)`
- `pub fn lego_apartment_block(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, floors: i32, wall_col: Color,)`
- `pub fn lego_barn_farmhouse(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_treehouse(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_greenhouse(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_igloo_camp(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_stilt_hut(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_lighthouse_cottage(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_interiors` (8 builders — `lego_interiors.rt`)
- `pub fn lego_bookshelf(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_kitchen_counter(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_lab_bench(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_street_lamp(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_studio_cove(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_window_sunbeam(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_brick_storefront(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_office_desk(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_living_world` (8 builders — `lego_living_world.rt`)
- `pub fn lego_sofa_set(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, fabric_col: Color)`
- `pub fn lego_royal_bed(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, quilt_col: Color)`
- `pub fn lego_chandelier(scene: &mut Scene, pos: Vec3, scale: f64)`
- `pub fn lego_fireplace_hearth(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_animal_horse(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, coat_col: Color)`
- `pub fn lego_animal_elephant(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_animal_bird_flock(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_animal_koi_school(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`

## `lego_markets` (8 builders — `lego_markets.rt`)
- `pub fn lego_market_stall(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, awning_col: Color)`
- `pub fn lego_ramen_stand(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_coffee_shop(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_bistro_umbrella(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, col: Color)`
- `pub fn lego_barrels_crates(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_bakery_shop(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_vending_machine(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, paint: Color)`
- `pub fn lego_lantern_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_medical` (8 builders — `lego_medical.rt`)
- `pub fn lego_blood_vessel(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_brain_holo(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_heart_model(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_hospital_bed(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_pill_capsule(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_stethoscope(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_syringe_prop(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, level: f64)`
- `pub fn lego_virus_cell(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_medieval_props` (8 builders — `lego_medieval_props.rt`)
- `pub fn lego_catapult_siege(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_knight_armor_stand(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_treasure_chest(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, open_amt: f64)`
- `pub fn lego_blacksmith_forge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_stone_well(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_war_banner(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, banner_col: Color)`
- `pub fn lego_stone_altar(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_wooden_tavern_sign(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_monuments` (8 builders — `lego_monuments.rt`)
- `pub fn lego_shikhara_temple(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, stone_col: Color)`
- `pub fn lego_buddhist_stupa(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_gothic_cathedral(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_clock_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_triumphal_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, stone_col: Color)`
- `pub fn lego_windmill_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_stepped_ghat(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, stone_col: Color)`
- `pub fn lego_obelisk_monument(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_music` (8 builders — `lego_music.rt`)
- `pub fn lego_drum_kit(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_electric_guitar(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_grand_piano(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_mixing_console(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_speaker_stack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_stage_truss(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_vintage_mic(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_vinyl_turntable(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_nature` (8 builders — `lego_nature.rt`)
- `pub fn lego_campfire_site(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_cloud_bank(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_meadow_fence(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_oak_tree(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_pine_cluster(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_rock_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_waterfall_cliff(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_wooden_pier(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_ocean` (8 builders — `lego_ocean.rt`)
- `pub fn lego_buoy_beacon(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_coral_reef(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_dock_crane(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_hydro_vent(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_iceberg_spire(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_lighthouse_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_pirate_hull(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_sunken_anchor(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_props` (8 builders — `lego_props.rt`)
- `pub fn lego_gold_vault(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_hanging_lantern(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_magnifying_glass(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_dynamite_crate(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_pocket_clock(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_vintage_car(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_rail_coach(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_barrels_crates(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_railroad` (8 builders — `lego_railroad.rt`)
- `pub fn lego_canyon_wall(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64)`
- `pub fn lego_desert_boulders(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_prickly_cactus(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_rail_corridor(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64)`
- `pub fn lego_rail_signpost(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_telegraph_pole(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_steam_locomotive(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_trestle_bridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64)`

## `lego_roads_bridges` (8 builders — `lego_roads_bridges.rt`)
- `pub fn lego_suspension_bridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, tower_col: Color)`
- `pub fn lego_railway_viaduct(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_road_segment(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, length: f64)`
- `pub fn lego_bus_shelter(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_rope_bridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_toll_booth(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_boulevard_lamp(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_crosswalk_pad(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_scifi` (8 builders — `lego_scifi.rt`)
- `pub fn lego_control_console(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_cryo_tube(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_drone_pod(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_energy_pylon(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_satellite_dish(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_server_rack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_warp_ring(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_holo_globe(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_sky_celestial` (8 builders — `lego_sky_celestial.rt`)
- `pub fn lego_cloud_hero(scene: &mut Scene, pos: Vec3, scale: f64, style: i32, time: f64,)`
- `pub fn lego_sun_hero(scene: &mut Scene, pos: Vec3, scale: f64, style: i32, time: f64)`
- `pub fn lego_moon_hero(scene: &mut Scene, pos: Vec3, scale: f64, style: i32)`
- `pub fn lego_starfield_3d(scene: &mut Scene, center: Vec3, spread: f64, count: i32, time: f64)`
- `pub fn lego_shooting_comet(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`
- `pub fn lego_ringed_planet(scene: &mut Scene, pos: Vec3, scale: f64, planet_col: Color)`
- `pub fn lego_rainbow_arch(scene: &mut Scene, pos: Vec3, radius: f64)`
- `pub fn lego_aurora_curtain(scene: &mut Scene, pos: Vec3, scale: f64, time: f64)`

## `lego_space` (8 builders — `lego_space.rt`)
- `pub fn lego_asteroid_cluster(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_launch_gantry(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_lunar_lander(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_mars_rover(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_nebula_cloud(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_ringed_planet(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_solar_array(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_space_station(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_sports` (8 builders — `lego_sports.rt`)
- `pub fn lego_basketball_hoop(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_bowling_lane(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_boxing_ring(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_dumbbell_rack(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_race_barrier(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_scoreboard(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_soccer_goal(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_trophy_pedestal(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_stage_props` (8 builders — `lego_stage_props.rt`)
- `pub fn lego_scale_justice(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_podium_mic(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_chalkboard_easel(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_treasure_chest(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_brass_telescope(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_giant_thermometer(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, level: f64)`
- `pub fn lego_clapperboard(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_globe_stand(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_tech` (8 builders — `lego_tech.rt`)
- `pub fn lego_circuit_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_ev_charger(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_fiber_bundle(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_gpu_chip(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_quantum_fridge(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_robotic_arm(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_smartphone_kiosk(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_vr_stand(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`

## `lego_vehicles` (8 builders — `lego_vehicles.rt`)
- `pub fn lego_hot_air_balloon(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_rocket_pad(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_steam_tender(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_sailboat_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_biplane_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_cargo_truck(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_submarine_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
- `pub fn lego_stagecoach(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_wildlife_pets` (8 builders — `lego_wildlife_pets.rt`)
- `pub fn lego_pet_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, coat: Color)`
- `pub fn lego_deer_stag(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, coat: Color)`
- `pub fn lego_camel_desert(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_sea_creature(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, time: f64)`
- `pub fn lego_dinosaur_hero(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, style: i32, skin: Color)`
- `pub fn lego_dragon_fantasy(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, scale_col: Color, time: f64)`
- `pub fn lego_butterfly_swarm(scene: &mut Scene, pos: Vec3, scale: f64, wing_col: Color, time: f64)`
- `pub fn lego_penguin_colony(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`

## `lego_wildwest` (8 builders — `lego_wildwest.rt`)
- `pub fn lego_covered_wagon(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_desert_sign(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_mesa_arch(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_mine_entrance(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_rail_water_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_saloon_facade(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_sheriff_office(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64)`
- `pub fn lego_windmill_tower(scene: &mut Scene, pos: Vec3, yaw: f64, scale: f64, time: f64)`
