#!/usr/bin/env python3
"""Comprehensive tests for the AnimeRattle SDK, Scene IR exporter, and CLI."""

import copy
import io
import json
import math
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI_DIR = REPO_ROOT / "cli"
if str(CLI_DIR) not in sys.path:
    sys.path.insert(0, str(CLI_DIR))

import animerattle_cli as cli  # noqa: E402
import animerattle_sdk as sdk  # noqa: E402


def make_demo_ir(render_cfg=None, include_animations=True):
    scene = sdk.Scene(sky_top=0x336699, sky_bottom="white", exposure=1.1)
    red = sdk.MeshStandardMaterial(
        color=0xFF0000,
        roughness=0.4,
        metalness=0.1,
        emissive=0x110000,
        emissive_intensity=2.0,
        texture="checker",
        bump_scale=0.2,
        name="red",
    )
    glass = sdk.MeshPhysicalMaterial(
        color="#88ccff",
        roughness=0.05,
        metalness=0.0,
        transmission=0.9,
        ior=1.45,
        clearcoat=0.6,
        attenuation_color=(0.2, 0.8, 0.4),
        attenuation_distance=2.0,
        name="glass",
    )
    unnamed = sdk.MeshStandardMaterial(color=0x00FF00)

    root = sdk.Group(name="set")
    pivot = sdk.Object3D(
        name="pivot",
        position=(1.0, 0.0, 0.0),
        rotation=(0.0, 0.5, 0.0),
        scale=(1.0, 2.0, 1.0),
    )
    ball = sdk.Mesh(
        sdk.SphereGeometry(radius=0.5, width_segments=16, height_segments=8),
        red,
        name="ball",
        position=(0.0, 1.0, 0.0),
    )
    table = sdk.Mesh(
        sdk.BoxGeometry(4.0, 0.2, 2.0),
        unnamed,
        name="table",
        position=(0.0, -0.1, 0.0),
    )
    lens = sdk.Mesh(
        sdk.CylinderGeometry(0.3, 0.3, 0.1, 16),
        glass,
        name="lens",
    )
    pivot.add(ball)
    root.add(pivot, table, lens)
    scene.add(root)

    camera = sdk.PerspectiveCamera(
        fov=50.0,
        aspect=16.0 / 9.0,
        position=(4.0, 3.0, 6.0),
        target=(0.0, 1.0, 0.0),
        aperture=0.05,
    )
    lights = [
        sdk.RectAreaLight(
            position=(2.0, 4.0, 3.0),
            target=(0.0, 1.0, 0.0),
            width=3.0,
            height=2.0,
            color=0xFFFFFF,
            intensity=8.0,
        ),
        sdk.DirectionalLight(
            color=0xFFF0E0,
            intensity=1.5,
            position=(5.0, 5.0, 2.0),
            target=(0.0, 0.0, 0.0),
        ),
    ]
    animations = []
    if include_animations:
        animations = [
            sdk.AnimationClip(
                name="demo",
                tracks=[
                    sdk.KeyframeTrack(
                        "ball",
                        "position",
                        [0.0, 0.5, 1.0],
                        [(0.0, 1.0, 0.0), (0.0, 2.0, 0.0), (0.0, 1.0, 0.0)],
                        easing="ease_in_out",
                    ),
                    sdk.KeyframeTrack(
                        "Camera",
                        "camera_pos",
                        [0.0, 1.0],
                        [(4.0, 3.0, 6.0), (5.0, 3.0, 5.0)],
                        easing="linear",
                    ),
                    sdk.KeyframeTrack(
                        "Camera",
                        "focus_dist",
                        [0.0, 1.0],
                        [7.5, 1.0],
                        easing="spring",
                    ),
                ],
            )
        ]
    ir = sdk.SceneExporter.to_json(
        scene, camera, lights, animations, render_cfg
    )
    return ir, scene, camera, lights, animations


class TestVec3(unittest.TestCase):
    def test_construction_variants(self):
        self.assertEqual(sdk.Vec3(), sdk.Vec3(0, 0, 0))
        self.assertEqual(sdk.Vec3(1, 2, 3).to_list(), [1.0, 2.0, 3.0])
        self.assertEqual(sdk.Vec3((4, 5, 6)).to_list(), [4.0, 5.0, 6.0])
        self.assertEqual(sdk.Vec3([7, 8, 9]).to_tuple(), (7.0, 8.0, 9.0))
        source = sdk.Vec3(1, 2, 3)
        copied = sdk.Vec3(source)
        self.assertEqual(copied, source)
        self.assertIsNot(copied, source)
        with self.assertRaises(ValueError):
            sdk.Vec3((1, 2))
        with self.assertRaises(TypeError):
            sdk.Vec3("a", 1, 2)
        with self.assertRaises(ValueError):
            sdk.Vec3(float("nan"), 0, 0)

    def test_mutation_helpers(self):
        v = sdk.Vec3(1, 2, 3)
        self.assertIs(v.set(4, 5, 6), v)
        self.assertEqual(v.to_list(), [4.0, 5.0, 6.0])
        self.assertIs(v.set((7, 8, 9)), v)
        self.assertEqual(v.to_list(), [7.0, 8.0, 9.0])
        self.assertIs(v.copy(sdk.Vec3(1, 1, 1)), v)
        self.assertEqual(v.to_list(), [1.0, 1.0, 1.0])
        clone = v.clone()
        clone.add(sdk.Vec3(2, 0, -1))
        self.assertEqual(clone.to_list(), [3.0, 1.0, 0.0])
        self.assertEqual(v.to_list(), [1.0, 1.0, 1.0])
        clone.sub((1, 1, 0)).multiply_scalar(2)
        self.assertEqual(clone.to_list(), [4.0, 0.0, 0.0])
        clone.divide_scalar(4)
        self.assertEqual(clone.to_list(), [1.0, 0.0, 0.0])
        clone.add_scaled((0, 2, 0), 0.5)
        self.assertEqual(clone.to_list(), [1.0, 1.0, 0.0])
        with self.assertRaises(ValueError):
            clone.divide_scalar(0)

    def test_operators_and_vector_math(self):
        a = sdk.Vec3(1, 2, 3)
        b = sdk.Vec3(4, 5, 6)
        self.assertEqual((a + b).to_list(), [5.0, 7.0, 9.0])
        self.assertEqual((a - b).to_list(), [-3.0, -3.0, -3.0])
        self.assertEqual((a * 2).to_list(), [2.0, 4.0, 6.0])
        self.assertEqual((2 * a).to_list(), [2.0, 4.0, 6.0])
        self.assertEqual((a / 2).to_list(), [0.5, 1.0, 1.5])
        self.assertEqual((-a).to_list(), [-1.0, -2.0, -3.0])
        self.assertEqual(a.dot(b), 32.0)
        self.assertEqual(a.cross(b).to_list(), [-3.0, 6.0, -3.0])
        self.assertAlmostEqual(sdk.Vec3(3, 4, 0).length(), 5.0)
        self.assertEqual(sdk.Vec3(3, 4, 0).length_squared(), 25.0)
        unit = sdk.Vec3(0, 5, 0).normalize()
        self.assertEqual(unit.to_list(), [0.0, 1.0, 0.0])
        zero = sdk.Vec3(0, 0, 0).normalize()
        self.assertEqual(zero.to_list(), [0.0, 0.0, 0.0])
        self.assertAlmostEqual(sdk.Vec3(0, 0, 0).distance_to(sdk.Vec3(1, 2, 2)), 3.0)
        lerped = sdk.Vec3(0, 0, 0)
        lerped.lerp((10, 0, 0), 0.25)
        self.assertEqual(lerped.to_list(), [2.5, 0.0, 0.0])
        self.assertTrue(sdk.Vec3(1, 2, 3).equals(sdk.Vec3(1, 2, 3)))
        self.assertFalse(sdk.Vec3(1, 2, 3).equals(sdk.Vec3(1, 2, 4)))
        self.assertEqual(tuple(sdk.Vec3(1, 2, 3)), (1.0, 2.0, 3.0))
        self.assertEqual(sdk.Vec3(1, 2, 3)[1], 2.0)
        self.assertEqual(len(sdk.Vec3(1, 2, 3)), 3)
        self.assertIn("Vec3(", repr(sdk.Vec3(1, 2, 3)))


