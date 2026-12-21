#!/usr/bin/env python3
"""Build and validate the four canonical Scene IR v1 showcase scenes.

Each scene is a self-contained JSON document describing a Cycles-style
physically based path-traced still or animation. Field names, geometry
parameter sets, color formats, texture names, easing names, and animation
properties follow the AnimeRattle Scene IR v1 contract enforced by
``cli/animerattle_sdk.py::validate_scene_ir``.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

SCENES_DIR = Path(__file__).resolve().parent

SCENE_NAMES = (
    "pbr_materials.json",
    "studio_cornell.json",
    "hierarchical_rig.json",
    "foodtech_hero.json",
)

RENDER_KEYS = ("width", "height", "fps", "frames", "spp", "bounces", "denoise", "exposure")
CAMERA_KEYS = ("type", "fov", "position", "target", "aperture", "focus_dist")
ENV_KEYS = ("sky_top", "sky_bottom")
LIGHT_KEYS = ("type", "position", "target", "color", "intensity", "width", "height", "radius")
MATERIAL_KEYS = (
    "name", "color", "roughness", "metalness", "emissive", "transmission",
    "ior", "clearcoat", "attenuation", "texture", "bump",
)
OBJECT_KEYS = ("name", "parent", "geometry", "material", "position", "rotation", "scale")
ANIM_KEYS = ("target", "property", "easing", "times", "values")

LIGHT_TYPES = {"rect_area", "directional", "point", "spot"}
TEXTURE_TYPES = {"none", "checker", "marble", "wood", "noise"}
EASINGS = {"linear", "ease_in_out", "spring", "catmull_rom"}
ANIM_PROPERTIES = {"position", "rotation", "scale", "camera_pos", "camera_target", "focus_dist"}

GEOMETRY_PARAMS = {
    "sphere": ("radius", "width_segments", "height_segments"),
    "box": ("width", "height", "depth"),
    "torus": ("radius", "tube", "radial_segments", "tubular_segments"),
    "plane": ("width", "height", "width_segments", "height_segments"),
    "cylinder": ("radius_top", "radius_bottom", "height", "radial_segments"),
    "cone": ("radius", "height", "radial_segments"),
    "capsule": ("radius", "length", "cap_segments", "radial_segments"),
    "icosahedron": ("radius", "detail"),
}
SEGMENT_PARAMS = {
    "width_segments", "height_segments", "radial_segments",
    "tubular_segments", "cap_segments",
}


def r(value: float, digits: int = 6) -> float:
    """Round a float and normalize negative zero so JSON stays deterministic."""
    out = round(float(value), digits)
    return 0.0 if out == 0 else out


def v3(x: float, y: float, z: float) -> list[float]:
    return [r(x), r(y), r(z)]


def col(hex_color: str) -> list[float]:
    """Convert an sRGB hex color to normalized [r, g, b] components."""
    h = hex_color.lstrip("#")
    return [r(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)]


def material(
    name: str,
    color: str,
    *,
    roughness: float = 0.5,
    metalness: float = 0.0,
    emissive: str = "#000000",
    transmission: float = 0.0,
    ior: float = 1.45,
    clearcoat: float = 0.0,
    attenuation=(1.0, 1.0, 1.0),
    texture: str = "none",
    bump: float = 0.0,
) -> dict:
    return {
        "name": name,
        "color": col(color),
        "roughness": r(roughness),
        "metalness": r(metalness),
        "emissive": col(emissive),
        "transmission": r(transmission),
        "ior": r(ior),
        "clearcoat": r(clearcoat),
        "attenuation": v3(*attenuation),
        "texture": texture,
        "bump": r(bump),
    }


def light(
    type_: str,
    position,
    target,
    color: str,
    intensity: float,
    *,
    width: float = 0.0,
    height: float = 0.0,
    radius: float = 0.0,
) -> dict:
    return {
        "type": type_,
        "position": v3(*position),
        "target": v3(*target),
        "color": col(color),
        "intensity": r(intensity),
        "width": r(width),
        "height": r(height),
        "radius": r(radius),
    }


def sphere_geo(radius: float, width_segments: int = 48, height_segments: int = 32) -> dict:
    return {
        "type": "sphere",
        "radius": r(radius),
        "width_segments": width_segments,
        "height_segments": height_segments,
    }


def box_geo(size) -> dict:
    width, height, depth = size
    return {"type": "box", "width": r(width), "height": r(height), "depth": r(depth)}


def torus_geo(radius: float, tube: float, radial_segments: int = 96,
              tubular_segments: int = 48) -> dict:
    return {
        "type": "torus",
        "radius": r(radius),
        "tube": r(tube),
        "radial_segments": radial_segments,
        "tubular_segments": tubular_segments,
    }


def obj(
    name: str,
    geometry: dict,
    material_name: str,
    position,
    *,
    rotation=(0.0, 0.0, 0.0),
    scale=(1.0, 1.0, 1.0),
    parent: str | None = None,
) -> dict:
    return {
        "name": name,
        "parent": parent,
        "geometry": geometry,
        "material": material_name,
        "position": v3(*position),
        "rotation": v3(*rotation),
        "scale": v3(*scale),
    }


def anim(target: str, property_: str, easing: str, times, values) -> dict:
    return {
        "target": target,
        "property": property_,
        "easing": easing,
        "times": [r(t) for t in times],
        "values": values,
    }


def camera(type_: str, fov: float, position, target, aperture: float, focus_dist: float) -> dict:
    return {
        "type": type_,
        "fov": r(fov),
        "position": v3(*position),
        "target": v3(*target),
        "aperture": r(aperture),
        "focus_dist": r(focus_dist),
    }


def render(width: int, height: int, fps: int, frames: int, spp: int, denoise: bool,
           exposure: float, bounces: int = 8) -> dict:
    return {
        "width": width,
        "height": height,
        "fps": fps,
        "frames": frames,
        "spp": spp,
        "bounces": bounces,
        "denoise": denoise,
        "exposure": r(exposure),
    }


# ---------------------------------------------------------------------------
# Scene 1 -- PBR material showcase
# ---------------------------------------------------------------------------

def build_pbr_materials() -> dict:
    materials = [
        material("studio_floor", "#d6cfc4", roughness=0.42, metalness=0.08,
                 ior=1.45, clearcoat=0.35),
        material("studio_backdrop", "#39424f", roughness=0.72, metalness=0.0,
                 ior=1.45),
        material("mirror_chrome", "#eef2f6", roughness=0.05, metalness=1.0,
                 ior=1.5, clearcoat=0.0),
        material("brushed_gold", "#f3c56b", roughness=0.25, metalness=1.0,
                 ior=1.5, clearcoat=0.15, texture="noise", bump=0.09),
        material("emerald_glass", "#e8fff4", roughness=0.04, metalness=0.0,
                 transmission=0.95, ior=1.52, clearcoat=0.4,
                 attenuation=(0.3, 0.95, 0.6)),
        material("terracotta_ceramic", "#c96b4a", roughness=0.75, metalness=0.0,
                 ior=1.5, clearcoat=0.05, texture="marble", bump=0.12),
        material("amber_emissive", "#ffb347", roughness=0.22, metalness=0.0,
                 emissive="#ff8c1a", ior=1.5, clearcoat=0.5),
    ]

    objects = [
        obj("studio_floor", box_geo((26.0, 0.2, 22.0)), "studio_floor",
            (0.0, -0.1, -2.0)),
        obj("studio_backdrop", box_geo((26.0, 10.0, 0.2)), "studio_backdrop",
            (0.0, 5.0, -6.2)),
        obj("mirror_chrome_sphere", sphere_geo(0.56, 64, 48), "mirror_chrome",
            (-2.25, 0.56, 0.35)),
        obj("brushed_gold_torus", torus_geo(0.46, 0.16), "brushed_gold",
            (-1.12, 0.9, 0.05), rotation=(0.55, 0.75, 0.25)),
        obj("emerald_glass_sphere", sphere_geo(0.64, 64, 48), "emerald_glass",
            (0.05, 0.64, 0.45)),
        obj("terracotta_ceramic_sphere", sphere_geo(0.52, 64, 48), "terracotta_ceramic",
            (1.23, 0.52, 0.1)),
        obj("amber_emissive_core", sphere_geo(0.36, 48, 36), "amber_emissive",
            (2.35, 0.36, 0.45)),
    ]

    lights = [
        light("rect_area", (-3.0, 4.0, 3.6), (0.0, 0.7, 0.0), "#ffd7b0", 16.0,
              width=2.8, height=2.0, radius=0.18),
        light("rect_area", (3.2, 3.0, -3.4), (0.0, 0.9, 0.0), "#8ec5ff", 12.0,
              width=2.2, height=3.0, radius=0.15),
    ]

    return {
        "version": 1,
        "render": render(640, 400, 30, 1, 48, True, 1.0, bounces=8),
        "camera": camera("perspective", 36.0, (0.0, 1.62, 6.3), (0.0, 0.78, 0.0),
                         0.0, 6.4),
        "environment": {"sky_top": col("#121722"), "sky_bottom": col("#332a22")},
        "lights": lights,
        "materials": materials,
        "objects": objects,
        "animations": [],
    }


# ---------------------------------------------------------------------------
# Scene 2 -- Studio Cornell box
# ---------------------------------------------------------------------------

def build_studio_cornell() -> dict:
    materials = [
        material("cornell_white", "#ece7dd", roughness=0.82, metalness=0.0, ior=1.5),
        material("cornell_red", "#c0271f", roughness=0.78, metalness=0.0, ior=1.5),
        material("cornell_green", "#1f9c4a", roughness=0.78, metalness=0.0, ior=1.5),
        material("mirror_chrome", "#eef2f6", roughness=0.02, metalness=1.0, ior=1.5),
        material("clear_glass", "#e6f7ff", roughness=0.03, metalness=0.0,
                 transmission=0.96, ior=1.5, clearcoat=0.3,
                 attenuation=(0.78, 0.93, 0.9)),
        material("brushed_gold", "#f0c169", roughness=0.25, metalness=1.0,
                 ior=1.5, clearcoat=0.1, texture="noise", bump=0.08),
    ]

    objects = [
        obj("cornell_floor", box_geo((5.2, 0.2, 5.2)), "cornell_white", (0.0, -0.1, 0.0)),
        obj("cornell_ceiling", box_geo((5.2, 0.2, 5.2)), "cornell_white", (0.0, 4.1, 0.0)),
        obj("cornell_back_wall", box_geo((5.2, 4.2, 0.2)), "cornell_white", (0.0, 2.0, -2.6)),
        obj("cornell_left_wall", box_geo((0.2, 4.2, 5.0)), "cornell_red", (-2.6, 2.0, 0.0)),
        obj("cornell_right_wall", box_geo((0.2, 4.2, 5.0)), "cornell_green", (2.6, 2.0, 0.0)),
        obj("mirror_sphere", sphere_geo(0.8, 64, 48), "mirror_chrome",
            (-1.25, 0.8, 0.25)),
        obj("glass_torus", torus_geo(0.58, 0.2), "clear_glass",
            (0.15, 0.22, 1.05), rotation=(1.5708, 0.0, 0.0)),
        obj("gold_box", box_geo((1.15, 1.15, 1.15)), "brushed_gold",
            (1.15, 0.575, -0.25), rotation=(0.0, 0.42, 0.0)),
    ]

    lights = [
        light("rect_area", (0.0, 3.92, 0.15), (0.0, 0.0, 0.0), "#fff1db", 42.0,
              width=2.4, height=2.4, radius=0.18),
    ]

    return {
        "version": 1,
        "render": render(512, 512, 30, 1, 48, True, 1.0, bounces=8),
        "camera": camera("perspective", 34.0, (0.0, 2.05, 8.4), (0.0, 1.85, 0.0),
                         0.0, 8.4),
        "environment": {"sky_top": col("#0a0b10"), "sky_bottom": col("#050507")},
        "lights": lights,
        "materials": materials,
        "objects": objects,
        "animations": [],
    }


# ---------------------------------------------------------------------------
# Scene 3 -- Hierarchical kinetic rig
# ---------------------------------------------------------------------------

def build_hierarchical_rig() -> dict:
    materials = [
        material("stage_obsidian", "#1b1f2b", roughness=0.32, metalness=0.25,
                 ior=1.5, clearcoat=0.6, texture="marble", bump=0.05),
        material("carbon_black", "#14161f", roughness=0.4, metalness=0.35,
                 ior=1.5, clearcoat=0.25),
        material("titanium_arm", "#8f9bb3", roughness=0.28, metalness=0.9,
                 ior=1.5, clearcoat=0.15, texture="noise", bump=0.07),
        material("gold_ring", "#f2c46d", roughness=0.2, metalness=1.0,
                 ior=1.5, clearcoat=0.1, texture="noise", bump=0.06),
        material("amber_glow", "#ffc266", roughness=0.2, metalness=0.0,
                 emissive="#ff9a2b", ior=1.5, clearcoat=0.4),
        material("cyan_glow", "#8be6ff", roughness=0.2, metalness=0.0,
                 emissive="#35c8ff", ior=1.5, clearcoat=0.4),
        material("violet_glow", "#c8a8ff", roughness=0.25, metalness=0.0,
                 emissive="#8a64ff", ior=1.5, clearcoat=0.4),
    ]

    objects = [
        obj("stage_floor", box_geo((18.0, 0.2, 18.0)), "stage_obsidian", (0.0, -0.1, 0.0)),
        obj("stage_ring", torus_geo(1.75, 0.05), "cyan_glow",
            (0.0, 0.06, 0.0), rotation=(1.5708, 0.0, 0.0)),
        obj("kinetic_base", box_geo((2.4, 0.22, 2.4)), "carbon_black",
            (0.0, 0.11, 0.0)),
        obj("hub_joint", sphere_geo(0.26, 48, 32), "titanium_arm",
            (0.0, 0.24, 0.0), parent="kinetic_base"),
        obj("tilted_arm", box_geo((0.2, 2.1, 0.2)), "titanium_arm",
            (0.0, 1.25, 0.0), rotation=(0.34, 0.0, 0.28), parent="kinetic_base"),
        obj("spinning_torus", torus_geo(0.9, 0.17), "gold_ring",
            (0.0, 1.15, 0.0), rotation=(1.2, 0.0, 0.0), parent="tilted_arm"),
        obj("reactor_core", sphere_geo(0.26, 48, 32), "amber_glow",
            (0.0, 1.15, 0.0), parent="tilted_arm"),
        obj("satellite_amber", sphere_geo(0.19, 40, 28), "amber_glow",
            (0.9, 0.0, 0.0), parent="spinning_torus"),
        obj("satellite_cyan", sphere_geo(0.16, 36, 24), "cyan_glow",
            (-0.45, 0.7794, 0.0), parent="spinning_torus"),
        obj("satellite_violet", sphere_geo(0.14, 36, 24), "violet_glow",
            (-0.45, -0.7794, 0.0), parent="spinning_torus"),
    ]

    lights = [
        light("rect_area", (-4.0, 5.0, 3.5), (0.0, 1.4, 0.0), "#ffd5a8", 18.0,
              width=2.6, height=2.6, radius=0.2),
        light("rect_area", (4.2, 3.6, -3.8), (0.0, 1.5, 0.0), "#84bfff", 14.0,
              width=2.2, height=3.2, radius=0.18),
    ]

    duration = 2.0
    spin_times = [0.0, 0.5, 1.0, 1.5, 2.0]
    spin_values = [v3(0.0, 2.0 * math.pi * i / 4.0, 0.0) for i in range(5)]
    torus_values = [v3(1.2, 4.0 * math.pi * i / 4.0, 0.0) for i in range(5)]

    arm_times = [0.0, 0.5, 1.0, 1.5, 2.0]
    arm_values = [
        v3(0.34, 0.0, 0.28),
        v3(0.38, 0.0, 0.30),
        v3(0.34, 0.0, 0.28),
        v3(0.30, 0.0, 0.26),
        v3(0.34, 0.0, 0.28),
    ]

    pulse_times = [0.0, 1.0, 2.0]
    pulse_values = [v3(1.0, 1.0, 1.0), v3(1.14, 1.14, 1.14), v3(1.0, 1.0, 1.0)]

    # Full 360-degree orbiting camera track in 8 linear segments.
    orbit_radius = 6.4
    orbit_samples = 8
    cam_times: list[float] = []
    cam_positions: list[list[float]] = []
    for i in range(orbit_samples + 1):
        t = duration * i / orbit_samples
        a = 2.0 * math.pi * i / orbit_samples
        cam_times.append(t)
        cam_positions.append(v3(
            orbit_radius * math.sin(a),
            2.4 + 0.25 * math.sin(2.0 * a),
            orbit_radius * math.cos(a),
        ))

    animations = [
        anim("kinetic_base", "rotation", "linear", spin_times, spin_values),
        anim("tilted_arm", "rotation", "ease_in_out", arm_times, arm_values),
        anim("spinning_torus", "rotation", "linear", spin_times, torus_values),
        anim("reactor_core", "scale", "ease_in_out", pulse_times, pulse_values),
        anim("satellite_amber", "scale", "ease_in_out",
             [0.0, 0.5, 1.0, 1.5, 2.0],
             [v3(1, 1, 1), v3(1.18, 1.18, 1.18), v3(1, 1, 1),
              v3(0.9, 0.9, 0.9), v3(1, 1, 1)]),
        anim("satellite_cyan", "scale", "ease_in_out",
             [0.0, 0.5, 1.0, 1.5, 2.0],
             [v3(1.1, 1.1, 1.1), v3(0.92, 0.92, 0.92), v3(1.08, 1.08, 1.08),
              v3(1.16, 1.16, 1.16), v3(1.1, 1.1, 1.1)]),
        anim("camera", "camera_pos", "linear", cam_times, cam_positions),
    ]

    return {
        "version": 1,
        "render": render(540, 540, 30, 60, 24, True, 1.08, bounces=6),
        "camera": camera("perspective", 40.0, (0.0, 2.4, 6.4), (0.0, 1.5, 0.0),
                         0.03, 6.46),
        "environment": {"sky_top": col("#0b1020"), "sky_bottom": col("#1c1424")},
        "lights": lights,
        "materials": materials,
        "objects": objects,
        "animations": animations,
    }


# ---------------------------------------------------------------------------
# Scene 4 -- Food-tech hero (vertical 9:16)
# ---------------------------------------------------------------------------

def _orbit_rise_track(phase: float, orbit_radius: float, y_start: float, y_end: float,
                      duration: float = 2.0, samples: int = 8,
                      shrink: float = 0.12) -> list[list[float]]:
    values: list[list[float]] = []
    for i in range(samples + 1):
        progress = i / samples
        a = phase + 2.0 * math.pi * progress
        rad = orbit_radius * (1.0 - shrink * progress)
        y = y_start + (y_end - y_start) * (0.5 - 0.5 * math.cos(math.pi * progress))
        values.append(v3(rad * math.cos(a), y, rad * math.sin(a)))
    return values


def build_foodtech_hero() -> dict:
    materials = [
        material("warm_marble", "#eadbc8", roughness=0.28, metalness=0.0,
                 ior=1.55, clearcoat=0.45, texture="marble", bump=0.04),
        material("kitchen_backdrop", "#3b2f26", roughness=0.8, metalness=0.0,
                 ior=1.45, texture="noise", bump=0.05),
        material("glass_bowl", "#f2fbff", roughness=0.03, metalness=0.0,
                 transmission=0.96, ior=1.5, clearcoat=0.7,
                 attenuation=(0.82, 0.92, 0.97)),
        material("golden_crystal", "#ffd27a", roughness=0.12, metalness=0.15,
                 emissive="#ff9a22", transmission=0.45, ior=1.62,
                 clearcoat=0.85, attenuation=(1.0, 0.68, 0.24),
                 texture="noise", bump=0.06),
        material("honey_crystal", "#ffe6a8", roughness=0.1, metalness=0.1,
                 emissive="#ffc04d", transmission=0.55, ior=1.66,
                 clearcoat=0.9, attenuation=(1.0, 0.78, 0.34),
                 texture="noise", bump=0.06),
    ]

    objects = [
        obj("kitchen_wall", box_geo((9.0, 9.0, 0.2)), "kitchen_backdrop",
            (0.0, 4.0, -3.2)),
        obj("marble_counter", box_geo((9.0, 0.5, 6.0)), "warm_marble",
            (0.0, -0.25, 0.2)),
        obj("glass_bowl", sphere_geo(1.05, 64, 40), "glass_bowl",
            (0.0, 0.58, 0.0), scale=(1.0, 0.55, 1.0)),
        obj("bowl_rim", torus_geo(1.05, 0.04), "glass_bowl",
            (0.0, 0.58, 0.0), rotation=(1.5708, 0.0, 0.0)),
    ]

    crystal_specs = [
        ("crystal_01", 0.13, "golden_crystal", 0.0, 0.46, 0.36, 0.96),
        ("crystal_02", 0.10, "honey_crystal", 0.9, 0.62, 0.30, 0.82),
        ("crystal_03", 0.11, "golden_crystal", 1.8, 0.38, 0.42, 1.02),
        ("crystal_04", 0.085, "honey_crystal", 2.7, 0.55, 0.34, 0.88),
        ("crystal_05", 0.12, "golden_crystal", 3.6, 0.28, 0.38, 0.92),
        ("crystal_06", 0.075, "honey_crystal", 4.5, 0.50, 0.44, 1.05),
        ("crystal_07", 0.09, "golden_crystal", 5.3, 0.34, 0.32, 0.78),
    ]

    duration = 2.0
    key_times = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
    animations = []

    for name, rad, mat_name, phase, orbit_radius, y0, y1 in crystal_specs:
        values = _orbit_rise_track(phase, orbit_radius, y0, y1, duration, samples=8)
        objects.append(obj(name, sphere_geo(rad, 36, 24), mat_name, values[0]))
        animations.append(anim(name, "position", "ease_in_out", key_times, values))

    # Gentle breathing scale on the three hero crystals.
    pulse_specs = [
        ("crystal_01", 1.0, 1.16, 1.0, 0.94, 1.0),
        ("crystal_03", 1.08, 0.92, 1.1, 1.16, 1.08),
        ("crystal_05", 1.0, 1.12, 0.94, 1.08, 1.0),
    ]
    for name, *scales in pulse_specs:
        animations.append(anim(
            name, "scale", "ease_in_out", [0.0, 0.5, 1.0, 1.5, 2.0],
            [v3(s, s, s) for s in scales],
        ))

    lights = [
        light("rect_area", (-2.6, 3.6, 3.0), (0.0, 0.85, 0.0), "#ffd9b0", 16.0,
              width=2.2, height=2.8, radius=0.2),
        light("rect_area", (2.4, 2.9, -2.6), (0.0, 0.95, 0.0), "#a9d6ff", 11.0,
              width=1.8, height=2.6, radius=0.16),
        light("point", (0.0, 0.72, 0.0), (0.0, 0.72, 0.0), "#ffb347", 1.6,
              radius=0.35),
    ]

    # Thin-lens rack focus drifting between bowl front, crystals, and rim.
    rack_times = [0.0, 0.5, 1.0, 1.5, 2.0]
    rack_values = [4.55, 5.35, 6.05, 5.15, 4.85]
    animations.append(anim("camera", "focus_dist", "ease_in_out",
                           rack_times, rack_values))

    return {
        "version": 1,
        "render": render(540, 960, 30, 60, 24, True, 1.05, bounces=6),
        "camera": camera("perspective", 42.0, (0.0, 1.7, 5.4), (0.0, 0.85, 0.0),
                         0.06, 4.55),
        "environment": {"sky_top": col("#1a1410"), "sky_bottom": col("#2b2016")},
        "lights": lights,
        "materials": materials,
        "objects": objects,
        "animations": animations,
    }


# ---------------------------------------------------------------------------
# Scene IR v1 validation (mirrors cli/animerattle_sdk.py::validate_scene_ir)
# ---------------------------------------------------------------------------

def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _is_vec3(x) -> bool:
    return isinstance(x, list) and len(x) == 3 and all(_is_num(c) for c in x)


def _is_color(x, *, allow_hdr: bool = False) -> bool:
    if not _is_vec3(x):
        return False
    if any(c < 0 for c in x):
        return False
    return allow_hdr or all(c <= 1.0 + 1e-9 for c in x)


def validate_scene(scene: dict, label: str = "scene") -> list[str]:
    """Return a list of human-readable violations of Scene IR v1 (empty if valid)."""
    errors: list[str] = []

    def err(msg: str) -> None:
        errors.append(f"{label}: {msg}")

    if not isinstance(scene, dict):
        return [f"{label}: scene root must be a JSON object"]

    expected_top = {"version", "render", "camera", "environment", "lights",
                    "materials", "objects", "animations"}
    missing = expected_top - scene.keys()
    extra = scene.keys() - expected_top
    if missing:
        err(f"missing top-level fields: {sorted(missing)}")
    if extra:
        err(f"unexpected top-level fields: {sorted(extra)}")
    if not isinstance(scene.get("version"), int) or isinstance(scene.get("version"), bool) \
            or scene.get("version") != 1:
        err("version must be the integer 1")

    # render ---------------------------------------------------------------
    render_obj = scene.get("render")
    duration = 1.0
    if not isinstance(render_obj, dict):
        err("render must be an object")
    else:
        if set(render_obj.keys()) != set(RENDER_KEYS):
            err(f"render keys must be exactly {list(RENDER_KEYS)}")
        for key in ("width", "height", "fps", "frames", "spp"):
            val = render_obj.get(key)
            if not isinstance(val, int) or isinstance(val, bool) or val <= 0:
                err(f"render.{key} must be a positive integer")
        bounces = render_obj.get("bounces")
        if not isinstance(bounces, int) or isinstance(bounces, bool) or bounces < 0:
            err("render.bounces must be an integer >= 0")
        if not isinstance(render_obj.get("denoise"), bool):
            err("render.denoise must be a boolean")
        exp = render_obj.get("exposure")
        if not _is_num(exp) or exp < 0:
            err("render.exposure must be a non-negative number")
        fps = render_obj.get("fps")
        frames = render_obj.get("frames")
        if isinstance(fps, int) and isinstance(frames, int) and fps > 0 and frames > 0:
            duration = frames / fps

    # camera ---------------------------------------------------------------
    cam = scene.get("camera")
    if not isinstance(cam, dict):
        err("camera must be an object")
    else:
        if set(cam.keys()) != set(CAMERA_KEYS):
            err(f"camera keys must be exactly {list(CAMERA_KEYS)}")
        if cam.get("type") not in {"perspective", "ortho"}:
            err("camera.type must be 'perspective' or 'ortho'")
        fov = cam.get("fov")
        if not _is_num(fov) or not (0 < fov <= 180):
            err("camera.fov must be within (0, 180]")
        if not _is_vec3(cam.get("position")):
            err("camera.position must be a vec3")
        if not _is_vec3(cam.get("target")):
            err("camera.target must be a vec3")
        aperture = cam.get("aperture")
        if not _is_num(aperture) or aperture < 0:
            err("camera.aperture must be >= 0")
        focus = cam.get("focus_dist")
        if not _is_num(focus) or focus < 0:
            err("camera.focus_dist must be >= 0")

    # environment ----------------------------------------------------------
    env = scene.get("environment")
    if not isinstance(env, dict):
        err("environment must be an object")
    else:
        if set(env.keys()) != set(ENV_KEYS):
            err(f"environment keys must be exactly {list(ENV_KEYS)}")
        for key in ENV_KEYS:
            if not _is_color(env.get(key)):
                err(f"environment.{key} must be an RGB vec3 in [0, 1]")

    # lights ---------------------------------------------------------------
    lights = scene.get("lights")
    if not isinstance(lights, list):
        err("lights must be a list")
    else:
        for i, lt in enumerate(lights):
            if not isinstance(lt, dict):
                err(f"lights[{i}] must be an object")
                continue
            if set(lt.keys()) != set(LIGHT_KEYS):
                err(f"lights[{i}] keys must be exactly {list(LIGHT_KEYS)}")
            ltype = lt.get("type")
            if ltype not in LIGHT_TYPES:
                err(f"lights[{i}].type must be one of {sorted(LIGHT_TYPES)}")
            if not _is_vec3(lt.get("position")):
                err(f"lights[{i}].position must be a vec3")
            if not _is_vec3(lt.get("target")):
                err(f"lights[{i}].target must be a vec3")
            if not _is_color(lt.get("color")):
                err(f"lights[{i}].color must be an RGB vec3 in [0, 1]")
            for key in ("intensity", "width", "height", "radius"):
                val = lt.get(key)
                if not _is_num(val) or val < 0:
                    err(f"lights[{i}].{key} must be a non-negative number")
            if ltype == "rect_area":
                if not _is_num(lt.get("width")) or lt["width"] <= 0:
                    err(f"lights[{i}].width must be > 0 for rect_area")
                if not _is_num(lt.get("height")) or lt["height"] <= 0:
                    err(f"lights[{i}].height must be > 0 for rect_area")

    # materials ------------------------------------------------------------
    materials = scene.get("materials")
    material_names: set[str] = set()
    if not isinstance(materials, list):
        err("materials must be a list")
    else:
        for i, mat in enumerate(materials):
            if not isinstance(mat, dict):
                err(f"materials[{i}] must be an object")
                continue
            if set(mat.keys()) != set(MATERIAL_KEYS):
                err(f"materials[{i}] keys must be exactly {list(MATERIAL_KEYS)}")
            name = mat.get("name")
            if not isinstance(name, str) or not name.strip():
                err(f"materials[{i}].name must be a non-empty string")
            elif name in material_names:
                err(f"duplicate material name '{name}'")
            else:
                material_names.add(name)
            if not _is_color(mat.get("color")):
                err(f"materials[{i}].color must be an RGB vec3 in [0, 1]")
            if not _is_color(mat.get("emissive"), allow_hdr=True):
                err(f"materials[{i}].emissive must be a non-negative RGB vec3")
            for key in ("roughness", "metalness", "transmission", "clearcoat"):
                val = mat.get(key)
                if not _is_num(val) or not (0.0 <= val <= 1.0):
                    err(f"materials[{i}].{key} must be within [0, 1]")
            ior = mat.get("ior")
            if not _is_num(ior) or ior < 1.0:
                err(f"materials[{i}].ior must be >= 1")
            if not _is_color(mat.get("attenuation")):
                err(f"materials[{i}].attenuation must be an RGB vec3 in [0, 1]")
            if mat.get("texture") not in TEXTURE_TYPES:
                err(f"materials[{i}].texture must be one of {sorted(TEXTURE_TYPES)}")
            bump = mat.get("bump")
            if not _is_num(bump) or bump < 0:
                err(f"materials[{i}].bump must be a non-negative number")

    # objects --------------------------------------------------------------
    objects = scene.get("objects")
    object_names: set[str] = set()
    object_map: dict[str, dict] = {}
    if not isinstance(objects, list):
        err("objects must be a list")
    else:
        for i, o in enumerate(objects):
            if not isinstance(o, dict):
                err(f"objects[{i}] must be an object")
                continue
            if set(o.keys()) != set(OBJECT_KEYS):
                err(f"objects[{i}] keys must be exactly {list(OBJECT_KEYS)}")
            name = o.get("name")
            if not isinstance(name, str) or not name.strip():
                err(f"objects[{i}].name must be a non-empty string")
                continue
            if name in object_names:
                err(f"duplicate object name '{name}'")
                continue
            object_names.add(name)
            object_map[name] = o

            geom = o.get("geometry")
            mat_name = o.get("material")
            if mat_name is not None and not isinstance(mat_name, str):
                err(f"object '{name}'.material must be a string or null")
            if geom is None:
                if mat_name is not None:
                    err(f"object '{name}' has null geometry but a material")
            elif not isinstance(geom, dict):
                err(f"object '{name}'.geometry must be an object or null")
            else:
                gtype = geom.get("type")
                if gtype not in GEOMETRY_PARAMS:
                    err(f"object '{name}'.geometry.type '{gtype}' is not supported")
                else:
                    expected = ("type",) + GEOMETRY_PARAMS[gtype]
                    if set(geom.keys()) != set(expected):
                        err(f"object '{name}'.geometry keys must be exactly {list(expected)}")
                    for pname in GEOMETRY_PARAMS[gtype]:
                        pval = geom.get(pname)
                        if pname == "detail":
                            if not isinstance(pval, int) or isinstance(pval, bool) or pval < 0:
                                err(f"object '{name}'.geometry.detail must be int >= 0")
                        elif pname in SEGMENT_PARAMS:
                            if not isinstance(pval, int) or isinstance(pval, bool) or pval < 1:
                                err(f"object '{name}'.geometry.{pname} must be int >= 1")
                        elif pname == "length":
                            if not _is_num(pval) or pval < 0:
                                err(f"object '{name}'.geometry.length must be >= 0")
                        elif pname in ("radius_top", "radius_bottom"):
                            if not _is_num(pval) or pval < 0:
                                err(f"object '{name}'.geometry.{pname} must be >= 0")
                        else:
                            if not _is_num(pval) or pval <= 0:
                                err(f"object '{name}'.geometry.{pname} must be > 0")
            for key in ("position", "rotation", "scale"):
                if not _is_vec3(o.get(key)):
                    err(f"object '{name}'.{key} must be a vec3")
            parent = o.get("parent")
            if parent is not None and (not isinstance(parent, str) or not parent):
                err(f"object '{name}'.parent must be a non-empty string or null")

        for o in objects:
            if not isinstance(o, dict):
                continue
            name = o.get("name")
            if not isinstance(name, str) or name not in object_map:
                continue
            parent = o.get("parent")
            if isinstance(parent, str):
                if parent == name:
                    err(f"object '{name}' cannot be its own parent")
                elif parent not in object_names:
                    err(f"object '{name}' has unknown parent '{parent}'")
            mat_name = o.get("material")
            if isinstance(mat_name, str) and mat_name not in material_names:
                err(f"object '{name}' references unknown material '{mat_name}'")

        for name in object_names:
            seen: set[str] = set()
            cur: str | None = name
            while isinstance(cur, str) and cur in object_map:
                if cur in seen:
                    err(f"parent cycle involving object '{name}'")
                    break
                seen.add(cur)
                parent = object_map[cur].get("parent")
                cur = parent if isinstance(parent, str) else None

    # animations -----------------------------------------------------------
    animations = scene.get("animations")
    if not isinstance(animations, list):
        err("animations must be a list")
    else:
        for i, an in enumerate(animations):
            if not isinstance(an, dict):
                err(f"animations[{i}] must be an object")
                continue
            if set(an.keys()) != set(ANIM_KEYS):
                err(f"animations[{i}] keys must be exactly {list(ANIM_KEYS)}")
            target = an.get("target")
            if not isinstance(target, str) or not target.strip():
                err(f"animations[{i}].target must be a non-empty string")
            prop = an.get("property")
            if prop not in ANIM_PROPERTIES:
                err(f"animations[{i}].property '{prop}' is not supported")
            if prop in ("position", "rotation", "scale") and target not in object_names:
                err(f"animations[{i}].target '{target}' must name an object for {prop}")
            if an.get("easing") not in EASINGS:
                err(f"animations[{i}].easing '{an.get('easing')}' is not supported")
            times = an.get("times")
            values = an.get("values")
            if not isinstance(times, list) or not times:
                err(f"animations[{i}].times must be a non-empty list")
                continue
            if not all(_is_num(t) for t in times):
                err(f"animations[{i}].times must be finite numbers")
                continue
            if any(times[j] < 0 for j in range(len(times))):
                err(f"animations[{i}].times must be >= 0")
            if any(times[j] > times[j + 1] for j in range(len(times) - 1)):
                err(f"animations[{i}].times must be non-decreasing")
            if times[-1] > duration + 1e-5:
                err(f"animations[{i}].times ends after clip duration ({times[-1]} > {duration})")
            if not isinstance(values, list) or len(values) != len(times):
                err(f"animations[{i}].values length must match times length")
                continue
            if prop == "focus_dist":
                if not all(_is_num(v) for v in values):
                    err(f"animations[{i}].values must be scalars for focus_dist")
            elif not all(_is_vec3(v) for v in values):
                err(f"animations[{i}].values must be vec3 for {prop}")

    return errors


def scene_summary(scene: dict) -> dict:
    return {
        "version": scene["version"],
        "resolution": f"{scene['render']['width']}x{scene['render']['height']}",
        "frames": scene["render"]["frames"],
        "fps": scene["render"]["fps"],
        "spp": scene["render"]["spp"],
        "denoise": scene["render"]["denoise"],
        "materials": len(scene["materials"]),
        "objects": len(scene["objects"]),
        "lights": len(scene["lights"]),
        "animations": len(scene["animations"]),
    }


def build_all() -> dict[str, dict]:
    builders = {
        "pbr_materials.json": build_pbr_materials,
        "studio_cornell.json": build_studio_cornell,
        "hierarchical_rig.json": build_hierarchical_rig,
        "foodtech_hero.json": build_foodtech_hero,
    }
    return {name: builders[name]() for name in SCENE_NAMES}


def main() -> int:
    SCENES_DIR.mkdir(parents=True, exist_ok=True)
    scenes = build_all()
    failed = False
    for name in SCENE_NAMES:
        scene = scenes[name]
        errors = validate_scene(scene, name)
        if errors:
            failed = True
            print(f"FAIL {name}")
            for msg in errors:
                print(f"  - {msg}")
            continue
        path = SCENES_DIR / name
        path.write_text(json.dumps(scene, indent=2) + "\n", encoding="utf-8")
        reloaded = json.loads(path.read_text(encoding="utf-8"))
        recheck = validate_scene(reloaded, name)
        if recheck:
            failed = True
            print(f"FAIL {name} (re-read validation)")
            for msg in recheck:
                print(f"  - {msg}")
            continue
        print(f"OK   {name}  {scene_summary(scene)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
