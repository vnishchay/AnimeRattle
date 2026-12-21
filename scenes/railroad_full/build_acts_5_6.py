#!/usr/bin/env python3
"""Build Acts 5 & 6 of the railroad short as canonical Scene IR v1 JSON files.

Outputs:
  - /home/alfred/AnimeRattle/scenes/railroad_full/act5_summer_heat.json
      360x640, 24fps, 216 frames (9.0s), 8 spp, 3 bounces, denoise=true, exposure=1.15
  - /home/alfred/AnimeRattle/scenes/railroad_full/act6_boss_vs_bridge.json
      360x640, 24fps, 192 frames (8.0s), 8 spp, 3 bounces, denoise=true, exposure=1.15
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
CLI_DIR = REPO_ROOT / "cli"
if str(CLI_DIR) not in sys.path:
    sys.path.insert(0, str(CLI_DIR))

import animerattle_sdk as sdk  # noqa: E402

ACT5_PATH = HERE / "act5_summer_heat.json"
ACT6_PATH = HERE / "act6_boss_vs_bridge.json"


# ---------------------------------------------------------------------------
# Small authoring helpers
# ---------------------------------------------------------------------------


def std(
    name: str,
    color,
    *,
    roughness: float = 0.5,
    metalness: float = 0.0,
    emissive=0x000000,
    emissive_intensity: float = 1.0,
    texture: str = "none",
    bump_scale: float = 0.0,
) -> sdk.MeshStandardMaterial:
    return sdk.MeshStandardMaterial(
        color=color,
        roughness=roughness,
        metalness=metalness,
        emissive=emissive,
        emissive_intensity=emissive_intensity,
        texture=texture,
        bump_scale=bump_scale,
        name=name,
    )


def box(name: str, size, material, position=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0)):
    return sdk.Mesh(
        sdk.BoxGeometry(*size),
        material,
        name=name,
        position=position,
        rotation=rotation,
    )


def cyl(
    name: str,
    r_top: float,
    r_bottom: float,
    height: float,
    segments: int,
    material,
    position=(0.0, 0.0, 0.0),
    rotation=(0.0, 0.0, 0.0),
    scale=(1.0, 1.0, 1.0),
):
    return sdk.Mesh(
        sdk.CylinderGeometry(r_top, r_bottom, height, segments),
        material,
        name=name,
        position=position,
        rotation=rotation,
        scale=scale,
    )


def sphere(
    name: str,
    radius: float,
    w_seg: int,
    h_seg: int,
    material,
    position=(0.0, 0.0, 0.0),
    scale=(1.0, 1.0, 1.0),
):
    return sdk.Mesh(
        sdk.SphereGeometry(radius, w_seg, h_seg),
        material,
        name=name,
        position=position,
        scale=scale,
    )


def cone(
    name: str,
    radius: float,
    height: float,
    segments: int,
    material,
    position=(0.0, 0.0, 0.0),
    rotation=(0.0, 0.0, 0.0),
):
    return sdk.Mesh(
        sdk.ConeGeometry(radius, height, segments),
        material,
        name=name,
        position=position,
        rotation=rotation,
    )


def make_materials() -> dict[str, sdk.MeshStandardMaterial]:
    mats = {}

    def add(m):
        mats[m.name] = m
        return m

    # Canyon walls
    add(std("canyon_terracotta", (0.78, 0.27, 0.14), roughness=0.84, texture="marble", bump_scale=0.22))
    add(std("canyon_ochre", (0.90, 0.45, 0.16), roughness=0.82, texture="noise", bump_scale=0.18))
    add(std("canyon_deep", (0.50, 0.15, 0.11), roughness=0.88, texture="marble", bump_scale=0.24))
    add(std("canyon_sand", (0.94, 0.62, 0.30), roughness=0.90, texture="noise", bump_scale=0.14))

    # Ballast & ties
    add(std("gravel_ballast", (0.39, 0.31, 0.25), roughness=0.95, texture="noise", bump_scale=0.50))
    add(std("pebble_dark", (0.21, 0.16, 0.13), roughness=0.92, texture="noise", bump_scale=0.28))
    add(std("pebble_warm", (0.60, 0.36, 0.21), roughness=0.90, texture="noise", bump_scale=0.24))
    add(std("pebble_pale", (0.72, 0.62, 0.50), roughness=0.88, texture="noise", bump_scale=0.20))
    add(std("tie_wood", (0.24, 0.125, 0.062), roughness=0.86, texture="wood", bump_scale=0.24))
    add(std("deck_wood", (0.33, 0.20, 0.11), roughness=0.84, texture="wood", bump_scale=0.22))
    add(std("trestle_steel", (0.16, 0.15, 0.16), roughness=0.52, metalness=0.78, texture="noise", bump_scale=0.06))
    add(std("iron_dark", (0.10, 0.095, 0.11), roughness=0.46, metalness=0.82, texture="noise", bump_scale=0.05))

    # Heated rails (Act 5: warm magenta -> molten gold gradient)
    add(
        std(
            "rail_hot_magenta",
            (0.76, 0.22, 0.36),
            roughness=0.26,
            metalness=0.88,
            emissive=(0.95, 0.18, 0.42),
            emissive_intensity=1.65,
            texture="noise",
            bump_scale=0.04,
        )
    )
    add(
        std(
            "rail_hot_gold",
            (0.95, 0.62, 0.22),
            roughness=0.20,
            metalness=0.86,
            emissive=(1.0, 0.58, 0.12),
            emissive_intensity=2.8,
            texture="noise",
            bump_scale=0.03,
        )
    )
    add(
        std(
            "rail_end_molten",
            (1.0, 0.80, 0.36),
            roughness=0.14,
            metalness=0.65,
            emissive=(1.0, 0.72, 0.18),
            emissive_intensity=4.4,
        )
    )

    # Heated rails (Act 6: intense hot magenta-red compression glow)
    add(
        std(
            "rail_compression_red",
            (0.84, 0.14, 0.30),
            roughness=0.22,
            metalness=0.85,
            emissive=(1.0, 0.10, 0.34),
            emissive_intensity=3.4,
            texture="noise",
            bump_scale=0.035,
        )
    )
    add(
        std(
            "rail_compression_core",
            (1.0, 0.30, 0.46),
            roughness=0.15,
            metalness=0.55,
            emissive=(1.0, 0.22, 0.44),
            emissive_intensity=4.8,
        )
    )

    # Props: green wooden toolbox & red-and-white thermometer
    add(std("toolbox_green", (0.14, 0.44, 0.24), roughness=0.66, texture="wood", bump_scale=0.14))
    add(std("toolbox_green_dark", (0.08, 0.28, 0.15), roughness=0.72, texture="wood", bump_scale=0.14))
    add(std("brass_trim", (0.92, 0.68, 0.24), roughness=0.24, metalness=0.90))
    add(std("thermo_white", (0.96, 0.95, 0.92), roughness=0.38))
    add(
        std(
            "thermo_red",
            (0.88, 0.10, 0.08),
            roughness=0.20,
            emissive=(1.0, 0.12, 0.08),
            emissive_intensity=1.2,
        )
    )
    add(std("thermo_tick", (0.12, 0.10, 0.12), roughness=0.60))

    # Mogul & beach umbrella
    add(std("suit_black", (0.05, 0.05, 0.065), roughness=0.45, metalness=0.12))
    add(std("shirt_white", (0.96, 0.96, 0.98), roughness=0.40))
    add(std("skin_warm", (0.96, 0.84, 0.72), roughness=0.48))
    add(std("hat_band_red", (0.82, 0.08, 0.10), roughness=0.45))
    add(std("umbrella_yellow", (0.98, 0.80, 0.14), roughness=0.48))
    add(std("umbrella_red", (0.88, 0.14, 0.10), roughness=0.48))
    add(std("chair_canvas", (0.94, 0.86, 0.68), roughness=0.72))
    add(std("drink_amber", (0.98, 0.72, 0.18), roughness=0.16, emissive=(0.95, 0.64, 0.12), emissive_intensity=0.6))

    return mats


# ---------------------------------------------------------------------------
# Act 5: Summer Heat Expansion Gap (Extreme Macro)
# ---------------------------------------------------------------------------


def build_macro_rail_segment(prefix: str, side: int, length: float, mats: dict) -> sdk.Group:
    """Build a realistic I-beam rail segment whose gap face sits at local x = 0.

    side = -1 -> extends into -X (left rail, inner face at x=0)
    side = +1 -> extends into +X (right rail, inner face at x=0)
    """
    grp = sdk.Group(name=prefix)
    cx = side * (length * 0.5)

    # Bottom flange, web, crown head
    grp.add(box(f"{prefix}_flange", (length, 0.042, 0.18), mats["rail_hot_magenta"], (cx, 0.021, 0.0)))
    grp.add(box(f"{prefix}_web", (length, 0.12, 0.052), mats["rail_hot_magenta"], (cx, 0.095, 0.0)))
    grp.add(box(f"{prefix}_head", (length, 0.056, 0.115), mats["rail_hot_gold"], (cx, 0.178, 0.0)))
    # Top polished crown runner
    grp.add(
        cyl(
            f"{prefix}_crown",
            0.056,
            0.056,
            length,
            16,
            mats["rail_hot_gold"],
            (cx, 0.194, 0.0),
            rotation=(0.0, 0.0, math.pi * 0.5),
            scale=(0.45, 1.0, 1.0),
        )
    )
    # Molten hot tip band right near the expansion gap face
    tip_len = 0.14
    tip_x = side * (tip_len * 0.5)
    grp.add(box(f"{prefix}_tip_head", (tip_len, 0.060, 0.120), mats["rail_end_molten"], (tip_x, 0.178, 0.0)))
    grp.add(box(f"{prefix}_tip_web", (tip_len * 0.7, 0.122, 0.056), mats["rail_hot_gold"], (side * tip_len * 0.35, 0.095, 0.0)))
    return grp


def build_toolbox(mats: dict, position=(0.0, 0.0, 0.0)) -> sdk.Group:
    grp = sdk.Group(name="green_toolbox", position=position, rotation=(0.0, -0.32, 0.0))
    grp.add(box("toolbox_body", (0.76, 0.30, 0.36), mats["toolbox_green"], (0.0, 0.15, 0.0)))
    grp.add(box("toolbox_trim_band", (0.78, 0.04, 0.38), mats["toolbox_green_dark"], (0.0, 0.28, 0.0)))
    # Slightly domed lid
    grp.add(box("toolbox_lid", (0.79, 0.09, 0.39), mats["toolbox_green"], (0.0, 0.335, 0.0)))
    grp.add(box("toolbox_lid_ridge", (0.72, 0.05, 0.24), mats["toolbox_green_dark"], (0.0, 0.39, 0.0)))
    # Brass latches & handle
    grp.add(box("toolbox_latch_l", (0.055, 0.08, 0.025), mats["brass_trim"], (-0.22, 0.27, 0.19)))
    grp.add(box("toolbox_latch_r", (0.055, 0.08, 0.025), mats["brass_trim"], (0.22, 0.27, 0.19)))
    grp.add(box("toolbox_handle_post_l", (0.035, 0.09, 0.035), mats["iron_dark"], (-0.12, 0.44, 0.0)))
    grp.add(box("toolbox_handle_post_r", (0.035, 0.09, 0.035), mats["iron_dark"], (0.12, 0.44, 0.0)))
    grp.add(
        cyl(
            "toolbox_handle_bar",
            0.022,
            0.022,
            0.28,
            12,
            mats["brass_trim"],
            (0.0, 0.48, 0.0),
            rotation=(0.0, 0.0, math.pi * 0.5),
        )
    )
    return grp


def build_thermometer(mats: dict, position=(0.0, 0.0, 0.0)) -> sdk.Group:
    grp = sdk.Group(name="thermometer_prop", position=position, rotation=(0.0, 0.18, -0.04))
    # Red outer rim backing + white scale plate
    grp.add(box("thermo_frame", (0.24, 1.08, 0.045), mats["thermo_red"], (0.0, 0.54, 0.0)))
    grp.add(box("thermo_plate", (0.18, 0.96, 0.028), mats["thermo_white"], (0.0, 0.55, 0.022)))
    # Top cap rounded mount
    grp.add(
        cyl(
            "thermo_top_cap",
            0.12,
            0.12,
            0.046,
            20,
            mats["thermo_red"],
            (0.0, 1.08, 0.0),
            rotation=(math.pi * 0.5, 0.0, 0.0),
        )
    )
    # Glass bulb & near-boiling red mercury column
    grp.add(sphere("thermo_bulb", 0.088, 18, 12, mats["thermo_red"], (0.0, 0.16, 0.055)))
    grp.add(cyl("thermo_column", 0.026, 0.026, 0.78, 14, mats["thermo_red"], (0.0, 0.58, 0.048)))
    # Graduated tick marks
    for i in range(9):
        y = 0.28 + i * 0.085
        w = 0.055 if i % 2 == 0 else 0.036
        grp.add(box(f"thermo_tick_l_{i}", (w, 0.012, 0.012), mats["thermo_tick"], (-0.055, y, 0.038)))
        grp.add(box(f"thermo_tick_r_{i}", (w, 0.012, 0.012), mats["thermo_tick"], (0.055, y, 0.038)))
    return grp


def build_act5_summer_heat() -> dict:
    mats = make_materials()
    scene = sdk.Scene(
        sky_top=(0.98, 0.68, 0.36),
        sky_bottom=(0.94, 0.42, 0.20),
        exposure=1.15,
        name="Act5SummerHeat",
    )

    # Lights: blazing summer sun + warm bounce + molten gap point light
    scene.add(
        sdk.DirectionalLight(
            color=(1.0, 0.88, 0.70),
            intensity=3.6,
            position=(4.5, 6.8, 3.2),
            target=(0.0, 0.12, 0.0),
            radius=0.35,
            name="sun_key",
        ),
        sdk.RectAreaLight(
            position=(-3.0, 2.2, 2.6),
            target=(0.0, 0.18, 0.0),
            width=4.0,
            height=2.2,
            color=(1.0, 0.66, 0.42),
            intensity=2.4,
            name="canyon_bounce",
        ),
        sdk.PointLight(
            color=(1.0, 0.48, 0.28),
            intensity=3.8,
            position=(0.0, 0.26, 0.18),
            radius=0.08,
            name="gap_heat_glow",
        ),
    )

    # Gravel ballast bed
    scene.add(box("ballast_bed", (18.0, 0.6, 14.0), mats["gravel_ballast"], (0.0, -0.34, -2.5)))

    # Wooden ties beneath hero track
    tie_xs = [-1.65, -1.10, -0.55, 0.0, 0.55, 1.10, 1.65]
    for i, tx in enumerate(tie_xs):
        scene.add(box(f"tie_{i}", (0.28, 0.13, 2.75), mats["tie_wood"], (tx, -0.065, -0.68)))
        # Iron tie plate & spikes under hero rail
        scene.add(box(f"tie_plate_{i}", (0.24, 0.022, 0.30), mats["iron_dark"], (tx, 0.008, 0.0)))
        scene.add(box(f"spike_f_{i}", (0.032, 0.048, 0.032), mats["iron_dark"], (tx, 0.032, 0.115)))
        scene.add(box(f"spike_b_{i}", (0.032, 0.048, 0.032), mats["iron_dark"], (tx, 0.032, -0.115)))

    # Scattered macro gravel pebbles around the gap
    rng = random.Random(505)
    pebble_mats = [mats["pebble_dark"], mats["pebble_warm"], mats["pebble_pale"]]
    for i in range(44):
        px = rng.uniform(-1.8, 1.8)
        pz = rng.uniform(-0.85, 0.95)
        if abs(pz) < 0.16 and abs(px) > 0.20:
            continue
        r = rng.uniform(0.025, 0.062)
        scene.add(
            sphere(
                f"pebble_{i}",
                r,
                10,
                8,
                pebble_mats[i % 3],
                (px, -0.02 + r * 0.45, pz),
                scale=(rng.uniform(0.9, 1.5), rng.uniform(0.5, 0.85), rng.uniform(0.8, 1.35)),
            )
        )

    # Hero foreground twin steel rails meeting at expansion gap centered at x = 0
    rail_len = 4.2
    gap_wide_half = 0.095   # 19 cm wide coin-sized macro opening at t = 0
    gap_thin_half = 0.004   # 8 mm paper-thin slit at t = 9.0

    hero_left = build_macro_rail_segment("hero_rail_left", -1, rail_len, mats)
    hero_left.position.set(-gap_wide_half, 0.012, 0.0)
    hero_right = build_macro_rail_segment("hero_rail_right", 1, rail_len, mats)
    hero_right.position.set(gap_wide_half, 0.012, 0.0)
    scene.add(hero_left, hero_right)

    # Parallel background companion rail pair (same expansion gap in sync)
    bg_left = build_macro_rail_segment("bg_rail_left", -1, rail_len, mats)
    bg_left.position.set(-gap_wide_half, 0.012, -1.42)
    bg_right = build_macro_rail_segment("bg_rail_right", 1, rail_len, mats)
    bg_right.position.set(gap_wide_half, 0.012, -1.42)
    scene.add(bg_left, bg_right)

    # Background storytelling props: green wooden toolbox + red-and-white thermometer
    scene.add(build_toolbox(mats, position=(-0.82, -0.04, -2.18)))
    scene.add(build_thermometer(mats, position=(0.74, -0.04, -2.02)))

    # Warm red canyon wall strata behind the track
    scene.add(box("canyon_wall_low", (24.0, 2.2, 2.0), mats["canyon_terracotta"], (0.0, 0.9, -6.4)))
    scene.add(box("canyon_wall_mid", (26.0, 2.8, 2.4), mats["canyon_ochre"], (-1.5, 3.1, -7.2)))
    scene.add(box("canyon_wall_high", (28.0, 3.4, 2.8), mats["canyon_deep"], (2.2, 5.6, -8.4)))
    scene.add(box("canyon_butte_l", (5.5, 4.8, 3.2), mats["canyon_terracotta"], (-4.2, 2.3, -5.8), (0.0, 0.12, 0.0)))
    scene.add(box("canyon_butte_r", (6.0, 5.4, 3.2), mats["canyon_sand"], (4.6, 2.5, -6.1), (0.0, -0.14, 0.0)))

    # Camera: extreme macro framing the expansion gap with gentle shallow DOF
    camera = sdk.PerspectiveCamera(
        fov=36.0,
        aspect=360.0 / 640.0,
        position=(-0.38, 0.56, 1.38),
        target=(0.0, 0.16, -0.05),
        aperture=0.022,
        focus_dist=1.45,
        name="MacroGapCamera",
    )

    # Animation: 9.0s (216 frames @ 24fps)
    # Two hot glowing rails slowly expand inward, closing the gap from wide -> razor-thin!
    t_rails = [0.0, 2.2, 4.5, 6.8, 8.5, 9.0]
    half_gaps = [gap_wide_half, 0.072, 0.044, 0.019, 0.005, gap_thin_half]

    animations = [
        sdk.KeyframeTrack(
            "hero_rail_left",
            "position",
            t_rails,
            [(-g, 0.012, 0.0) for g in half_gaps],
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "hero_rail_right",
            "position",
            t_rails,
            [(g, 0.012, 0.0) for g in half_gaps],
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "bg_rail_left",
            "position",
            t_rails,
            [(-g, 0.012, -1.42) for g in half_gaps],
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "bg_rail_right",
            "position",
            t_rails,
            [(g, 0.012, -1.42) for g in half_gaps],
            easing="ease_in_out",
        ),
        # Slow lateral camera dolly across the closing gap
        sdk.KeyframeTrack(
            "MacroGapCamera",
            "camera_pos",
            [0.0, 4.5, 9.0],
            [(-0.38, 0.56, 1.38), (0.04, 0.46, 1.18), (0.36, 0.38, 1.02)],
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "MacroGapCamera",
            "camera_target",
            [0.0, 4.5, 9.0],
            [(0.0, 0.16, -0.05), (0.0, 0.16, -0.02), (0.0, 0.16, 0.0)],
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "MacroGapCamera",
            "focus_dist",
            [0.0, 4.5, 9.0],
            [1.45, 1.24, 1.08],
            easing="ease_in_out",
        ),
    ]

    render_cfg = {
        "width": 360,
        "height": 640,
        "fps": 24,
        "frames": 216,
        "spp": 8,
        "bounces": 3,
        "denoise": True,
        "exposure": 1.15,
    }
    return sdk.SceneExporter.to_json(scene, camera=camera, animations=animations, render_cfg=render_cfg)


# ---------------------------------------------------------------------------
# Act 6: Boss vs Bridge (Wide Low-Angle Seamless Glowing Rails)
# ---------------------------------------------------------------------------


def build_mogul_and_umbrella(mats: dict, position=(2.18, 0.0, -18.5)) -> sdk.Group:
    """Tiny top-hat mogul relaxing on a lounge chair under a striped beach umbrella."""
    grp = sdk.Group(name="mogul_oasis", position=position, rotation=(0.0, -0.35, 0.0))

    # Beach lounge chair
    grp.add(box("chair_seat", (0.72, 0.08, 0.86), mats["chair_canvas"], (0.0, 0.38, 0.0)))
    grp.add(
        box(
            "chair_back",
            (0.72, 0.84, 0.08),
            mats["chair_canvas"],
            (0.0, 0.72, -0.44),
            rotation=(-0.48, 0.0, 0.0),
        )
    )
    for lx in (-0.31, 0.31):
        for lz in (-0.34, 0.34):
            grp.add(box(f"chair_leg_{lx:.1f}_{lz:.1f}", (0.06, 0.38, 0.06), mats["tie_wood"], (lx, 0.19, lz)))

    # Mogul figure (seated)
    grp.add(box("mogul_legs", (0.42, 0.22, 0.62), mats["suit_black"], (0.0, 0.52, 0.18)))
    grp.add(box("mogul_torso", (0.48, 0.56, 0.30), mats["suit_black"], (0.0, 0.88, -0.10)))
    grp.add(box("mogul_shirt", (0.20, 0.44, 0.05), mats["shirt_white"], (0.0, 0.92, 0.055)))
    grp.add(box("mogul_bowtie", (0.14, 0.055, 0.04), mats["hat_band_red"], (0.0, 1.11, 0.085)))
    grp.add(sphere("mogul_head", 0.20, 16, 12, mats["skin_warm"], (0.0, 1.32, -0.06)))
    # Top hat
    grp.add(cyl("mogul_hat_brim", 0.29, 0.29, 0.038, 20, mats["suit_black"], (0.0, 1.48, -0.06)))
    grp.add(cyl("mogul_hat_band", 0.185, 0.185, 0.065, 20, mats["hat_band_red"], (0.0, 1.53, -0.06)))
    grp.add(cyl("mogul_hat_crown", 0.195, 0.178, 0.34, 20, mats["suit_black"], (0.0, 1.72, -0.06)))
    # Tiny iced drink held to the side
    grp.add(cyl("mogul_drink", 0.06, 0.048, 0.14, 12, mats["drink_amber"], (-0.36, 0.86, 0.18)))

    # Yellow-and-red striped beach umbrella
    grp.add(
        cyl(
            "umbrella_pole",
            0.042,
            0.048,
            2.95,
            12,
            mats["brass_trim"],
            (0.18, 1.46, -0.22),
            rotation=(0.08, 0.0, 0.12),
        )
    )
    canopy = sdk.Group(name="umbrella_canopy", position=(0.0, 2.86, -0.10), rotation=(0.08, 0.0, 0.12))
    # Inner dome core + 12 alternating yellow/red radial panels
    canopy.add(cone("umbrella_core", 1.52, 0.62, 12, mats["umbrella_yellow"], (0.0, 0.0, 0.0)))
    panel_count = 12
    for i in range(panel_count):
        ang = (2.0 * math.pi * i) / panel_count
        mat = mats["umbrella_yellow"] if i % 2 == 0 else mats["umbrella_red"]
        px = math.cos(ang) * 0.80
        pz = math.sin(ang) * 0.80
        canopy.add(
            box(
                f"umbrella_stripe_{i}",
                (1.56, 0.06, 0.44),
                mat,
                (px, -0.04, pz),
                rotation=(0.0, -ang, -0.34),
            )
        )
    canopy.add(sphere("umbrella_finial", 0.09, 12, 8, mats["brass_trim"], (0.0, 0.34, 0.0)))
    grp.add(canopy)
    return grp


def build_act6_boss_vs_bridge() -> dict:
    mats = make_materials()
    scene = sdk.Scene(
        sky_top=(0.12, 0.40, 0.88),
        sky_bottom=(0.98, 0.56, 0.22),
        exposure=1.15,
        name="Act6BossVsBridge",
    )

    # Lights: blazing summer blue-orange sky sun + canyon bounce + hot rail glow accents
    scene.add(
        sdk.DirectionalLight(
            color=(1.0, 0.90, 0.72),
            intensity=3.8,
            position=(18.0, 24.0, 10.0),
            target=(0.0, 0.0, -24.0),
            radius=0.45,
            name="summer_sun",
        ),
        sdk.RectAreaLight(
            position=(-10.0, 6.0, -14.0),
            target=(0.5, 0.5, -20.0),
            width=12.0,
            height=6.0,
            color=(1.0, 0.58, 0.28),
            intensity=2.1,
            name="canyon_warm_fill",
        ),
        sdk.PointLight(
            color=(1.0, 0.16, 0.38),
            intensity=6.0,
            position=(0.0, 0.55, -8.0),
            radius=0.25,
            name="rail_glow_near",
        ),
        sdk.PointLight(
            color=(1.0, 0.16, 0.38),
            intensity=7.5,
            position=(0.0, 0.65, -24.0),
            radius=0.30,
            name="rail_glow_mid",
        ),
    )

    bridge_len = 110.0
    bridge_center_z = -42.0

    # High canyon bridge deck & steel girders
    scene.add(box("bridge_deck_planks", (6.8, 0.32, bridge_len), mats["deck_wood"], (0.0, -0.16, bridge_center_z)))
    scene.add(box("bridge_girder_l", (0.48, 1.35, bridge_len), mats["trestle_steel"], (-3.1, -0.96, bridge_center_z)))
    scene.add(box("bridge_girder_r", (0.48, 1.35, bridge_len), mats["trestle_steel"], (3.1, -0.96, bridge_center_z)))

    # Side handrails along the walkway
    scene.add(box("handrail_top_l", (0.14, 0.10, bridge_len), mats["tie_wood"], (-3.28, 1.05, bridge_center_z)))
    scene.add(box("handrail_top_r", (0.14, 0.10, bridge_len), mats["tie_wood"], (3.28, 1.05, bridge_center_z)))
    for idx, z in enumerate(range(10, -96, -8)):
        scene.add(box(f"post_l_{idx}", (0.14, 1.12, 0.14), mats["tie_wood"], (-3.28, 0.54, float(z))))
        scene.add(box(f"post_r_{idx}", (0.14, 1.12, 0.14), mats["tie_wood"], (3.28, 0.54, float(z))))

    # Trestle bents plunging down into the canyon chasm
    for idx, z in enumerate(range(0, -92, -14)):
        zf = float(z)
        scene.add(box(f"trestle_leg_l_{idx}", (0.52, 22.0, 0.52), mats["trestle_steel"], (-3.6, -12.0, zf), (0.0, 0.0, -0.11)))
        scene.add(box(f"trestle_leg_r_{idx}", (0.52, 22.0, 0.52), mats["trestle_steel"], (3.6, -12.0, zf), (0.0, 0.0, 0.11)))
        scene.add(box(f"trestle_cross_{idx}", (8.8, 0.36, 0.36), mats["trestle_steel"], (0.0, -6.5, zf)))

    # Railroad ties across the bridge deck (no expansion gap anywhere!)
    for idx, z in enumerate(range(10, -94, -1)):
        scene.add(box(f"bridge_tie_{idx}", (2.65, 0.12, 0.24), mats["tie_wood"], (0.0, 0.06, float(z))))

    # Long seamless gapless rails glowing intense hot magenta-red
    def build_seamless_rail(name: str, x_pos: float) -> sdk.Group:
        g = sdk.Group(name=name, position=(x_pos, 0.12, bridge_center_z))
        g.add(box(f"{name}_flange", (0.20, 0.045, bridge_len), mats["rail_compression_red"], (0.0, 0.022, 0.0)))
        g.add(box(f"{name}_web", (0.062, 0.14, bridge_len), mats["rail_compression_red"], (0.0, 0.11, 0.0)))
        g.add(box(f"{name}_head", (0.135, 0.068, bridge_len), mats["rail_compression_core"], (0.0, 0.205, 0.0)))
        return g

    scene.add(build_seamless_rail("seamless_rail_left", -0.72))
    scene.add(build_seamless_rail("seamless_rail_right", 0.72))

    # Tiny top-hat mogul relaxing under his yellow-and-red striped beach umbrella
    scene.add(build_mogul_and_umbrella(mats, position=(2.18, 0.0, -18.5)))

    # Towering red canyon walls framing both sides of the chasm + distant mesa
    scene.add(box("canyon_left_base", (18.0, 38.0, 130.0), mats["canyon_terracotta"], (-22.0, -4.0, -45.0)))
    scene.add(box("canyon_left_ledge", (14.0, 16.0, 120.0), mats["canyon_ochre"], (-26.0, 16.0, -48.0)))
    scene.add(box("canyon_right_base", (18.0, 36.0, 130.0), mats["canyon_terracotta"], (23.0, -5.0, -45.0)))
    scene.add(box("canyon_right_ledge", (15.0, 18.0, 120.0), mats["canyon_deep"], (27.0, 15.0, -48.0)))
    scene.add(box("canyon_mesa_far", (48.0, 26.0, 14.0), mats["canyon_ochre"], (0.0, 4.0, -104.0)))
    scene.add(box("canyon_floor", (70.0, 2.0, 150.0), mats["canyon_deep"], (0.0, -23.0, -45.0)))

    # Wide low-angle camera looking straight down the glowing seamless rails
    camera = sdk.PerspectiveCamera(
        fov=54.0,
        aspect=360.0 / 640.0,
        position=(0.0, 0.56, 6.5),
        target=(0.15, 0.86, -28.0),
        aperture=0.0,
        focus_dist=20.0,
        name="BridgePushCamera",
    )

    # Rapid push down the groaning rails over 8.0s (192 frames @ 24fps)
    # Plus subtle thermal compression shudder on the long seamless rails
    shudder_t = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    shudder_l = [(-0.72 + (0.018 if i % 2 else -0.012) * (i / 8.0), 0.12, bridge_center_z) for i in range(len(shudder_t))]
    shudder_r = [(0.72 - (0.018 if i % 2 else -0.012) * (i / 8.0), 0.12, bridge_center_z) for i in range(len(shudder_t))]

    animations = [
        sdk.KeyframeTrack(
            "BridgePushCamera",
            "camera_pos",
            [0.0, 2.5, 5.5, 8.0],
            [(0.0, 0.56, 6.5), (-0.08, 0.52, -0.5), (0.06, 0.54, -8.8), (0.02, 0.62, -13.6)],
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "BridgePushCamera",
            "camera_target",
            [0.0, 2.5, 5.5, 8.0],
            [(0.15, 0.86, -28.0), (0.35, 0.92, -30.0), (0.72, 1.04, -32.0), (1.15, 1.15, -34.0)],
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack("seamless_rail_left", "position", shudder_t, shudder_l, easing="linear"),
        sdk.KeyframeTrack("seamless_rail_right", "position", shudder_t, shudder_r, easing="linear"),
    ]

    render_cfg = {
        "width": 360,
        "height": 640,
        "fps": 24,
        "frames": 192,
        "spp": 8,
        "bounces": 3,
        "denoise": True,
        "exposure": 1.15,
    }
    return sdk.SceneExporter.to_json(scene, camera=camera, animations=animations, render_cfg=render_cfg)


def write_and_validate(path: Path, data: dict) -> None:
    sdk.validate_scene_ir(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    r = data["render"]
    print(
        f"OK {path} | {r['width']}x{r['height']} {r['fps']}fps "
        f"{r['frames']}f ({r['frames']/r['fps']:.1f}s) spp={r['spp']} "
        f"bounces={r['bounces']} denoise={r['denoise']} exp={r['exposure']} | "
        f"objects={len(data['objects'])} materials={len(data['materials'])} "
        f"lights={len(data['lights'])} anims={len(data['animations'])}"
    )


def main() -> None:
    write_and_validate(ACT5_PATH, build_act5_summer_heat())
    write_and_validate(ACT6_PATH, build_act6_boss_vs_bridge())


if __name__ == "__main__":
    main()