class TestColor(unittest.TestCase):
    def test_color_parsing_variants(self):
        self.assertEqual(sdk.Color(0xFF0000).to_tuple(), (1.0, 0.0, 0.0))
        self.assertEqual(sdk.Color("#ff0000").to_tuple(), (1.0, 0.0, 0.0))
        self.assertEqual(sdk.Color("#f00").to_tuple(), (1.0, 0.0, 0.0))
        self.assertEqual(sdk.Color("0x00ff00").to_tuple(), (0.0, 1.0, 0.0))
        self.assertEqual(sdk.Color("blue").to_tuple(), (0.0, 0.0, 1.0))
        self.assertEqual(sdk.Color("RED").to_list(), [1.0, 0.0, 0.0])
        self.assertEqual(sdk.Color(0.25, 0.5, 0.75).to_list(), [0.25, 0.5, 0.75])
        self.assertEqual(sdk.Color(255, 128, 0).to_list()[0], 1.0)
        self.assertAlmostEqual(sdk.Color(255, 128, 0).to_list()[1], 128 / 255)
        self.assertEqual(sdk.Color((1, 0, 0)).to_tuple(), (1.0, 0.0, 0.0))
        self.assertEqual(sdk.Color([0.5, 0.5, 0.5]).to_list(), [0.5, 0.5, 0.5])
        self.assertEqual(sdk.Color(0.5).to_tuple(), (0.5, 0.5, 0.5))
        source = sdk.Color(0x112233)
        copied = sdk.Color(source)
        self.assertEqual(copied, source)
        self.assertIsNot(copied, source)
        self.assertEqual(sdk.Color.from_hex(0x0000FF), sdk.Color(0, 0, 1))
        self.assertEqual(sdk.Color(0xFF8000).to_hex(), 0xFF8000)
        self.assertEqual(sdk.Color(0x123456).get_hex(), 0x123456)

    def test_color_methods(self):
        c = sdk.Color(0x000000)
        self.assertIs(c.set("#ffffff"), c)
        self.assertEqual(c.to_list(), [1.0, 1.0, 1.0])
        self.assertIs(c.copy(0x00FF00), c)
        self.assertEqual(c.clone().to_tuple(), (0.0, 1.0, 0.0))
        self.assertIsNot(c.clone(), c)
        self.assertEqual(list(sdk.Color(0x010203)), [1 / 255, 2 / 255, 3 / 255])
        self.assertEqual(sdk.Color(0x010203)[2], 3 / 255)
        self.assertIn("Color(", repr(c))

    def test_color_errors(self):
        with self.assertRaises(ValueError):
            sdk.Color("not-a-color")
        with self.assertRaises(ValueError):
            sdk.Color("#12345")
        with self.assertRaises(ValueError):
            sdk.Color(-1)
        with self.assertRaises(ValueError):
            sdk.Color(0x1000000)
        with self.assertRaises(ValueError):
            sdk.Color(-0.1, 0.0, 0.0)
        with self.assertRaises(ValueError):
            sdk.Color(300, 0, 0)
        with self.assertRaises(TypeError):
            sdk.Color(True)
        with self.assertRaises(TypeError):
            sdk.Color(1, 0)
        with self.assertRaises(ValueError):
            sdk.Color((1, 2))


class TestGeometries(unittest.TestCase):
    def test_defaults_and_dicts(self):
        cases = [
            (
                sdk.SphereGeometry(),
                "sphere",
                {"radius": 1.0, "width_segments": 32, "height_segments": 16},
            ),
            (
                sdk.BoxGeometry(),
                "box",
                {"width": 1.0, "height": 1.0, "depth": 1.0},
            ),
            (
                sdk.CylinderGeometry(),
                "cylinder",
                {
                    "radius_top": 1.0,
                    "radius_bottom": 1.0,
                    "height": 1.0,
                    "radial_segments": 32,
                },
            ),
            (
                sdk.TorusGeometry(),
                "torus",
                {
                    "radius": 1.0,
                    "tube": 0.4,
                    "radial_segments": 12,
                    "tubular_segments": 48,
                },
            ),
            (
                sdk.PlaneGeometry(),
                "plane",
                {
                    "width": 1.0,
                    "height": 1.0,
                    "width_segments": 1,
                    "height_segments": 1,
                },
            ),
            (
                sdk.ConeGeometry(),
                "cone",
                {"radius": 1.0, "height": 1.0, "radial_segments": 32},
            ),
            (
                sdk.CapsuleGeometry(),
                "capsule",
                {
                    "radius": 1.0,
                    "length": 1.0,
                    "cap_segments": 4,
                    "radial_segments": 8,
                },
            ),
            (
                sdk.IcosahedronGeometry(),
                "icosahedron",
                {"radius": 1.0, "detail": 0},
            ),
        ]
        for geometry, expected_type, expected_params in cases:
            with self.subTest(type=expected_type):
                exported = geometry.to_dict()
                self.assertEqual(exported["type"], expected_type)
                self.assertEqual(
                    {k: v for k, v in exported.items() if k != "type"},
                    expected_params,
                )
                self.assertEqual(geometry.params, expected_params)

    def test_custom_parameters(self):
        sphere = sdk.SphereGeometry(2, 12, 8)
        self.assertEqual(
            sphere.to_dict(),
            {
                "type": "sphere",
                "radius": 2.0,
                "width_segments": 12,
                "height_segments": 8,
            },
        )
        box = sdk.BoxGeometry(width=2, height=3, depth=4)
        self.assertEqual(
            box.to_dict(),
            {"type": "box", "width": 2.0, "height": 3.0, "depth": 4.0},
        )
        cylinder = sdk.CylinderGeometry(0.2, 0.8, 3, 12)
        self.assertEqual(
            cylinder.to_dict(),
            {
                "type": "cylinder",
                "radius_top": 0.2,
                "radius_bottom": 0.8,
                "height": 3.0,
                "radial_segments": 12,
            },
        )
        torus = sdk.TorusGeometry(2, 0.25, 8, 24)
        self.assertEqual(torus.to_dict()["tube"], 0.25)
        self.assertEqual(torus.to_dict()["tubular_segments"], 24)
        plane = sdk.PlaneGeometry(5, 4, 2, 3)
        self.assertEqual(
            plane.to_dict(),
            {
                "type": "plane",
                "width": 5.0,
                "height": 4.0,
                "width_segments": 2,
                "height_segments": 3,
            },
        )
        cone = sdk.ConeGeometry(1.5, 2.5, 16)
        self.assertEqual(
            cone.to_dict(),
            {"type": "cone", "radius": 1.5, "height": 2.5, "radial_segments": 16},
        )
        capsule = sdk.CapsuleGeometry(0.5, 2.0, 6, 12)
        self.assertEqual(
            capsule.to_dict(),
            {
                "type": "capsule",
                "radius": 0.5,
                "length": 2.0,
                "cap_segments": 6,
                "radial_segments": 12,
            },
        )
        ico = sdk.IcosahedronGeometry(2.0, 2)
        self.assertEqual(
            ico.to_dict(),
            {"type": "icosahedron", "radius": 2.0, "detail": 2},
        )

    def test_geometry_validation(self):
        with self.assertRaises(ValueError):
            sdk.SphereGeometry(0)
        with self.assertRaises(ValueError):
            sdk.SphereGeometry(1, 2, 4)
        with self.assertRaises(ValueError):
            sdk.SphereGeometry(1, 4, 1)
        with self.assertRaises(TypeError):
            sdk.SphereGeometry(1, 8.5, 4)
        with self.assertRaises(ValueError):
            sdk.BoxGeometry(width=-1)
        with self.assertRaises(ValueError):
            sdk.CylinderGeometry(0, 0, 1, 8)
        with self.assertRaises(ValueError):
            sdk.CylinderGeometry(1, 1, 0, 8)
        with self.assertRaises(ValueError):
            sdk.CylinderGeometry(1, 1, 1, 2)
        with self.assertRaises(ValueError):
            sdk.TorusGeometry(tube=0)
        with self.assertRaises(ValueError):
            sdk.PlaneGeometry(width_segments=0)
        with self.assertRaises(ValueError):
            sdk.ConeGeometry(radius=-1)
        with self.assertRaises(ValueError):
            sdk.CapsuleGeometry(length=-1)
        with self.assertRaises(ValueError):
            sdk.CapsuleGeometry(cap_segments=0)
        with self.assertRaises(ValueError):
            sdk.IcosahedronGeometry(detail=-1)
        with self.assertRaises(TypeError):
            sdk.IcosahedronGeometry(detail=1.5)

    def test_clone(self):
        original = sdk.SphereGeometry(2, 12, 8)
        cloned = original.clone()
        self.assertIsNot(cloned, original)
        cloned.radius = 5
        self.assertEqual(original.radius, 2.0)
        self.assertIn("SphereGeometry", repr(original))


