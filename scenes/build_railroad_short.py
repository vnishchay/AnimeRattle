#!/usr/bin/env python3
"""Build the 3.0s vertical hero opening shot for "Why Perfect Railroads Don't Work".

The scene is authored with the Three.js-compatible AnimeRattle SDK and exported
as canonical Scene IR v1 JSON validated by ``cli/animerattle_sdk.py``.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI_DIR = REPO_ROOT / "cli"
if str(CLI_DIR) not in sys.path:
    sys.path.insert(0, str(CLI_DIR))

import animerattle_sdk as sdk  # noqa: E402

SCENES_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = SCENES_DIR / "railroad_short.json"
DURATION = 3.0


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


def build_materials() -> dict[str, sdk.MeshStandardMaterial]:
    mats = {}

    def add(mat):
        mats[mat.name] = mat
        return mat

    # Canyon strata
    add(std("canyon_terracotta", (0.76, 0.28, 0.14), roughness=0.82,
            texture="marble", bump_scale=0.20))
    add(std("canyon_ochre", (0.88, 0.46, 0.16), roughness=0.80,
            texture="noise", bump_scale=0.16))
    add(std("canyon_deep", (0.52, 0.17, 0.12), roughness=0.86,
            texture="marble", bump_scale=0.22))
    add(std("canyon_sand", (0.93, 0.62, 0.32), roughness=0.90,
            texture="noise", bump_scale=0.14))

    # Track bed
    add(std("gravel_ballast", (0.40, 0.325, 0.265), roughness=0.95,
            texture="noise", bump_scale=0.50))
    add(std("pebble_dark", (0.22, 0.17, 0.14), roughness=0.92,
            texture="noise", bump_scale=0.28))
    add(std("pebble_warm", (0.58, 0.37, 0.23), roughness=0.90,
            texture="noise", bump_scale=0.24))
    add(std("pebble_pale", (0.70, 0.62, 0.52), roughness=0.88,
            texture="noise", bump_scale=0.20))
    add(std("tie_wood", (0.23, 0.12, 0.06), roughness=0.86,
            texture="wood", bump_scale=0.24))
    add(std("rail_steel", (0.73, 0.77, 0.83), roughness=0.22, metalness=0.92,
            texture="noise", bump_scale=0.035))
    add(std("rail_brass", (0.94, 0.62, 0.20), roughness=0.25, metalness=0.86,
            texture="noise", bump_scale=0.05))
    add(std("gap_void", (0.016, 0.012, 0.010), roughness=1.0))

    # Locomotive
    add(std("loco_boiler", (0.045, 0.125, 0.095), roughness=0.32, metalness=0.55,
            texture="noise", bump_scale=0.035))
    add(std("loco_iron", (0.060, 0.066, 0.072), roughness=0.42, metalness=0.72,
            texture="noise", bump_scale=0.04))
    add(std("loco_brass", (0.93, 0.68, 0.26), roughness=0.22, metalness=0.92,
            texture="noise", bump_scale=0.045))
    add(std("loco_red", (0.74, 0.075, 0.055), roughness=0.32, metalness=0.25,
            texture="noise", bump_scale=0.04))
    add(std("loco_window", (1.0, 0.74, 0.32), roughness=0.25,
            emissive=(1.0, 0.62, 0.20), emissive_intensity=1.8))
    add(std("headlamp_gold", (1.0, 0.78, 0.38), roughness=0.12, metalness=0.1,
            emissive=(1.0, 0.72, 0.24), emissive_intensity=5.0))
    add(std("smoke_dark", (0.050, 0.042, 0.042), roughness=0.95,
            texture="noise", bump_scale=0.12))

    # Railroad worker
    add(std("skin_porcelain", (0.97, 0.93, 0.86), roughness=0.48))
    add(std("ink_dark", (0.022, 0.020, 0.026), roughness=0.55, metalness=0.10))
    add(std("hair_brown", (0.27, 0.155, 0.070), roughness=0.80,
            texture="noise", bump_scale=0.08))
    add(std("cap_blue", (0.10, 0.28, 0.62), roughness=0.55,
            texture="noise", bump_scale=0.04))
    add(std("cap_white", (0.95, 0.96, 0.98), roughness=0.52))
    add(std("cap_navy", (0.045, 0.085, 0.19), roughness=0.42))
    add(std("vest_turquoise", (0.065, 0.68, 0.56), roughness=0.62,
            texture="noise", bump_scale=0.05))
    add(std("vest_trim", (0.035, 0.34, 0.30), roughness=0.65))
    add(std("bandana_red", (0.78, 0.085, 0.065), roughness=0.60))
    add(std("boot_brown", (0.15, 0.080, 0.042), roughness=0.78,
            texture="noise", bump_scale=0.06))
    add(std("crowbar_steel", (0.46, 0.49, 0.55), roughness=0.28, metalness=0.90,
            texture="noise", bump_scale=0.04))
    add(std("crowbar_red", (0.78, 0.16, 0.06), roughness=0.38, metalness=0.35))

    # Set dressing
    add(std("cactus_green", (0.16, 0.46, 0.30), roughness=0.78,
            texture="noise", bump_scale=0.14))
    add(std("pole_wood", (0.20, 0.125, 0.075), roughness=0.88,
            texture="wood", bump_scale=0.18))
    add(std("insulator_blue", (0.20, 0.52, 0.68), roughness=0.20, metalness=0.15))

    return mats


def add_canyon(scene: sdk.Scene, mats) -> None:
    """Layered, stepped sandstone canyon walls on both sides of the track."""
    left = sdk.Group(name="canyon_left")
    right = sdk.Group(name="canyon_right")
    scene.add(left, right)

    # (setback from inner face, depth, height, preferred material key)
    layers = [
        (0.00, 1.75, 1.70, "canyon_terracotta"),
        (0.22, 2.30, 1.60, "canyon_ochre"),
        (0.54, 2.85, 1.95, "canyon_terracotta"),
        (0.90, 3.45, 2.50, "canyon_ochre"),
    ]
    inner_face = 1.52
    seg_len = 3.60
    seg_gap = 0.06
    z_front = 1.25

    for side, root in ((-1.0, left), (1.0, right)):
        tag = "l" if side < 0 else "r"
        for j in range(9):
            z0 = z_front - j * seg_len
            zc = z0 - seg_len * 0.5
            # Deterministic per-segment variation keeps the strata jagged.
            wave = math.sin(0.9 * j + (0.0 if side < 0 else 1.7))
            wave2 = math.sin(1.7 * j + (2.1 if side < 0 else 0.4))
            y_cursor = 0.0
            for li, (setback, depth, base_h, base_mat) in enumerate(layers):
                h = base_h + 0.28 * math.sin(1.3 * j + li * 1.9 + side)
                h = max(0.95, h)
                d = depth + 0.22 * wave * (1.0 if li > 0 else 0.35)
                inner = inner_face + setback + 0.10 * wave2 * (1.0 if li == 0 else 0.3)
                x_center = side * (inner + d * 0.5)
                y_center = y_cursor + h * 0.5

                if li == 0:
                    mat_key = "canyon_deep" if (j + (0 if side < 0 else 1)) % 4 == 0 else base_mat
                elif li == 1:
                    mat_key = "canyon_terracotta" if j % 4 == 3 else base_mat
                elif li == 2:
                    mat_key = "canyon_deep" if (j + li + (0 if side < 0 else 2)) % 3 == 0 else base_mat
                else:
                    mat_key = "canyon_terracotta" if j % 5 == 1 else (
                        "canyon_deep" if j % 5 == 3 else base_mat
                    )

                seg_name = f"canyon_{tag}_{j}_{li}"
                block = box(
                    seg_name,
                    (d, h, seg_len - seg_gap),
                    mats[mat_key],
                    (x_center, y_center, zc),
                )
                root.add(block)
                y_cursor += h - 0.12

            # Broken ledge blocks / talus slabs at the inner foot.
            foot_h = 0.42 + 0.22 * (0.5 + 0.5 * wave2)
            foot_d = 0.48 + 0.16 * (0.5 + 0.5 * wave)
            foot_x = side * (inner_face - foot_d * 0.5 + 0.05)
            foot_label = "terracotta" if j % 2 == 0 else "deep"
            foot_mat = mats["canyon_deep"] if foot_label == "deep" else mats["canyon_sand"]
            root.add(box(
                f"canyon_{tag}_foot_{j}",
                (foot_d, foot_h, seg_len * 0.62),
                foot_mat,
                (foot_x, foot_h * 0.5, zc + 0.35 * wave),
                rotation=(0.0, 0.0, 0.0),
            ))

        # Stepped cap rocks along the rim for a strong sculpted skyline.
        for j in range(5):
            zc = -2.0 - j * 6.2
            cap_h = 1.25 + 0.35 * math.sin(1.1 * j + side)
            cap = box(
                f"canyon_{tag}_cap_{j}",
                (2.6, cap_h, 3.3),
                mats["canyon_ochre" if (j + (1 if side > 0 else 0)) % 2 == 0 else "canyon_terracotta"],
                (side * (inner_face + 2.55), 7.35 + cap_h * 0.5 - 0.2, zc),
            )
            root.add(cap)

    # Distant mesas closing the far horizon on both sides of the open sky.
    far = sdk.Group(name="canyon_far")
    scene.add(far)
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        far.add(box(f"far_mesa_{tag}_a", (7.5, 5.4, 5.0), mats["canyon_deep"],
                    (side * 7.2, 2.7, -35.0)))
        far.add(box(f"far_mesa_{tag}_b", (5.5, 3.8, 4.0), mats["canyon_terracotta"],
                    (side * 5.0, 1.9, -39.0)))


def add_track(scene: sdk.Scene, mats) -> None:
    track = sdk.Group(name="track_root")
    scene.add(track)

    # Gravel ballast bed (top at y = 0)
    track.add(box("ballast_bed", (3.55, 0.36, 32.0), mats["gravel_ballast"],
                  (0.0, -0.18, -10.5)))

    # 22 wooden ties evenly spaced from z=+4 to z=-24
    tie_count = 22
    z_start, z_end = 4.0, -24.0
    tie_step = (z_start - z_end) / (tie_count - 1)
    for i in range(tie_count):
        z = z_start - i * tie_step
        track.add(box(
            f"tie_{i:02d}",
            (1.92, 0.105, 0.23),
            mats["tie_wood"],
            (0.0, 0.0525, z),
        ))
        # Small brass tie plates under both rails.
        for side, tag in ((-1.0, "l"), (1.0, "r")):
            track.add(box(
                f"tie_plate_{i:02d}_{tag}",
                (0.17, 0.025, 0.17),
                mats["rail_brass"],
                (side * 0.55, 0.117, z),
            ))

    # Continuous left rail
    track.add(box("rail_left", (0.088, 0.18, 28.0), mats["rail_steel"],
                  (-0.55, 0.19, -10.0)))

    # Right rail is split to leave the visible expansion gap at z=1.10..1.35
    gap_z0, gap_z1 = 1.10, 1.35
    front_len = 4.0 - gap_z1
    track.add(box("rail_right_front", (0.088, 0.18, front_len), mats["rail_steel"],
                  (0.55, 0.19, gap_z1 + front_len * 0.5)))
    back_len = gap_z0 - (-24.0)
    track.add(box("rail_right_back", (0.088, 0.18, back_len), mats["rail_steel"],
                  (0.55, 0.19, -24.0 + back_len * 0.5)))

    # Dark gap cavity plus bright brass end caps make the expansion gap readable.
    track.add(box("expansion_gap_void", (0.18, 0.055, 0.26), mats["gap_void"],
                  (0.55, 0.095, 0.5 * (gap_z0 + gap_z1))))
    track.add(box("expansion_gap_cap_front", (0.115, 0.195, 0.055), mats["rail_brass"],
                  (0.55, 0.19, gap_z1 + 0.045)))
    track.add(box("expansion_gap_cap_back", (0.115, 0.195, 0.055), mats["rail_brass"],
                  (0.55, 0.19, gap_z0 - 0.045)))
    track.add(box("expansion_gap_cap_back_lip", (0.12, 0.03, 0.16), mats["rail_brass"],
                  (0.55, 0.285, gap_z0 + 0.02)))
    track.add(box("expansion_gap_cap_front_lip", (0.12, 0.03, 0.16), mats["rail_brass"],
                  (0.55, 0.285, gap_z1 - 0.02)))

    # Scatter foreground pebbles for gravel texture and parallax.
    pebble_mats = [mats["pebble_dark"], mats["pebble_warm"], mats["pebble_pale"]]
    pebble_geo_variants = [
        sdk.SphereGeometry(1.0, 10, 6),
        sdk.SphereGeometry(1.0, 8, 6),
        sdk.SphereGeometry(1.0, 10, 8),
    ]
    seed = 12345
    for i in range(42):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        u = (seed % 1000) / 1000.0
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        v = (seed % 1000) / 1000.0
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        w = (seed % 1000) / 1000.0
        x = -1.45 + 2.9 * u
        z = 3.65 - 6.4 * v
        r = 0.028 + 0.055 * w
        pebble = mesh(
            f"pebble_{i:02d}",
            pebble_geo_variants[i % 3],
            pebble_mats[(i * 7 + 1) % 3],
            (x, r * 0.42, z),
            rotation=(0.0, (i % 5) * 0.7, 0.0),
            scale=(r, r * 0.62, r * (0.8 + 0.35 * u)),
        )
        track.add(pebble)


def add_locomotive(scene: sdk.Scene, mats) -> sdk.Group:
    train = sdk.Group(name="train_root", position=(0.0, 0.0, -16.0))
    scene.add(train)

    # Frame and running gear
    train.add(box("train_chassis", (1.16, 0.25, 4.15), mats["loco_iron"],
                  (0.0, 0.78, -0.06)))
    train.add(box("train_buffer_beam", (1.42, 0.22, 0.20), mats["loco_red"],
                  (0.0, 0.78, 2.08)))
    train.add(box("train_coupler", (0.15, 0.15, 0.24), mats["loco_iron"],
                  (0.0, 0.74, 2.26)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        train.add(cylinder(f"train_buffer_{tag}", 0.085, 0.085, 0.22, 14,
                           mats["loco_brass"], (side * 0.44, 0.78, 2.23),
                           rotation=(math.pi / 2.0, 0.0, 0.0)))

    # Front cowcatcher cone
    train.add(mesh(
        "train_cowcatcher",
        sdk.ConeGeometry(0.50, 0.90, 8),
        mats["loco_iron"],
        position=(0.0, 0.48, 2.08),
        rotation=(math.pi / 2.0, 0.0, 0.0),
        scale=(1.30, 1.0, 0.76),
    ))

    # Eight wheels + brass hubs, with steel side rods
    wheel_z = (-1.55, -0.55, 0.55, 1.42)
    wheels = []
    for wi, wz in enumerate(wheel_z):
        for side, tag in ((-1.0, "l"), (1.0, "r")):
            wname = f"train_wheel_{wi}_{tag}"
            wheel = cylinder(wname, 0.25, 0.25, 0.115, 22, mats["loco_iron"],
                             (side * 0.55, 0.53, wz), rotation=(0.0, 0.0, math.pi / 2.0))
            train.add(wheel)
            wheels.append(wheel)
            train.add(cylinder(f"train_hub_{wi}_{tag}", 0.085, 0.085, 0.145, 14,
                               mats["loco_brass"], (side * 0.55, 0.53, wz),
                               rotation=(0.0, 0.0, math.pi / 2.0)))
        for side, tag in ((-1.0, "l"), (1.0, "r")):
            if wi < 2:
                train.add(box(f"train_side_rod_{wi}_{tag}", (0.045, 0.065, 2.35),
                              mats["rail_steel"], (side * 0.635, 0.50, -0.05)))

    # Boiler, smokebox, brass rings and dome
    train.add(cylinder("train_boiler", 0.52, 0.52, 2.28, 28, mats["loco_boiler"],
                       (0.0, 1.32, -0.15), rotation=(math.pi / 2.0, 0.0, 0.0)))
    train.add(cylinder("train_smokebox", 0.565, 0.565, 0.38, 28, mats["loco_iron"],
                       (0.0, 1.32, 1.18), rotation=(math.pi / 2.0, 0.0, 0.0)))
    train.add(cylinder("train_smokebox_door", 0.48, 0.48, 0.075, 26, mats["loco_boiler"],
                       (0.0, 1.32, 1.395), rotation=(math.pi / 2.0, 0.0, 0.0)))
    for ri, rz in enumerate((0.95, 0.12, -0.72)):
        train.add(mesh(
            f"train_brass_ring_{ri}",
            sdk.TorusGeometry(0.535, 0.042, 12, 40),
            mats["loco_brass"],
            position=(0.0, 1.32, rz),
        ))
    train.add(mesh(
        "train_smokebox_ring",
        sdk.TorusGeometry(0.58, 0.045, 12, 40),
        mats["loco_brass"],
        position=(0.0, 1.32, 1.365),
    ))
    train.add(sphere("train_steam_dome", 0.20, 24, 16, mats["loco_brass"],
                     (0.0, 1.88, -0.18), scale=(1.0, 0.95, 1.35)))

    # Smokestack
    train.add(cylinder("train_stack_base", 0.25, 0.27, 0.10, 18, mats["loco_brass"],
                       (0.0, 1.88, 0.55)))
    train.add(cylinder("train_smokestack", 0.145, 0.225, 0.64, 20, mats["loco_iron"],
                       (0.0, 2.22, 0.55)))
    train.add(cylinder("train_smokestack_flare", 0.275, 0.155, 0.26, 20, mats["loco_iron"],
                       (0.0, 2.63, 0.55)))

    # Engineer cab
    train.add(box("train_cab", (1.16, 1.04, 1.12), mats["loco_boiler"],
                  (0.0, 1.32, -1.26)))
    train.add(box("train_cab_roof", (1.32, 0.095, 1.34), mats["loco_iron"],
                  (0.0, 1.90, -1.26)))
    train.add(box("train_cab_roof_trim", (1.36, 0.035, 1.38), mats["loco_brass"],
                  (0.0, 2.00, -1.26)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        train.add(box(f"train_cab_window_{tag}", (0.15, 0.21, 0.035),
                      mats["loco_window"], (side * 0.435, 1.66, -0.685)))
        train.add(box(f"train_cab_step_{tag}", (0.18, 0.055, 0.52),
                      mats["loco_iron"], (side * 0.66, 0.42, -1.12)))

    # Headlamp housing + bright golden beam sphere
    train.add(cylinder("train_headlamp_housing", 0.225, 0.225, 0.26, 22,
                       mats["loco_brass"], (0.0, 1.73, 1.40),
                       rotation=(math.pi / 2.0, 0.0, 0.0)))
    train.add(mesh(
        "train_headlamp_rim",
        sdk.TorusGeometry(0.225, 0.038, 12, 36),
        mats["loco_brass"],
        position=(0.0, 1.73, 1.53),
    ))
    train.add(sphere("train_headlamp", 0.175, 32, 24, mats["headlamp_gold"],
                     (0.0, 1.73, 1.555)))
    train.add(cylinder("train_headlamp_bracket", 0.075, 0.09, 0.34, 12,
                       mats["loco_iron"], (0.0, 1.55, 1.30),
                       rotation=(math.pi / 2.0, 0.0, 0.0)))

    # Three rising smoke puffs from the stack
    puffs = [
        ("smoke_puff_1", 0.25, (0.02, 2.98, 0.53)),
        ("smoke_puff_2", 0.31, (0.10, 3.30, 0.45)),
        ("smoke_puff_3", 0.37, (-0.06, 3.65, 0.35)),
    ]
    for name, radius, pos in puffs:
        train.add(sphere(name, radius, 20, 14, mats["smoke_dark"], pos,
                         scale=(1.0, 0.92, 1.0)))

    return {"root": train, "wheels": wheels}


def add_worker(scene: sdk.Scene, mats) -> sdk.Group:
    # Base lean of -0.36 rad tilts the upper body toward the rail gap on +X.
    worker = sdk.Group(
        name="worker_root",
        position=(-0.85, 0.0, 1.20),
        rotation=(0.0, 0.0, -0.36),
    )
    scene.add(worker)

    # Head
    worker.add(sphere("worker_head", 0.255, 36, 26, mats["skin_porcelain"],
                      (0.0, 1.46, 0.04)))
    worker.add(sphere("worker_hair_back", 0.225, 26, 18, mats["hair_brown"],
                      (0.0, 1.54, -0.085), scale=(1.04, 0.80, 0.72)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        worker.add(sphere(f"worker_hair_{tag}", 0.088, 18, 12, mats["hair_brown"],
                          (side * 0.205, 1.53, 0.02), scale=(0.72, 1.05, 0.95)))
        worker.add(sphere(f"worker_ear_{tag}", 0.055, 16, 12, mats["skin_porcelain"],
                          (side * 0.250, 1.455, 0.04)))
        # Eyes and determined brows
        worker.add(sphere(f"worker_eye_{tag}", 0.033, 16, 12, mats["ink_dark"],
                          (side * 0.080, 1.485, 0.286), scale=(1.0, 1.25, 0.55)))
        brow_rot = 0.22 if side < 0 else -0.22
        worker.add(box(f"worker_brow_{tag}", (0.115, 0.030, 0.030),
                       mats["ink_dark"], (side * 0.082, 1.552, 0.286),
                       rotation=(0.0, 0.0, brow_rot)))
    worker.add(sphere("worker_nose", 0.038, 14, 10, mats["skin_porcelain"],
                      (0.0, 1.43, 0.308)))
    worker.add(box("worker_mouth", (0.108, 0.030, 0.028), mats["ink_dark"],
                   (0.016, 1.350, 0.292), rotation=(0.0, 0.0, -0.14)))

    # Striped engineer cap: blue crown + white stripes + navy visor
    worker.add(cylinder("worker_cap_band", 0.272, 0.272, 0.050, 24, mats["cap_navy"],
                        (0.0, 1.675, 0.04), rotation=(0.10, 0.0, 0.0)))
    worker.add(cylinder("worker_cap_crown", 0.245, 0.268, 0.150, 24, mats["cap_blue"],
                        (0.0, 1.745, 0.04)))
    stripe_count = 7
    for si in range(stripe_count):
        angle = -1.18 + si * (2.36 / (stripe_count - 1))
        r = 0.263
        worker.add(box(
            f"worker_cap_stripe_{si}",
            (0.048, 0.128, 0.022),
            mats["cap_white"],
            (r * math.sin(angle), 1.735, 0.04 + r * math.cos(angle)),
            rotation=(0.0, angle, 0.0),
        ))
    worker.add(sphere("worker_cap_button", 0.045, 16, 12, mats["cap_white"],
                      (0.0, 1.832, 0.04)))
    worker.add(box("worker_cap_visor", (0.44, 0.036, 0.25), mats["cap_navy"],
                   (0.025, 1.645, 0.315), rotation=(0.16, 0.0, 0.0)))

    # Torso / turquoise vest
    worker.add(cylinder("worker_torso", 0.195, 0.238, 0.58, 22, mats["vest_turquoise"],
                        (0.0, 1.03, 0.0)))
    worker.add(box("worker_vest_placket", (0.058, 0.46, 0.03), mats["vest_trim"],
                   (0.0, 1.03, 0.228)))
    for bi, by in enumerate((1.16, 1.03, 0.90)):
        worker.add(sphere(f"worker_button_{bi}", 0.024, 12, 8, mats["loco_brass"],
                          (0.0, by, 0.247)))
    worker.add(mesh(
        "worker_bandana",
        sdk.ConeGeometry(0.072, 0.145, 12),
        mats["bandana_red"],
        position=(0.0, 1.130, 0.195),
        rotation=(0.0, 0.0, math.pi),
    ))
    worker.add(sphere("worker_bandana_knot", 0.032, 12, 10, mats["bandana_red"],
                      (0.0, 1.198, 0.215)))
    worker.add(box("worker_belt", (0.475, 0.075, 0.36), mats["ink_dark"],
                   (0.0, 0.735, 0.0)))
    worker.add(box("worker_buckle", (0.115, 0.070, 0.035), mats["loco_brass"],
                   (0.0, 0.735, 0.205)))
    worker.add(box("worker_hips", (0.40, 0.17, 0.29), mats["vest_trim"],
                   (0.0, 0.625, 0.0)))

    # Legs and boots
    worker.add(capsule("worker_leg_l", 0.055, 0.40, 4, 10, mats["ink_dark"],
                       (-0.115, 0.365, 0.02), rotation=(0.0, 0.0, 0.10)))
    worker.add(capsule("worker_leg_r", 0.055, 0.40, 4, 10, mats["ink_dark"],
                       (0.120, 0.365, 0.02), rotation=(0.0, 0.0, -0.12)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        worker.add(box(f"worker_boot_{tag}", (0.155, 0.11, 0.26),
                       mats["boot_brown"], (side * 0.118, 0.060, 0.065)))

    # Left arm rests on the hip
    worker.add(capsule("worker_arm_l", 0.050, 0.32, 4, 10, mats["ink_dark"],
                       (-0.275, 0.970, 0.035), rotation=(0.0, 0.0, 2.86)))
    worker.add(sphere("worker_hand_l", 0.064, 14, 10, mats["ink_dark"],
                      (-0.335, 0.795, 0.045)))

    # Right arm extends to grip the crowbar
    worker.add(capsule("worker_upper_arm_r", 0.052, 0.22, 4, 10, mats["ink_dark"],
                       (0.285, 1.065, 0.050), rotation=(0.0, 0.0, -2.66)))
    worker.add(capsule("worker_forearm_r", 0.046, 0.22, 4, 10, mats["ink_dark"],
                       (0.235, 0.850, 0.070), rotation=(0.0, 0.0, 2.33)))
    worker.add(sphere("worker_hand_r", 0.066, 14, 10, mats["ink_dark"],
                      (0.130, 0.750, 0.062)))

    # Crowbar: local placement/rotation puts the tip on the right-rail gap at
    # world x ~= 0.58, y ~= 0.33, z ~= 1.24.
    crowbar = sdk.Group(
        name="worker_crowbar",
        position=(0.700, 0.790, 0.040),
        rotation=(0.0, 0.0, -1.50),
    )
    worker.add(crowbar)
    crowbar.add(cylinder("crowbar_shaft", 0.032, 0.032, 1.15, 12,
                         mats["crowbar_steel"], (0.0, 0.0, 0.0)))
    crowbar.add(cylinder("crowbar_grip", 0.044, 0.044, 0.24, 12,
                         mats["cap_navy"], (0.0, -0.455, 0.0)))
    crowbar.add(cylinder("crowbar_tip_hook", 0.036, 0.030, 0.22, 10,
                         mats["crowbar_red"], (0.0, 0.635, 0.0),
                         rotation=(0.0, 0.0, 0.85)))
    crowbar.add(cylinder("crowbar_tip_claw", 0.026, 0.026, 0.12, 10,
                         mats["crowbar_steel"], (0.075, 0.725, 0.0),
                         rotation=(0.0, 0.0, -1.55)))

    return worker


def add_set_dressing(scene: sdk.Scene, mats) -> None:
    dressing = sdk.Group(name="set_dressing")
    scene.add(dressing)

    # Saguaro cacti tucked against the canyon feet
    for ci, (cx, cz, ch) in enumerate(((-1.24, -3.1, 1.75), (1.27, -7.4, 1.55),
                                       (-1.28, -10.2, 1.85))):
        cactus = sdk.Group(name=f"cactus_{ci}", position=(cx, 0.0, cz))
        dressing.add(cactus)
        cactus.add(capsule(f"cactus_{ci}_trunk", 0.12, ch - 0.24, 4, 10,
                           mats["cactus_green"], (0.0, ch * 0.5, 0.0)))
        arm_y = ch * 0.56
        cactus.add(capsule(f"cactus_{ci}_arm_l", 0.075, 0.38, 4, 8,
                           mats["cactus_green"], (-0.20, arm_y + 0.08, 0.0),
                           rotation=(0.0, 0.0, 1.02)))
        cactus.add(capsule(f"cactus_{ci}_arm_l_up", 0.072, 0.40, 4, 8,
                           mats["cactus_green"], (-0.31, arm_y + 0.37, 0.0)))
        cactus.add(capsule(f"cactus_{ci}_arm_r", 0.070, 0.30, 4, 8,
                           mats["cactus_green"], (0.18, arm_y - 0.08, 0.0),
                           rotation=(0.0, 0.0, -1.05)))
        cactus.add(capsule(f"cactus_{ci}_arm_r_up", 0.066, 0.30, 4, 8,
                           mats["cactus_green"], (0.27, arm_y + 0.14, 0.0)))

    # Wooden telegraph pole behind the worker, with crossarms and insulators
    pole = sdk.Group(name="telegraph_pole", position=(-1.34, 0.0, -4.35))
    dressing.add(pole)
    pole.add(cylinder("telegraph_pole_post", 0.055, 0.078, 4.25, 12,
                      mats["pole_wood"], (0.0, 2.125, 0.0)))
    pole.add(box("telegraph_crossarm_top", (1.12, 0.080, 0.085), mats["pole_wood"],
                 (0.0, 3.92, 0.0), rotation=(0.0, 0.0, 0.04)))
    pole.add(box("telegraph_crossarm_low", (0.86, 0.070, 0.075), mats["pole_wood"],
                 (0.0, 3.56, 0.0), rotation=(0.0, 0.0, -0.03)))
    for pi, px in enumerate((-0.44, -0.16, 0.16, 0.44)):
        pole.add(cylinder(f"telegraph_insulator_{pi}", 0.052, 0.052, 0.105, 12,
                          mats["insulator_blue"], (px, 4.015, 0.0)))
        if abs(px) < 0.3:
            pole.add(cylinder(f"telegraph_insulator_low_{pi}", 0.046, 0.046, 0.095, 12,
                              mats["insulator_blue"], (px * 0.6, 3.655, 0.0)))

    # A couple of faceted boulders near the track bed edges
    for bi, (bx, bz, s) in enumerate(((-1.35, 0.4, 0.34), (1.36, -1.9, 0.42),
                                      (-1.33, -6.6, 0.48), (1.34, -11.0, 0.52))):
        dressing.add(sphere(f"boulder_{bi}", 1.0, 10, 7, mats["canyon_deep"],
                            (bx, s * 0.42, bz), rotation=(0.2, bi * 0.8, 0.1),
                            scale=(s, s * 0.72, s * 1.18)))


def build_scene():
    scene = sdk.Scene(
        sky_top=(0.18, 0.48, 0.88),
        sky_bottom=(0.65, 0.82, 0.96),
        exposure=1.15,
        name="railroad_short",
    )
    mats = build_materials()
    add_canyon(scene, mats)
    add_track(scene, mats)
    train = add_locomotive(scene, mats)
    add_worker(scene, mats)
    add_set_dressing(scene, mats)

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
        aspect=540.0 / 960.0,
        position=(0.35, 1.45, 4.4),
        target=(-0.15, 0.65, -1.5),
        aperture=0.0,
        name="hero_camera",
    )

    camera_times = [0.0, 0.375, 0.75, 1.125, 1.5, 1.875, 2.25, 2.625, 3.0]
    camera_positions = []
    for t in camera_times:
        u = t / DURATION
        # Smoothstep push-in matching the ease_in_out feel of the camera move.
        e = u * u * (3.0 - 2.0 * u)
        camera_positions.append((
            0.35 + (0.20 - 0.35) * e,
            1.45 + (1.25 - 1.45) * e,
            4.4 + (3.2 - 4.4) * e,
        ))

    worker_rot_times = [0.0, 0.75, 1.5, 2.25, 3.0]
    worker_rot_values = [
        (0.015, 0.025, -0.360),
        (0.030, -0.020, -0.388),
        (0.010, -0.035, -0.352),
        (0.005, 0.010, -0.382),
        (0.015, 0.025, -0.360),
    ]
    worker_pos_times = [0.0, 0.75, 1.5, 2.25, 3.0]
    worker_pos_values = [
        (-0.85, 0.000, 1.20),
        (-0.85, 0.026, 1.20),
        (-0.85, 0.004, 1.20),
        (-0.85, 0.022, 1.20),
        (-0.85, 0.000, 1.20),
    ]

    tracks = [
        sdk.KeyframeTrack(
            "train_root", "position", [0.0, 3.0],
            [(0.0, 0.0, -16.0), (0.0, 0.0, -4.5)],
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "hero_camera", "camera_pos", camera_times, camera_positions,
            easing="linear",
        ),
        sdk.KeyframeTrack(
            "worker_root", "rotation", worker_rot_times, worker_rot_values,
            easing="ease_in_out",
        ),
        sdk.KeyframeTrack(
            "worker_root", "position", worker_pos_times, worker_pos_values,
            easing="ease_in_out",
        ),
    ]

    # Wheel roll tracks for the eight locomotive wheels
    for wi_wheel in train["wheels"]:
        tracks.append(sdk.KeyframeTrack(
            wi_wheel.name, "rotation", [0.0, 3.0],
            [(0.0, 0.0, math.pi / 2.0), (-8.5, 0.0, math.pi / 2.0)],
            easing="linear",
        ))

    # Smoke puffs rise and swell subtly over the shot
    smoke_puffs = [
        ("smoke_puff_1", (0.02, 2.98, 0.53), 0.16),
        ("smoke_puff_2", (0.10, 3.30, 0.45), 0.22),
        ("smoke_puff_3", (-0.06, 3.65, 0.35), 0.28),
    ]
    for name, (px, py, pz), rise in smoke_puffs:
        tracks.append(sdk.KeyframeTrack(
            name, "position", [0.0, 1.5, 3.0],
            [(px, py, pz), (px + 0.05, py + rise * 0.55, pz - 0.03),
             (px - 0.04, py + rise, pz - 0.07)],
            easing="ease_in_out",
        ))

    clip = sdk.AnimationClip(name="railroad_hero_take", tracks=tracks, duration=DURATION)

    render_cfg = {
        "width": 540,
        "height": 960,
        "fps": 30,
        "frames": 90,
        "spp": 20,
        "bounces": 4,
        "denoise": True,
        "exposure": 1.15,
    }
    return scene, camera, [sun, rim], [clip], render_cfg


def main() -> int:
    scene, camera, lights, animations, render_cfg = build_scene()
    ir = sdk.SceneExporter.to_json(scene, camera, lights, animations, render_cfg)
    for mat in ir["materials"]:
        mat["emissive"] = [round(float(c), 6) for c in mat["emissive"]]
    sdk.validate_scene_ir(ir)
    OUTPUT_PATH.write_text(json.dumps(ir, indent=2) + "\n", encoding="utf-8")
    reloaded = json.loads(OUTPUT_PATH.read_text(encoding="utf-8"))
    sdk.validate_scene_ir(reloaded)
    summary = {
        "resolution": f"{ir['render']['width']}x{ir['render']['height']}",
        "frames": ir["render"]["frames"],
        "fps": ir["render"]["fps"],
        "spp": ir["render"]["spp"],
        "materials": len(ir["materials"]),
        "objects": len(ir["objects"]),
        "lights": len(ir["lights"]),
        "animations": len(ir["animations"]),
    }
    print(f"OK   {OUTPUT_PATH.name}  {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
