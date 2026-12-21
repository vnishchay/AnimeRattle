#!/usr/bin/env python3
"""Build acts 3 and 4 of the railroad short as canonical Scene IR v1 JSON.

Act 3: close-up canyon tracks with the angry purple boss (10.0s, 240 frames).
Act 4: gapless seamless track with the Vandergold luxury train (9.0s, 216 frames).
Both scenes are authored with the AnimeRattle SDK and validated by
``cli/animerattle_sdk.py``.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CLI_DIR = REPO_ROOT / "cli"
if str(CLI_DIR) not in sys.path:
    sys.path.insert(0, str(CLI_DIR))

import animerattle_sdk as sdk  # noqa: E402

OUT_DIR = Path(__file__).resolve().parent
ACT3_PATH = OUT_DIR / "act3_angry_boss.json"
ACT4_PATH = OUT_DIR / "act4_gapless_train.json"


# ---------------------------------------------------------------------------
# Authoring helpers
# ---------------------------------------------------------------------------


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


def phys(name, color, *, roughness=0.3, metalness=0.0, emissive=0x000000,
         emissive_intensity=1.0, clearcoat=0.0, transmission=0.0, ior=1.5,
         texture="none", bump_scale=0.0):
    return sdk.MeshPhysicalMaterial(
        color=color,
        roughness=roughness,
        metalness=metalness,
        emissive=emissive,
        emissive_intensity=emissive_intensity,
        clearcoat=clearcoat,
        transmission=transmission,
        ior=ior,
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


def box(name, size, material, position, rotation=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    return mesh(name, sdk.BoxGeometry(*size), material, position, rotation, scale)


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


def capsule(name, radius, length, cap_segments, radial_segments, material,
            position, rotation=(0.0, 0.0, 0.0)):
    return mesh(
        name,
        sdk.CapsuleGeometry(radius, length, cap_segments, radial_segments),
        material,
        position,
        rotation,
    )


def torus(name, radius, tube, radial_segments, tubular_segments, material,
          position, rotation=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    return mesh(
        name,
        sdk.TorusGeometry(radius, tube, radial_segments, tubular_segments),
        material,
        position,
        rotation,
        scale,
    )


def cone(name, radius, height, radial_segments, material, position,
         rotation=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0)):
    return mesh(
        name,
        sdk.ConeGeometry(radius, height, radial_segments),
        material,
        position,
        rotation,
        scale,
    )


def beam_between(name, p1, p2, thickness, material, geometry="box"):
    """Place a beam between two points using Euler XYZ (Ry * Rz)."""
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    dz = p2[2] - p1[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length <= 1e-6:
        length = 1e-6
    mid = ((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, (p1[2] + p2[2]) * 0.5)
    rot_z = math.asin(max(-1.0, min(1.0, dy / length)))
    rot_y = math.atan2(-dz, dx)
    if geometry == "cylinder":
        return mesh(
            name,
            sdk.CylinderGeometry(thickness, thickness, length, 12),
            material,
            mid,
            (0.0, rot_y, rot_z + math.pi / 2.0),
        )
    return box(
        name,
        (length, thickness, thickness),
        material,
        mid,
        (0.0, rot_y, rot_z),
    )


def emit(scene, camera, lights, animations, render_cfg, out_path):
    ir = sdk.SceneExporter.to_json(scene, camera, lights, animations, render_cfg)
    for mat in ir["materials"]:
        mat["emissive"] = [round(float(c), 6) for c in mat["emissive"]]
    sdk.validate_scene_ir(ir)
    out_path.write_text(json.dumps(ir, indent=2) + "\n", encoding="utf-8")
    reloaded = json.loads(out_path.read_text(encoding="utf-8"))
    sdk.validate_scene_ir(reloaded)
    summary = {
        "resolution": f"{ir['render']['width']}x{ir['render']['height']}",
        "frames": ir["render"]["frames"],
        "fps": ir["render"]["fps"],
        "spp": ir["render"]["spp"],
        "bounces": ir["render"]["bounces"],
        "exposure": ir["render"]["exposure"],
        "materials": len(ir["materials"]),
        "objects": len(ir["objects"]),
        "lights": len(ir["lights"]),
        "animations": len(ir["animations"]),
    }
    print(f"OK   {out_path.name}  {summary}")
    return summary


# ===========================================================================
# ACT 3 - The Angry Boss
# ===========================================================================

ACT3_DURATION = 10.0


def build_act3_materials():
    mats = {}

    def add(mat):
        mats[mat.name] = mat
        return mat

    # Stratified red sandstone
    add(std("a3_sand_red", (0.72, 0.22, 0.12), roughness=0.85,
            texture="marble", bump_scale=0.24))
    add(std("a3_sand_ochre", (0.86, 0.38, 0.16), roughness=0.82,
            texture="noise", bump_scale=0.18))
    add(std("a3_sand_deep", (0.48, 0.11, 0.08), roughness=0.88,
            texture="marble", bump_scale=0.26))
    add(std("a3_sand_rust", (0.62, 0.18, 0.10), roughness=0.86,
            texture="noise", bump_scale=0.22))
    add(std("a3_sand_pale", (0.92, 0.56, 0.30), roughness=0.90,
            texture="noise", bump_scale=0.16))
    add(std("a3_ground_dust", (0.58, 0.30, 0.17), roughness=0.95,
            texture="noise", bump_scale=0.30))

    # Track
    add(std("a3_ballast", (0.42, 0.34, 0.27), roughness=0.95,
            texture="noise", bump_scale=0.50))
    add(std("a3_tie_wood", (0.24, 0.12, 0.055), roughness=0.88,
            texture="wood", bump_scale=0.26))
    add(std("a3_rail_steel", (0.82, 0.86, 0.92), roughness=0.14, metalness=0.96,
            texture="noise", bump_scale=0.02))
    add(std("a3_rail_brass", (0.96, 0.68, 0.22), roughness=0.22, metalness=0.92,
            texture="noise", bump_scale=0.04))
    add(std("a3_gap_void", (0.012, 0.010, 0.008), roughness=1.0))
    add(std("a3_pebble_dark", (0.22, 0.17, 0.14), roughness=0.92,
            texture="noise", bump_scale=0.28))
    add(std("a3_pebble_warm", (0.58, 0.37, 0.23), roughness=0.90,
            texture="noise", bump_scale=0.24))

    # Worker (calm, striped cap, turquoise vest)
    add(std("a3_skin", (0.97, 0.92, 0.85), roughness=0.48))
    add(std("a3_ink", (0.022, 0.020, 0.026), roughness=0.55, metalness=0.10))
    add(std("a3_hair", (0.28, 0.16, 0.07), roughness=0.80,
            texture="noise", bump_scale=0.08))
    add(std("a3_cap_blue", (0.10, 0.28, 0.62), roughness=0.55,
            texture="noise", bump_scale=0.04))
    add(std("a3_cap_white", (0.95, 0.96, 0.98), roughness=0.52))
    add(std("a3_cap_navy", (0.045, 0.085, 0.19), roughness=0.42))
    add(std("a3_vest_turquoise", (0.06, 0.68, 0.56), roughness=0.62,
            texture="noise", bump_scale=0.05))
    add(std("a3_vest_trim", (0.03, 0.32, 0.29), roughness=0.65))
    add(std("a3_shirt_white", (0.93, 0.93, 0.90), roughness=0.55))
    add(std("a3_boot_brown", (0.15, 0.080, 0.042), roughness=0.78,
            texture="noise", bump_scale=0.06))

    # Boss (purple head, gold vest, bowler hat)
    add(std("a3_boss_purple_head", (0.55, 0.14, 0.72), roughness=0.42,
            emissive=(0.55, 0.14, 0.72), emissive_intensity=0.35))
    add(std("a3_boss_suit", (0.080, 0.085, 0.105), roughness=0.70,
            texture="noise", bump_scale=0.04))
    add(std("a3_boss_lapel", (0.045, 0.050, 0.062), roughness=0.55))
    add(std("a3_boss_gold", (0.94, 0.71, 0.18), roughness=0.36, metalness=0.45,
            texture="noise", bump_scale=0.03))
    add(std("a3_boss_gold_metal", (0.96, 0.74, 0.24), roughness=0.20, metalness=0.92,
            texture="noise", bump_scale=0.03))
    add(std("a3_bowler_black", (0.025, 0.025, 0.032), roughness=0.34,
            texture="noise", bump_scale=0.02))
    add(std("a3_hat_band", (0.58, 0.06, 0.07), roughness=0.45))
    add(std("a3_brow_black", (0.010, 0.010, 0.014), roughness=0.60))
    add(std("a3_teeth_white", (0.97, 0.97, 0.94), roughness=0.28,
            emissive=(0.92, 0.92, 0.88), emissive_intensity=0.22))
    add(std("a3_eye_white", (0.95, 0.95, 0.93), roughness=0.35,
            emissive=(0.85, 0.85, 0.82), emissive_intensity=0.15))
    add(std("a3_steam_white", (0.96, 0.97, 1.00), roughness=0.95,
            emissive=(0.85, 0.90, 1.00), emissive_intensity=0.55))
    add(std("a3_cane_wood", (0.18, 0.09, 0.04), roughness=0.48,
            texture="wood", bump_scale=0.06))
    add(std("a3_shoe_black", (0.028, 0.026, 0.030), roughness=0.42))

    return mats


def add_act3_environment(scene, mats):
    # Ground behind the track up to the sandstone wall
    ground = sdk.Group(name="a3_ground")
    scene.add(ground)
    ground.add(box("a3_ground_slab", (14.0, 0.24, 11.0), mats["a3_ground_dust"],
                   (0.0, -0.24, -1.6)))
    ground.add(box("a3_ground_front", (14.0, 0.20, 6.0), mats["a3_ground_dust"],
                   (0.0, -0.20, 2.6)))

    # Stratified red sandstone wall behind the characters
    wall = sdk.Group(name="a3_sandstone_wall")
    scene.add(wall)
    layers = [
        (0.62, "a3_sand_red", 0.00, 0.00, 9.6),
        (0.48, "a3_sand_deep", -0.12, 0.28, 9.0),
        (0.66, "a3_sand_ochre", 0.06, -0.22, 9.6),
        (0.52, "a3_sand_red", -0.06, 0.16, 9.1),
        (0.58, "a3_sand_rust", 0.08, -0.10, 9.6),
        (0.46, "a3_sand_deep", -0.08, 0.22, 9.0),
        (0.64, "a3_sand_red", 0.04, 0.02, 9.6),
        (0.54, "a3_sand_pale", -0.05, -0.16, 9.2),
        (0.60, "a3_sand_red", 0.00, 0.10, 9.6),
    ]
    y_cursor = -0.15
    depth = 1.6
    for i, (h, key, z_off, x_off, width) in enumerate(layers):
        zc = -2.2 + z_off
        wall.add(box(f"a3_wall_layer_{i:02d}", (width, h, depth), mats[key],
                     (x_off, y_cursor + h * 0.5, zc)))
        lip_mat = mats["a3_sand_ochre"] if i % 2 == 0 else mats[key]
        wall.add(box(f"a3_wall_lip_{i:02d}", (width * 0.98, 0.06, 0.18), lip_mat,
                     (x_off, y_cursor + h - 0.03, zc + depth * 0.5 + 0.09)))
        y_cursor += h

    # Broken protruding strata columns for a sculpted, fractured face
    columns = [
        (-2.25, 0.20, 0.55, 1.35, "a3_sand_rust"),
        (-1.05, 0.12, 0.48, 0.95, "a3_sand_pale"),
        (0.70, 0.16, 0.52, 1.20, "a3_sand_deep"),
        (1.95, 0.22, 0.60, 1.55, "a3_sand_ochre"),
    ]
    for ci, (cx, cz, cw, ch, key) in enumerate(columns):
        wall.add(box(f"a3_wall_buttress_{ci}", (cw, ch, 0.42), mats[key],
                     (cx, 0.35 + ch * 0.5, -1.34 + cz * 0.2)))
        wall.add(box(f"a3_wall_buttress_cap_{ci}", (cw * 1.18, 0.10, 0.50),
                     mats["a3_sand_red" if ci % 2 == 0 else "a3_sand_ochre"],
                     (cx, 0.35 + ch + 0.02, -1.34 + cz * 0.2)))

    # Talus boulders at the wall foot
    boulders = [
        (-1.70, -0.55, 0.34, "a3_sand_deep"),
        (1.55, -0.72, 0.40, "a3_sand_rust"),
        (0.10, -0.95, 0.32, "a3_sand_red"),
        (-0.65, -0.85, 0.26, "a3_sand_ochre"),
    ]
    for bi, (bx, bz, s, key) in enumerate(boulders):
        wall.add(sphere(f"a3_boulder_{bi}", 1.0, 10, 7, mats[key],
                        (bx, s * 0.45, bz), rotation=(0.2, bi * 0.9, 0.1),
                        scale=(s, s * 0.72, s * 1.15)))

    # Near-side canyon wall wings to frame the close-up
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        wing = sdk.Group(name=f"a3_canyon_wing_{tag}")
        scene.add(wing)
        for li, (h, key, y0) in enumerate((
            (1.2, "a3_sand_deep", 0.0),
            (1.0, "a3_sand_red", 1.05),
            (1.1, "a3_sand_ochre", 1.9),
            (0.9, "a3_sand_red", 2.85),
        )):
            wing.add(box(
                f"a3_wing_{tag}_{li}",
                (1.4, h, 4.6),
                mats[key],
                (side * (3.05 + li * 0.16), y0 + h * 0.5, 0.9 - li * 0.08),
            ))


def add_act3_track(scene, mats):
    track = sdk.Group(name="a3_track_root")
    scene.add(track)

    # Gravel ballast bed (top at y = 0)
    track.add(box("a3_ballast_bed", (4.6, 0.36, 13.4), mats["a3_ballast"],
                  (0.0, -0.18, -0.4)))

    # Wooden ties with brass tie plates
    tie_count = 26
    z_start, z_end = 5.05, -6.0
    step = (z_start - z_end) / (tie_count - 1)
    for i in range(tie_count):
        z = z_start - i * step
        track.add(box(f"a3_tie_{i:02d}", (2.06, 0.105, 0.24), mats["a3_tie_wood"],
                      (0.0, 0.0525, z)))
        for side, tag in ((-1.0, "l"), (1.0, "r")):
            track.add(box(f"a3_tie_plate_{i:02d}_{tag}", (0.18, 0.026, 0.18),
                          mats["a3_rail_brass"], (side * 0.58, 0.118, z)))

    # Continuous left rail
    track.add(box("a3_rail_left", (0.095, 0.18, 13.2), mats["a3_rail_steel"],
                  (-0.58, 0.19, -0.35)))

    # Right rail split around the visible expansion gap at z = 1.50..1.78
    gap_z0, gap_z1 = 1.50, 1.78
    z_front, z_back = 6.25, -6.95
    front_len = z_front - gap_z1
    track.add(box("a3_rail_right_front", (0.095, 0.18, front_len),
                  mats["a3_rail_steel"],
                  (0.58, 0.19, gap_z1 + front_len * 0.5)))
    back_len = gap_z0 - z_back
    track.add(box("a3_rail_right_back", (0.095, 0.18, back_len),
                  mats["a3_rail_steel"],
                  (0.58, 0.19, z_back + back_len * 0.5)))

    # Dark gap cavity with bright brass end caps and lips
    gap_zc = 0.5 * (gap_z0 + gap_z1)
    track.add(box("a3_expansion_gap_void", (0.20, 0.06, 0.32), mats["a3_gap_void"],
                  (0.58, 0.098, gap_zc)))
    track.add(box("a3_expansion_gap_cap_front", (0.125, 0.205, 0.065),
                  mats["a3_rail_brass"], (0.58, 0.19, gap_z1 + 0.05)))
    track.add(box("a3_expansion_gap_cap_back", (0.125, 0.205, 0.065),
                  mats["a3_rail_brass"], (0.58, 0.19, gap_z0 - 0.05)))
    track.add(box("a3_expansion_gap_lip_front", (0.135, 0.032, 0.17),
                  mats["a3_rail_brass"], (0.58, 0.288, gap_z1 - 0.02)))
    track.add(box("a3_expansion_gap_lip_back", (0.135, 0.032, 0.17),
                  mats["a3_rail_brass"], (0.58, 0.288, gap_z0 + 0.02)))
    track.add(box("a3_expansion_gap_floor", (0.24, 0.03, 0.42),
                  mats["a3_rail_brass"], (0.58, 0.058, gap_zc)))

    # Scattered foreground pebbles
    pebble_mats = [mats["a3_pebble_dark"], mats["a3_pebble_warm"]]
    seed = 424242
    for i in range(26):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        u = (seed % 1000) / 1000.0
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        v = (seed % 1000) / 1000.0
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        w = (seed % 1000) / 1000.0
        x = -2.05 + 4.1 * u
        z = 4.2 - 6.6 * v
        r = 0.028 + 0.055 * w
        track.add(sphere(
            f"a3_pebble_{i:02d}",
            1.0, 9, 6,
            pebble_mats[(i * 5 + 1) % 2],
            (x, r * 0.42, z),
            rotation=(0.0, (i % 5) * 0.7, 0.0),
            scale=(r, r * 0.62, r * (0.8 + 0.35 * u)),
        ))


def add_act3_worker(scene, mats):
    worker = sdk.Group(name="a3_worker_root", position=(-0.82, 0.0, 0.65))
    scene.add(worker)

    # Head (calm, relaxed expression)
    worker.add(sphere("a3_worker_head", 0.245, 32, 24, mats["a3_skin"],
                      (0.0, 1.48, 0.03)))
    worker.add(sphere("a3_worker_hair_back", 0.225, 24, 16, mats["a3_hair"],
                      (0.0, 1.55, -0.075), scale=(1.04, 0.80, 0.70)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        worker.add(sphere(f"a3_worker_hair_{tag}", 0.086, 16, 12, mats["a3_hair"],
                          (side * 0.205, 1.535, 0.02), scale=(0.72, 1.05, 0.92)))
        worker.add(sphere(f"a3_worker_ear_{tag}", 0.052, 14, 10, mats["a3_skin"],
                          (side * 0.245, 1.475, 0.03)))
        # Calm, half-lidded eyes
        worker.add(sphere(f"a3_worker_eye_{tag}", 0.030, 16, 12, mats["a3_ink"],
                          (side * 0.078, 1.500, 0.268), scale=(1.05, 0.62, 0.50)))
        brow_rot = -0.05 if side < 0 else 0.05
        worker.add(box(f"a3_worker_brow_{tag}", (0.105, 0.028, 0.030),
                       mats["a3_ink"], (side * 0.080, 1.560, 0.272),
                       rotation=(0.0, 0.0, brow_rot)))
    worker.add(sphere("a3_worker_nose", 0.036, 14, 10, mats["a3_skin"],
                      (0.0, 1.445, 0.292)))
    # Gentle closed-mouth smile
    worker.add(box("a3_worker_mouth", (0.082, 0.020, 0.026), mats["a3_ink"],
                   (0.0, 1.378, 0.278)))
    worker.add(box("a3_worker_smile_l", (0.032, 0.016, 0.024), mats["a3_ink"],
                   (-0.052, 1.386, 0.276), rotation=(0.0, 0.0, -0.45)))
    worker.add(box("a3_worker_smile_r", (0.032, 0.016, 0.024), mats["a3_ink"],
                   (0.052, 1.386, 0.276), rotation=(0.0, 0.0, 0.45)))

    # Striped engineer cap
    worker.add(cylinder("a3_worker_cap_band", 0.262, 0.262, 0.050, 24,
                        mats["a3_cap_navy"], (0.0, 1.672, 0.03),
                        rotation=(0.10, 0.0, 0.0)))
    worker.add(cylinder("a3_worker_cap_crown", 0.238, 0.258, 0.150, 24,
                        mats["a3_cap_blue"], (0.0, 1.742, 0.03)))
    stripe_count = 7
    for si in range(stripe_count):
        angle = -1.18 + si * (2.36 / (stripe_count - 1))
        r = 0.253
        worker.add(box(
            f"a3_worker_cap_stripe_{si}",
            (0.046, 0.128, 0.022),
            mats["a3_cap_white"],
            (r * math.sin(angle), 1.732, 0.03 + r * math.cos(angle)),
            rotation=(0.0, angle, 0.0),
        ))
    worker.add(sphere("a3_worker_cap_button", 0.043, 16, 12, mats["a3_cap_white"],
                      (0.0, 1.830, 0.03)))
    worker.add(box("a3_worker_cap_visor", (0.42, 0.034, 0.24), mats["a3_cap_navy"],
                   (0.022, 1.644, 0.300), rotation=(0.16, 0.0, 0.0)))

    # Turquoise vest torso
    worker.add(cylinder("a3_worker_torso", 0.192, 0.232, 0.58, 22,
                        mats["a3_vest_turquoise"], (0.0, 1.03, 0.0)))
    worker.add(box("a3_worker_shirt_collar", (0.15, 0.10, 0.05),
                   mats["a3_shirt_white"], (0.0, 1.295, 0.155),
                   rotation=(0.10, 0.0, 0.0)))
    worker.add(box("a3_worker_vest_placket", (0.055, 0.44, 0.03),
                   mats["a3_vest_trim"], (0.0, 1.02, 0.222)))
    for bi, by in enumerate((1.15, 1.02, 0.89)):
        worker.add(sphere(f"a3_worker_button_{bi}", 0.023, 12, 8,
                          mats["a3_boss_gold_metal"], (0.0, by, 0.242)))
    worker.add(box("a3_worker_belt", (0.465, 0.072, 0.35), mats["a3_ink"],
                   (0.0, 0.735, 0.0)))
    worker.add(box("a3_worker_buckle", (0.11, 0.068, 0.035),
                   mats["a3_boss_gold_metal"], (0.0, 0.735, 0.200)))
    worker.add(box("a3_worker_hips", (0.39, 0.17, 0.28), mats["a3_vest_trim"],
                   (0.0, 0.625, 0.0)))

    # Legs and boots
    worker.add(capsule("a3_worker_leg_l", 0.056, 0.40, 4, 10, mats["a3_ink"],
                       (-0.112, 0.365, 0.02)))
    worker.add(capsule("a3_worker_leg_r", 0.056, 0.40, 4, 10, mats["a3_ink"],
                       (0.118, 0.365, 0.02)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        worker.add(box(f"a3_worker_boot_{tag}", (0.155, 0.11, 0.26),
                       mats["a3_boot_brown"], (side * 0.116, 0.060, 0.065)))

    # Relaxed arms resting at his sides
    worker.add(capsule("a3_worker_arm_l", 0.050, 0.34, 4, 10, mats["a3_ink"],
                       (-0.280, 0.965, 0.035), rotation=(0.0, 0.0, -0.10)))
    worker.add(capsule("a3_worker_arm_r", 0.050, 0.34, 4, 10, mats["a3_ink"],
                       (0.282, 0.965, 0.035), rotation=(0.0, 0.0, 0.10)))
    worker.add(sphere("a3_worker_hand_l", 0.060, 14, 10, mats["a3_skin"],
                      (-0.300, 0.742, 0.050)))
    worker.add(sphere("a3_worker_hand_r", 0.060, 14, 10, mats["a3_skin"],
                      (0.302, 0.742, 0.050)))
    return worker


def add_act3_boss(scene, mats):
    boss = sdk.Group(
        name="a3_boss_root",
        position=(0.84, 0.0, 0.92),
        rotation=(0.0, -0.12, 0.0),
    )
    scene.add(boss)

    # Legs, shoes, hips
    boss.add(capsule("a3_boss_leg_l", 0.062, 0.40, 4, 10, mats["a3_boss_suit"],
                     (-0.118, 0.375, 0.02)))
    boss.add(capsule("a3_boss_leg_r", 0.062, 0.40, 4, 10, mats["a3_boss_suit"],
                     (0.118, 0.375, 0.02)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        boss.add(box(f"a3_boss_shoe_{tag}", (0.165, 0.11, 0.28),
                     mats["a3_shoe_black"], (side * 0.120, 0.060, 0.070)))
    boss.add(box("a3_boss_hips", (0.40, 0.17, 0.29), mats["a3_boss_suit"],
                 (0.0, 0.63, 0.0)))
    boss.add(box("a3_boss_belt", (0.46, 0.072, 0.34), mats["a3_brow_black"],
                 (0.0, 0.735, 0.0)))
    boss.add(box("a3_boss_buckle", (0.115, 0.072, 0.040),
                 mats["a3_boss_gold_metal"], (0.0, 0.735, 0.185)))

    # Suit torso with prominent gold vest
    boss.add(cylinder("a3_boss_torso", 0.205, 0.255, 0.60, 24,
                      mats["a3_boss_suit"], (0.0, 1.03, 0.0)))
    boss.add(box("a3_boss_gold_vest", (0.335, 0.44, 0.125),
                 mats["a3_boss_gold"], (0.0, 1.045, 0.195)))
    boss.add(box("a3_boss_shirt", (0.115, 0.155, 0.055),
                 mats["a3_shirt_white"], (0.0, 1.285, 0.195)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        boss.add(box(f"a3_boss_lapel_{tag}", (0.075, 0.35, 0.048),
                     mats["a3_boss_lapel"], (side * 0.155, 1.115, 0.212),
                     rotation=(0.0, 0.0, side * -0.18)))
    for bi, by in enumerate((1.16, 1.05, 0.94)):
        boss.add(sphere(f"a3_boss_vest_button_{bi}", 0.023, 12, 8,
                        mats["a3_boss_gold_metal"], (0.0, by, 0.264)))
    # Black bow tie
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        boss.add(box(f"a3_boss_bowtie_{tag}", (0.070, 0.048, 0.032),
                     mats["a3_brow_black"], (side * 0.044, 1.228, 0.262),
                     rotation=(0.0, 0.0, side * -0.35)))
    boss.add(box("a3_boss_bowtie_knot", (0.032, 0.038, 0.036),
                 mats["a3_boss_lapel"], (0.0, 1.228, 0.272)))

    # Neck
    boss.add(cylinder("a3_boss_neck", 0.088, 0.095, 0.13, 16,
                      mats["a3_boss_purple_head"], (0.0, 1.30, 0.0)))

    # Right arm (viewer left) reaching forward to hold the cane
    boss.add(capsule("a3_boss_arm_cane", 0.056, 0.33, 4, 10, mats["a3_boss_suit"],
                     (-0.255, 1.08, 0.185), rotation=(-0.77, 0.0, 0.0)))
    boss.add(cylinder("a3_boss_cuff_cane", 0.050, 0.050, 0.045, 12,
                      mats["a3_shirt_white"], (-0.245, 0.955, 0.292),
                      rotation=(-0.77, 0.0, 0.0)))
    boss.add(sphere("a3_boss_hand_cane", 0.064, 16, 12, mats["a3_skin"],
                    (-0.240, 0.920, 0.340)))

    # Left arm hanging at his side with a clenched fist
    boss.add(capsule("a3_boss_arm_l", 0.056, 0.33, 4, 10, mats["a3_boss_suit"],
                     (0.325, 1.03, 0.095), rotation=(-0.30, 0.0, 0.0)))
    boss.add(sphere("a3_boss_fist", 0.064, 16, 12, mats["a3_skin"],
                    (0.335, 0.820, 0.160)))

    # Head group (relative to head centre at local (0, 1.50, 0.03))
    head = sdk.Group(name="a3_boss_head", position=(0.0, 1.50, 0.03))
    boss.add(head)

    head.add(sphere("a3_boss_head_ball", 0.270, 36, 26,
                    mats["a3_boss_purple_head"], (0.0, 0.0, 0.0)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        head.add(sphere(f"a3_boss_ear_{tag}", 0.060, 16, 12,
                        mats["a3_boss_purple_head"], (side * 0.265, -0.01, 0.0),
                        scale=(0.72, 1.0, 0.9)))
    head.add(sphere("a3_boss_nose", 0.048, 16, 12, mats["a3_boss_purple_head"],
                    (0.0, -0.045, 0.275), scale=(1.0, 0.86, 0.9)))

    # Eyes: wide white sclera with dark angry pupils
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        head.add(sphere(f"a3_boss_eye_{tag}", 0.046, 18, 14,
                        mats["a3_eye_white"], (side * 0.095, 0.018, 0.245),
                        scale=(1.0, 0.82, 0.50)))
        head.add(sphere(f"a3_boss_pupil_{tag}", 0.022, 14, 10,
                        mats["a3_brow_black"], (side * 0.082, 0.012, 0.272),
                        scale=(1.0, 1.0, 0.6)))
        # V-shaped angry black eyebrows (inner ends low)
        brow_rot = -0.58 if side < 0 else 0.58
        head.add(box(f"a3_boss_brow_{tag}", (0.165, 0.050, 0.048),
                     mats["a3_brow_black"], (side * 0.095, 0.085, 0.258),
                     rotation=(0.0, 0.0, brow_rot)))

    # Gritted white teeth inside a dark mouth
    head.add(box("a3_boss_mouth_void", (0.240, 0.110, 0.040),
                 mats["a3_brow_black"], (0.0, -0.125, 0.250)))
    head.add(box("a3_boss_teeth", (0.208, 0.080, 0.032),
                 mats["a3_teeth_white"], (0.0, -0.125, 0.266)))
    for gi, gx in enumerate((-0.0625, -0.0208, 0.0208, 0.0625)):
        head.add(box(f"a3_boss_teeth_gap_{gi}", (0.012, 0.080, 0.014),
                     mats["a3_brow_black"], (gx, -0.125, 0.284)))
    # Bared lower lip line
    head.add(box("a3_boss_mouth_lip", (0.215, 0.018, 0.026),
                 mats["a3_boss_purple_head"], (0.0, -0.190, 0.245)))

    # Bowler hat
    head.add(cylinder("a3_bowler_brim", 0.375, 0.375, 0.045, 30,
                      mats["a3_bowler_black"], (0.0, 0.225, 0.0)))
    head.add(cylinder("a3_bowler_crown", 0.226, 0.252, 0.225, 30,
                      mats["a3_bowler_black"], (0.0, 0.350, 0.0)))
    head.add(sphere("a3_bowler_top", 0.228, 24, 14, mats["a3_bowler_black"],
                    (0.0, 0.462, 0.0), scale=(1.0, 0.36, 1.0)))
    head.add(cylinder("a3_bowler_band", 0.256, 0.256, 0.055, 28,
                      mats["a3_hat_band"], (0.0, 0.272, 0.0)))

    # Cane pivoting at the gripped hand, tip resting at the expansion gap
    cane = sdk.Group(
        name="a3_boss_cane",
        position=(-0.24, 0.92, 0.34),
        rotation=(-0.62, 0.16, 0.0),
    )
    boss.add(cane)
    cane.add(cylinder("a3_cane_shaft", 0.022, 0.031, 0.72, 14,
                      mats["a3_cane_wood"], (0.0, -0.340, 0.0)))
    cane.add(cylinder("a3_cane_ferrule", 0.033, 0.030, 0.090, 14,
                      mats["a3_boss_gold_metal"], (0.0, -0.735, 0.0)))
    cane.add(cylinder("a3_cane_handle", 0.030, 0.030, 0.170, 16,
                      mats["a3_boss_gold_metal"], (0.0, 0.058, 0.0),
                      rotation=(0.0, 0.0, math.pi / 2.0)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        cane.add(sphere(f"a3_cane_knob_{tag}", 0.040, 16, 12,
                        mats["a3_boss_gold_metal"], (side * 0.090, 0.058, 0.0)))

    # Four white steam-cloud spheres puffing outward from both head sides
    puffs = [
        ("a3_steam_l_upper", (-0.31, 1.60, 0.05), (-0.42, 0.16, 0.05), 0.00),
        ("a3_steam_l_lower", (-0.32, 1.40, 0.09), (-0.44, -0.10, 0.08), 0.22),
        ("a3_steam_r_upper", (0.31, 1.60, 0.05), (0.42, 0.16, 0.05), 0.11),
        ("a3_steam_r_lower", (0.32, 1.40, 0.09), (0.44, -0.10, 0.08), 0.34),
    ]
    for name, base, direction, phase in puffs:
        boss.add(sphere(name, 0.110, 18, 12, mats["a3_steam_white"], base))

    return {"root": boss, "head": head, "cane": cane, "puffs": puffs}


def make_puff_tracks(name, base, direction, phase, duration=ACT3_DURATION,
                     cycle=1.25):
    events = []
    k = 0
    while True:
        start = phase + k * cycle
        if start > duration + 1e-9:
            break
        for dt, frac, sc in (
            (0.00, 0.00, 0.08),
            (0.30, 0.45, 0.95),
            (0.62, 0.85, 1.28),
            (0.88, 1.10, 0.05),
        ):
            t = start + dt
            if t <= duration + 1e-9:
                events.append((min(t, duration), frac, sc))
        k += 1

    if not events:
        events = [(0.0, 0.0, 0.08), (0.5, 0.6, 1.0), (0.9, 1.1, 0.05)]
    if events[0][0] > 1e-9:
        events.insert(0, (0.0, 0.0, 0.06))
    if events[-1][0] < duration - 1e-9:
        events.append((duration, 1.10, 0.04))

    times = []
    pos_values = []
    scale_values = []
    last_t = -1.0
    for t, frac, sc in events:
        if t <= last_t + 1e-9:
            if t < duration - 1e-9:
                continue
            t = duration + 0.0
            if t <= last_t:
                continue
        last_t = t
        times.append(float(t))
        pos_values.append((
            base[0] + direction[0] * frac,
            base[1] + direction[1] * frac,
            base[2] + direction[2] * frac,
        ))
        scale_values.append((sc, sc, sc))

    return [
        sdk.KeyframeTrack(name, "position", times, pos_values, easing="linear"),
        sdk.KeyframeTrack(name, "scale", times, scale_values, easing="linear"),
    ]


def build_act3_scene():
    scene = sdk.Scene(
        sky_top=(0.16, 0.46, 0.88),
        sky_bottom=(0.68, 0.84, 0.96),
        exposure=1.15,
        name="act3_angry_boss",
    )
    mats = build_act3_materials()
    add_act3_environment(scene, mats)
    add_act3_track(scene, mats)
    add_act3_worker(scene, mats)
    boss = add_act3_boss(scene, mats)

    sun = sdk.DirectionalLight(
        color=0xFFE3BC,
        intensity=2.9,
        position=(-4.5, 8.0, 5.2),
        target=(0.0, 0.9, 0.2),
        name="a3_desert_sun",
    )
    rim = sdk.RectAreaLight(
        position=(3.2, 4.2, -1.4),
        target=(0.35, 1.15, 0.85),
        width=3.2,
        height=2.6,
        color=0xFFD0A0,
        intensity=14.0,
        radius=0.25,
        name="a3_canyon_rim",
    )
    fill = sdk.RectAreaLight(
        position=(2.2, 2.8, 4.8),
        target=(0.45, 1.35, 0.85),
        width=3.0,
        height=2.4,
        color=0xFFF0E2,
        intensity=4.5,
        radius=0.30,
        name="a3_front_fill",
    )
    scene.add(sun, rim, fill)

    camera = sdk.PerspectiveCamera(
        fov=46.0,
        aspect=360.0 / 640.0,
        position=(0.0, 1.42, 6.0),
        target=(0.05, 0.95, 0.50),
        aperture=0.0,
        name="a3_camera",
    )

    # Dramatic push-in toward the furious purple boss
    cam_times = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    push = [0.00, 0.015, 0.05, 0.13, 0.27, 0.45, 0.64, 0.80, 0.91, 0.975, 1.00]
    p0 = (0.0, 1.42, 6.0)
    p1 = (0.62, 1.53, 3.05)
    t0 = (0.05, 0.95, 0.50)
    t1 = (0.84, 1.46, 0.95)
    cam_pos_values = []
    cam_target_values = []
    for s in push:
        arc = math.sin(math.pi * s)
        cam_pos_values.append((
            p0[0] + (p1[0] - p0[0]) * s + 0.10 * arc,
            p0[1] + (p1[1] - p0[1]) * s + 0.04 * arc,
            p0[2] + (p1[2] - p0[2]) * s,
        ))
        cam_target_values.append((
            t0[0] + (t1[0] - t0[0]) * s,
            t0[1] + (t1[1] - t0[1]) * s + 0.12 * arc,
            t0[2] + (t1[2] - t0[2]) * s,
        ))

    tracks = [
        sdk.KeyframeTrack("a3_camera", "camera_pos", cam_times,
                          cam_pos_values, easing="linear"),
        sdk.KeyframeTrack("a3_camera", "camera_target", cam_times,
                          cam_target_values, easing="linear"),
    ]

    # Boss trembling with anger while leaning toward the gap
    boss_times = [round(t * 0.25, 4) for t in range(41)]
    boss_rot_values = []
    for t in boss_times:
        u = t / ACT3_DURATION
        smooth = u * u * (3.0 - 2.0 * u)
        lean = 0.02 + 0.06 * smooth
        boss_rot_values.append((
            0.02 + 0.012 * math.sin(t * 21.0) + 0.008 * math.sin(t * 33.0),
            -0.12 + 0.030 * math.sin(t * 5.0),
            lean + 0.010 * math.sin(t * 17.0 + 1.0),
        ))
    tracks.append(sdk.KeyframeTrack(
        "a3_boss_root", "rotation", boss_times, boss_rot_values,
        easing="linear",
    ))

    # Boss head jitter/glance
    head_times = [round(t * 0.25, 4) for t in range(41)]
    head_rot_values = []
    for t in head_times:
        head_rot_values.append((
            0.020 * math.sin(t * 13.0),
            0.050 * math.sin(t * 2.2),
            0.025 * math.sin(t * 9.0),
        ))
    tracks.append(sdk.KeyframeTrack(
        "a3_boss_head", "rotation", head_times, head_rot_values,
        easing="linear",
    ))

    # Cane nudging/bending toward the rail gap in pulses
    pulse_times = (1.2, 2.7, 4.2, 5.7, 7.2, 8.7)
    cane_times = [round(t * 0.25, 4) for t in range(41)]
    cane_rot_values = []
    for t in cane_times:
        pulse = 0.0
        for tp in pulse_times:
            pulse += max(0.0, 1.0 - abs(t - tp) / 0.35)
        pulse = min(1.0, pulse)
        cane_rot_values.append((
            -0.62 - 0.05 * pulse + 0.008 * math.sin(t * 19.0),
            0.16 + 0.10 * pulse,
            0.0,
        ))
    tracks.append(sdk.KeyframeTrack(
        "a3_boss_cane", "rotation", cane_times, cane_rot_values,
        easing="linear",
    ))

    # Four steam puffs bursting outward from both sides of his head
    for name, base, direction, phase in boss["puffs"]:
        tracks.extend(make_puff_tracks(name, base, direction, phase))

    # Calm worker steady breathing
    breathe_times = [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]
    worker_pos = [
        (-0.82, 0.000, 0.65),
        (-0.82, 0.012, 0.65),
        (-0.82, 0.002, 0.65),
        (-0.82, 0.010, 0.65),
        (-0.82, 0.000, 0.65),
        (-0.82, 0.006, 0.65),
    ]
    tracks.append(sdk.KeyframeTrack(
        "a3_worker_root", "position", breathe_times, worker_pos,
        easing="ease_in_out",
    ))
    worker_rot = [
        (0.0, 0.0, 0.000),
        (0.0, 0.0, 0.008),
        (0.0, 0.0, -0.004),
        (0.0, 0.0, 0.009),
        (0.0, 0.0, 0.000),
        (0.0, 0.0, 0.005),
    ]
    tracks.append(sdk.KeyframeTrack(
        "a3_worker_root", "rotation", breathe_times, worker_rot,
        easing="ease_in_out",
    ))

    clip = sdk.AnimationClip(name="act3_angry_boss_take", tracks=tracks,
                             duration=ACT3_DURATION)
    render_cfg = {
        "width": 360,
        "height": 640,
        "fps": 24,
        "frames": 240,
        "spp": 8,
        "bounces": 3,
        "denoise": True,
        "exposure": 1.15,
    }
    return scene, camera, [sun, rim, fill], [clip], render_cfg


# ===========================================================================
# ACT 4 - The Gapless Train
# ===========================================================================

ACT4_DURATION = 9.0


def build_act4_materials():
    mats = {}

    def add(mat):
        mats[mat.name] = mat
        return mat

    # Canyon and backdrop
    add(std("a4_canyon_floor", (0.52, 0.22, 0.13), roughness=0.95,
            texture="noise", bump_scale=0.30))
    add(std("a4_sand_red", (0.74, 0.24, 0.13), roughness=0.86,
            texture="marble", bump_scale=0.22))
    add(std("a4_sand_ochre", (0.86, 0.42, 0.18), roughness=0.84,
            texture="noise", bump_scale=0.18))
    add(std("a4_sand_deep", (0.45, 0.12, 0.09), roughness=0.88,
            texture="marble", bump_scale=0.24))
    add(std("a4_sand_rust", (0.63, 0.19, 0.11), roughness=0.86,
            texture="noise", bump_scale=0.20))
    add(std("a4_sand_pale", (0.92, 0.60, 0.33), roughness=0.90,
            texture="noise", bump_scale=0.16))
    add(std("a4_mesa_red", (0.66, 0.28, 0.17), roughness=0.90,
            texture="noise", bump_scale=0.22))

    # Bridge and track
    add(std("a4_deck_steel", (0.20, 0.24, 0.27), roughness=0.45, metalness=0.75,
            texture="noise", bump_scale=0.03))
    add(std("a4_bridge_green", (0.15, 0.27, 0.25), roughness=0.42, metalness=0.70,
            texture="noise", bump_scale=0.04))
    add(std("a4_tie_wood", (0.22, 0.11, 0.055), roughness=0.88,
            texture="wood", bump_scale=0.24))
    add(std("a4_walkway_wood", (0.30, 0.18, 0.10), roughness=0.86,
            texture="wood", bump_scale=0.20))
    add(std("a4_rail_steel", (0.84, 0.88, 0.94), roughness=0.12, metalness=0.97,
            texture="noise", bump_scale=0.015))
    add(std("a4_pier_stone", (0.50, 0.36, 0.26), roughness=0.90,
            texture="noise", bump_scale=0.22))

    # Construction crane
    add(std("a4_crane_yellow", (0.98, 0.76, 0.08), roughness=0.46, metalness=0.18,
            texture="noise", bump_scale=0.02))
    add(std("a4_crane_dark", (0.10, 0.10, 0.11), roughness=0.58, metalness=0.35))
    add(std("a4_crane_cable", (0.055, 0.055, 0.060), roughness=0.50, metalness=0.55))
    add(std("a4_counterweight", (0.55, 0.55, 0.52), roughness=0.90,
            texture="noise", bump_scale=0.10))

    # Vandergold luxury car
    add(phys("a4_vandergold_green", (0.012, 0.115, 0.062), roughness=0.15,
             metalness=0.45, clearcoat=0.90, texture="noise", bump_scale=0.008))
    add(std("a4_gold_trim", (0.96, 0.74, 0.22), roughness=0.18, metalness=0.95,
            texture="noise", bump_scale=0.02))
    add(std("a4_dark_roof", (0.018, 0.070, 0.045), roughness=0.22, metalness=0.40,
            texture="noise", bump_scale=0.02))
    add(std("a4_window_glow", (1.00, 0.78, 0.36), roughness=0.20,
            emissive=(1.00, 0.60, 0.20), emissive_intensity=2.60))
    add(std("a4_interior_glow", (0.92, 0.62, 0.28), roughness=0.55,
            emissive=(1.00, 0.65, 0.25), emissive_intensity=1.80))
    add(phys("a4_glass", (0.90, 0.95, 0.92), roughness=0.03, metalness=0.0,
             transmission=0.90, ior=1.45, clearcoat=0.80))
    add(std("a4_velvet_red", (0.58, 0.035, 0.055), roughness=0.92,
            emissive=(0.58, 0.035, 0.055), emissive_intensity=0.12))
    add(std("a4_velvet_dark", (0.40, 0.020, 0.035), roughness=0.94))
    add(std("a4_mogul_skin", (0.96, 0.82, 0.68), roughness=0.50,
            emissive=(0.96, 0.80, 0.64), emissive_intensity=0.18))
    add(std("a4_mogul_suit", (0.060, 0.060, 0.078), roughness=0.66))
    add(std("a4_mogul_hat", (0.020, 0.020, 0.024), roughness=0.34))
    add(std("a4_teeth_white", (0.97, 0.97, 0.94), roughness=0.30,
            emissive=(0.92, 0.92, 0.88), emissive_intensity=0.35))
    add(std("a4_ink_dark", (0.02, 0.02, 0.025), roughness=0.55))
    add(std("a4_train_iron", (0.070, 0.075, 0.082), roughness=0.42, metalness=0.80,
            texture="noise", bump_scale=0.03))
    add(std("a4_wheel_steel", (0.33, 0.35, 0.38), roughness=0.32, metalness=0.92,
            texture="noise", bump_scale=0.03))
    add(std("a4_wood_warm", (0.32, 0.15, 0.06), roughness=0.70,
            texture="wood", bump_scale=0.06))

    return mats


def add_act4_canyon(scene, mats):
    far = sdk.Group(name="a4_far_canyon")
    scene.add(far)

    # Canyon floor far below the bridge
    far.add(box("a4_canyon_floor_slab", (64.0, 0.5, 20.0),
                mats["a4_canyon_floor"], (1.5, -6.75, -12.0)))

    # Stratified far canyon wall
    layers = [
        (1.5, "a4_sand_deep", -0.10, 0.0, 46.0),
        (1.3, "a4_sand_red", 0.06, 0.4, 45.0),
        (1.6, "a4_sand_ochre", -0.05, -0.3, 46.0),
        (1.2, "a4_sand_red", 0.08, 0.2, 45.0),
        (1.5, "a4_sand_rust", -0.04, -0.2, 46.0),
        (1.4, "a4_sand_red", 0.05, 0.3, 45.0),
        (1.3, "a4_sand_pale", 0.0, 0.0, 46.0),
    ]
    y_cursor = -6.2
    depth = 3.0
    for i, (h, key, z_off, x_off, width) in enumerate(layers):
        zc = -15.5 + z_off
        far.add(box(f"a4_far_wall_{i:02d}", (width, h, depth), mats[key],
                    (1.5 + x_off, y_cursor + h * 0.5, zc)))
        far.add(box(f"a4_far_wall_lip_{i:02d}", (width * 0.985, 0.07, 0.30),
                    mats["a4_sand_ochre" if i % 2 == 0 else key],
                    (1.5 + x_off, y_cursor + h - 0.035, zc + depth * 0.5 + 0.12)))
        y_cursor += h

    # Distant mesas rising above the canyon rim
    far.add(box("a4_mesa_left_a", (7.5, 3.4, 5.0), mats["a4_mesa_red"],
                (-5.8, 4.85, -17.6)))
    far.add(box("a4_mesa_left_b", (5.0, 2.3, 4.0), mats["a4_sand_ochre"],
                (-5.2, 7.55, -17.2)))
    far.add(box("a4_mesa_right_a", (6.5, 2.9, 5.0), mats["a4_sand_rust"],
                (8.8, 4.65, -17.6)))
    far.add(box("a4_mesa_right_b", (4.0, 1.9, 4.0), mats["a4_sand_pale"],
                (8.4, 6.85, -17.2)))


def add_act4_bridge(scene, mats):
    bridge = sdk.Group(name="a4_bridge_root")
    scene.add(bridge)

    # Bridge deck slab (top at y = 0)
    bridge.add(box("a4_bridge_deck", (42.0, 0.30, 3.2), mats["a4_deck_steel"],
                   (0.0, -0.15, 0.0)))
    # Wooden walkways along both deck edges
    for side, tag in ((-1.0, "far"), (1.0, "near")):
        bridge.add(box(f"a4_walkway_{tag}", (42.0, 0.06, 0.45),
                       mats["a4_walkway_wood"], (0.0, 0.03, side * 1.12)))

    # Steel side girders: chords + verticals + diagonal braces (near side)
    for side, tag in ((-1.0, "far"), (1.0, "near")):
        z_g = side * 1.32
        bridge.add(box(f"a4_girder_top_chord_{tag}", (42.0, 0.10, 0.20),
                       mats["a4_bridge_green"], (0.0, -0.16, z_g)))
        bridge.add(box(f"a4_girder_bottom_chord_{tag}", (42.0, 0.14, 0.24),
                       mats["a4_bridge_green"], (0.0, -0.82, z_g)))
        for pi in range(18):
            px = -20.4 + pi * 2.4
            bridge.add(box(f"a4_girder_post_{tag}_{pi:02d}",
                           (0.10, 0.60, 0.14), mats["a4_deck_steel"],
                           (px, -0.48, z_g)))
    diag_len = math.sqrt(2.4 * 2.4 + 0.60 * 0.60) * 0.94
    diag_ang = math.atan2(0.60, 2.4)
    for bi in range(17):
        bx = -19.2 + bi * 2.4
        sign = 1.0 if bi % 2 == 0 else -1.0
        bridge.add(box(f"a4_girder_diag_{bi:02d}", (diag_len, 0.07, 0.10),
                       mats["a4_deck_steel"], (bx, -0.49, 1.32),
                       rotation=(0.0, 0.0, sign * diag_ang)))

    # Far-side safety railing
    for pi in range(18):
        px = -20.4 + pi * 2.4
        bridge.add(box(f"a4_far_rail_post_{pi:02d}", (0.08, 1.0, 0.08),
                       mats["a4_bridge_green"], (px, 0.50, -1.48)))
    bridge.add(box("a4_far_rail_top", (42.0, 0.07, 0.07),
                   mats["a4_bridge_green"], (0.0, 1.00, -1.48)))
    bridge.add(box("a4_far_rail_mid", (42.0, 0.05, 0.05),
                   mats["a4_bridge_green"], (0.0, 0.55, -1.48)))

    # Near-side low kerb railing (frames the bottom edge)
    bridge.add(box("a4_near_kerb", (42.0, 0.16, 0.14),
                   mats["a4_deck_steel"], (0.0, 0.08, 1.46)))
    for pi in range(18):
        px = -20.4 + pi * 2.4
        bridge.add(box(f"a4_near_rail_post_{pi:02d}", (0.08, 0.28, 0.08),
                       mats["a4_bridge_green"], (px, 0.30, 1.46)))
    bridge.add(box("a4_near_rail_top", (42.0, 0.06, 0.06),
                   mats["a4_bridge_green"], (0.0, 0.44, 1.46)))

    # Bridge piers plunging into the canyon
    for pi, px in enumerate((-4.8, 4.2)):
        bridge.add(box(f"a4_pier_cap_{pi}", (2.0, 0.35, 3.0),
                       mats["a4_pier_stone"], (px, -0.94, 0.0)))
        bridge.add(box(f"a4_pier_shaft_{pi}", (1.6, 7.7, 2.6),
                       mats["a4_pier_stone"], (px, -4.85, 0.0)))
        bridge.add(box(f"a4_pier_band_{pi}", (1.8, 0.25, 2.8),
                       mats["a4_sand_deep"], (px, -3.2, 0.0)))

    # Wooden ties spanning the deck
    tie_step = 0.55
    tie_count = 73
    x_start = -tie_step * (tie_count - 1) * 0.5
    for i in range(tie_count):
        tx = x_start + i * tie_step
        bridge.add(box(f"a4_tie_{i:02d}", (0.26, 0.105, 2.0),
                       mats["a4_tie_wood"], (tx, 0.0525, 0.0)))

    # Two single, unbroken seamless steel rails (zero gaps)
    for side, tag in ((-1.0, "far"), (1.0, "near")):
        bridge.add(box(f"a4_seamless_rail_{tag}", (42.0, 0.18, 0.095),
                       mats["a4_rail_steel"], (0.0, 0.19, side * 0.56)))


def add_act4_crane(scene, mats):
    crane = sdk.Group(name="a4_crane_root", position=(1.44, 0.0, -11.0))
    scene.add(crane)

    yellow = mats["a4_crane_yellow"]
    dark = mats["a4_crane_dark"]
    cable = mats["a4_crane_cable"]

    half = 0.70
    tower_bottom = -6.0
    tower_top = 6.0
    rung_step = 0.75
    rung_count = 17
    bay_count = rung_count - 1

    # Corner posts
    for sx, sx_tag in ((-1.0, "l"), (1.0, "r")):
        for sz, sz_tag in ((-1.0, "b"), (1.0, "f")):
            crane.add(box(
                f"a4_crane_post_{sx_tag}{sz_tag}",
                (0.14, 12.2, 0.14),
                yellow,
                (sx * half, 0.02, sz * half),
            ))

    # Horizontal rungs
    for ri in range(rung_count):
        ry = tower_bottom + ri * rung_step
        crane.add(box(f"a4_crane_rung_x_front_{ri:02d}", (1.4, 0.07, 0.07),
                      yellow, (0.0, ry, half)))
        crane.add(box(f"a4_crane_rung_x_back_{ri:02d}", (1.4, 0.07, 0.07),
                      yellow, (0.0, ry, -half)))
        crane.add(box(f"a4_crane_rung_z_right_{ri:02d}", (0.07, 0.07, 1.4),
                      yellow, (half, ry, 0.0)))
        crane.add(box(f"a4_crane_rung_z_left_{ri:02d}", (0.07, 0.07, 1.4),
                      yellow, (-half, ry, 0.0)))

    # Lattice diagonals on front and side faces
    diag_len = math.sqrt(1.4 * 1.4 + rung_step * rung_step)
    diag_ang = math.atan2(rung_step, 1.4)
    for bi in range(bay_count):
        y_mid = tower_bottom + (bi + 0.5) * rung_step
        angle = diag_ang if bi % 2 == 0 else -diag_ang
        crane.add(box(f"a4_crane_diag_front_{bi:02d}", (diag_len, 0.06, 0.06),
                      yellow, (0.0, y_mid, half),
                      rotation=(0.0, 0.0, angle)))
        crane.add(box(f"a4_crane_diag_right_{bi:02d}", (diag_len, 0.06, 0.06),
                      yellow, (half, y_mid, 0.0),
                      rotation=(0.0, math.pi / 2.0, angle)))
        crane.add(box(f"a4_crane_diag_left_{bi:02d}", (diag_len, 0.06, 0.06),
                      yellow, (-half, y_mid, 0.0),
                      rotation=(0.0, -math.pi / 2.0, angle)))

    # Slewing platform, operator cab, apex A-frame
    crane.add(box("a4_crane_slewing", (1.8, 0.40, 1.8), yellow,
                  (0.0, 6.20, 0.0)))
    crane.add(box("a4_crane_cab", (0.85, 0.95, 0.85), yellow,
                  (1.05, 6.82, 0.25)))
    crane.add(box("a4_crane_cab_window", (0.50, 0.38, 0.06), dark,
                  (1.05, 6.92, 0.70)))
    crane.add(beam_between("a4_crane_aframe_l", (-0.55, 6.40, 0.0),
                           (0.0, 8.30, 0.0), 0.11, yellow))
    crane.add(beam_between("a4_crane_aframe_r", (0.55, 6.40, 0.0),
                           (0.0, 8.30, 0.0), 0.11, yellow))
    crane.add(box("a4_crane_apex", (0.30, 0.28, 0.30), yellow,
                  (0.0, 8.32, 0.0)))

    # Horizontal lattice jib + counter-jib
    jib_left, jib_right = -3.2, 11.3
    jib_center = 0.5 * (jib_left + jib_right)
    jib_len = jib_right - jib_left
    for sz, tag in ((-1.0, "b"), (1.0, "f")):
        crane.add(box(f"a4_crane_jib_chord_{tag}", (jib_len, 0.10, 0.10),
                      yellow, (jib_center, 7.10, sz * 0.35)))
    crane.add(box("a4_crane_jib_top_chord", (jib_len, 0.09, 0.09), yellow,
                  (jib_center, 7.72, 0.0)))
    station_count = 13
    station_xs = [jib_left + i * (jib_len / (station_count - 1))
                  for i in range(station_count)]
    for si, sx in enumerate(station_xs):
        for sz, tag in ((-1.0, "b"), (1.0, "f")):
            crane.add(box(f"a4_crane_jib_strut_{si:02d}_{tag}",
                          (0.06, 0.62, 0.06), yellow,
                          (sx, 7.41, sz * 0.35)))
    for bi in range(station_count - 1):
        x1 = station_xs[bi]
        x2 = station_xs[bi + 1]
        if bi % 2 == 0:
            p1, p2 = (x1, 7.10, 0.35), (x2, 7.72, 0.35)
        else:
            p1, p2 = (x1, 7.72, 0.35), (x2, 7.10, 0.35)
        crane.add(beam_between(f"a4_crane_jib_diag_{bi:02d}", p1, p2,
                               0.055, yellow))

    # Counterweight, tie cables
    crane.add(box("a4_crane_counterweight", (1.20, 0.65, 0.85),
                  mats["a4_counterweight"], (-2.75, 6.95, 0.0)))
    crane.add(beam_between("a4_crane_cable_front", (0.0, 8.30, 0.0),
                           (9.6, 7.72, 0.0), 0.045, cable))
    crane.add(beam_between("a4_crane_cable_back", (0.0, 8.30, 0.0),
                           (-3.0, 7.20, 0.0), 0.045, cable))

    # Trolley, hoist cable, hook block and suspended yellow beam
    crane.add(box("a4_crane_trolley", (0.55, 0.20, 0.80), dark,
                  (6.4, 6.98, 0.0)))
    crane.add(cylinder("a4_crane_hoist_cable", 0.035, 0.035, 4.60, 10,
                       cable, (6.4, 4.68, 0.0)))
    crane.add(box("a4_crane_hook_block", (0.35, 0.42, 0.30), yellow,
                  (6.4, 2.25, 0.0)))
    crane.add(box("a4_crane_load_beam", (2.20, 0.22, 0.22), yellow,
                  (6.4, 1.95, 0.0), rotation=(0.0, 0.0, 0.10)))
    crane.add(beam_between("a4_crane_sling_l", (6.4, 2.10, 0.12),
                           (5.45, 1.94, 0.12), 0.04, cable))
    crane.add(beam_between("a4_crane_sling_r", (6.4, 2.10, 0.12),
                           (7.35, 2.00, 0.12), 0.04, cable))


def add_act4_train(scene, mats):
    train = sdk.Group(name="a4_train_root", position=(-1.6, 0.0, 0.0))
    scene.add(train)

    green = mats["a4_vandergold_green"]
    gold = mats["a4_gold_trim"]
    iron = mats["a4_train_iron"]

    # Underframe and skirt
    train.add(box("a4_train_underframe", (2.50, 0.12, 1.10), iron, (0.0, 0.80, 0.0)))
    train.add(box("a4_train_skirt", (2.76, 0.16, 1.44), mats["a4_dark_roof"],
                  (0.0, 0.90, 0.0)))
    train.add(cylinder("a4_train_air_tank", 0.090, 0.090, 1.10, 16, iron,
                       (0.0, 0.70, 0.36), rotation=(0.0, 0.0, math.pi / 2.0)))
    train.add(box("a4_train_battery_box", (0.55, 0.20, 0.28), iron,
                  (-0.55, 0.72, -0.26)))

    # Glossy dark-green body and gold belt trim
    train.add(box("a4_train_body", (2.72, 1.42, 1.40), green, (0.0, 1.65, 0.0)))
    train.add(box("a4_gold_belt_upper", (2.74, 0.050, 1.43), gold,
                  (0.0, 2.330, 0.0)))
    train.add(box("a4_gold_belt_lower", (2.74, 0.075, 1.43), gold,
                  (0.0, 1.430, 0.0)))
    train.add(box("a4_gold_skirt_line", (2.74, 0.045, 1.42), gold,
                  (0.0, 1.020, 0.0)))

    # Arched roof with brass ribs and vents
    train.add(box("a4_roof_base", (2.74, 0.10, 1.44), mats["a4_dark_roof"],
                  (0.0, 2.37, 0.0)))
    train.add(cylinder("a4_roof_dome", 0.62, 0.62, 2.76, 32, mats["a4_dark_roof"],
                       (0.0, 2.30, 0.0), rotation=(0.0, 0.0, math.pi / 2.0)))
    for ri, rx in enumerate((-1.00, -0.35, 0.35, 1.00)):
        train.add(torus(f"a4_roof_rib_{ri}", 0.626, 0.022, 8, 36, gold,
                        (rx, 2.30, 0.0), rotation=(0.0, math.pi / 2.0, 0.0)))
    for vi, vx in enumerate((-0.72, 0.0, 0.72)):
        train.add(cylinder(f"a4_roof_vent_{vi}", 0.050, 0.075, 0.14, 12, gold,
                           (vx, 2.96, 0.0)))

    # End gangways, couplers and buffers
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        train.add(box(f"a4_gangway_{tag}", (0.14, 0.95, 0.62), iron,
                      (side * 1.43, 1.65, 0.0)))
        train.add(box(f"a4_coupler_{tag}", (0.18, 0.14, 0.18), iron,
                      (side * 1.52, 0.72, 0.0)))
        for sz, sz_tag in ((-1.0, "l"), (1.0, "r")):
            train.add(cylinder(f"a4_buffer_{tag}_{sz_tag}", 0.075, 0.075, 0.16,
                               14, gold, (side * 1.50, 0.78, sz * 0.42),
                               rotation=(0.0, 0.0, math.pi / 2.0)))

    # ---- Central glass window diorama (Vandergold interior) ----
    cx = 0.07
    train.add(box("a4_int_backdrop", (0.97, 0.73, 0.008),
                  mats["a4_interior_glow"], (0.0, 1.92, 0.703)))
    train.add(box("a4_int_wainscot", (0.95, 0.20, 0.010),
                  mats["a4_wood_warm"], (0.0, 1.66, 0.709)))

    # Red velvet armchair
    train.add(box("a4_armchair_back", (0.42, 0.40, 0.07),
                  mats["a4_velvet_red"], (cx, 1.86, 0.720)))
    train.add(cylinder("a4_armchair_roll", 0.050, 0.050, 0.44, 16,
                       mats["a4_velvet_red"], (cx, 2.055, 0.720),
                       rotation=(0.0, 0.0, math.pi / 2.0)))
    train.add(box("a4_armchair_seat", (0.42, 0.10, 0.12),
                  mats["a4_velvet_red"], (cx, 1.64, 0.748)))
    train.add(box("a4_armchair_arm_l", (0.075, 0.24, 0.13),
                  mats["a4_velvet_dark"], (cx - 0.21, 1.74, 0.748)))
    train.add(box("a4_armchair_arm_r", (0.075, 0.24, 0.13),
                  mats["a4_velvet_dark"], (cx + 0.21, 1.74, 0.748)))

    # Smiling top-hat mogul
    train.add(box("a4_mogul_torso", (0.20, 0.30, 0.085),
                  mats["a4_mogul_suit"], (cx, 1.845, 0.745)))
    train.add(box("a4_mogul_vest", (0.13, 0.21, 0.020),
                  gold, (cx, 1.85, 0.797)))
    train.add(box("a4_mogul_collar", (0.09, 0.05, 0.015),
                  mats["a4_teeth_white"], (cx, 1.975, 0.800)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        train.add(box(f"a4_mogul_bowtie_{tag}", (0.046, 0.030, 0.012),
                      gold, (cx + side * 0.028, 1.950, 0.803),
                      rotation=(0.0, 0.0, side * -0.30)))
    train.add(box("a4_mogul_bowtie_knot", (0.018, 0.026, 0.016),
                  gold, (cx, 1.950, 0.808)))

    train.add(sphere("a4_mogul_head", 0.082, 24, 18,
                     mats["a4_mogul_skin"], (cx, 2.045, 0.742),
                     scale=(1.0, 1.0, 0.82)))
    train.add(sphere("a4_mogul_nose", 0.016, 12, 10,
                     mats["a4_mogul_skin"], (cx, 2.038, 0.805)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        train.add(sphere(f"a4_mogul_eye_{tag}", 0.010, 12, 10,
                         mats["a4_ink_dark"], (cx + side * 0.032, 2.072, 0.802)))
        train.add(box(f"a4_mogul_brow_{tag}", (0.030, 0.008, 0.010),
                      mats["a4_ink_dark"], (cx + side * 0.034, 2.092, 0.798),
                      rotation=(0.0, 0.0, side * -0.12)))
        train.add(box(f"a4_mogul_mustache_{tag}", (0.038, 0.011, 0.010),
                      mats["a4_ink_dark"], (cx + side * 0.026, 2.026, 0.807),
                      rotation=(0.0, 0.0, side * 0.18)))
    # Smiling teeth with upturned corners
    train.add(box("a4_mogul_smile", (0.062, 0.018, 0.012),
                  mats["a4_teeth_white"], (cx, 2.005, 0.806)))
    train.add(box("a4_mogul_smile_l", (0.024, 0.013, 0.011),
                  mats["a4_teeth_white"], (cx - 0.038, 2.014, 0.802),
                  rotation=(0.0, 0.0, -0.50)))
    train.add(box("a4_mogul_smile_r", (0.024, 0.013, 0.011),
                  mats["a4_teeth_white"], (cx + 0.038, 2.014, 0.802),
                  rotation=(0.0, 0.0, 0.50)))

    # Top hat (squashed depth so it stays behind the glass)
    train.add(cylinder("a4_mogul_hat_brim", 0.135, 0.135, 0.018, 24,
                       mats["a4_mogul_hat"], (cx, 2.125, 0.742),
                       scale=(1.0, 1.0, 0.42)))
    train.add(cylinder("a4_mogul_hat_crown", 0.092, 0.100, 0.120, 24,
                       mats["a4_mogul_hat"], (cx, 2.195, 0.742),
                       scale=(1.0, 1.0, 0.62)))
    train.add(cylinder("a4_mogul_hat_band", 0.102, 0.102, 0.026, 24,
                       gold, (cx, 2.148, 0.742), scale=(1.0, 1.0, 0.62)))

    # Mogul arms and knees
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        train.add(capsule(f"a4_mogul_arm_{tag}", 0.032, 0.13, 4, 8,
                          mats["a4_mogul_suit"],
                          (cx + side * 0.125, 1.870, 0.765),
                          rotation=(0.0, 0.0, side * -0.55)))
        train.add(sphere(f"a4_mogul_hand_{tag}", 0.030, 12, 10,
                         mats["a4_mogul_skin"],
                         (cx + side * 0.165, 1.795, 0.775)))
        train.add(box(f"a4_mogul_knee_{tag}", (0.070, 0.120, 0.080),
                      mats["a4_mogul_suit"],
                      (cx + side * 0.058, 1.60, 0.765)))

    # Brass bay-window frame and glass pane
    train.add(box("a4_window_frame_top", (1.06, 0.08, 0.14), gold,
                  (0.0, 2.32, 0.765)))
    train.add(box("a4_window_frame_bottom", (1.06, 0.08, 0.14), gold,
                  (0.0, 1.52, 0.765)))
    train.add(box("a4_window_frame_left", (0.08, 0.88, 0.14), gold,
                  (-0.52, 1.92, 0.765)))
    train.add(box("a4_window_frame_right", (0.08, 0.88, 0.14), gold,
                  (0.52, 1.92, 0.765)))
    train.add(box("a4_window_glass", (0.96, 0.72, 0.016), mats["a4_glass"],
                  (0.0, 1.92, 0.826)))

    # ---- Flanking glowing golden windows with brass frames ----
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        wx = side * 0.86
        train.add(box(f"a4_side_window_{tag}", (0.52, 0.66, 0.020),
                      mats["a4_window_glow"], (wx, 1.92, 0.706)))
        train.add(box(f"a4_side_frame_top_{tag}", (0.60, 0.055, 0.06),
                      gold, (wx, 2.2775, 0.722)))
        train.add(box(f"a4_side_frame_bottom_{tag}", (0.60, 0.055, 0.06),
                      gold, (wx, 1.5625, 0.722)))
        train.add(box(f"a4_side_frame_inner_{tag}", (0.055, 0.77, 0.06),
                      gold, (wx - side * 0.2725, 1.92, 0.722)))
        train.add(box(f"a4_side_frame_outer_{tag}", (0.055, 0.77, 0.06),
                      gold, (wx + side * 0.2725, 1.92, 0.722)))

    # Gold crest and VANDERGOLD nameplate on lower body
    train.add(cylinder("a4_crest_disk", 0.085, 0.085, 0.025, 24, gold,
                       (0.0, 1.20, 0.708), rotation=(math.pi / 2.0, 0.0, 0.0)))
    train.add(cylinder("a4_crest_inner", 0.055, 0.055, 0.022, 24, green,
                       (0.0, 1.20, 0.724), rotation=(math.pi / 2.0, 0.0, 0.0)))
    train.add(torus("a4_crest_ring", 0.072, 0.014, 8, 28, gold,
                    (0.0, 1.20, 0.728)))
    train.add(box("a4_nameplate_back", (0.90, 0.085, 0.020), gold,
                  (0.0, 1.335, 0.710)))
    train.add(box("a4_nameplate_inset", (0.84, 0.055, 0.012),
                  mats["a4_dark_roof"], (0.0, 1.335, 0.723)))
    for li in range(10):
        lx = -0.315 + li * 0.070
        train.add(box(f"a4_nameplate_letter_{li:02d}",
                      (0.030, 0.040, 0.010), gold, (lx, 1.335, 0.732)))

    # Bogies and wheels
    for side, tag in ((-1.0, "far"), (1.0, "near")):
        wz = side * 0.56
        for wi, wx in enumerate((-1.08, -0.56, 0.56, 1.08)):
            train.add(cylinder(f"a4_wheel_{tag}_{wi}", 0.27, 0.27, 0.10, 26,
                               mats["a4_wheel_steel"], (wx, 0.55, wz),
                               rotation=(math.pi / 2.0, 0.0, 0.0)))
            train.add(cylinder(f"a4_wheel_hub_{tag}_{wi}", 0.085, 0.085, 0.12,
                               16, gold, (wx, 0.55, side * 0.62),
                               rotation=(math.pi / 2.0, 0.0, 0.0)))
            if side > 0:
                train.add(torus(f"a4_wheel_rim_{tag}_{wi}", 0.18, 0.018, 8, 28,
                                gold, (wx, 0.55, 0.686)))
                train.add(sphere(f"a4_wheel_cap_{tag}_{wi}", 0.042, 12, 10,
                                 gold, (wx, 0.55, 0.692),
                                 scale=(1.0, 1.0, 0.55)))
    for bi, bx in enumerate((-0.82, 0.82)):
        train.add(box(f"a4_bogie_beam_{bi}", (0.74, 0.10, 0.08), iron,
                      (bx, 0.78, 0.50)))

    return train


def build_act4_scene():
    scene = sdk.Scene(
        sky_top=(0.16, 0.46, 0.88),
        sky_bottom=(0.68, 0.84, 0.96),
        exposure=1.15,
        name="act4_gapless_train",
    )
    mats = build_act4_materials()
    add_act4_canyon(scene, mats)
    add_act4_bridge(scene, mats)
    add_act4_crane(scene, mats)
    add_act4_train(scene, mats)

    sun = sdk.DirectionalLight(
        color=0xFFF0D6,
        intensity=3.0,
        position=(6.5, 10.5, 7.5),
        target=(1.6, 1.0, 0.0),
        name="a4_sun",
    )
    fill = sdk.RectAreaLight(
        position=(2.0, 3.8, 7.2),
        target=(1.6, 1.5, 0.0),
        width=5.0,
        height=3.0,
        color=0xFFE8CC,
        intensity=6.0,
        radius=0.30,
        name="a4_front_fill",
    )
    rim = sdk.RectAreaLight(
        position=(-3.0, 5.0, -3.5),
        target=(1.6, 1.6, 0.0),
        width=4.5,
        height=3.0,
        color=0xCFE2FF,
        intensity=7.0,
        radius=0.30,
        name="a4_sky_rim",
    )
    scene.add(sun, fill, rim)

    camera = sdk.PerspectiveCamera(
        fov=46.0,
        aspect=360.0 / 640.0,
        position=(-1.5, 2.05, 6.9),
        target=(-1.6, 1.55, 0.0),
        aperture=0.0,
        name="a4_camera",
    )

    # Smooth constant-speed glide along the seamless track
    train_start_x = -1.6
    train_end_x = 4.8
    travel = train_end_x - train_start_x
    tracks = [
        sdk.KeyframeTrack(
            "a4_train_root", "position", [0.0, ACT4_DURATION],
            [(train_start_x, 0.0, 0.0), (train_end_x, 0.0, 0.0)],
            easing="linear",
        ),
    ]

    # Camera tracks alongside the train at the same speed
    cam_times = []
    cam_pos_values = []
    cam_target_values = []
    for i in range(13):
        t = ACT4_DURATION * i / 12.0
        tx = train_start_x + travel * (t / ACT4_DURATION)
        bob = math.sin(2.0 * math.pi * t / 3.0)
        cam_times.append(round(t, 6))
        cam_pos_values.append((
            tx + 0.10,
            2.05 + 0.020 * bob,
            6.90,
        ))
        cam_target_values.append((
            tx,
            1.55 + 0.012 * math.sin(2.0 * math.pi * t / 3.0 + 0.8),
            0.0,
        ))
    tracks.append(sdk.KeyframeTrack(
        "a4_camera", "camera_pos", cam_times, cam_pos_values, easing="linear",
    ))
    tracks.append(sdk.KeyframeTrack(
        "a4_camera", "camera_target", cam_times, cam_target_values,
        easing="linear",
    ))

    clip = sdk.AnimationClip(name="act4_gapless_train_take", tracks=tracks,
                             duration=ACT4_DURATION)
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
    return scene, camera, [sun, fill, rim], [clip], render_cfg


def main() -> int:
    emit(*build_act3_scene(), ACT3_PATH)
    emit(*build_act4_scene(), ACT4_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main())