class TestMaterials(unittest.TestCase):
    EXPECTED_KEYS = [
        "name",
        "color",
        "roughness",
        "metalness",
        "emissive",
        "transmission",
        "ior",
        "clearcoat",
        "attenuation",
        "texture",
        "bump",
    ]

    def test_basic_material(self):
        material = sdk.MeshBasicMaterial(color=0x00FF00, name="flat", texture="wood")
        data = material.to_dict()
        self.assertEqual(list(data.keys()), self.EXPECTED_KEYS)
        self.assertEqual(data["name"], "flat")
        self.assertEqual(data["color"], [0.0, 1.0, 0.0])
        self.assertEqual(data["roughness"], 1.0)
        self.assertEqual(data["metalness"], 0.0)
        self.assertEqual(data["emissive"], [0.0, 1.0, 0.0])
        self.assertEqual(data["transmission"], 0.0)
        self.assertEqual(data["ior"], 1.5)
        self.assertEqual(data["clearcoat"], 0.0)
        self.assertEqual(data["attenuation"], [1.0, 1.0, 1.0])
        self.assertEqual(data["texture"], "wood")
        self.assertEqual(data["bump"], 0.0)

    def test_standard_material(self):
        material = sdk.MeshStandardMaterial(
            color="#336699",
            roughness=0.25,
            metalness=0.75,
            emissive=0x102030,
            emissive_intensity=2.0,
            texture="marble",
            bump_scale=0.4,
            name="stone",
        )
        data = material.to_dict()
        self.assertEqual(list(data.keys()), self.EXPECTED_KEYS)
        self.assertEqual(data["name"], "stone")
        self.assertAlmostEqual(data["color"][0], 0x33 / 255)
        self.assertAlmostEqual(data["color"][1], 0x66 / 255)
        self.assertAlmostEqual(data["color"][2], 0x99 / 255)
        self.assertEqual(data["roughness"], 0.25)
        self.assertEqual(data["metalness"], 0.75)
        self.assertAlmostEqual(data["emissive"][0], (0x10 / 255) * 2.0)
        self.assertAlmostEqual(data["emissive"][1], (0x20 / 255) * 2.0)
        self.assertAlmostEqual(data["emissive"][2], (0x30 / 255) * 2.0)
        self.assertEqual(data["transmission"], 0.0)
        self.assertEqual(data["ior"], 1.5)
        self.assertEqual(data["clearcoat"], 0.0)
        self.assertEqual(data["attenuation"], [1.0, 1.0, 1.0])
        self.assertEqual(data["texture"], "marble")
        self.assertEqual(data["bump"], 0.4)

    def test_physical_material(self):
        material = sdk.MeshPhysicalMaterial(
            color=(0.8, 0.9, 1.0),
            roughness=0.05,
            metalness=0.0,
            emissive=0x000000,
            emissive_intensity=1.0,
            texture="noise",
            bump_scale=0.05,
            transmission=0.85,
            ior=1.33,
            clearcoat=0.7,
            attenuation_color=(0.1, 0.5, 0.9),
            attenuation_distance=3.5,
            name="water",
        )
        data = material.to_dict()
        self.assertEqual(list(data.keys()), self.EXPECTED_KEYS)
        self.assertEqual(data["name"], "water")
        self.assertEqual(data["color"], [0.8, 0.9, 1.0])
        self.assertEqual(data["transmission"], 0.85)
        self.assertEqual(data["ior"], 1.33)
        self.assertEqual(data["clearcoat"], 0.7)
        self.assertEqual(data["attenuation"], [0.1, 0.5, 0.9])
        self.assertEqual(data["texture"], "noise")
        self.assertEqual(data["bump"], 0.05)
        self.assertEqual(material.attenuation_distance, 3.5)

    def test_material_name_fallbacks_and_overrides(self):
        unnamed = sdk.MeshStandardMaterial()
        self.assertEqual(unnamed.to_dict()["name"], "material")
        self.assertEqual(unnamed.to_dict(name="override")["name"], "override")
        named = sdk.MeshStandardMaterial(name="explicit")
        self.assertEqual(named.to_dict(name="override")["name"], "override")
        with self.assertRaises(ValueError):
            sdk.MeshStandardMaterial(name="")
        with self.assertRaises(ValueError):
            sdk.MeshStandardMaterial(name=123)

    def test_material_validation(self):
        with self.assertRaises(ValueError):
            sdk.MeshStandardMaterial(roughness=1.5)
        with self.assertRaises(ValueError):
            sdk.MeshStandardMaterial(roughness=-0.1)
        with self.assertRaises(ValueError):
            sdk.MeshStandardMaterial(metalness=-0.1)
        with self.assertRaises(ValueError):
            sdk.MeshStandardMaterial(emissive_intensity=-1)
        with self.assertRaises(ValueError):
            sdk.MeshStandardMaterial(bump_scale=-0.5)
        with self.assertRaises(ValueError):
            sdk.MeshStandardMaterial(texture="brick")
        with self.assertRaises(TypeError):
            sdk.MeshStandardMaterial(texture=42)
        with self.assertRaises(ValueError):
            sdk.MeshPhysicalMaterial(transmission=1.2)
        with self.assertRaises(ValueError):
            sdk.MeshPhysicalMaterial(ior=0.9)
        with self.assertRaises(ValueError):
            sdk.MeshPhysicalMaterial(clearcoat=-0.1)
        with self.assertRaises(ValueError):
            sdk.MeshPhysicalMaterial(attenuation_distance=0)
        with self.assertRaises(ValueError):
            sdk.MeshBasicMaterial(texture="invalid")

    def test_materials_json_serializable(self):
        for material in (
            sdk.MeshBasicMaterial(color="red"),
            sdk.MeshStandardMaterial(color=0x123456, emissive=0x111111),
            sdk.MeshPhysicalMaterial(color=0x654321, transmission=0.5),
        ):
            json.dumps(material.to_dict())


class TestLights(unittest.TestCase):
    EXPECTED_KEYS = [
        "type",
        "position",
        "target",
        "color",
        "intensity",
        "width",
        "height",
        "radius",
    ]

    def test_rect_area_light(self):
        light = sdk.RectAreaLight(
            position=(1, 2, 3),
            target=(0, 0.5, 0),
            width=4,
            height=2.5,
            color=0xFFEEDD,
            intensity=12,
            radius=0.2,
        )
        data = light.to_dict()
        self.assertEqual(list(data.keys()), self.EXPECTED_KEYS)
        self.assertEqual(data["type"], "rect_area")
        self.assertEqual(data["position"], [1.0, 2.0, 3.0])
        self.assertEqual(data["target"], [0.0, 0.5, 0.0])
        self.assertAlmostEqual(data["color"][0], 1.0)
        self.assertAlmostEqual(data["color"][1], 0xEE / 255)
        self.assertAlmostEqual(data["color"][2], 0xDD / 255)
        self.assertEqual(data["intensity"], 12.0)
        self.assertEqual(data["width"], 4.0)
        self.assertEqual(data["height"], 2.5)
        self.assertEqual(data["radius"], 0.2)

    def test_rect_area_pos_alias(self):
        light = sdk.RectAreaLight(pos=(3, 4, 5), target=[1, 2, 3])
        self.assertEqual(light.position.to_list(), [3.0, 4.0, 5.0])
        self.assertEqual(light.target.to_list(), [1.0, 2.0, 3.0])
        self.assertEqual(light.width, 2.0)
        self.assertEqual(light.height, 2.0)
        light.look_at((9, 9, 9))
        self.assertEqual(light.to_dict()["target"], [9.0, 9.0, 9.0])
        with self.assertRaises(ValueError):
            sdk.RectAreaLight(width=0)
        with self.assertRaises(ValueError):
            sdk.RectAreaLight(height=-1)

    def test_directional_point_spot_lights(self):
        directional = sdk.DirectionalLight(0xFFFFFF, 2.0, position=(0, 5, 0))
        point = sdk.PointLight(color="red", intensity=3.0, pos=(1, 1, 1), radius=0.1)
        spot = sdk.SpotLight(
            color=0x00FF00,
            intensity=4.0,
            position=(0, 4, 0),
            target=(0, 0, 0),
            radius=0.5,
        )
        d = directional.to_dict()
        p = point.to_dict()
        s = spot.to_dict()
        self.assertEqual(list(d.keys()), self.EXPECTED_KEYS)
        self.assertEqual(d["type"], "directional")
        self.assertEqual(d["position"], [0.0, 5.0, 0.0])
        self.assertEqual(d["intensity"], 2.0)
        self.assertEqual(d["width"], 0.0)
        self.assertEqual(d["height"], 0.0)
        self.assertEqual(d["radius"], 0.0)
        self.assertEqual(p["type"], "point")
        self.assertEqual(p["position"], [1.0, 1.0, 1.0])
        self.assertEqual(p["color"], [1.0, 0.0, 0.0])
        self.assertEqual(p["radius"], 0.1)
        self.assertEqual(s["type"], "spot")
        self.assertEqual(s["color"], [0.0, 1.0, 0.0])
        self.assertEqual(s["radius"], 0.5)

    def test_light_validation_and_vector_target(self):
        with self.assertRaises(ValueError):
            sdk.PointLight(intensity=-1)
        with self.assertRaises(ValueError):
            sdk.PointLight(radius=-1)
        with self.assertRaises(ValueError):
            sdk.DirectionalLight(radius=-1)
        with self.assertRaises(ValueError):
            sdk.SpotLight(intensity=-0.01)
        with self.assertRaises(ValueError):
            sdk.PointLight(position=(1, 2))
        obj = sdk.Object3D(position=(1, 2, 3))
        light = sdk.PointLight(target=obj)
        self.assertEqual(light.to_dict()["target"], [1.0, 2.0, 3.0])
        self.assertEqual(sdk.PointLight(color="red").to_dict()["color"], [1.0, 0.0, 0.0])
        with self.assertRaises(ValueError):
            sdk.PointLight(color="nope")


