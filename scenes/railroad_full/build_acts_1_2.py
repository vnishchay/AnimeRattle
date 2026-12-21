#!/usr/bin/env python3
"""Build Act 1 and Act 2 canonical Scene IR v1 JSON files for the railroad short.

Act 1 reuses the desert canyon / locomotive / worker set from
``build_railroad_short.py`` stretched to a 4.0s, 96-frame, 24fps push-in.
Act 2 is a bespoke high steel trestle bridge over a blue-shadowed red canyon
gorge that orbits to a golden platform where the railroad mogul Vandergold
stands beside four glowing money bags.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

SCENES_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCENES_ROOT.parent
CLI_DIR = REPO_ROOT / "cli"
for _dir in (str(CLI_DIR), str(SCENES_ROOT)):
    if _dir not in sys.path:
        sys.path.insert(0, _dir)

import animerattle_sdk as sdk  # noqa: E402
import build_railroad_short as short  # noqa: E402

ACT1_PATH = OUT_DIR / "act1_canyon_gap.json"
ACT2_PATH = OUT_DIR / "act2_bridge_mogul.json"

WIDTH = 360
HEIGHT = 640
FPS = 24
SPP = 8
BOUNCES = 3
EXPOSURE = 1.15

DECK_Y = 5.5
GORGE_FLOOR_Y = -5.0
RIM_X = 9.0


def std(name, color, *, roughness=0.5, metalness=0.0, emissive=0x000000,
        emissive_intensity=1.0, texture="none", bump_scale=0.0):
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


def mesh(name, geometry, material, position=(0.0, 0.0, 0.0),
         rotation=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    return sdk.Mesh(
        geometry,
        material,
        name=name,
        position=position,
        rotation=rotation,
        scale=scale,
    )


def box(name, size, material, position, rotation=(0.0, 0.0, 0.0)):
    return mesh(name, sdk.BoxGeometry(*size), material, position, rotation)


def cylinder(name, r_top, r_bottom, height, segments, material, position,
             rotation=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    return mesh(
        name,
        sdk.CylinderGeometry(r_top, r_bottom, height, segments),
        material,
        position,
        rotation,
        scale,
    )


def sphere(name, radius, width_segments, height_segments, material, position,
           rotation=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    return mesh(
        name,
        sdk.SphereGeometry(radius, width_segments, height_segments),
        material,
        position,
        rotation,
        scale,
    )


def capsule(name, radius, length, cap_segments, radial_segments, material,
            position, rotation=(0.0, 0.0, 0.0)):
    return mesh(
        name,
        sdk.CapsuleGeometry(radius, length, cap_segments, radial_segments),
        material,
        position,
        rotation,
    )


def smoothstep(u):
    return u * u * (3.0 - 2.0 * u)


def export_and_validate(scene, camera, lights, animations, render_cfg, path):
    ir = sdk.SceneExporter.to_json(scene, camera, lights, animations, render_cfg)
    for mat in ir["materials"]:
        mat["emissive"] = [round(float(c), 6) for c in mat["emissive"]]
    sdk.validate_scene_ir(ir)
    path.write_text(json.dumps(ir, indent=2) + "\n", encoding="utf-8")
    reloaded = json.loads(path.read_text(encoding="utf-8"))
    sdk.validate_scene_ir(reloaded)
    summary = {
        "resolution": f"{ir['render']['width']}x{ir['render']['height']}",
        "fps": ir["render"]["fps"],
        "frames": ir["render"]["frames"],
        "duration": round(ir["render"]["frames"] / ir["render"]["fps"], 3),
        "spp": ir["render"]["spp"],
        "bounces": ir["render"]["bounces"],
        "materials": len(ir["materials"]),
        "objects": len(ir["objects"]),
        "lights": len(ir["lights"]),
        "animations": len(ir["animations"]),
    }
    print(f"OK   {path.name}  {summary}")
    return ir


# ---------------------------------------------------------------------------
# Act 1 - Canyon gap
# ---------------------------------------------------------------------------

ACT1_DURATION = 4.0
ACT1_FRAMES = 96


def build_act1():
    scene = sdk.Scene(
        sky_top=(0.18, 0.48, 0.88),
        sky_bottom=(0.65, 0.82, 0.96),
        exposure=EXPOSURE,
        name="act1_canyon_gap",
    )
    mats = short.build_materials()
    short.add_canyon(scene, mats)
    short.add_track(scene, mats)
    train = short.add_locomotive(scene, mats)
    short.add_worker(scene, mats)
    short.add_set_dressing(scene, mats)

    sun = sdk.DirectionalLight(
        color=0xFFE2B8,
        intensity=2.8,
        position=(-5.5, 9.5, 4.8),
        target=(0.0, 0.0, -5.0),
        name="desert_sun",
    )
    rim = sdk.RectAreaLight(
        position=(3.4, 4.6, -3.6),
        target=(0.0, 0.8, 0.6),
        width=3.6,
        height=3.0,
        color=0xFFD2A0,
        intensity=15.0,
        radius=0.25,
        name="warm_canyon_rim",
    )
    scene.add(sun, rim)

    camera = sdk.PerspectiveCamera(
        fov=46.0,
        aspect=WIDTH / HEIGHT,
        position=(0.35, 1.45, 4.4),
        target=(-0.15, 0.65, -1.5),
        aperture=0.0,
        name="act1_camera",
    )

    camera_times = [ACT1_DURATION * i / 16.0 for i in range(17)]
    camera_positions = []
    for t in camera_times:
        e = smoothstep(t / ACT1_DURATION)
        camera_positions.append((
            0.35 + (0.20 - 0.35) * e,
            1.45 + (1.25 - 1.45) * e,
            4.4 + (3.2 - 4.4) * e,
        ))

    worker_times = [0.0, 1.0, 2.0, 3.0, 4.0]
    worker_rot_values = [
        (0.015, 0.025, -0.360),
        (0.030, -0.020, -0.388),
        (0.010, -0.035, -0.352),
        (0.005, 0.010, -0.382),
        (0.015, 0.025, -0.360),
    ]
    worker_pos_values = [
        (-0.85, 0.000, 1.20),
        (-0.85, 0.026, 1.20),
        (-0.85, 0.004, 1.20),
        (-0.85, 0.022, 1.20),
        (-0.85, 0.000, 1.20),
    ]

    tracks = [
        sdk.KeyframeTrack(
            "train_root", "position", [0.0, ACT1_DURATION],
            [(0.0, 0.0, -16.0), (0.0, 0.0, -4.5)],
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "act1_camera", "camera_pos", camera_times, camera_positions,
            easing="linear",
        ),
        sdk.KeyframeTrack(
            "worker_root", "rotation", worker_times, worker_rot_values,
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "worker_root", "position", worker_times, worker_pos_values,
            easing="ease_in_out",
        ),
    ]

    for wheel in train["wheels"]:
        tracks.append(sdk.KeyframeTrack(
            wheel.name, "rotation", [0.0, ACT1_DURATION],
            [(0.0, 0.0, math.pi / 2.0),
             (-4.0 / 3.0 * 8.5, 0.0, math.pi / 2.0)],
            easing="linear",
        ))

    smoke_puffs = [
        ("smoke_puff_1", (0.02, 2.98, 0.53), 0.16),
        ("smoke_puff_2", (0.10, 3.30, 0.45), 0.22),
        ("smoke_puff_3", (-0.06, 3.65, 0.35), 0.28),
    ]
    for name, (px, py, pz), rise in smoke_puffs:
        rise *= 1.25
        tracks.append(sdk.KeyframeTrack(
            name, "position", [0.0, ACT1_DURATION * 0.5, ACT1_DURATION],
            [(px, py, pz), (px + 0.05, py + rise * 0.55, pz - 0.03),
             (px - 0.04, py + rise, pz - 0.07)],
            easing="ease_in_out",
        ))

    clip = sdk.AnimationClip(
        name="act1_canyon_gap_take", tracks=tracks, duration=ACT1_DURATION
    )
    render_cfg = {
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "frames": ACT1_FRAMES,
        "spp": SPP,
        "bounces": BOUNCES,
        "denoise": True,
        "exposure": EXPOSURE,
    }
    return export_and_validate(
        scene, camera, [sun, rim], [clip], render_cfg, ACT1_PATH
    )


# ---------------------------------------------------------------------------
# Act 2 - Trestle bridge + mogul platform
# ---------------------------------------------------------------------------

ACT2_DURATION = 8.0
ACT2_FRAMES = 192


def build_act2_materials():
    mats = {}

    def add(mat):
        mats[mat.name] = mat
        return mat

    # Canyon strata (red-orange sandstone, plus blue-shadowed depths)
    add(std("gorge_terracotta", (0.72, 0.24, 0.12), roughness=0.84,
            texture="marble", bump_scale=0.22))
    add(std("gorge_ochre", (0.86, 0.42, 0.15), roughness=0.82,
            texture="noise", bump_scale=0.18))
    add(std("gorge_deep", (0.46, 0.14, 0.11), roughness=0.88,
            texture="marble", bump_scale=0.24))
    add(std("gorge_sand", (0.90, 0.56, 0.28), roughness=0.90,
            texture="noise", bump_scale=0.15))
    add(std("gorge_shadow", (0.20, 0.12, 0.19), roughness=0.92,
            texture="marble", bump_scale=0.20))
    add(std("gorge_water", (0.035, 0.09, 0.24), roughness=0.22, metalness=0.35,
            emissive=(0.02, 0.06, 0.18), emissive_intensity=0.9,
            texture="noise", bump_scale=0.10))
    add(std("gorge_ripple", (0.16, 0.34, 0.66), roughness=0.18, metalness=0.30,
            emissive=(0.10, 0.24, 0.52), emissive_intensity=0.9))

    # Bridge steel
    add(std("bridge_steel", (0.11, 0.22, 0.17), roughness=0.42, metalness=0.72,
            texture="noise", bump_scale=0.05))
    add(std("bridge_steel_dark", (0.055, 0.085, 0.080), roughness=0.48, metalness=0.68,
            texture="noise", bump_scale=0.05))
    add(std("bridge_steel_light", (0.22, 0.30, 0.26), roughness=0.36, metalness=0.78,
            texture="noise", bump_scale=0.04))
    add(std("rail_steel", (0.73, 0.77, 0.83), roughness=0.22, metalness=0.92,
            texture="noise", bump_scale=0.035))
    add(std("tie_wood", (0.23, 0.12, 0.06), roughness=0.86,
            texture="wood", bump_scale=0.24))
    add(std("ballast_dark", (0.30, 0.25, 0.21), roughness=0.94,
            texture="noise", bump_scale=0.40))
    add(std("tie_plate_brass", (0.92, 0.64, 0.22), roughness=0.28, metalness=0.86))

    # Golden platform + red carpet
    add(std("platform_gold", (0.84, 0.61, 0.19), roughness=0.30, metalness=0.78,
            texture="noise", bump_scale=0.05))
    add(std("platform_gold_trim", (0.96, 0.74, 0.30), roughness=0.20, metalness=0.90))
    add(std("carpet_red", (0.60, 0.035, 0.055), roughness=0.88,
            texture="noise", bump_scale=0.08))
    add(std("carpet_trim", (0.95, 0.72, 0.24), roughness=0.32, metalness=0.80))

    # Money bags
    add(std("money_gold", (1.0, 0.74, 0.22), roughness=0.26, metalness=0.60,
            emissive=(1.0, 0.64, 0.16), emissive_intensity=1.75,
            texture="noise", bump_scale=0.06))
    add(std("money_gold_rope", (0.80, 0.50, 0.12), roughness=0.45, metalness=0.55,
            emissive=(0.9, 0.5, 0.12), emissive_intensity=0.6))
    add(std("sparkle_gold", (1.0, 0.86, 0.45), roughness=0.10,
            emissive=(1.0, 0.78, 0.30), emissive_intensity=3.2))

    # Vandergold the mogul
    add(std("mogul_white", (0.96, 0.94, 0.90), roughness=0.45))
    add(std("mogul_black", (0.028, 0.026, 0.032), roughness=0.46, metalness=0.14))
    add(std("mogul_tux", (0.040, 0.040, 0.052), roughness=0.58,
            texture="noise", bump_scale=0.05))
    add(std("mogul_gold_trim", (0.95, 0.72, 0.24), roughness=0.22, metalness=0.90))
    add(std("mogul_shirt", (0.93, 0.92, 0.88), roughness=0.60))
    add(std("cane_wood", (0.12, 0.06, 0.03), roughness=0.42, metalness=0.20,
            texture="wood", bump_scale=0.05))

    return mats


def add_gorge(scene, mats):
    gorge = sdk.Group(name="gorge_root")
    scene.add(gorge)

    # Deep blue-shadowed river at the canyon floor
    gorge.add(box("gorge_water_plane", (RIM_X * 2 + 10.0, 0.4, 74.0),
                  mats["gorge_water"], (0.0, GORGE_FLOOR_Y - 0.2, 0.0)))
    for ri, (rz, rw, rd, rx) in enumerate((
        (-14.0, 7.0, 0.7, -2.0),
        (-6.0, 5.0, 0.55, 1.5),
        (2.0, 9.0, 0.8, -0.5),
        (10.0, 5.5, 0.6, 2.0),
        (19.0, 8.0, 0.75, -1.5),
    )):
        gorge.add(box(f"gorge_ripple_{ri}", (rw, 0.05, rd),
                      mats["gorge_ripple"], (rx, GORGE_FLOOR_Y + 0.03, rz)))

    # Layered red sandstone canyon walls with blue-shadowed bases
    col_len = 5.0
    col_count = 10
    z_front = 22.5
    layer_count = 8
    layer_mats = ["gorge_terracotta", "gorge_ochre", "gorge_terracotta",
                  "gorge_deep", "gorge_ochre", "gorge_terracotta",
                  "gorge_sand", "gorge_terracotta"]

    for side, tag in ((-1.0, "w"), (1.0, "e")):
        wall = sdk.Group(name=f"gorge_wall_{tag}")
        gorge.add(wall)
        for j in range(col_count):
            zc = z_front - j * col_len
            wave = math.sin(0.8 * j + (0.0 if side < 0 else 1.4))
            wave2 = math.sin(1.6 * j + (2.2 if side < 0 else 0.5))
            y_cursor = GORGE_FLOOR_Y
            for li in range(layer_count):
                h = 2.25 + 0.34 * math.sin(1.2 * j + li * 1.7 + side)
                if li == layer_count - 1:
                    h = max(1.8, h)
                depth = 4.2 + 0.55 * wave * (1.0 if li > 0 else 0.5)
                inner = RIM_X + 0.12 * wave2 * (1.0 if li == 2 else 0.35)
                x_center = side * (inner + depth * 0.5)
                y_center = y_cursor + h * 0.5
                if li <= 1:
                    mat_key = "gorge_shadow"
                elif li == 2:
                    mat_key = "gorge_deep"
                else:
                    mat_key = layer_mats[(j + li + (0 if side < 0 else 2)) % len(layer_mats)]
                wall.add(box(
                    f"gorge_{tag}_{j}_{li}",
                    (depth, h, col_len - 0.08),
                    mats[mat_key],
                    (x_center, y_center, zc),
                ))
                y_cursor += h - 0.10

            # Broken red ledge slab along the inner canyon face
            if j % 2 == 0:
                slab_h = 0.55 + 0.25 * (0.5 + 0.5 * wave)
                wall.add(box(
                    f"gorge_{tag}_ledge_{j}",
                    (1.1, slab_h, col_len * 0.55),
                    mats["gorge_deep" if j % 4 == 0 else "gorge_sand"],
                    (side * (RIM_X - 0.35), GORGE_FLOOR_Y + 5.4 + slab_h * 0.5
                     + 0.4 * wave, zc + 0.3 * wave2),
                ))

        # Rim cap rocks above the wall line for a sculpted skyline
        for cj in range(5):
            zc = 18.0 - cj * 9.4
            cap_h = 1.9 + 0.45 * math.sin(1.1 * cj + side)
            wall.add(box(
                f"gorge_{tag}_cap_{cj}",
                (2.8, cap_h, 4.4),
                mats["gorge_ochre" if (cj + (1 if side > 0 else 0)) % 2 == 0
                     else "gorge_terracotta"],
                (side * (RIM_X + 1.5), 12.6 + cap_h * 0.5, zc),
            ))

    # Far canyon mesas closing the horizon
    far = sdk.Group(name="gorge_far")
    scene.add(far)
    far.add(box("far_mesa_center", (12.0, 12.0, 4.0), mats["gorge_deep"],
                (0.0, 2.5, -36.0)))
    far.add(box("far_mesa_left", (10.0, 9.0, 4.0), mats["gorge_terracotta"],
                (-11.0, 0.5, -33.0)))
    far.add(box("far_mesa_right", (10.0, 10.0, 4.0), mats["gorge_terracotta"],
                (11.0, 1.0, -33.0)))
    far.add(box("far_mesa_cap", (6.0, 3.4, 3.5), mats["gorge_ochre"],
                (-2.0, 9.5, -36.5)))


def add_bridge(scene, mats):
    bridge = sdk.Group(name="bridge_root")
    scene.add(bridge)

    span = RIM_X * 2.0
    deck_z = 1.60
    truss_z = 1.78

    # Deck girder body
    bridge.add(box("bridge_deck", (span + 0.4, 0.34, deck_z * 2.0),
                   mats["bridge_steel_dark"], (0.0, DECK_Y - 0.17, 0.0)))
    bridge.add(box("bridge_ballast", (span + 0.1, 0.10, deck_z * 2.0 - 0.45),
                   mats["ballast_dark"], (0.0, DECK_Y + 0.05, 0.0)))

    # 20 wooden ties + brass tie plates
    tie_count = 20
    x_start, x_end = -8.55, 8.55
    tie_step = (x_end - x_start) / (tie_count - 1)
    for i in range(tie_count):
        tx = x_start + i * tie_step
        bridge.add(box(f"bridge_tie_{i:02d}", (0.24, 0.10, 1.96),
                       mats["tie_wood"], (tx, DECK_Y + 0.15, 0.0)))
        for side, tag in ((-1.0, "s"), (1.0, "n")):
            bridge.add(box(f"bridge_tie_plate_{i:02d}_{tag}",
                           (0.18, 0.025, 0.18),
                           mats["tie_plate_brass"],
                           (tx, DECK_Y + 0.215, side * 0.55)))

    # Twin steel rails running the full span
    for side, tag in ((-1.0, "s"), (1.0, "n")):
        rz = side * 0.55
        bridge.add(box(f"bridge_rail_{tag}", (span + 0.2, 0.16, 0.09),
                       mats["rail_steel"], (0.0, DECK_Y + 0.28, rz)))
        bridge.add(box(f"bridge_rail_foot_{tag}", (span + 0.2, 0.05, 0.20),
                       mats["bridge_steel_light"], (0.0, DECK_Y + 0.215, rz)))

    # Tall side trusses: chords, posts, crossing diagonals
    post_xs = [-RIM_X + i * 3.0 for i in range(7)]
    bottom_y = 5.28
    top_y = 9.30
    bay_h = top_y - bottom_y
    post_y = 0.5 * (bottom_y + top_y)
    bay_w = 3.0
    diag_len = math.hypot(bay_w, bay_h)
    diag_ang = math.atan2(bay_h, bay_w)

    for side, tag in ((-1.0, "s"), (1.0, "n")):
        tz = side * truss_z
        bridge.add(box(f"truss_bottom_chord_{tag}", (span + 0.5, 0.26, 0.24),
                       mats["bridge_steel"], (0.0, bottom_y, tz)))
        bridge.add(box(f"truss_top_chord_{tag}", (span + 0.5, 0.24, 0.24),
                       mats["bridge_steel"], (0.0, top_y, tz)))
        for pi, px in enumerate(post_xs):
            bridge.add(box(f"truss_post_{tag}_{pi}", (0.24, bay_h, 0.24),
                           mats["bridge_steel_light"], (px, post_y, tz)))
        for bi in range(len(post_xs) - 1):
            bx = post_xs[bi] + bay_w * 0.5
            bridge.add(box(
                f"truss_diag_{tag}_{bi}_a", (diag_len, 0.16, 0.15),
                mats["bridge_steel"], (bx, post_y, tz),
                rotation=(0.0, 0.0, diag_ang),
            ))
            bridge.add(box(
                f"truss_diag_{tag}_{bi}_b", (diag_len, 0.16, 0.15),
                mats["bridge_steel"], (bx, post_y, tz),
                rotation=(0.0, 0.0, -diag_ang),
            ))
        # Rivet-like brass plates where diagonals cross
        for bi in range(len(post_xs) - 1):
            bx = post_xs[bi] + bay_w * 0.5
            bridge.add(cylinder(f"truss_gusset_{tag}_{bi}", 0.16, 0.16, 0.20, 10,
                                mats["tie_plate_brass"], (bx, post_y, tz),
                                rotation=(math.pi / 2.0, 0.0, 0.0)))

    # Overhead cross struts + under-deck cross beams at each truss post
    for pi, px in enumerate(post_xs):
        bridge.add(box(f"bridge_top_strut_{pi}", (0.22, 0.22, truss_z * 2.0 + 0.2),
                       mats["bridge_steel_light"], (px, top_y, 0.0)))
        bridge.add(box(f"bridge_under_beam_{pi}", (0.26, 0.24, truss_z * 2.0 + 0.2),
                       mats["bridge_steel_dark"], (px, DECK_Y - 0.44, 0.0)))

    # Tall steel trestle bents dropping into the blue gorge
    tower_xs = (-4.5, 0.0, 4.5)
    leg_y_top = DECK_Y - 0.36
    tower_h = leg_y_top - GORGE_FLOOR_Y
    leg_half_x = 0.85
    leg_z = 1.30
    level_ys = (-3.2, -0.8, 1.6, 3.9)

    for ti, tx in enumerate(tower_xs):
        for side, tag in ((-1.0, "s"), (1.0, "n")):
            # Two legs per side of the bent
            for lx, ltag in ((-leg_half_x, "a"), (leg_half_x, "b")):
                bridge.add(box(
                    f"trestle_{ti}_leg_{tag}_{ltag}", (0.30, tower_h, 0.30),
                    mats["bridge_steel"],
                    (tx + lx, GORGE_FLOOR_Y + tower_h * 0.5, side * leg_z),
                ))
            # Cross ties along Z joining the two legs at each level
            for li, ly in enumerate(level_ys):
                bridge.add(box(
                    f"trestle_{ti}_brace_x_{tag}_{li}", (leg_half_x * 2.0 + 0.3, 0.18, 0.18),
                    mats["bridge_steel_light"], (tx, ly, side * leg_z),
                ))
            # X-bracing on the Z faces
            for li in range(len(level_ys)):
                ly_top = level_ys[li]
                ly_bot = GORGE_FLOOR_Y if li == 0 else level_ys[li - 1]
                cy = 0.5 * (ly_top + ly_bot)
                dy = ly_top - ly_bot
                xdiag_len = math.hypot(leg_half_x * 2.0, dy)
                xdiag_ang = math.atan2(dy, leg_half_x * 2.0)
                bridge.add(box(
                    f"trestle_{ti}_xbrace_{tag}_{li}_a",
                    (xdiag_len, 0.13, 0.13),
                    mats["bridge_steel_light"], (tx, cy, side * leg_z),
                    rotation=(0.0, 0.0, xdiag_ang),
                ))
                bridge.add(box(
                    f"trestle_{ti}_xbrace_{tag}_{li}_b",
                    (xdiag_len, 0.13, 0.13),
                    mats["bridge_steel_light"], (tx, cy, side * leg_z),
                    rotation=(0.0, 0.0, -xdiag_ang),
                ))
        # Cross frames along X at each level
        for li, ly in enumerate(level_ys):
            bridge.add(box(
                f"trestle_{ti}_cross_z_{li}", (0.18, 0.18, leg_z * 2.0 + 0.2),
                mats["bridge_steel_dark"], (tx, ly, 0.0),
            ))

    # West approach abutment connecting the west rim
    bridge.add(box("bridge_west_abutment", (2.6, 0.7, 3.4),
                   mats["gorge_ochre"], (-RIM_X - 1.2, DECK_Y - 0.2, 0.0)))


def add_platform(scene, mats):
    plat = sdk.Group(name="platform_root")
    scene.add(plat)

    cx = 13.1
    plat.add(box("platform_base", (8.0, 0.5, 6.4), mats["platform_gold"],
                 (cx, DECK_Y - 0.25, 0.0)))
    plat.add(box("platform_skirt", (8.24, 0.16, 6.64), mats["platform_gold_trim"],
                 (cx, DECK_Y - 0.56, 0.0)))
    plat.add(box("platform_back_step", (8.0, 0.22, 0.5), mats["platform_gold_trim"],
                 (cx, DECK_Y + 0.06, -3.05)))

    # Red carpet runner with gold border trims
    carpet_x = 13.0
    plat.add(box("carpet_runner", (6.6, 0.05, 2.8), mats["carpet_red"],
                 (carpet_x, DECK_Y + 0.025, 0.40)))
    for side, tag in ((-1.0, "back"), (1.0, "front")):
        plat.add(box(f"carpet_trim_{tag}", (6.6, 0.032, 0.12),
                     mats["carpet_trim"],
                     (carpet_x, DECK_Y + 0.052, 0.40 + side * 1.34)))
    for side, tag in ((-1.0, "w"), (1.0, "e")):
        plat.add(box(f"carpet_end_{tag}", (0.12, 0.032, 2.68),
                     mats["carpet_trim"],
                     (carpet_x + side * 3.24, DECK_Y + 0.052, 0.40)))

    # Golden balustrade along the back edge and sides
    rail_z = -3.12
    plat.add(box("balustrade_back_rail", (7.8, 0.10, 0.12),
                 mats["platform_gold_trim"], (cx, DECK_Y + 0.86, rail_z)))
    for pi in range(9):
        px = 9.45 + pi * 0.92
        plat.add(cylinder(f"balustrade_post_{pi}", 0.055, 0.075, 0.86, 10,
                          mats["platform_gold_trim"],
                          (px, DECK_Y + 0.43, rail_z)))
        if pi < 8:
            plat.add(sphere(f"balustrade_finial_{pi}", 0.065, 12, 8,
                            mats["platform_gold"], (px, DECK_Y + 0.95, rail_z)))
    for side, tag in ((-1.0, "w"), (1.0, "e")):
        sx = cx + side * 3.94
        plat.add(box(f"balustrade_side_{tag}", (0.12, 0.10, 4.8),
                     mats["platform_gold_trim"], (sx, DECK_Y + 0.86, -0.6)))
        for pi in range(5):
            sz = 1.5 - pi * 1.05
            plat.add(cylinder(f"balustrade_side_post_{tag}_{pi}", 0.055, 0.075,
                              0.86, 10, mats["platform_gold_trim"],
                              (sx, DECK_Y + 0.43, sz)))

    # Two golden gateway pillars framing the bridge-to-platform threshold
    for side, tag in ((-1.0, "s"), (1.0, "n")):
        pz = side * 2.55
        plat.add(cylinder(f"gate_pillar_{tag}", 0.20, 0.24, 3.1, 16,
                          mats["platform_gold"], (9.55, DECK_Y + 1.55, pz)))
        plat.add(box(f"gate_pillar_base_{tag}", (0.62, 0.28, 0.62),
                     mats["platform_gold_trim"], (9.55, DECK_Y + 0.14, pz)))
        plat.add(sphere(f"gate_pillar_orb_{tag}", 0.24, 18, 12,
                        mats["sparkle_gold"], (9.55, DECK_Y + 3.32, pz)))


def add_money_bags(scene, mats):
    bags_root = sdk.Group(name="money_bags_root")
    scene.add(bags_root)

    bag_specs = [
        ("money_bag_0", (11.55, 1.30), 0.36, (0.0, 0.22, 0.0)),
        ("money_bag_1", (12.35, 1.72), 0.31, (0.0, -0.30, 0.0)),
        ("money_bag_2", (13.45, 1.68), 0.33, (0.0, 0.16, 0.0)),
        ("money_bag_3", (14.25, 1.12), 0.37, (0.0, -0.20, 0.0)),
    ]
    bag_names = []
    for name, (bx, bz), r, rot in bag_specs:
        bag = sdk.Group(name=name, position=(bx, DECK_Y, bz), rotation=rot)
        bags_root.add(bag)
        bag_names.append(name)
        bag.add(sphere(f"{name}_body", r, 26, 18, mats["money_gold"],
                       (0.0, r * 0.92, 0.0), scale=(1.0, 0.96, 1.0)))
        bag.add(cylinder(f"{name}_neck", r * 0.30, r * 0.48, r * 0.42, 16,
                         mats["money_gold"], (0.0, r * 1.88, 0.0)))
        bag.add(cylinder(f"{name}_tie", r * 0.34, r * 0.34, r * 0.15, 14,
                         mats["money_gold_rope"], (0.0, r * 1.82, 0.0)))
        bag.add(cylinder(f"{name}_ruffle", r * 0.58, r * 0.28, r * 0.36, 16,
                         mats["money_gold"], (0.0, r * 2.20, 0.0)))
        bag.add(sphere(f"{name}_knot", r * 0.14, 10, 8,
                       mats["money_gold_rope"], (0.0, r * 2.02, r * 0.30)))

    # Small glowing gold coins spilled around the bags
    coin_specs = [
        (11.10, 5.62, 1.68), (11.96, 5.60, 1.05),
        (12.88, 5.63, 1.86), (13.92, 5.61, 1.72), (14.66, 5.62, 1.32),
    ]
    for ci, (cx, cy, cz) in enumerate(coin_specs):
        bags_root.add(cylinder(f"gold_coin_{ci}", 0.115, 0.115, 0.032, 16,
                               mats["money_gold"], (cx, cy + 0.02, cz),
                               rotation=(0.12 * (ci % 3 - 1), 0.0, 0.15 * (ci % 2))))

    # Floating sparkles above the hoard
    sparkle_names = []
    sparkle_specs = [
        (11.3, 7.25, 1.45), (12.1, 7.75, 1.90), (12.95, 8.10, 1.55),
        (13.7, 7.65, 1.85), (14.55, 7.30, 1.25), (12.6, 8.35, 0.95),
    ]
    for si, (sx, sy, sz) in enumerate(sparkle_specs):
        sname = f"gold_sparkle_{si}"
        sparkle_names.append(sname)
        bags_root.add(sphere(sname, 0.055 + 0.012 * (si % 3), 12, 8,
                             mats["sparkle_gold"], (sx, sy, sz)))

    return bag_names, sparkle_names


def add_mogul(scene, mats):
    mogul = sdk.Group(name="mogul_root", position=(12.8, DECK_Y, 0.0))
    scene.add(mogul)

    # Shoes, legs, hips
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        mogul.add(box(f"mogul_shoe_{tag}", (0.21, 0.13, 0.38),
                      mats["mogul_black"], (side * 0.13, 0.065, 0.06)))
        mogul.add(capsule(f"mogul_leg_{tag}", 0.078, 0.62, 4, 12,
                          mats["mogul_tux"], (side * 0.13, 0.47, 0.0)))
    mogul.add(box("mogul_pelvis", (0.46, 0.22, 0.32),
                  mats["mogul_tux"], (0.0, 0.87, 0.0)))
    mogul.add(box("mogul_belt", (0.48, 0.06, 0.34),
                  mats["mogul_black"], (0.0, 0.965, 0.0)))
    mogul.add(box("mogul_buckle", (0.11, 0.075, 0.035),
                  mats["mogul_gold_trim"], (0.0, 0.965, 0.185)))

    # Tuxedo torso + white shirt front + gold trim + bow tie
    mogul.add(cylinder("mogul_torso", 0.235, 0.265, 0.68, 22,
                       mats["mogul_tux"], (0.0, 1.30, 0.0)))
    mogul.add(box("mogul_shirt_front", (0.165, 0.46, 0.05),
                  mats["mogul_shirt"], (0.0, 1.36, 0.228)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        mogul.add(box(f"mogul_lapel_{tag}", (0.05, 0.54, 0.045),
                      mats["mogul_gold_trim"], (side * 0.115, 1.34, 0.232),
                      rotation=(0.0, 0.0, side * 0.16)))
        mogul.add(box(f"mogul_vest_trim_{tag}", (0.035, 0.40, 0.035),
                      mats["mogul_gold_trim"], (side * 0.185, 1.02, 0.185),
                      rotation=(0.0, 0.0, side * -0.10)))
        mogul.add(box(f"mogul_bow_wing_{tag}", (0.115, 0.075, 0.04),
                      mats["mogul_black"], (side * 0.068, 1.585, 0.245),
                      rotation=(0.0, 0.0, side * 0.45)))
    mogul.add(sphere("mogul_bow_knot", 0.036, 12, 10, mats["mogul_gold_trim"],
                     (0.0, 1.585, 0.262)))
    for bi, by in enumerate((1.22, 1.08, 0.94)):
        mogul.add(sphere(f"mogul_button_{bi}", 0.028, 12, 8,
                         mats["mogul_gold_trim"], (0.0, by, 0.262)))

    # Shoulders + arms + gloves
    mogul.add(box("mogul_shoulders", (0.66, 0.17, 0.32),
                  mats["mogul_tux"], (0.0, 1.64, 0.0)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        mogul.add(capsule(f"mogul_arm_{tag}", 0.068, 0.52, 4, 12,
                          mats["mogul_tux"], (side * 0.385, 1.31, 0.03),
                          rotation=(0.0, 0.0, side * 0.14)))
        mogul.add(cylinder(f"mogul_cuff_{tag}", 0.074, 0.074, 0.09, 14,
                           mats["mogul_shirt"], (side * 0.425, 1.01, 0.035),
                           rotation=(0.0, 0.0, side * 0.14)))
        mogul.add(sphere(f"mogul_hand_{tag}", 0.078, 16, 12, mats["mogul_shirt"],
                         (side * 0.445, 0.92, 0.045)))

    # Cane in the mogul's right hand (world +x side)
    cane = sdk.Group(name="mogul_cane", position=(0.475, 0.0, 0.10),
                     rotation=(0.0, 0.0, -0.06))
    mogul.add(cane)
    cane.add(cylinder("cane_shaft", 0.026, 0.030, 1.06, 12, mats["cane_wood"],
                      (0.0, 0.56, 0.0)))
    cane.add(cylinder("cane_tip", 0.036, 0.030, 0.09, 12, mats["mogul_gold_trim"],
                      (0.0, 0.045, 0.0)))
    cane.add(sphere("cane_handle", 0.072, 18, 14, mats["mogul_gold_trim"],
                    (0.0, 1.12, 0.0), scale=(1.0, 0.86, 1.0)))

    # Neck and white head
    mogul.add(cylinder("mogul_neck", 0.078, 0.086, 0.14, 14,
                       mats["mogul_white"], (0.0, 1.70, 0.0)))
    mogul.add(sphere("mogul_head", 0.245, 32, 24, mats["mogul_white"],
                     (0.0, 1.97, 0.02)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        mogul.add(sphere(f"mogul_ear_{tag}", 0.052, 14, 10, mats["mogul_white"],
                         (side * 0.240, 1.95, 0.015)))
        mogul.add(sphere(f"mogul_eye_{tag}", 0.032, 14, 10, mats["mogul_black"],
                         (side * 0.082, 2.005, 0.225), scale=(1.0, 1.2, 0.55)))
        mogul.add(box(f"mogul_brow_{tag}", (0.115, 0.028, 0.03),
                      mats["mogul_black"], (side * 0.085, 2.065, 0.225),
                      rotation=(0.0, 0.0, side * -0.26)))
        # Grand handlebar mustache halves
        mogul.add(box(f"mogul_mustache_{tag}", (0.155, 0.05, 0.045),
                      mats["mogul_black"], (side * 0.085, 1.895, 0.238),
                      rotation=(0.0, 0.0, side * 0.30)))
        mogul.add(sphere(f"mogul_sideburn_{tag}", 0.06, 12, 10,
                         mats["mogul_black"], (side * 0.225, 2.03, 0.04),
                         scale=(0.5, 1.15, 0.8)))
    mogul.add(sphere("mogul_nose", 0.045, 14, 10, mats["mogul_white"],
                     (0.0, 1.955, 0.262)))

    # Tall black top hat with gold band
    mogul.add(cylinder("tophat_brim", 0.365, 0.365, 0.045, 32,
                       mats["mogul_black"], (0.0, 2.185, 0.02)))
    mogul.add(cylinder("tophat_crown", 0.235, 0.255, 0.74, 28,
                       mats["mogul_black"], (0.0, 2.57, 0.02)))
    mogul.add(cylinder("tophat_band", 0.252, 0.262, 0.11, 28,
                       mats["mogul_gold_trim"], (0.0, 2.29, 0.02)))
    mogul.add(box("tophat_buckle", (0.10, 0.10, 0.035),
                  mats["mogul_gold_trim"], (0.0, 2.29, 0.272)))
    mogul.add(mesh("tophat_rim", sdk.TorusGeometry(0.238, 0.024, 10, 32),
                   mats["mogul_gold_trim"], (0.0, 2.945, 0.02)))

    return mogul


def build_act2():
    scene = sdk.Scene(
        sky_top=(0.09, 0.23, 0.56),
        sky_bottom=(0.82, 0.55, 0.40),
        exposure=EXPOSURE,
        name="act2_bridge_mogul",
    )
    mats = build_act2_materials()
    add_gorge(scene, mats)
    add_bridge(scene, mats)
    add_platform(scene, mats)
    bag_names, sparkle_names = add_money_bags(scene, mats)
    add_mogul(scene, mats)

    sun = sdk.DirectionalLight(
        color=0xFFD7A0,
        intensity=3.1,
        position=(-8.0, 15.0, 9.0),
        target=(4.0, 3.0, 0.0),
        name="gorge_sun",
    )
    platform_rim = sdk.RectAreaLight(
        position=(9.0, 9.4, 6.0),
        target=(13.0, 6.2, 0.4),
        width=5.0,
        height=4.0,
        color=0xFFC97A,
        intensity=18.0,
        radius=0.3,
        name="platform_warm_rim",
    )
    gorge_fill = sdk.PointLight(
        color=0x3A6CFF,
        intensity=34.0,
        position=(0.0, -2.4, 0.0),
        target=(0.0, 4.0, 0.0),
        radius=7.0,
        name="gorge_blue_fill",
    )
    gold_glow = sdk.PointLight(
        color=0xFFC24A,
        intensity=26.0,
        position=(12.9, 6.9, 1.35),
        target=(12.9, 5.5, 1.0),
        radius=3.5,
        name="money_glow",
    )
    scene.add(sun, platform_rim, gorge_fill, gold_glow)

    # ---- Camera path: 0-4s bridge swoop, 4-8s orbit around the platform ----
    orbit_cx, orbit_cy, orbit_cz = 12.8, 6.3, 0.0
    orbit_r = 5.4
    a0 = math.radians(150.0)
    a1 = math.radians(55.0)

    p0 = (-13.0, 9.2, 8.0)
    pc = (-1.0, 10.8, 7.2)
    p1 = (orbit_cx + orbit_r * math.cos(a0), orbit_cy + 1.3,
          orbit_cz + orbit_r * math.sin(a0))
    t0 = (-5.0, 5.8, 0.0)
    t1 = (12.8, 6.6, 0.0)
    orbit_target = (12.8, 6.75, 0.15)

    def lerp3(a, b, u):
        return (
            a[0] + (b[0] - a[0]) * u,
            a[1] + (b[1] - a[1]) * u,
            a[2] + (b[2] - a[2]) * u,
        )

    def camera_at(t):
        if t <= 4.0:
            u = t / 4.0
            s = smoothstep(u)
            inv = 1.0 - s
            pos = (
                inv * inv * p0[0] + 2.0 * inv * s * pc[0] + s * s * p1[0],
                inv * inv * p0[1] + 2.0 * inv * s * pc[1] + s * s * p1[1],
                inv * inv * p0[2] + 2.0 * inv * s * pc[2] + s * s * p1[2],
            )
            target = lerp3(t0, t1, smoothstep(u))
            return pos, target
        w = (t - 4.0) / 4.0
        s = smoothstep(w)
        ang = a0 + (a1 - a0) * s
        pos = (
            orbit_cx + orbit_r * math.cos(ang),
            orbit_cy + 1.3 + 0.35 * math.sin(math.pi * w),
            orbit_cz + orbit_r * math.sin(ang),
        )
        target = lerp3(t1, orbit_target, smoothstep(min(1.0, w * 2.0)))
        return pos, target

    key_count = 33
    key_times = [ACT2_DURATION * i / (key_count - 1) for i in range(key_count)]
    cam_positions = []
    cam_targets = []
    for t in key_times:
        pos, target = camera_at(t)
        cam_positions.append(tuple(round(c, 5) for c in pos))
        cam_targets.append(tuple(round(c, 5) for c in target))

    start_pos, start_target = camera_at(0.0)
    camera = sdk.PerspectiveCamera(
        fov=48.0,
        aspect=WIDTH / HEIGHT,
        position=start_pos,
        target=start_target,
        aperture=0.0,
        name="act2_camera",
    )

    tracks = [
        sdk.KeyframeTrack("act2_camera", "camera_pos", key_times, cam_positions,
                          easing="linear"),
        sdk.KeyframeTrack("act2_camera", "camera_target", key_times, cam_targets,
                          easing="linear"),
    ]

    # Money bags breathe with a soft golden pulse
    for bi, bname in enumerate(bag_names):
        peak = 1.045 + 0.01 * (bi % 2)
        tracks.append(sdk.KeyframeTrack(
            bname, "scale", [0.0, 1.4, 2.8, 4.2, 5.6, 7.0, ACT2_DURATION],
            [(1.0, 1.0, 1.0), (peak, peak * 0.985, peak),
             (1.0, 1.0, 1.0), (peak, peak * 0.985, peak),
             (1.0, 1.0, 1.0), (peak, peak * 0.985, peak),
             (1.0, 1.0, 1.0)],
            easing="ease_in_out",
        ))

    # Sparkles drift upward gently
    base_sparkles = [
        (11.3, 7.25, 1.45), (12.1, 7.75, 1.90), (12.95, 8.10, 1.55),
        (13.7, 7.65, 1.85), (14.55, 7.30, 1.25), (12.6, 8.35, 0.95),
    ]
    for si, sname in enumerate(sparkle_names):
        bx, by, bz = base_sparkles[si]
        tracks.append(sdk.KeyframeTrack(
            sname, "position", [0.0, 2.0, 4.0, 6.0, ACT2_DURATION],
            [(bx, by, bz),
             (bx + 0.06, by + 0.16, bz + 0.04),
             (bx - 0.05, by + 0.02, bz - 0.05),
             (bx + 0.07, by + 0.18, bz + 0.03),
             (bx, by, bz)],
            easing="ease_in_out",
        ))

    clip = sdk.AnimationClip(
        name="act2_bridge_mogul_take", tracks=tracks, duration=ACT2_DURATION
    )
    render_cfg = {
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "frames": ACT2_FRAMES,
        "spp": SPP,
        "bounces": BOUNCES,
        "denoise": True,
        "exposure": EXPOSURE,
    }
    return export_and_validate(
        scene, camera, [sun, platform_rim, gorge_fill, gold_glow],
        [clip], render_cfg, ACT2_PATH,
    )


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_act1()
    build_act2()
    return 0


if __name__ == "__main__":
    sys.exit(main())
