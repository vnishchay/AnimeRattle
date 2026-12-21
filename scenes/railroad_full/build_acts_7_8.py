#!/usr/bin/env python3
"""Build Acts 7 & 8 of the railroad short as canonical Scene IR v1 JSON files.

Outputs:
  - /home/alfred/AnimeRattle/scenes/railroad_full/act7_hottest_day.json
  - /home/alfred/AnimeRattle/scenes/railroad_full/act8_buckle_explosion.json

Both scenes reuse shared materials, canyon geometry, locomotive, and set
dressing from ``scenes/build_railroad_short.py`` and are validated by
``cli/animerattle_sdk.py``.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
SCENES_DIR = OUT_DIR.parent
REPO_ROOT = SCENES_DIR.parent
CLI_DIR = REPO_ROOT / "cli"

for p in (str(CLI_DIR), str(SCENES_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import animerattle_sdk as sdk  # noqa: E402
import build_railroad_short as base  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def export_and_validate(
    out_path: Path,
    scene: sdk.Scene,
    camera: sdk.PerspectiveCamera,
    lights: list[sdk.Light],
    animations: list[sdk.AnimationClip],
    render_cfg: dict,
) -> dict:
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
        "denoise": ir["render"]["denoise"],
        "exposure": ir["render"]["exposure"],
        "materials": len(ir["materials"]),
        "objects": len(ir["objects"]),
        "lights": len(ir["lights"]),
        "animations": len(ir["animations"]),
    }
    print(f"OK   {out_path.name}  {summary}")
    return ir


def add_extra_materials(mats: dict[str, sdk.MeshStandardMaterial]) -> None:
    def add(mat: sdk.MeshStandardMaterial) -> None:
        mats[mat.name] = mat

    # Blazing sun & halos
    add(base.std(
        "sun_core", (1.0, 0.96, 0.72),
        roughness=0.1, emissive=(1.0, 0.88, 0.42), emissive_intensity=9.5,
    ))
    add(base.std(
        "sun_halo", (1.0, 0.78, 0.30),
        roughness=0.2, emissive=(1.0, 0.68, 0.22), emissive_intensity=4.2,
    ))

    # Warm-gold heated steel rails (Act 7)
    add(base.std(
        "rail_gold_warm", (0.95, 0.78, 0.38),
        roughness=0.22, metalness=0.88,
        emissive=(1.0, 0.62, 0.14), emissive_intensity=1.65,
        texture="noise", bump_scale=0.03,
    ))

    # Violently overheated buckling rails (Act 8)
    add(base.std(
        "rail_buckled_hot", (1.0, 0.56, 0.18),
        roughness=0.25, metalness=0.72,
        emissive=(1.0, 0.42, 0.08), emissive_intensity=3.2,
        texture="noise", bump_scale=0.04,
    ))

    # High canyon bridge materials
    add(base.std(
        "bridge_steel", (0.14, 0.145, 0.16),
        roughness=0.45, metalness=0.82,
        texture="noise", bump_scale=0.06,
    ))
    add(base.std(
        "bridge_timber", (0.20, 0.11, 0.06),
        roughness=0.88, texture="wood", bump_scale=0.26,
    ))
    add(base.std(
        "canyon_floor", (0.48, 0.22, 0.12),
        roughness=0.92, texture="noise", bump_scale=0.22,
    ))

    # Massive fiery explosion layers
    add(base.std(
        "explosion_white", (1.0, 0.99, 0.88),
        roughness=0.1, emissive=(1.0, 0.96, 0.76), emissive_intensity=14.0,
    ))
    add(base.std(
        "explosion_yellow", (1.0, 0.82, 0.20),
        roughness=0.15, emissive=(1.0, 0.74, 0.12), emissive_intensity=9.0,
    ))
    add(base.std(
        "explosion_orange", (1.0, 0.40, 0.06),
        roughness=0.25, emissive=(1.0, 0.34, 0.04), emissive_intensity=6.5,
    ))
    add(base.std(
        "explosion_red_ember", (0.92, 0.18, 0.04),
        roughness=0.35, emissive=(0.95, 0.18, 0.03), emissive_intensity=4.5,
    ))


# ---------------------------------------------------------------------------
# Act 7: Hottest Day — Gapped Rails Meet Safely
# ---------------------------------------------------------------------------


def add_happy_worker(scene: sdk.Scene, mats: dict[str, sdk.MeshStandardMaterial]) -> sdk.Group:
    """Striped-cap cartoon worker in turquoise vest standing happily by the track."""
    worker = sdk.Group(
        name="worker_root",
        position=(-0.92, 0.0, 1.25),
        rotation=(0.0, 0.38, 0.0),
    )
    scene.add(worker)

    # Head & cheerful expression
    worker.add(base.sphere("worker_head", 0.255, 36, 26, mats["skin_porcelain"],
                           (0.0, 1.46, 0.04)))
    worker.add(base.sphere("worker_hair_back", 0.225, 26, 18, mats["hair_brown"],
                           (0.0, 1.54, -0.085), scale=(1.04, 0.80, 0.72)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        worker.add(base.sphere(f"worker_hair_{tag}", 0.088, 18, 12, mats["hair_brown"],
                               (side * 0.205, 1.53, 0.02), scale=(0.72, 1.05, 0.95)))
        worker.add(base.sphere(f"worker_ear_{tag}", 0.055, 16, 12, mats["skin_porcelain"],
                               (side * 0.250, 1.455, 0.04)))
        worker.add(base.sphere(f"worker_eye_{tag}", 0.033, 16, 12, mats["ink_dark"],
                               (side * 0.080, 1.488, 0.286), scale=(1.0, 1.22, 0.55)))
        # Raised happy brows
        brow_rot = -0.14 if side < 0 else 0.14
        worker.add(base.box(f"worker_brow_{tag}", (0.110, 0.026, 0.026),
                            mats["ink_dark"], (side * 0.082, 1.568, 0.284),
                            rotation=(0.0, 0.0, brow_rot)))
    worker.add(base.sphere("worker_nose", 0.038, 14, 10, mats["skin_porcelain"],
                           (0.0, 1.43, 0.308)))
    # Happy wide smile built from three small curved segments
    worker.add(base.box("worker_smile_c", (0.075, 0.026, 0.024), mats["ink_dark"],
                        (0.0, 1.342, 0.292)))
    worker.add(base.box("worker_smile_l", (0.048, 0.024, 0.024), mats["ink_dark"],
                        (-0.052, 1.356, 0.286), rotation=(0.0, 0.0, -0.52)))
    worker.add(base.box("worker_smile_r", (0.048, 0.024, 0.024), mats["ink_dark"],
                        (0.052, 1.356, 0.286), rotation=(0.0, 0.0, 0.52)))

    # Striped engineer cap
    worker.add(base.cylinder("worker_cap_band", 0.272, 0.272, 0.050, 24, mats["cap_navy"],
                             (0.0, 1.675, 0.04), rotation=(0.06, 0.0, 0.0)))
    worker.add(base.cylinder("worker_cap_crown", 0.245, 0.268, 0.150, 24, mats["cap_blue"],
                             (0.0, 1.745, 0.04)))
    stripe_count = 7
    for si in range(stripe_count):
        angle = -1.18 + si * (2.36 / (stripe_count - 1))
        r = 0.263
        worker.add(base.box(
            f"worker_cap_stripe_{si}",
            (0.048, 0.128, 0.022),
            mats["cap_white"],
            (r * math.sin(angle), 1.735, 0.04 + r * math.cos(angle)),
            rotation=(0.0, angle, 0.0),
        ))
    worker.add(base.sphere("worker_cap_button", 0.045, 16, 12, mats["cap_white"],
                           (0.0, 1.832, 0.04)))
    worker.add(base.box("worker_cap_visor", (0.44, 0.036, 0.25), mats["cap_navy"],
                        (0.0, 1.648, 0.315), rotation=(0.14, 0.0, 0.0)))

    # Torso / turquoise vest
    worker.add(base.cylinder("worker_torso", 0.195, 0.238, 0.58, 22, mats["vest_turquoise"],
                             (0.0, 1.03, 0.0)))
    worker.add(base.box("worker_vest_placket", (0.058, 0.46, 0.03), mats["vest_trim"],
                        (0.0, 1.03, 0.228)))
    for bi, by in enumerate((1.16, 1.03, 0.90)):
        worker.add(base.sphere(f"worker_button_{bi}", 0.024, 12, 8, mats["loco_brass"],
                               (0.0, by, 0.247)))
    worker.add(base.mesh(
        "worker_bandana",
        sdk.ConeGeometry(0.072, 0.145, 12),
        mats["bandana_red"],
        position=(0.0, 1.130, 0.195),
        rotation=(0.0, 0.0, math.pi),
    ))
    worker.add(base.sphere("worker_bandana_knot", 0.032, 12, 10, mats["bandana_red"],
                           (0.0, 1.198, 0.215)))
    worker.add(base.box("worker_belt", (0.475, 0.075, 0.36), mats["ink_dark"],
                        (0.0, 0.735, 0.0)))
    worker.add(base.box("worker_buckle", (0.115, 0.070, 0.035), mats["loco_brass"],
                        (0.0, 0.735, 0.205)))
    worker.add(base.box("worker_hips", (0.40, 0.17, 0.29), mats["vest_trim"],
                        (0.0, 0.625, 0.0)))

    # Legs & boots
    worker.add(base.capsule("worker_leg_l", 0.055, 0.40, 4, 10, mats["ink_dark"],
                            (-0.115, 0.365, 0.02), rotation=(0.0, 0.0, 0.06)))
    worker.add(base.capsule("worker_leg_r", 0.055, 0.40, 4, 10, mats["ink_dark"],
                            (0.115, 0.365, 0.02), rotation=(0.0, 0.0, -0.06)))
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        worker.add(base.box(f"worker_boot_{tag}", (0.155, 0.11, 0.26),
                            mats["boot_brown"], (side * 0.118, 0.060, 0.065)))

    # Left arm happily on hip
    worker.add(base.capsule("worker_arm_l", 0.050, 0.32, 4, 10, mats["ink_dark"],
                            (-0.275, 0.970, 0.035), rotation=(0.0, 0.0, 2.86)))
    worker.add(base.sphere("worker_hand_l", 0.064, 14, 10, mats["ink_dark"],
                           (-0.335, 0.795, 0.045)))

    # Right arm raised in a cheerful wave toward the glowing rails
    arm_r = sdk.Group(name="worker_arm_r_pivot", position=(0.24, 1.18, 0.04))
    worker.add(arm_r)
    arm_r.add(base.capsule("worker_upper_arm_r", 0.050, 0.24, 4, 10, mats["ink_dark"],
                           (0.12, 0.14, 0.02), rotation=(0.0, 0.0, -0.78)))
    arm_r.add(base.capsule("worker_forearm_r", 0.045, 0.22, 4, 10, mats["ink_dark"],
                           (0.24, 0.34, 0.04), rotation=(0.0, 0.0, -0.18)))
    arm_r.add(base.sphere("worker_hand_r", 0.066, 14, 10, mats["ink_dark"],
                          (0.27, 0.49, 0.05)))
    return worker


def build_act7() -> dict:
    duration = 9.0
    frames = 216
    fps = 24

    scene = sdk.Scene(
        sky_top=(0.22, 0.50, 0.88),
        sky_bottom=(0.98, 0.78, 0.42),
        exposure=1.2,
        name="act7_hottest_day",
    )
    mats = base.build_materials()
    add_extra_materials(mats)

    base.add_canyon(scene, mats)
    base.add_set_dressing(scene, mats)

    # Blazing golden afternoon sun in the canyon sky
    sun_group = sdk.Group(name="blazing_sun_group", position=(0.0, 9.8, -32.0))
    scene.add(sun_group)
    sun_group.add(base.sphere("sun_orb", 3.6, 36, 26, mats["sun_core"], (0.0, 0.0, 0.0)))
    sun_group.add(base.sphere("sun_halo_inner", 5.2, 28, 20, mats["sun_halo"],
                              (0.0, 0.0, -0.8), scale=(1.15, 1.0, 0.45)))

    # Straight intact canyon track with warm-gold glowing rails that gently expand to meet safely
    track = sdk.Group(name="track_root")
    scene.add(track)
    track.add(base.box("ballast_bed", (3.55, 0.36, 40.0), mats["gravel_ballast"],
                       (0.0, -0.18, -14.0)))

    tie_count = 30
    z_start, z_end = 5.0, -32.0
    tie_step = (z_start - z_end) / (tie_count - 1)
    for i in range(tie_count):
        z = z_start - i * tie_step
        track.add(base.box(f"tie_{i:02d}", (1.92, 0.105, 0.23), mats["tie_wood"],
                           (0.0, 0.0525, z)))
        for side, tag in ((-1.0, "l"), (1.0, "r")):
            track.add(base.box(f"tie_plate_{i:02d}_{tag}", (0.17, 0.025, 0.17),
                               mats["rail_brass"], (side * 0.55, 0.117, z)))

    # Expansion gap centered at z=1.22 (initial open gap = 0.24m -> smoothly closes to 0.0m!)
    gap_center = 1.22
    gap_half_open = 0.12
    front_len = 5.0 - (gap_center + gap_half_open)
    back_len = (gap_center - gap_half_open) - (-32.0)

    for side, tag in ((-1.0, "l"), (1.0, "r")):
        rx = side * 0.55
        track.add(base.box(
            f"rail_{tag}_front",
            (0.095, 0.185, front_len),
            mats["rail_gold_warm"],
            (rx, 0.19, gap_center + gap_half_open + front_len * 0.5),
        ))
        track.add(base.box(
            f"rail_{tag}_back",
            (0.095, 0.185, back_len),
            mats["rail_gold_warm"],
            (rx, 0.19, -32.0 + back_len * 0.5),
        ))
        track.add(base.box(
            f"gap_void_{tag}",
            (0.16, 0.05, 0.28),
            mats["gap_void"],
            (rx, 0.095, gap_center),
        ))
        track.add(base.box(
            f"gap_fishplate_{tag}",
            (0.04, 0.11, 0.56),
            mats["rail_brass"],
            (rx + side * 0.065, 0.17, gap_center),
        ))

    add_happy_worker(scene, mats)

    # Lighting: blazing golden afternoon sun + warm horizon rim
    sun_light = sdk.DirectionalLight(
        color=0xFFD082,
        intensity=3.4,
        position=(-3.2, 8.8, -14.0),
        target=(0.0, 0.2, 1.0),
        name="golden_afternoon_sun",
    )
    fill_light = sdk.RectAreaLight(
        position=(2.8, 4.8, 5.2),
        target=(-0.2, 0.8, 0.0),
        width=4.0,
        height=3.2,
        color=0xFFE0B2,
        intensity=14.0,
        radius=0.3,
        name="warm_canyon_fill",
    )
    scene.add(sun_light, fill_light)

    camera = sdk.PerspectiveCamera(
        fov=46.0,
        aspect=360.0 / 640.0,
        position=(0.45, 1.38, 4.35),
        target=(-0.15, 0.68, 0.20),
        aperture=0.0,
        name="hero_camera",
    )

    # Smooth camera pull UP and BACK to reveal the straight, intact canyon track
    cam_times = [0.0, 1.8, 3.6, 5.4, 7.2, 9.0]
    cam_positions = []
    cam_targets = []
    for t in cam_times:
        u = t / duration
        e = u * u * (3.0 - 2.0 * u)
        cam_positions.append((
            0.45 + (0.20 - 0.45) * e,
            1.38 + (5.20 - 1.38) * e,
            4.35 + (10.60 - 4.35) * e,
        ))
        cam_targets.append((
            -0.15 + (0.0 - (-0.15)) * e,
            0.68 + (0.85 - 0.68) * e,
            0.20 + (-9.5 - 0.20) * e,
        ))

    tracks = [
        sdk.KeyframeTrack(
            "hero_camera", "camera_pos", cam_times, cam_positions, easing="linear",
        ),
        sdk.KeyframeTrack(
            "hero_camera", "camera_target", cam_times, cam_targets, easing="linear",
        ),
    ]

    # Gently expand both rails straight along Z so the gaps meet safely end-to-end (ZERO buckling!)
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        rx = side * 0.55
        f_z0 = gap_center + gap_half_open + front_len * 0.5
        b_z0 = -32.0 + back_len * 0.5
        tracks.append(sdk.KeyframeTrack(
            f"rail_{tag}_front", "position",
            [0.0, 1.2, 5.2, 9.0],
            [(rx, 0.19, f_z0), (rx, 0.19, f_z0 - 0.02),
             (rx, 0.19, f_z0 - gap_half_open), (rx, 0.19, f_z0 - gap_half_open)],
            easing="ease_in_out",
        ))
        tracks.append(sdk.KeyframeTrack(
            f"rail_{tag}_back", "position",
            [0.0, 1.2, 5.2, 9.0],
            [(rx, 0.19, b_z0), (rx, 0.19, b_z0 + 0.02),
             (rx, 0.19, b_z0 + gap_half_open), (rx, 0.19, b_z0 + gap_half_open)],
            easing="ease_in_out",
        ))

    # Cheerful worker idle bounce & happy waving arm
    tracks.append(sdk.KeyframeTrack(
        "worker_root", "position",
        [0.0, 1.5, 3.0, 4.5, 6.0, 7.5, 9.0],
        [(-0.92, 0.00, 1.25), (-0.92, 0.04, 1.25), (-0.92, 0.00, 1.25),
         (-0.92, 0.04, 1.25), (-0.92, 0.00, 1.25), (-0.92, 0.03, 1.25),
         (-0.92, 0.00, 1.25)],
        easing="ease_in_out",
    ))
    tracks.append(sdk.KeyframeTrack(
        "worker_arm_r_pivot", "rotation",
        [0.0, 0.75, 1.5, 2.25, 3.0, 3.75, 4.5, 5.5, 7.0, 9.0],
        [(0.0, 0.0, 0.0), (0.0, 0.0, -0.24), (0.0, 0.0, 0.18),
         (0.0, 0.0, -0.22), (0.0, 0.0, 0.16), (0.0, 0.0, -0.20),
         (0.0, 0.0, 0.12), (0.0, 0.0, -0.16), (0.0, 0.0, 0.12), (0.0, 0.0, 0.0)],
        easing="ease_in_out",
    ))

    # Subtle radiant sun pulse
    tracks.append(sdk.KeyframeTrack(
        "sun_halo_inner", "scale",
        [0.0, 4.5, 9.0],
        [(1.10, 1.0, 0.45), (1.28, 1.15, 0.50), (1.16, 1.05, 0.46)],
        easing="ease_in_out",
    ))

    clip = sdk.AnimationClip(name="act7_hottest_day_clip", tracks=tracks, duration=duration)
    render_cfg = {
        "width": 360,
        "height": 640,
        "fps": fps,
        "frames": frames,
        "spp": 8,
        "bounces": 3,
        "denoise": True,
        "exposure": 1.2,
    }
    return export_and_validate(
        OUT_DIR / "act7_hottest_day.json",
        scene,
        camera,
        [sun_light, fill_light],
        [clip],
        render_cfg,
    )


# ---------------------------------------------------------------------------
# Act 8: High Canyon Bridge Buckle, Derailment & Explosion
# ---------------------------------------------------------------------------


def add_high_canyon_bridge(scene: sdk.Scene, mats: dict[str, sdk.MeshStandardMaterial]) -> None:
    """High canyon gorge with steel-and-timber trestle bridge deck."""
    gorge = sdk.Group(name="canyon_gorge")
    scene.add(gorge)

    # Far canyon floor deep below the bridge
    gorge.add(base.box("gorge_floor", (36.0, 0.8, 60.0), mats["canyon_floor"],
                       (0.0, -10.4, -10.0)))

    # Steep terraced canyon walls far on left and right framing the high bridge drop
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        for j in range(7):
            zc = 6.0 - j * 6.5
            h_low = 11.0 + 1.2 * math.sin(j * 1.1 + side)
            gorge.add(base.box(
                f"gorge_wall_{tag}_{j}",
                (5.2, h_low, 6.2),
                mats["canyon_deep" if j % 2 == 0 else "canyon_terracotta"],
                (side * (7.2 + 0.4 * math.sin(j * 0.9)), -10.0 + h_low * 0.5, zc),
            ))
            gorge.add(base.box(
                f"gorge_cap_{tag}_{j}",
                (6.0, 3.8, 5.8),
                mats["canyon_ochre" if j % 2 == 0 else "canyon_terracotta"],
                (side * 9.0, 2.2 + 0.5 * math.cos(j), zc),
            ))

    bridge = sdk.Group(name="canyon_bridge")
    scene.add(bridge)

    # Main bridge deck spanning z=+10 to z=-30
    deck_len = 40.0
    deck_z = -10.0
    bridge.add(base.box("bridge_deck", (2.65, 0.28, deck_len), mats["bridge_timber"],
                        (0.0, -0.14, deck_z)))

    # Side steel girders & low guardrails
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        bridge.add(base.box(f"bridge_girder_{tag}", (0.22, 0.72, deck_len),
                            mats["bridge_steel"], (side * 1.38, -0.34, deck_z)))
        bridge.add(base.box(f"bridge_rail_post_bar_{tag}", (0.07, 0.07, deck_len),
                            mats["bridge_steel"], (side * 1.40, 0.58, deck_z)))

    # Bridge vertical railing posts
    for i in range(17):
        pz = 8.0 - i * 2.25
        for side, tag in ((-1.0, "l"), (1.0, "r")):
            bridge.add(base.box(f"bridge_post_{i:02d}_{tag}", (0.06, 0.62, 0.06),
                                mats["bridge_steel"], (side * 1.40, 0.28, pz)))

    # Tall trestle piers dropping down to the gorge floor
    for pi, pz in enumerate((4.0, -3.0, -10.0, -17.0, -24.0)):
        for side, tag in ((-1.0, "l"), (1.0, "r")):
            bridge.add(base.box(f"bridge_pier_{pi}_{tag}", (0.34, 10.0, 0.38),
                                mats["bridge_steel"], (side * 1.15, -5.28, pz)))
        # Cross bracing
        bridge.add(base.box(f"bridge_brace_top_{pi}", (2.4, 0.22, 0.24),
                            mats["bridge_steel"], (0.0, -2.8, pz)))
        bridge.add(base.box(f"bridge_brace_low_{pi}", (2.4, 0.22, 0.24),
                            mats["bridge_steel"], (0.0, -6.2, pz)))

    # Wooden railroad ties along the bridge deck
    tie_count = 36
    z_start, z_end = 9.0, -29.0
    tie_step = (z_start - z_end) / (tie_count - 1)
    for i in range(tie_count):
        z = z_start - i * tie_step
        bridge.add(base.box(f"bridge_tie_{i:02d}", (2.15, 0.105, 0.22),
                            mats["tie_wood"], (0.0, 0.0525, z)))


def add_buckling_rails(
    scene: sdk.Scene,
    mats: dict[str, sdk.MeshStandardMaterial],
) -> list[sdk.KeyframeTrack]:
    """Segmented glowing hot gapless rails that violently buckle into an S-curve."""
    rails_group = sdk.Group(name="buckling_rails")
    scene.add(rails_group)

    seg_count = 20
    z_front = 6.0
    z_back = -18.0
    total_len = z_front - z_back
    seg_len = total_len / seg_count
    # Slight overlap keeps segments gapless before and during buckling
    box_len = seg_len + 0.10

    times = [0.0, 1.2, 2.0, 2.9, 3.8, 4.5, 6.5, 8.2]
    # Amplitude along X for the dramatic S-curve
    amps = [0.0, 0.04, 0.22, 0.72, 1.22, 1.48, 1.56, 1.56]
    # Add opposing wobble during heat-stress buildup
    wobbles = [0.0, -0.05, 0.10, -0.06, 0.04, 0.0, 0.0, 0.0]

    tracks: list[sdk.KeyframeTrack] = []
    for side, tag in ((-1.0, "l"), (1.0, "r")):
        base_x = side * 0.55
        for i in range(seg_count):
            z = z_back + (i + 0.5) * seg_len
            name = f"rail_seg_{tag}_{i:02d}"
            rails_group.add(base.box(
                name,
                (0.098, 0.19, box_len),
                mats["rail_buckled_hot"],
                (base_x, 0.195, z),
            ))

            # Strongest S-curve focused in the hero bridge zone z in [-12, +3]
            u = (z - (-12.0)) / 15.0  # 0..1 across hero buckle zone
            if 0.0 <= u <= 1.0:
                env = math.sin(math.pi * u) ** 1.15
                curve = math.sin(2.0 * math.pi * u) * env
                # Approximate slope dx/dz for yaw alignment
                du = 0.02
                u2 = min(1.0, max(0.0, u + du))
                env2 = math.sin(math.pi * u2) ** 1.15
                curve2 = math.sin(2.0 * math.pi * u2) * env2
                dz = du * 15.0
                d_curve_dz = (curve2 - curve) / dz
            else:
                curve = 0.0
                d_curve_dz = 0.0

            pos_vals = []
            rot_vals = []
            for a, w in zip(amps, wobbles):
                eff_a = a + w * math.sin(i * 1.4)
                dx = eff_a * curve
                yaw = math.atan(eff_a * d_curve_dz)
                pos_vals.append((round(base_x + dx, 4), 0.195, round(z, 4)))
                rot_vals.append((0.0, round(yaw, 4), 0.0))

            tracks.append(sdk.KeyframeTrack(name, "position", times, pos_vals, easing="ease_in_out"))
            tracks.append(sdk.KeyframeTrack(name, "rotation", times, rot_vals, easing="ease_in_out"))

    return tracks


def add_explosion_layers(
    scene: sdk.Scene,
    mats: dict[str, sdk.MeshStandardMaterial],
) -> list[sdk.KeyframeTrack]:
    """Massive expanding fiery golden-orange explosion at 6.5-8.2s."""
    center = (1.35, 0.85, 0.65)
    exp = sdk.Group(name="explosion_root", position=center)
    scene.add(exp)

    # Start nearly invisible (0.001) until 6.45s, then expand dramatically 0.2 -> 6.0+
    layers = [
        ("explosion_core_white", mats["explosion_white"], (0.0, 0.1, 0.1), 0.20, 3.8),
        ("explosion_mid_yellow", mats["explosion_yellow"], (0.0, 0.0, 0.0), 0.26, 4.9),
        ("explosion_outer_orange", mats["explosion_orange"], (0.0, -0.05, -0.05), 0.34, 6.1),
        ("explosion_lobe_l", mats["explosion_orange"], (-0.85, 0.45, 0.15), 0.18, 3.6),
        ("explosion_lobe_r", mats["explosion_red_ember"], (0.95, 0.70, -0.10), 0.20, 3.9),
        ("explosion_lobe_up", mats["explosion_yellow"], (-0.15, 1.35, -0.15), 0.18, 3.7),
    ]

    tracks: list[sdk.KeyframeTrack] = []
    t_keys = [0.0, 6.42, 6.52, 7.05, 7.65, 8.2]
    for name, mat, offset, s_start, s_end in layers:
        exp.add(base.sphere(name, 1.0, 26, 18, mat, offset, scale=(0.001, 0.001, 0.001)))
        s_mid1 = s_start + (s_end - s_start) * 0.42
        s_mid2 = s_start + (s_end - s_start) * 0.80
        vals = [
            (0.001, 0.001, 0.001),
            (0.001, 0.001, 0.001),
            (s_start, s_start, s_start),
            (s_mid1, s_mid1, s_mid1),
            (s_mid2, s_mid2, s_mid2),
            (s_end, s_end, s_end),
        ]
        tracks.append(sdk.KeyframeTrack(name, "scale", t_keys, vals, easing="ease_in_out"))

    # Expanding shockwave ring
    exp.add(base.mesh(
        "explosion_shock_ring",
        sdk.TorusGeometry(1.0, 0.10, 12, 36),
        mats["explosion_yellow"],
        position=(0.0, 0.1, 0.2),
        rotation=(math.pi / 2.2, 0.0, 0.0),
        scale=(0.001, 0.001, 0.001),
    ))
    tracks.append(sdk.KeyframeTrack(
        "explosion_shock_ring", "scale", t_keys,
        [(0.001, 0.001, 0.001), (0.001, 0.001, 0.001),
         (0.35, 0.35, 0.35), (2.9, 2.9, 1.8), (5.2, 5.2, 2.1), (7.2, 7.2, 2.3)],
        easing="ease_in_out",
    ))

    return tracks


def build_act8() -> dict:
    duration = 8.2
    frames = 197
    fps = 24

    scene = sdk.Scene(
        sky_top=(0.24, 0.28, 0.56),
        sky_bottom=(0.98, 0.54, 0.20),
        exposure=1.25,
        name="act8_buckle_explosion",
    )
    mats = base.build_materials()
    add_extra_materials(mats)

    add_high_canyon_bridge(scene, mats)
    rail_tracks = add_buckling_rails(scene, mats)

    # Locomotive + tall billowing dark smoke plume
    train_info = base.add_locomotive(scene, mats)
    train = train_info["root"]
    train.position.set(0.0, 0.0, -24.0)

    extra_puffs = [
        ("smoke_plume_4", 0.44, (0.08, 4.05, 0.18)),
        ("smoke_plume_5", 0.54, (-0.10, 4.55, -0.05)),
        ("smoke_plume_6", 0.64, (0.14, 5.15, -0.35)),
        ("smoke_plume_7", 0.72, (-0.06, 5.80, -0.68)),
    ]
    for name, radius, pos in extra_puffs:
        train.add(base.sphere(name, radius, 18, 12, mats["smoke_dark"], pos,
                              scale=(1.1, 0.90, 1.15)))

    explosion_tracks = add_explosion_layers(scene, mats)

    # Dramatic high-heat lighting
    sun_light = sdk.DirectionalLight(
        color=0xFFC278,
        intensity=3.2,
        position=(-5.5, 9.2, 6.0),
        target=(0.0, 0.2, -4.0),
        name="bridge_sun",
    )
    horizon_rim = sdk.RectAreaLight(
        position=(3.6, 5.2, -16.0),
        target=(0.0, 1.2, -2.0),
        width=5.0,
        height=4.0,
        color=0xFF8C3A,
        intensity=22.0,
        radius=0.35,
        name="heat_horizon_rim",
    )
    scene.add(sun_light, horizon_rim)

    camera = sdk.PerspectiveCamera(
        fov=48.0,
        aspect=360.0 / 640.0,
        position=(0.15, 1.55, 7.60),
        target=(0.0, 1.15, -10.0),
        aperture=0.0,
        name="hero_camera",
    )

    tracks = list(rail_tracks) + list(explosion_tracks)

    # 0.0-4.5s: Charge straight down bridge toward camera
    # 4.5-6.5s: Hit buckled S-curve & tilt sharply sideways off the bridge edge!
    # 6.5-8.2s: Tumble further into the expanding fiery explosion
    tracks.append(sdk.KeyframeTrack(
        "train_root", "position",
        [0.0, 1.5, 3.0, 4.5, 5.1, 5.8, 6.5, 7.4, 8.2],
        [
            (0.0, 0.0, -24.0),
            (0.0, 0.0, -16.5),
            (0.0, 0.0, -8.8),
            (0.0, 0.0, -1.5),
            (0.42, 0.08, -0.4),
            (1.18, -0.45, 0.45),
            (1.95, -1.65, 1.05),
            (2.55, -3.10, 1.55),
            (2.95, -4.40, 1.85),
        ],
        easing="ease_in_out",
    ))
    tracks.append(sdk.KeyframeTrack(
        "train_root", "rotation",
        [0.0, 4.5, 5.0, 5.7, 6.5, 8.2],
        [
            (0.0, 0.0, 0.0),
            (0.0, 0.0, 0.0),
            (0.06, -0.18, -0.22),
            (0.18, -0.34, -0.68),
            (0.32, -0.42, -1.18),
            (0.48, -0.52, -1.52),
        ],
        easing="ease_in_out",
    ))

    # Fast spinning locomotive wheels
    for wheel in train_info["wheels"]:
        tracks.append(sdk.KeyframeTrack(
            wheel.name, "rotation", [0.0, 4.5, 6.5, 8.2],
            [(0.0, 0.0, math.pi / 2.0), (-26.0, 0.0, math.pi / 2.0),
             (-30.0, 0.0, math.pi / 2.0), (-31.0, 0.0, math.pi / 2.0)],
            easing="linear",
        ))

    # Billowing dark smoke plume animation
    all_puffs = [
        ("smoke_puff_1", (0.02, 2.98, 0.53), 0.25),
        ("smoke_puff_2", (0.10, 3.30, 0.45), 0.35),
        ("smoke_puff_3", (-0.06, 3.65, 0.35), 0.45),
        ("smoke_plume_4", (0.08, 4.05, 0.18), 0.58),
        ("smoke_plume_5", (-0.10, 4.55, -0.05), 0.72),
        ("smoke_plume_6", (0.14, 5.15, -0.35), 0.88),
        ("smoke_plume_7", (-0.06, 5.80, -0.68), 1.05),
    ]
    for name, (px, py, pz), rise in all_puffs:
        tracks.append(sdk.KeyframeTrack(
            name, "position", [0.0, 4.5, 8.2],
            [
                (px, py, pz),
                (px + 0.08, py + rise * 0.65, pz - 0.35),
                (px - 0.12, py + rise, pz - 0.75),
            ],
            easing="ease_in_out",
        ))

    # Camera pulls back slightly and shakes on derailment & explosion
    cam_times = [0.0, 2.2, 4.5, 4.75, 5.05, 6.45, 6.65, 6.95, 7.5, 8.2]
    cam_positions = [
        (0.15, 1.55, 7.60),
        (0.22, 1.72, 7.90),
        (0.85, 2.15, 8.40),
        (1.05, 2.02, 8.25),
        (1.22, 2.28, 8.55),
        (1.65, 2.40, 8.85),
        (1.42, 2.12, 8.65),
        (1.88, 2.55, 9.25),
        (1.80, 2.48, 9.65),
        (1.75, 2.45, 9.85),
    ]
    cam_targets = [
        (0.0, 1.15, -10.0),
        (0.0, 1.05, -6.5),
        (0.25, 0.90, -1.8),
        (0.35, 0.85, -1.2),
        (0.55, 0.85, -0.8),
        (1.10, 0.85, 0.4),
        (1.25, 0.95, 0.6),
        (1.30, 1.05, 0.6),
        (1.30, 1.10, 0.6),
        (1.30, 1.10, 0.6),
    ]
    tracks.append(sdk.KeyframeTrack(
        "hero_camera", "camera_pos", cam_times, cam_positions, easing="linear",
    ))
    tracks.append(sdk.KeyframeTrack(
        "hero_camera", "camera_target", cam_times, cam_targets, easing="linear",
    ))

    clip = sdk.AnimationClip(name="act8_buckle_explosion_clip", tracks=tracks, duration=duration)
    render_cfg = {
        "width": 360,
        "height": 640,
        "fps": fps,
        "frames": frames,
        "spp": 8,
        "bounces": 3,
        "denoise": True,
        "exposure": 1.25,
    }
    return export_and_validate(
        OUT_DIR / "act8_buckle_explosion.json",
        scene,
        camera,
        [sun_light, horizon_rim],
        [clip],
        render_cfg,
    )


def main() -> int:
    build_act7()
    build_act8()
    return 0


if __name__ == "__main__":
    sys.exit(main())