class TestCameras(unittest.TestCase):
    def test_perspective_defaults_and_auto_focus(self):
        camera = sdk.PerspectiveCamera()
        data = camera.to_dict()
        self.assertEqual(
            list(data.keys()),
            ["type", "fov", "position", "target", "aperture", "focus_dist"],
        )
        self.assertEqual(data["type"], "perspective")
        self.assertEqual(data["fov"], 45.0)
        self.assertEqual(data["position"], [0.0, 0.0, 5.0])
        self.assertEqual(data["target"], [0.0, 0.0, 0.0])
        self.assertEqual(data["aperture"], 0.0)
        self.assertEqual(data["focus_dist"], 5.0)

    def test_perspective_explicit_focus_and_look_at(self):
        camera = sdk.PerspectiveCamera(
            fov=60,
            aspect=1.5,
            position=(3, 4, 0),
            target=(0, 0, 0),
            aperture=0.1,
            focus_dist=2.5,
            name="HeroCam",
        )
        self.assertEqual(camera.name, "HeroCam")
        self.assertEqual(camera.aspect, 1.5)
        data = camera.to_dict()
        self.assertEqual(data["fov"], 60.0)
        self.assertEqual(data["focus_dist"], 2.5)
        camera.look_at((0, 4, 0))
        self.assertEqual(camera.to_dict()["target"], [0.0, 4.0, 0.0])

    def test_perspective_validation(self):
        with self.assertRaises(ValueError):
            sdk.PerspectiveCamera(fov=0)
        with self.assertRaises(ValueError):
            sdk.PerspectiveCamera(fov=180)
        with self.assertRaises(ValueError):
            sdk.PerspectiveCamera(fov=200)
        with self.assertRaises(ValueError):
            sdk.PerspectiveCamera(aspect=0)
        with self.assertRaises(ValueError):
            sdk.PerspectiveCamera(aspect=-1)
        with self.assertRaises(ValueError):
            sdk.PerspectiveCamera(aperture=-0.01)
        with self.assertRaises(ValueError):
            sdk.PerspectiveCamera(focus_dist=-1)
        with self.assertRaises(TypeError):
            sdk.PerspectiveCamera(fov="wide")

    def test_orthographic_camera(self):
        camera = sdk.OrthographicCamera(
            left=-2,
            right=2,
            top=1.5,
            bottom=-1.5,
            position=(0, 0, 10),
            target=(0, 0, 0),
            fov=30,
        )
        data = camera.to_dict()
        self.assertEqual(data["type"], "ortho")
        self.assertEqual(data["fov"], 30.0)
        self.assertEqual(data["focus_dist"], 10.0)
        self.assertEqual(
            list(data.keys()),
            ["type", "fov", "position", "target", "aperture", "focus_dist"],
        )
        with self.assertRaises(ValueError):
            sdk.OrthographicCamera(left=1, right=1)
        with self.assertRaises(ValueError):
            sdk.OrthographicCamera(top=-1, bottom=1)


class TestSceneGraph(unittest.TestCase):
    def test_object_hierarchy_and_parents(self):
        scene = sdk.Scene()
        group = sdk.Group(name="group")
        pivot = sdk.Object3D(name="pivot", position=(1, 0, 0))
        mesh = sdk.Mesh(
            sdk.BoxGeometry(),
            sdk.MeshStandardMaterial(color="red"),
            name="box",
            position=(0, 2, 0),
        )
        sibling = sdk.Mesh(sdk.SphereGeometry(), name="sphere")
        pivot.add(mesh)
        group.add(pivot)
        scene.add(group, sibling)
        self.assertIs(group.parent, scene)
        self.assertIs(pivot.parent, group)
        self.assertIs(mesh.parent, pivot)
        self.assertIs(sibling.parent, scene)
        self.assertEqual(group.children, [pivot])
        self.assertEqual(pivot.children, [mesh])
        self.assertEqual(len(scene.children), 2)
        self.assertIs(scene.get_object_by_name("box"), mesh)

        visited = []
        scene.traverse(lambda node: visited.append(node))
        self.assertEqual(visited, [scene, group, pivot, mesh, sibling])

        # Re-parenting removes from the previous parent.
        group.add(sibling)
        self.assertEqual(sibling.parent, group)
        self.assertNotIn(sibling, scene.children)
        self.assertEqual(scene.children, [group])

        # Removal clears parent.
        group.remove(sibling)
        self.assertIsNone(sibling.parent)
        self.assertNotIn(sibling, group.children)

        # Cycle detection.
        with self.assertRaises(ValueError):
            mesh.add(pivot)
        with self.assertRaises(ValueError):
            group.add(group)
        with self.assertRaises(TypeError):
            group.add("not-an-object")

    def test_mesh_and_scene_validation(self):
        with self.assertRaises(ValueError):
            sdk.Mesh()
        with self.assertRaises(TypeError):
            sdk.Mesh(geometry="sphere")
        with self.assertRaises(TypeError):
            sdk.Mesh(sdk.SphereGeometry(), material="red")
        with self.assertRaises(ValueError):
            sdk.Group(name="")
        scene = sdk.Scene(background=0x112233)
        self.assertEqual(scene.background, sdk.Color(0x112233))
        with self.assertRaises(ValueError):
            sdk.Scene(exposure=-1)
        with self.assertRaises(ValueError):
            sdk.Scene(background="invalid")
        with self.assertRaises(ValueError):
            sdk.PerspectiveCamera(position=(1, 2))

    def test_scene_environment_resolution(self):
        scene = sdk.Scene(background=0x102030)
        self.assertEqual(
            scene.environment_dict(),
            {
                "sky_top": sdk.Color(0x102030).to_list(),
                "sky_bottom": sdk.Color(0x102030).to_list(),
            },
        )
        scene = sdk.Scene(sky_top=0x336699)
        self.assertEqual(
            scene.environment_dict(),
            {
                "sky_top": sdk.Color(0x336699).to_list(),
                "sky_bottom": sdk.Color(0x336699).to_list(),
            },
        )
        scene = sdk.Scene(sky_top=0x336699, sky_bottom="white")
        self.assertEqual(scene.environment_dict()["sky_bottom"], [1.0, 1.0, 1.0])
        scene = sdk.Scene(background=0x101010, sky_top=0x336699)
        self.assertEqual(
            scene.environment_dict()["sky_bottom"], sdk.Color(0x101010).to_list()
        )
        scene = sdk.Scene()
        self.assertEqual(
            scene.environment_dict(),
            {"sky_top": [0.0, 0.0, 0.0], "sky_bottom": [0.0, 0.0, 0.0]},
        )


class TestSceneExporter(unittest.TestCase):
    def test_demo_scene_full_ir(self):
        ir, scene, camera, lights, animations = make_demo_ir()
        self.assertEqual(
            list(ir.keys()),
            [
                "version",
                "render",
                "camera",
                "environment",
                "lights",
                "materials",
                "objects",
                "animations",
            ],
        )
        self.assertEqual(ir["version"], 1)
        self.assertEqual(
            ir["render"],
            {
                "width": 640,
                "height": 360,
                "fps": 24,
                "frames": 1,
                "spp": 16,
                "bounces": 4,
                "denoise": True,
                "exposure": 1.1,
            },
        )
        self.assertEqual(ir["camera"]["type"], "perspective")
        self.assertEqual(ir["camera"]["fov"], 50.0)
        self.assertEqual(ir["camera"]["position"], [4.0, 3.0, 6.0])
        self.assertEqual(ir["camera"]["target"], [0.0, 1.0, 0.0])
        self.assertEqual(ir["camera"]["aperture"], 0.05)
        self.assertAlmostEqual(ir["camera"]["focus_dist"], math.sqrt(56.0))
        self.assertEqual(
            ir["environment"],
            {
                "sky_top": sdk.Color(0x336699).to_list(),
                "sky_bottom": [1.0, 1.0, 1.0],
            },
        )
        self.assertEqual(len(ir["lights"]), 2)
        self.assertEqual(ir["lights"][0]["type"], "rect_area")
        self.assertEqual(ir["lights"][0]["width"], 3.0)
        self.assertEqual(ir["lights"][0]["height"], 2.0)
        self.assertEqual(ir["lights"][1]["type"], "directional")

        material_names = [m["name"] for m in ir["materials"]]
        self.assertEqual(material_names, ["red", "material_0", "glass"])
        self.assertEqual(len(ir["materials"]), 3)

        objects = ir["objects"]
        self.assertEqual([o["name"] for o in objects], ["set", "pivot", "ball", "table", "lens"])
        by_name = {o["name"]: o for o in objects}
        self.assertIsNone(by_name["set"]["parent"])
        self.assertEqual(by_name["pivot"]["parent"], "set")
        self.assertEqual(by_name["ball"]["parent"], "pivot")
        self.assertEqual(by_name["table"]["parent"], "set")
        self.assertEqual(by_name["lens"]["parent"], "set")
        self.assertIsNone(by_name["set"]["geometry"])
        self.assertIsNone(by_name["pivot"]["geometry"])
        self.assertIsNone(by_name["set"]["material"])
        self.assertEqual(by_name["pivot"]["position"], [1.0, 0.0, 0.0])
        self.assertEqual(by_name["pivot"]["rotation"], [0.0, 0.5, 0.0])
        self.assertEqual(by_name["pivot"]["scale"], [1.0, 2.0, 1.0])
        self.assertEqual(by_name["ball"]["material"], "red")
        self.assertEqual(
            by_name["ball"]["geometry"],
            {
                "type": "sphere",
                "radius": 0.5,
                "width_segments": 16,
                "height_segments": 8,
            },
        )
        self.assertEqual(by_name["table"]["material"], "material_0")
        self.assertEqual(by_name["lens"]["material"], "glass")

        self.assertEqual(len(ir["animations"]), 3)
        first_anim = ir["animations"][0]
        self.assertEqual(
            list(first_anim.keys()),
            ["target", "property", "easing", "times", "values"],
        )
        self.assertEqual(first_anim["target"], "ball")
        self.assertEqual(first_anim["property"], "position")
        self.assertEqual(first_anim["easing"], "ease_in_out")
        self.assertEqual(first_anim["times"], [0.0, 0.5, 1.0])
        self.assertEqual(
            first_anim["values"],
            [[0.0, 1.0, 0.0], [0.0, 2.0, 0.0], [0.0, 1.0, 0.0]],
        )
        self.assertEqual(ir["animations"][2]["values"], [7.5, 1.0])

        # Output must be pure JSON data with no tuples or custom objects.
        encoded = json.dumps(ir)
        self.assertEqual(json.loads(encoded), ir)
        sdk.validate_scene_ir(ir)

    def test_render_config_overrides(self):
        ir, *_ = make_demo_ir(
            render_cfg={
                "width": 1280,
                "height": 720,
                "fps": 30,
                "frames": 90,
                "spp": 64,
                "bounces": 8,
                "denoise": False,
                "exposure": 0.75,
                "ignored_extra": "x",
            }
        )
        self.assertEqual(
            ir["render"],
            {
                "width": 1280,
                "height": 720,
                "fps": 30,
                "frames": 90,
                "spp": 64,
                "bounces": 8,
                "denoise": False,
                "exposure": 0.75,
            },
        )
        sdk.validate_scene_ir(ir)

    def test_render_config_validation(self):
        scene = sdk.Scene()
        camera = sdk.PerspectiveCamera()
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(scene, camera, render_cfg={"width": 0})
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(scene, camera, render_cfg={"height": -4})
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(scene, camera, render_cfg={"fps": 0})
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(scene, camera, render_cfg={"frames": 0})
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(scene, camera, render_cfg={"spp": 0})
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(scene, camera, render_cfg={"bounces": -1})
        with self.assertRaises(TypeError):
            sdk.SceneExporter.to_json(scene, camera, render_cfg={"denoise": 1})
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(scene, camera, render_cfg={"exposure": -0.5})
        with self.assertRaises(TypeError):
            sdk.SceneExporter.to_json(scene, camera, render_cfg=[("width", 10)])
        with self.assertRaises(TypeError):
            sdk.SceneExporter.to_json("not-a-scene", camera)
        with self.assertRaises(TypeError):
            sdk.SceneExporter.to_json(scene, "not-a-camera")

    def test_default_camera_and_empty_scene(self):
        scene = sdk.Scene()
        ir = sdk.SceneExporter.to_json(scene, None, None, None, None)
        self.assertEqual(ir["version"], 1)
        self.assertEqual(ir["camera"]["type"], "perspective")
        self.assertEqual(ir["camera"]["focus_dist"], 5.0)
        self.assertEqual(ir["objects"], [])
        self.assertEqual(ir["materials"], [])
        self.assertEqual(ir["lights"], [])
        self.assertEqual(ir["animations"], [])
        self.assertEqual(ir["render"]["frames"], 1)
        self.assertEqual(ir["render"]["exposure"], 1.0)
        sdk.validate_scene_ir(ir)

    def test_scene_lights_collected_and_explicit_override(self):
        scene = sdk.Scene()
        point = sdk.PointLight(intensity=2.0)
        rect = sdk.RectAreaLight(intensity=5.0, width=2, height=2)
        scene.add(point, rect)
        scene.add(point)  # duplicate ignored
        self.assertEqual(len(scene.lights), 2)
        ir = sdk.SceneExporter.to_json(scene, sdk.PerspectiveCamera())
        self.assertEqual([l["type"] for l in ir["lights"]], ["point", "rect_area"])
        ir_override = sdk.SceneExporter.to_json(
            scene, sdk.PerspectiveCamera(), lights=[sdk.DirectionalLight()]
        )
        self.assertEqual([l["type"] for l in ir_override["lights"]], ["directional"])
        ir_single = sdk.SceneExporter.to_json(
            scene, sdk.PerspectiveCamera(), lights=sdk.SpotLight()
        )
        self.assertEqual([l["type"] for l in ir_single["lights"]], ["spot"])
        ir_empty = sdk.SceneExporter.to_json(scene, sdk.PerspectiveCamera(), lights=[])
        self.assertEqual(ir_empty["lights"], [])

    def test_material_dedupe_and_auto_names(self):
        shared = sdk.MeshStandardMaterial(color="red")
        scene = sdk.Scene()
        mesh_a = sdk.Mesh(sdk.BoxGeometry(), shared, name="a")
        mesh_b = sdk.Mesh(sdk.SphereGeometry(), shared, name="b")
        scene.add(mesh_a, mesh_b)
        ir = sdk.SceneExporter.to_json(scene, sdk.PerspectiveCamera())
        self.assertEqual(len(ir["materials"]), 1)
        self.assertEqual(ir["materials"][0]["name"], "material_0")
        self.assertEqual(ir["objects"][0]["material"], "material_0")
        self.assertEqual(ir["objects"][1]["material"], "material_0")

        explicit = sdk.MeshStandardMaterial(color="blue", name="material_0")
        auto = sdk.MeshStandardMaterial(color="green", name="material_1")
        scene2 = sdk.Scene()
        scene2.add(
            sdk.Mesh(sdk.BoxGeometry(), explicit, name="c"),
            sdk.Mesh(sdk.BoxGeometry(), auto, name="d"),
            sdk.Mesh(sdk.BoxGeometry(), sdk.MeshStandardMaterial(color="white"), name="e"),
        )
        ir2 = sdk.SceneExporter.to_json(scene2, sdk.PerspectiveCamera())
        self.assertEqual(
            [m["name"] for m in ir2["materials"]],
            ["material_0", "material_1", "material_2"],
        )
        sdk.validate_scene_ir(ir2)

    def test_auto_object_names_and_duplicates(self):
        scene = sdk.Scene()
        first = sdk.Mesh(sdk.BoxGeometry())
        second = sdk.Mesh(sdk.BoxGeometry())
        group = sdk.Group()
        mesh_named_mesh_0 = sdk.Mesh(sdk.BoxGeometry(), name="Mesh_0")
        scene.add(first, group, second, mesh_named_mesh_0)
        ir = sdk.SceneExporter.to_json(scene, sdk.PerspectiveCamera())
        names = [o["name"] for o in ir["objects"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(names[0], "Mesh_1")
        self.assertEqual(names[1], "Group_0")
        self.assertEqual(names[2], "Mesh_2")
        self.assertEqual(names[3], "Mesh_0")
        self.assertIsNone(ir["objects"][2]["parent"])
        sdk.validate_scene_ir(ir)

        dup_scene = sdk.Scene()
        dup_scene.add(
            sdk.Mesh(sdk.BoxGeometry(), name="same"),
            sdk.Mesh(sdk.BoxGeometry(), name="same"),
        )
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(dup_scene, sdk.PerspectiveCamera())

        dup_mat_scene = sdk.Scene()
        dup_mat_scene.add(
            sdk.Mesh(sdk.BoxGeometry(), sdk.MeshStandardMaterial(name="mat")),
            sdk.Mesh(sdk.BoxGeometry(), sdk.MeshStandardMaterial(name="mat")),
        )
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(dup_mat_scene, sdk.PerspectiveCamera())

    def test_mesh_material_none_and_empty_group(self):
        scene = sdk.Scene()
        scene.add(sdk.Group(name="empty"))
        scene.add(sdk.Mesh(sdk.PlaneGeometry(10, 10), None, name="floor", rotation=(-1.5707963, 0, 0)))
        ir = sdk.SceneExporter.to_json(scene, sdk.PerspectiveCamera())
        self.assertEqual(ir["materials"], [])
        by_name = {o["name"]: o for o in ir["objects"]}
        self.assertIsNone(by_name["floor"]["material"])
        self.assertIsNone(by_name["empty"]["geometry"])
        self.assertEqual(by_name["floor"]["rotation"][0], -1.5707963)
        self.assertEqual(by_name["floor"]["geometry"]["type"], "plane")
        sdk.validate_scene_ir(ir)

    def test_orthographic_camera_in_exporter(self):
        scene = sdk.Scene()
        camera = sdk.OrthographicCamera(position=(0, 0, 8), target=(0, 0, 0), fov=35)
        ir = sdk.SceneExporter.to_json(scene, camera)
        self.assertEqual(ir["camera"]["type"], "ortho")
        self.assertEqual(ir["camera"]["fov"], 35.0)
        self.assertEqual(ir["camera"]["focus_dist"], 8.0)
        sdk.validate_scene_ir(ir)

    def test_string_and_file_export(self):
        scene = sdk.Scene(sky_top=0x112233)
        scene.add(sdk.Mesh(sdk.BoxGeometry(), sdk.MeshStandardMaterial(color="red"), name="cube"))
        camera = sdk.PerspectiveCamera()
        text = sdk.SceneExporter.to_json_string(scene, camera, [], [], {"width": 320})
        parsed = json.loads(text)
        self.assertEqual(parsed["render"]["width"], 320)
        self.assertEqual(
            sdk.SceneExporter.dumps(scene, camera, [], [], {"width": 320}),
            json.dumps(parsed, indent=2),
        )
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "scene.json"
            sdk.SceneExporter.save(out, scene, camera)
            saved = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(saved["version"], 1)
            sdk.validate_scene_ir(saved)


class TestAnimation(unittest.TestCase):
    def test_keyframe_track_vector_properties(self):
        for prop in ("position", "rotation", "scale", "camera_pos", "camera_target"):
            with self.subTest(prop=prop):
                track = sdk.KeyframeTrack(
                    "target",
                    prop,
                    [0, 1],
                    [(0, 0, 0), sdk.Vec3(1, 2, 3)],
                    easing="catmull_rom",
                )
                data = track.to_dict()
                self.assertEqual(data["target"], "target")
                self.assertEqual(data["property"], prop)
                self.assertEqual(data["easing"], "catmull_rom")
                self.assertEqual(data["times"], [0.0, 1.0])
                self.assertEqual(data["values"], [[0.0, 0.0, 0.0], [1.0, 2.0, 3.0]])
                self.assertEqual(track.property, prop)
                self.assertEqual(track.duration, 1.0)

    def test_keyframe_track_scalar_property_and_easings(self):
        for easing in ("linear", "ease_in_out", "spring", "catmull_rom"):
            with self.subTest(easing=easing):
                track = sdk.KeyframeTrack(
                    "Camera",
                    "focus_dist",
                    [0.0, 2.0],
                    [4.0, 1.5],
                    easing=easing,
                )
                data = track.to_dict()
                self.assertEqual(data["property"], "focus_dist")
                self.assertEqual(data["easing"], easing)
                self.assertEqual(data["values"], [4.0, 1.5])
        # Single-element list scalars and property keyword alias.
        track = sdk.KeyframeTrack(
            target_name="Camera",
            property="focus_dist",
            times=[0],
            values=[[2.5]],
        )
        self.assertEqual(track.to_dict()["values"], [2.5])

    def test_keyframe_track_validation(self):
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("", "position", [0], [(0, 0, 0)])
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("x", "opacity", [0], [(0, 0, 0)])
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("x", "position", [0], [(0, 0, 0)], easing="bounce")
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("x", "position", [], [])
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("x", "position", [0, 1], [(0, 0, 0)])
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("x", "position", [1, 0], [(0, 0, 0), (1, 1, 1)])
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("x", "position", [-1], [(0, 0, 0)])
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("x", "position", [0], [(0, 0)])
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("x", "focus_dist", [0], [(1, 2, 3)])
        with self.assertRaises(TypeError):
            sdk.KeyframeTrack("x", "position", "0", [(0, 0, 0)])
        with self.assertRaises(TypeError):
            sdk.KeyframeTrack("x", "position", [0], "abc")
        with self.assertRaises(TypeError):
            sdk.KeyframeTrack("x", "position", [0], [(0, 0, 0)], easing=1)
        with self.assertRaises(ValueError):
            sdk.KeyframeTrack("x", prop="position", property="rotation", times=[0], values=[(0, 0, 0)])

    def test_animation_clip_constructors_and_methods(self):
        t1 = sdk.KeyframeTrack("ball", "position", [0, 1], [(0, 0, 0), (0, 1, 0)])
        t2 = sdk.KeyframeTrack("ball", "scale", [0, 1], [(1, 1, 1), (2, 2, 2)])
        clip_a = sdk.AnimationClip([t1, t2])
        self.assertEqual(clip_a.tracks, [t1, t2])
        self.assertEqual(len(clip_a), 2)
        self.assertEqual(clip_a[1], t2)
        self.assertEqual(list(clip_a), [t1, t2])
        self.assertEqual(clip_a.duration, 1.0)

        clip_b = sdk.AnimationClip("walk", [t1])
        self.assertEqual(clip_b.name, "walk")
        self.assertEqual(clip_b.tracks, [t1])

        clip_c = sdk.AnimationClip("walk", 2.0, [t1, t2])
        self.assertEqual(clip_c.name, "walk")
        self.assertEqual(clip_c.duration, 2.0)

        clip_d = sdk.AnimationClip(tracks=[t1], name="named", duration=3.5)
        self.assertEqual(clip_d.duration, 3.5)
        clip_d.duration = 4.0
        self.assertEqual(clip_d.duration, 4.0)

        clip_e = sdk.AnimationClip(t2)
        self.assertEqual(clip_e.tracks, [t2])
        clip_e.add_track(t1)
        self.assertEqual(clip_e.tracks, [t2, t1])
        clip_e.add(t2).add(t1)
        self.assertEqual(len(clip_e), 4)
        with self.assertRaises(TypeError):
            clip_e.add_track("nope")
        with self.assertRaises(TypeError):
            sdk.AnimationClip(123)
        with self.assertRaises(TypeError):
            sdk.AnimationClip([t1], 2.0, [t2], "extra")
        with self.assertRaises(ValueError):
            sdk.AnimationClip(duration=-1)

    def test_animation_clip_export_flattening(self):
        scene = sdk.Scene()
        ball = sdk.Mesh(sdk.SphereGeometry(), sdk.MeshStandardMaterial(), name="ball")
        scene.add(ball)
        t1 = sdk.KeyframeTrack("ball", "position", [0, 1], [(0, 0, 0), (0, 1, 0)])
        t2 = sdk.KeyframeTrack("ball", "rotation", [0, 1], [(0, 0, 0), (0, 3, 0)])
        t3 = sdk.KeyframeTrack("Camera", "camera_target", [0, 1], [(0, 0, 0), (0, 0, 1)])
        t4 = sdk.KeyframeTrack("Camera", "focus_dist", [0, 1], [5, 2])
        clips = [sdk.AnimationClip("a", [t1, t2]), sdk.AnimationClip("b", [t3])]
        ir = sdk.SceneExporter.to_json(
            scene, sdk.PerspectiveCamera(), None, clips + [t4]
        )
        self.assertEqual(
            [a["property"] for a in ir["animations"]],
            ["position", "rotation", "camera_target", "focus_dist"],
        )
        # Track passed directly (not inside a list) also works.
        ir_direct = sdk.SceneExporter.to_json(
            scene, sdk.PerspectiveCamera(), None, t1
        )
        self.assertEqual(len(ir_direct["animations"]), 1)
        # Generator input works.
        ir_gen = sdk.SceneExporter.to_json(
            scene, sdk.PerspectiveCamera(), None, (t for t in [t1])
        )
        self.assertEqual(len(ir_gen["animations"]), 1)
        # Empty / None animations exports empty list.
        ir_none = sdk.SceneExporter.to_json(scene, sdk.PerspectiveCamera(), None, None)
        self.assertEqual(ir_none["animations"], [])
        sdk.validate_scene_ir(ir)

    def test_animation_target_validation(self):
        scene = sdk.Scene()
        scene.add(sdk.Mesh(sdk.SphereGeometry(), name="ball"))
        missing = sdk.KeyframeTrack("ghost", "position", [0, 1], [(0, 0, 0), (1, 1, 1)])
        with self.assertRaises(ValueError):
            sdk.SceneExporter.to_json(scene, sdk.PerspectiveCamera(), None, [missing])
        camera_track = sdk.KeyframeTrack("whatever", "camera_pos", [0, 1], [(0, 0, 5), (1, 0, 5)])
        ir = sdk.SceneExporter.to_json(scene, sdk.PerspectiveCamera(), None, camera_track)
        self.assertEqual(ir["animations"][0]["target"], "whatever")
        with self.assertRaises(TypeError):
            sdk.SceneExporter.to_json(scene, sdk.PerspectiveCamera(), None, ["bad"])


class TestSceneIRValidation(unittest.TestCase):
    def setUp(self):
        self.ir, *_ = make_demo_ir()
        sdk.validate_scene_ir(self.ir)

    def mutate(self, callback):
        data = copy.deepcopy(self.ir)
        callback(data)
        with self.assertRaises(ValueError):
            sdk.validate_scene_ir(data)

    def test_valid_ir_passes(self):
        self.assertIsNone(sdk.validate_scene_ir(self.ir))
        minimal = {
            "version": 1,
            "render": {
                "width": 16,
                "height": 16,
                "fps": 24,
                "frames": 1,
                "spp": 1,
                "bounces": 0,
                "denoise": False,
                "exposure": 1.0,
            },
            "camera": {
                "type": "ortho",
                "fov": 45.0,
                "position": [0.0, 0.0, 5.0],
                "target": [0.0, 0.0, 0.0],
                "aperture": 0.0,
                "focus_dist": 5.0,
            },
            "environment": {"sky_top": [0, 0, 0], "sky_bottom": [1, 1, 1]},
            "lights": [],
            "materials": [],
            "objects": [],
            "animations": [],
        }
        self.assertIsNone(sdk.validate_scene_ir(minimal))

    def test_top_level_schema_errors(self):
        self.mutate(lambda d: d.__setitem__("version", 2))
        self.mutate(lambda d: d.__setitem__("version", True))
        self.mutate(lambda d: d.pop("lights"))
        self.mutate(lambda d: d.__setitem__("extra", 1))
        self.mutate(lambda d: d.__setitem__("objects", {}))
        self.mutate(lambda d: d.__setitem__("render", []))

    def test_render_errors(self):
        self.mutate(lambda d: d["render"].__setitem__("width", 0))
        self.mutate(lambda d: d["render"].__setitem__("height", -5))
        self.mutate(lambda d: d["render"].__setitem__("fps", 1.5))
        self.mutate(lambda d: d["render"].__setitem__("frames", 0))
        self.mutate(lambda d: d["render"].__setitem__("spp", "16"))
        self.mutate(lambda d: d["render"].__setitem__("bounces", -1))
        self.mutate(lambda d: d["render"].__setitem__("denoise", "yes"))
        self.mutate(lambda d: d["render"].__setitem__("exposure", -1.0))
        self.mutate(lambda d: d["render"].pop("spp"))

    def test_camera_and_environment_errors(self):
        self.mutate(lambda d: d["camera"].__setitem__("type", "fisheye"))
        self.mutate(lambda d: d["camera"].__setitem__("fov", 0))
        self.mutate(lambda d: d["camera"].__setitem__("fov", 181))
        self.mutate(lambda d: d["camera"].__setitem__("position", [1, 2]))
        self.mutate(lambda d: d["camera"].__setitem__("aperture", -0.1))
        self.mutate(lambda d: d["camera"].__setitem__("focus_dist", -1))
        self.mutate(lambda d: d["environment"].__setitem__("sky_top", [2, 0, 0]))
        self.mutate(lambda d: d["environment"].__setitem__("sky_bottom", [0, 0]))
        self.mutate(lambda d: d["environment"].pop("sky_bottom"))

    def test_light_errors(self):
        self.mutate(lambda d: d["lights"][0].__setitem__("type", "laser"))
        self.mutate(lambda d: d["lights"][0].__setitem__("position", [1, 2, 3, 4]))
        self.mutate(lambda d: d["lights"][0].__setitem__("color", [1.5, 0, 0]))
        self.mutate(lambda d: d["lights"][0].__setitem__("intensity", -1))
        self.mutate(lambda d: d["lights"][0].__setitem__("width", 0))
        self.mutate(lambda d: d["lights"][1].__setitem__("radius", -0.1))
        self.mutate(lambda d: d["lights"][0].pop("radius"))

    def test_material_errors(self):
        self.mutate(lambda d: d["materials"][0].__setitem__("texture", "brick"))
        self.mutate(lambda d: d["materials"][0].__setitem__("roughness", 1.5))
        self.mutate(lambda d: d["materials"][0].__setitem__("metalness", -0.1))
        self.mutate(lambda d: d["materials"][0].__setitem__("transmission", 2))
        self.mutate(lambda d: d["materials"][0].__setitem__("ior", 0.5))
        self.mutate(lambda d: d["materials"][0].__setitem__("clearcoat", 1.1))
        self.mutate(lambda d: d["materials"][0].__setitem__("attenuation", [2, 2, 2]))
        self.mutate(lambda d: d["materials"][0].__setitem__("bump", -1))
        self.mutate(lambda d: d["materials"][0].__setitem__("emissive", [-1, 0, 0]))
        self.mutate(lambda d: d["materials"][1].__setitem__("name", d["materials"][0]["name"]))
        self.mutate(lambda d: d["materials"][0].pop("name"))

    def test_object_errors(self):
        self.mutate(lambda d: d["objects"][2].__setitem__("parent", "does_not_exist"))
        self.mutate(lambda d: d["objects"][2].__setitem__("parent", "ball"))
        self.mutate(lambda d: d["objects"][0].__setitem__("parent", "lens"))
        self.mutate(lambda d: d["objects"][2].__setitem__("material", "missing_mat"))
        self.mutate(lambda d: d["objects"][2].__setitem__("position", [1, 2]))
        self.mutate(lambda d: d["objects"][2]["geometry"].__setitem__("type", "torus_knot"))
        self.mutate(lambda d: d["objects"][2]["geometry"].__setitem__("radius", -1))
        self.mutate(lambda d: d["objects"][2]["geometry"].__setitem__("width_segments", 0))
        self.mutate(lambda d: d["objects"][2]["geometry"].pop("height_segments"))
        self.mutate(lambda d: d["objects"][2].__setitem__("geometry", "sphere"))
        self.mutate(lambda d: d["objects"][0].__setitem__("material", "red"))
        self.mutate(lambda d: d["objects"].append(copy.deepcopy(d["objects"][2])))
        # Parent cycle.
        def make_cycle(d):
            d["objects"][0]["parent"] = "pivot"
        self.mutate(make_cycle)

    def test_animation_errors(self):
        self.mutate(lambda d: d["animations"][0].__setitem__("property", "scale_x"))
        self.mutate(lambda d: d["animations"][0].__setitem__("easing", "bounce"))
        self.mutate(lambda d: d["animations"][0].__setitem__("target", "ghost"))
        self.mutate(lambda d: d["animations"][0].__setitem__("times", []))
        self.mutate(lambda d: d["animations"][0].__setitem__("times", [0.0, 0.5]))
        self.mutate(lambda d: d["animations"][0].__setitem__("times", [-1.0, 0.0, 1.0]))
        self.mutate(
            lambda d: d["animations"][0].__setitem__("times", [0.0, 1.0, 0.5])
        )
        self.mutate(
            lambda d: d["animations"][0].__setitem__("values", [(0, 0, 0), (0, 0, 0), (0, 0)])
        )
        self.mutate(
            lambda d: d["animations"][2].__setitem__("values", [7.5, [1.0]])
        )
        self.mutate(lambda d: d["animations"][0].pop("easing"))


class TestCLI(unittest.TestCase):
    def make_scene_file(self, tmpdir, width=32, height=32, fps=24, frames=1):
        scene_path = Path(tmpdir) / "scene.json"
        scene_path.write_text(
            json.dumps(
                {
                    "render": {
                        "width": width,
                        "height": height,
                        "fps": fps,
                        "frames": frames,
                        "spp": 1,
                        "bounces": 1,
                        "denoise": False,
                        "exposure": 1.0,
                    }
                }
            ),
            encoding="utf-8",
        )
        return scene_path

    def make_fake_native(self, tmpdir, body, name="fake_native.py"):
        script = Path(tmpdir) / name
        script.write_text("#!/usr/bin/env python3\n" + body, encoding="utf-8")
        script.chmod(0o755)
        return script

    def test_load_render_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene_path = self.make_scene_file(tmp, width=80, height=60, fps=12, frames=5)
            config = cli.load_render_config(scene_path)
            self.assertEqual(
                config, {"width": 80, "height": 60, "fps": 12, "frames": 5}
            )
            defaults_path = Path(tmp) / "defaults.json"
            defaults_path.write_text(json.dumps({"render": {}}), encoding="utf-8")
            self.assertEqual(
                cli.load_render_config(defaults_path),
                {"width": 640, "height": 360, "fps": 24, "frames": 1},
            )
            with self.assertRaises(FileNotFoundError):
                cli.load_render_config(Path(tmp) / "missing.json")
            bad_path = Path(tmp) / "bad.json"
            bad_path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(ValueError):
                cli.load_render_config(bad_path)
            no_render = Path(tmp) / "norender.json"
            no_render.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                cli.load_render_config(no_render)
            zero = Path(tmp) / "zero.json"
            zero.write_text(json.dumps({"render": {"width": 0}}), encoding="utf-8")
            with self.assertRaises(ValueError):
                cli.load_render_config(zero)

    def test_raw_frame_to_ppm(self):
        ppm = cli.raw_frame_to_ppm(b"\x01\x02\x03\x04\x05\x06", 2, 1)
        self.assertEqual(ppm, b"P6\n2 1\n255\n\x01\x02\x03\x04\x05\x06")
        with self.assertRaises(ValueError):
            cli.raw_frame_to_ppm(b"\x00", 2, 1)
        with self.assertRaises(ValueError):
            cli.raw_frame_to_ppm(b"", 0, 1)

    def test_command_builders(self):
        mp4_cmd = cli.build_mp4_command("out.mp4", 640, 360, 24, frames=48, ffmpeg="ffmpeg")
        self.assertEqual(mp4_cmd[0], "ffmpeg")
        self.assertIn("-f", mp4_cmd)
        self.assertEqual(mp4_cmd[mp4_cmd.index("-f") + 1], "rawvideo")
        self.assertEqual(mp4_cmd[mp4_cmd.index("-pix_fmt") + 1], "rgb24")
        self.assertEqual(mp4_cmd[mp4_cmd.index("-video_size") + 1], "640x360")
        self.assertEqual(mp4_cmd[mp4_cmd.index("-framerate") + 1], "24")
        self.assertEqual(mp4_cmd[mp4_cmd.index("-frames:v") + 1], "48")
        self.assertEqual(mp4_cmd[-1], "out.mp4")
        self.assertIn("libx264", mp4_cmd)
        no_limit = cli.build_mp4_command("out.mp4", 16, 16, 24)
        self.assertNotIn("-frames:v", no_limit)
        png_cmd = cli.build_png_command("out.png", ffmpeg="/usr/bin/ffmpeg")
        self.assertEqual(png_cmd[0], "/usr/bin/ffmpeg")
        self.assertEqual(png_cmd[png_cmd.index("-vcodec") + 1], "ppm")
        self.assertEqual(png_cmd[-1], "out.png")
        with self.assertRaises(ValueError):
            cli.build_mp4_command("out.mp4", 0, 10, 24)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_cli_png_from_raw_and_ppm(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene_path = self.make_scene_file(tmp, width=16, height=16, frames=1)
            raw_script = self.make_fake_native(
                tmp,
                "import sys\n"
                "w, h = 16, 16\n"
                "data = bytes((i * 11 + 7) % 256 for i in range(w * h * 3))\n"
                "sys.stdout.buffer.write(data)\n",
                name="fake_raw.py",
            )
            out_png = Path(tmp) / "raw.png"
            env = {cli.NATIVE_BIN_ENV: str(raw_script)}
            with mock.patch.dict(os.environ, env, clear=False):
                rc = cli.main(["render", str(scene_path), "--out", str(out_png)])
            self.assertEqual(rc, 0)
            self.assertTrue(out_png.exists())
            self.assertTrue(out_png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

            ppm_script = self.make_fake_native(
                tmp,
                "import sys\n"
                "sys.stdout.buffer.write(b'P6\\n16 16\\n255\\n' + bytes((i * 13) % 256 for i in range(16 * 16 * 3)))\n",
                name="fake_ppm.py",
            )
            out_ppm_png = Path(tmp) / "ppm.png"
            env = {cli.NATIVE_BIN_ENV: str(ppm_script)}
            with mock.patch.dict(os.environ, env, clear=False):
                rc = cli.main(["render", str(scene_path), "--out", str(out_ppm_png)])
            self.assertEqual(rc, 0)
            self.assertTrue(ppm_script.exists())
            self.assertTrue(out_ppm_png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_cli_mp4_video_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene_path = self.make_scene_file(
                tmp, width=32, height=32, fps=24, frames=2
            )
            script = self.make_fake_native(
                tmp,
                "import sys\n"
                "w, h, n = 32, 32, 2\n"
                "out = bytearray()\n"
                "for f in range(n):\n"
                "    out.extend(bytes(((i + f * 97) * 17) % 256 for i in range(w * h * 3)))\n"
                "sys.stdout.buffer.write(bytes(out))\n",
                name="fake_video.py",
            )
            out_mp4 = Path(tmp) / "out.mp4"
            env = {cli.NATIVE_BIN_ENV: str(script)}
            with mock.patch.dict(os.environ, env, clear=False):
                rc = cli.main(["render", str(scene_path), "--out", str(out_mp4)])
            self.assertEqual(rc, 0)
            self.assertTrue(out_mp4.exists())
            data = out_mp4.read_bytes()
            self.assertGreater(len(data), 100)
            self.assertIn(b"ftyp", data[:64])

    def test_cli_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            scene_path = self.make_scene_file(tmp, width=8, height=8)
            out_dir = Path(tmp) / "renders"
            out_bad = out_dir / "out.gif"
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                rc = cli.main(["render", str(scene_path), "--out", str(out_bad)])
            self.assertEqual(rc, 1)
            self.assertIn("expected .mp4 or .png", stderr.getvalue())
            self.assertFalse(out_bad.exists())

            script = self.make_fake_native(tmp, "import sys\nsys.exit(3)\n")
            out_png = out_dir / "fail.png"
            stderr = io.StringIO()
            env = {cli.NATIVE_BIN_ENV: str(script)}
            with mock.patch.dict(os.environ, env, clear=False):
                with redirect_stderr(stderr):
                    rc = cli.main(["render", str(scene_path), "--out", str(out_png)])
            self.assertEqual(rc, 1)
            self.assertIn("status 3", stderr.getvalue())

            env = {cli.NATIVE_BIN_ENV: str(Path(tmp) / "no_such_native")}
            stderr = io.StringIO()
            with mock.patch.dict(os.environ, env, clear=False):
                with redirect_stderr(stderr):
                    rc = cli.main(["render", str(scene_path), "--out", str(out_dir / "x.png")])
            self.assertEqual(rc, 1)
            self.assertIn("native renderer not found", stderr.getvalue())

            stderr = io.StringIO()
            with redirect_stderr(stderr):
                rc = cli.main(["render", str(Path(tmp) / "missing.json"), "--out", str(out_dir / "x.png")])
            self.assertEqual(rc, 1)
            self.assertIn("not found", stderr.getvalue())

            script_empty = self.make_fake_native(tmp, "pass\n", name="empty_native.py")
            stderr = io.StringIO()
            env = {cli.NATIVE_BIN_ENV: str(script_empty)}
            with mock.patch.dict(os.environ, env, clear=False):
                with redirect_stderr(stderr):
                    rc = cli.main(["render", str(scene_path), "--out", str(out_dir / "empty.png")])
            self.assertEqual(rc, 1)
            self.assertIn("no output", stderr.getvalue())

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_cli_accepts_sdk_exported_scene(self):
        with tempfile.TemporaryDirectory() as tmp:
            ir, *_ = make_demo_ir(
                render_cfg={"width": 16, "height": 16, "fps": 24, "frames": 1},
                include_animations=False,
            )
            sdk.validate_scene_ir(ir)
            scene_path = Path(tmp) / "exported_scene.json"
            scene_path.write_text(json.dumps(ir), encoding="utf-8")
            script = self.make_fake_native(
                tmp,
                "import sys\n"
                "sys.stdout.buffer.write(bytes((i * 5) % 256 for i in range(16 * 16 * 3)))\n",
                name="fake_sdk_scene.py",
            )
            out_png = Path(tmp) / "sdk_scene.png"
            env = {cli.NATIVE_BIN_ENV: str(script)}
            with mock.patch.dict(os.environ, env, clear=False):
                rc = cli.main(["render", str(scene_path), "--out", str(out_png)])
            self.assertEqual(rc, 0)
            self.assertTrue(out_png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
