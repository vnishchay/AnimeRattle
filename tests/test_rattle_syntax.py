#!/usr/bin/env python3
"""Scene IR v1 and Rattle crate verifier tests for AnimeRattle.

Run with:
    python3 -m unittest /home/alfred/AnimeRattle/tests/test_rattle_syntax.py
"""

from __future__ import annotations

import importlib.util
import json
import math
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCENES_DIR = ROOT / "scenes"
RATTLE_DIR = ROOT / "rattle"

SCENE_FILES = (
    "pbr_materials.json",
    "studio_cornell.json",
    "hierarchical_rig.json",
    "foodtech_hero.json",
)

RENDER_KEYS = {"width", "height", "fps", "frames", "spp", "bounces", "denoise", "exposure"}
CAMERA_KEYS = {"type", "fov", "position", "target", "aperture", "focus_dist"}
ENV_KEYS = {"sky_top", "sky_bottom"}
LIGHT_KEYS = {"type", "position", "target", "color", "intensity", "width", "height", "radius"}
MATERIAL_KEYS = {
    "name", "color", "roughness", "metalness", "emissive", "transmission",
    "ior", "clearcoat", "attenuation", "texture", "bump",
}
OBJECT_KEYS = {"name", "parent", "geometry", "material", "position", "rotation", "scale"}
ANIM_KEYS = {"target", "property", "easing", "times", "values"}

TEXTURE_TYPES = {"none", "checker", "marble", "wood", "noise"}
EASINGS = {"linear", "ease_in_out", "spring", "catmull_rom"}
ANIM_PROPS = {"position", "rotation", "scale", "camera_pos", "camera_target", "focus_dist"}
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

THREEJS_PARITY_SYMBOLS = {
    "vector2", "vector3", "vector4", "matrix3", "matrix4", "quaternion", "euler",
    "color", "box3", "sphere", "ray", "plane", "frustum", "object3d", "scene",
    "mesh", "group", "camera", "perspectivecamera", "orthographiccamera",
    "buffergeometry", "boxgeometry", "spheregeometry", "torusgeometry",
    "planedgeometry", "cylindergometry", "conegometry", "capsulegeometry",
    "material", "meshbasicmaterial", "meshstandardmaterial", "meshphysicalmaterial",
    "texture", "light", "ambientlight", "directionallight", "pointlight",
    "rectarealight", "spotlight", "hemisphericallight", "animationclip",
    "animationmixer", "keyframetrack", "vector3keyframetrack",
    "quaternionkeyframetrack", "propertybinding", "webglrenderer", "renderer",
    "clock", "raycaster", "bvh", "bvhnode", "aabb", "onb", "sampler", "rng",
    "ggx", "fresnel", "metalworkflow", "dielectric", "beerlambert",
    "thinlenscamera",
}


def is_num(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_vec3(value) -> bool:
    return isinstance(value, list) and len(value) == 3 and all(is_num(v) for v in value)


def is_color(value, *, allow_hdr: bool = False) -> bool:
    if not is_vec3(value) or any(c < 0 for c in value):
        return False
    return allow_hdr or all(c <= 1.0 + 1e-9 for c in value)


def is_warm(color) -> bool:
    return color[0] > color[2]


def is_cool(color) -> bool:
    return color[2] > color[0]


# ---------------------------------------------------------------------------
# Independent Scene IR v1 validator (mirrors cli/animerattle_sdk.py)
# ---------------------------------------------------------------------------

def validate_scene_ir(scene: dict, label: str) -> list[str]:
    errors: list[str] = []

    def err(msg: str) -> None:
        errors.append(f"{label}: {msg}")

    if not isinstance(scene, dict):
        return [f"{label}: root is not a JSON object"]

    expected_top = {"version", "render", "camera", "environment", "lights",
                    "materials", "objects", "animations"}
    if set(scene.keys()) != expected_top:
        err(f"top-level keys mismatch: missing={sorted(expected_top - scene.keys())} "
            f"extra={sorted(scene.keys() - expected_top)}")
    if not is_int(scene.get("version")) or scene.get("version") != 1:
        err("version must be integer 1")

    duration = 1.0
    rnd = scene.get("render")
    if not isinstance(rnd, dict):
        err("render missing/not object")
    else:
        if set(rnd.keys()) != RENDER_KEYS:
            err(f"render keys mismatch: {sorted(rnd.keys())}")
        for key in ("width", "height", "fps", "frames", "spp"):
            if not is_int(rnd.get(key)) or rnd[key] < 1:
                err(f"render.{key} must be positive int")
        if not is_int(rnd.get("bounces")) or rnd["bounces"] < 0:
            err("render.bounces must be int >= 0")
        if not isinstance(rnd.get("denoise"), bool):
            err("render.denoise must be bool")
        if not is_num(rnd.get("exposure")) or rnd["exposure"] < 0:
            err("render.exposure must be >= 0")
        if is_int(rnd.get("fps")) and is_int(rnd.get("frames")) and rnd["fps"] > 0 and rnd["frames"] > 0:
            duration = rnd["frames"] / rnd["fps"]

    cam = scene.get("camera")
    if not isinstance(cam, dict):
        err("camera missing/not object")
    else:
        if set(cam.keys()) != CAMERA_KEYS:
            err(f"camera keys mismatch: {sorted(cam.keys())}")
        if cam.get("type") not in {"perspective", "ortho"}:
            err(f"camera.type invalid: {cam.get('type')}")
        fov = cam.get("fov")
        if not is_num(fov) or not (0 < fov <= 180):
            err("camera.fov out of range")
        if not is_vec3(cam.get("position")):
            err("camera.position must be vec3")
        if not is_vec3(cam.get("target")):
            err("camera.target must be vec3")
        ap = cam.get("aperture")
        if not is_num(ap) or ap < 0:
            err("camera.aperture must be >= 0")
        fd = cam.get("focus_dist")
        if not is_num(fd) or fd < 0:
            err("camera.focus_dist must be >= 0")

    env = scene.get("environment")
    if not isinstance(env, dict):
        err("environment missing/not object")
    else:
        if set(env.keys()) != ENV_KEYS:
            err(f"environment keys mismatch: {sorted(env.keys())}")
        for key in ENV_KEYS:
            if not is_color(env.get(key)):
                err(f"environment.{key} must be RGB vec3 in [0, 1]")

    lights = scene.get("lights")
    if not isinstance(lights, list):
        err("lights must be list")
    else:
        for i, lt in enumerate(lights):
            if not isinstance(lt, dict) or set(lt.keys()) != LIGHT_KEYS:
                err(f"lights[{i}] keys mismatch")
                if not isinstance(lt, dict):
                    continue
            if lt.get("type") not in {"rect_area", "directional", "point", "spot"}:
                err(f"lights[{i}].type invalid: {lt.get('type')}")
            for key in ("position", "target"):
                if not is_vec3(lt.get(key)):
                    err(f"lights[{i}].{key} must be vec3")
            if not is_color(lt.get("color")):
                err(f"lights[{i}].color must be RGB vec3 in [0, 1]")
            for key in ("intensity", "width", "height", "radius"):
                if not is_num(lt.get(key)) or lt[key] < 0:
                    err(f"lights[{i}].{key} must be >= 0")
            if lt.get("type") == "rect_area":
                if not is_num(lt.get("width")) or lt["width"] <= 0:
                    err(f"lights[{i}].width must be > 0")
                if not is_num(lt.get("height")) or lt["height"] <= 0:
                    err(f"lights[{i}].height must be > 0")

    mats = scene.get("materials")
    material_names: set[str] = set()
    if not isinstance(mats, list):
        err("materials must be list")
    else:
        for i, mat in enumerate(mats):
            if not isinstance(mat, dict) or set(mat.keys()) != MATERIAL_KEYS:
                err(f"materials[{i}] keys mismatch")
                if not isinstance(mat, dict):
                    continue
            name = mat.get("name")
            if not isinstance(name, str) or not name.strip():
                err(f"materials[{i}].name invalid")
            elif name in material_names:
                err(f"materials[{i}] duplicate name '{name}'")
            else:
                material_names.add(name)
            if not is_color(mat.get("color")):
                err(f"materials[{i}].color must be RGB vec3 in [0, 1]")
            if not is_color(mat.get("emissive"), allow_hdr=True):
                err(f"materials[{i}].emissive must be non-negative RGB vec3")
            for key in ("roughness", "metalness", "transmission", "clearcoat"):
                if not is_num(mat.get(key)) or not (0.0 <= mat[key] <= 1.0):
                    err(f"materials[{i}].{key} must be within [0, 1]")
            if not is_num(mat.get("ior")) or mat["ior"] < 1.0:
                err(f"materials[{i}].ior must be >= 1")
            if not is_color(mat.get("attenuation")):
                err(f"materials[{i}].attenuation must be RGB vec3 in [0, 1]")
            if mat.get("texture") not in TEXTURE_TYPES:
                err(f"materials[{i}].texture must be one of {sorted(TEXTURE_TYPES)}")
            if not is_num(mat.get("bump")) or mat["bump"] < 0:
                err(f"materials[{i}].bump must be >= 0")

    objs = scene.get("objects")
    object_names: set[str] = set()
    object_map: dict[str, dict] = {}
    if not isinstance(objs, list):
        err("objects must be list")
    else:
        for i, o in enumerate(objs):
            if not isinstance(o, dict) or set(o.keys()) != OBJECT_KEYS:
                err(f"objects[{i}] keys mismatch")
                if not isinstance(o, dict):
                    continue
            name = o.get("name")
            if not isinstance(name, str) or not name.strip():
                err(f"objects[{i}].name invalid")
                continue
            if name in object_names:
                err(f"objects[{i}] duplicate name '{name}'")
                continue
            object_names.add(name)
            object_map[name] = o

            geom = o.get("geometry")
            mat_name = o.get("material")
            if mat_name is not None and not isinstance(mat_name, str):
                err(f"objects[{i}].material must be string or null")
            if geom is None:
                if mat_name is not None:
                    err(f"objects[{i}] null geometry cannot have material")
            elif not isinstance(geom, dict):
                err(f"objects[{i}].geometry must be object or null")
            else:
                gt = geom.get("type")
                if gt not in GEOMETRY_PARAMS:
                    err(f"objects[{i}].geometry.type invalid: {gt}")
                else:
                    expected_keys = ("type",) + GEOMETRY_PARAMS[gt]
                    if set(geom.keys()) != set(expected_keys):
                        err(f"objects[{i}] geometry keys mismatch, expected {list(expected_keys)}")
                    for pname in GEOMETRY_PARAMS[gt]:
                        pval = geom.get(pname)
                        if pname == "detail":
                            if not is_int(pval) or pval < 0:
                                err(f"objects[{i}].geometry.detail invalid")
                        elif pname in SEGMENT_PARAMS:
                            if not is_int(pval) or pval < 1:
                                err(f"objects[{i}].geometry.{pname} invalid")
                        elif pname == "length":
                            if not is_num(pval) or pval < 0:
                                err(f"objects[{i}].geometry.length invalid")
                        elif pname in ("radius_top", "radius_bottom"):
                            if not is_num(pval) or pval < 0:
                                err(f"objects[{i}].geometry.{pname} invalid")
                        else:
                            if not is_num(pval) or pval <= 0:
                                err(f"objects[{i}].geometry.{pname} invalid")

            mname = o.get("material")
            if isinstance(mname, str) and mname not in material_names:
                err(f"objects[{i}] unknown material '{mname}'")
            for key in ("position", "rotation", "scale"):
                if not is_vec3(o.get(key)):
                    err(f"objects[{i}].{key} must be vec3")
            parent = o.get("parent")
            if parent is not None and (not isinstance(parent, str) or not parent):
                err(f"objects[{i}].parent must be non-empty string or null")

        for name, o in object_map.items():
            parent = o.get("parent")
            if isinstance(parent, str):
                if parent == name:
                    err(f"object '{name}' cannot be its own parent")
                elif parent not in object_names:
                    err(f"object '{name}' unknown parent '{parent}'")

        for name in object_names:
            seen: set[str] = set()
            cur: str | None = name
            while isinstance(cur, str) and cur in object_map:
                if cur in seen:
                    err(f"parent cycle at '{cur}'")
                    break
                seen.add(cur)
                parent = object_map[cur].get("parent")
                cur = parent if isinstance(parent, str) else None

    anims = scene.get("animations")
    if not isinstance(anims, list):
        err("animations must be list")
    else:
        for i, an in enumerate(anims):
            if not isinstance(an, dict) or set(an.keys()) != ANIM_KEYS:
                err(f"animations[{i}] keys mismatch")
                if not isinstance(an, dict):
                    continue
            target = an.get("target")
            if not isinstance(target, str) or not target.strip():
                err(f"animations[{i}].target must be non-empty string")
            prop = an.get("property")
            if prop not in ANIM_PROPS:
                err(f"animations[{i}].property invalid: {prop}")
            if prop in {"position", "rotation", "scale"} and target not in object_names:
                err(f"animations[{i}].target '{target}' must be an object")
            if an.get("easing") not in EASINGS:
                err(f"animations[{i}].easing invalid: {an.get('easing')}")
            times = an.get("times")
            values = an.get("values")
            if not isinstance(times, list) or not times or not all(is_num(t) for t in times):
                err(f"animations[{i}].times must be non-empty numbers")
                continue
            if any(t < 0 for t in times):
                err(f"animations[{i}].times must be >= 0")
            if any(times[j] > times[j + 1] for j in range(len(times) - 1)):
                err(f"animations[{i}].times must be non-decreasing")
            if times[-1] > duration + 1e-5:
                err(f"animations[{i}].times out of clip range [0, {duration}]")
            if not isinstance(values, list) or len(values) != len(times):
                err(f"animations[{i}] times/values length mismatch")
                continue
            if prop == "focus_dist":
                if not all(is_num(v) for v in values):
                    err(f"animations[{i}] scalar values expected")
            elif not all(is_vec3(v) for v in values):
                err(f"animations[{i}] vec3 values expected")

    return errors


class SceneIRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scenes = {}
        for name in SCENE_FILES:
            path = SCENES_DIR / name
            if path.is_file():
                cls.scenes[name] = json.loads(path.read_text(encoding="utf-8"))

    def require_scene(self, name: str) -> dict:
        self.assertIn(name, self.scenes, f"missing scene file {name}")
        return self.scenes[name]

    def test_all_scene_files_exist_and_parse(self):
        self.assertTrue(SCENES_DIR.is_dir(), "scenes/ directory missing")
        self.assertTrue((SCENES_DIR / "build_scenes.py").is_file(),
                        "scenes/build_scenes.py missing")
        for name in SCENE_FILES:
            with self.subTest(scene=name):
                path = SCENES_DIR / name
                self.assertTrue(path.is_file(), f"{name} not generated")
                data = json.loads(path.read_text(encoding="utf-8"))
                self.assertIsInstance(data, dict)

    def test_scene_ir_v1_schema(self):
        for name in SCENE_FILES:
            with self.subTest(scene=name):
                scene = self.require_scene(name)
                errors = validate_scene_ir(scene, name)
                self.assertEqual(errors, [], "\n".join(errors))

    def test_scenes_pass_cli_sdk_validator(self):
        sdk_path = ROOT / "cli" / "animerattle_sdk.py"
        if not sdk_path.is_file():
            self.skipTest("cli/animerattle_sdk.py not present")
        spec = importlib.util.spec_from_file_location("animerattle_sdk_under_test", sdk_path)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for name in SCENE_FILES:
            with self.subTest(scene=name):
                scene = self.require_scene(name)
                module.validate_scene_ir(scene)

    def test_build_script_reproduces_valid_scenes(self):
        proc = subprocess.run(
            [sys.executable, str(SCENES_DIR / "build_scenes.py")],
            cwd=str(ROOT), capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        for name in SCENE_FILES:
            self.assertTrue((SCENES_DIR / name).is_file(), f"{name} missing after build")
            data = json.loads((SCENES_DIR / name).read_text(encoding="utf-8"))
            self.assertEqual(validate_scene_ir(data, name), [])

    def test_pbr_materials_scene(self):
        scene = self.require_scene("pbr_materials.json")
        rnd = scene["render"]
        self.assertEqual((rnd["width"], rnd["height"]), (640, 400))
        self.assertEqual(rnd["frames"], 1)
        self.assertEqual(rnd["spp"], 48)
        self.assertTrue(rnd["denoise"])
        self.assertEqual(scene["animations"], [])

        mats = scene["materials"]
        by_name = {m["name"]: m for m in mats}
        used = {o["material"] for o in scene["objects"]}

        chrome = [m for m in mats if m["metalness"] == 1.0 and m["roughness"] <= 0.06]
        gold = [m for m in mats if m["metalness"] == 1.0 and abs(m["roughness"] - 0.25) < 1e-9
                and m["bump"] > 0 and m["texture"] != "none"]
        emerald = [m for m in mats if m["transmission"] >= 0.9 and abs(m["ior"] - 1.52) < 1e-6
                   and all(abs(a - b) < 1e-6 for a, b in zip(m["attenuation"], [0.3, 0.95, 0.6]))]
        terracotta = [m for m in mats if abs(m["roughness"] - 0.75) < 1e-9
                      and (m["texture"] == "marble" or m["bump"] > 0)]
        amber = [m for m in mats if any(c > 0 for c in m["emissive"]) and is_warm(m["emissive"])]

        for label, group in (("chrome", chrome), ("gold", gold), ("emerald glass", emerald),
                             ("terracotta", terracotta), ("emissive amber", amber)):
            with self.subTest(hero=label):
                self.assertTrue(group, f"no material satisfies {label} spec")
                self.assertTrue(any(m["name"] in used for m in group),
                                f"{label} material not assigned to an object")

        hero_materials = {m["name"] for m in chrome + gold + emerald + terracotta + amber}
        hero_geo_types = {o["geometry"]["type"] for o in scene["objects"]
                          if o["material"] in hero_materials}
        self.assertIn("sphere", hero_geo_types)
        self.assertIn("torus", hero_geo_types)

        rect_lights = [lt for lt in scene["lights"] if lt["type"] == "rect_area"]
        self.assertGreaterEqual(len(rect_lights), 2, "need warm key + cool rim softboxes")
        warm = [lt for lt in rect_lights if is_warm(lt["color"])]
        cool = [lt for lt in rect_lights if is_cool(lt["color"])]
        self.assertTrue(warm, "missing warm key softbox")
        self.assertTrue(cool, "missing cool rim softbox")
        for lt in rect_lights:
            self.assertGreater(lt["width"], 0)
            self.assertGreater(lt["height"], 0)
        self.assertGreaterEqual(len(by_name), 5)

    def test_studio_cornell_scene(self):
        scene = self.require_scene("studio_cornell.json")
        rnd = scene["render"]
        self.assertEqual((rnd["width"], rnd["height"]), (512, 512))
        self.assertEqual(rnd["frames"], 1)
        self.assertEqual(rnd["spp"], 48)
        self.assertTrue(rnd["denoise"])
        self.assertEqual(scene["animations"], [])

        mats = {m["name"]: m for m in scene["materials"]}
        objs = scene["objects"]

        def obj_color(o):
            return mats[o["material"]]["color"]

        red_walls = [o for o in objs if o["parent"] is None
                     and (lambda c: c[0] > 0.4 and c[0] > c[1] * 2 and c[0] > c[2] * 2)(obj_color(o))]
        green_walls = [o for o in objs if o["parent"] is None
                       and (lambda c: c[1] > 0.35 and c[1] > c[0] * 2 and c[1] > c[2] * 1.5)(obj_color(o))]
        white_walls = [o for o in objs if (lambda c: min(c) > 0.7 and max(c) - min(c) < 0.15)(obj_color(o))]
        self.assertTrue(red_walls, "red left wall missing")
        self.assertTrue(green_walls, "green right wall missing")
        self.assertGreaterEqual(len(white_walls), 3, "white floor/ceiling/back walls missing")

        mirror = [o for o in objs if o["material"] == "mirror_chrome"]
        self.assertTrue(mirror, "mirror sphere missing")
        self.assertTrue(any(o["geometry"]["type"] == "sphere" for o in mirror))
        chrome_mat = mats["mirror_chrome"]
        self.assertEqual(chrome_mat["metalness"], 1.0)
        self.assertLessEqual(chrome_mat["roughness"], 0.06)

        glass = [o for o in objs if mats[o["material"]]["transmission"] >= 0.9]
        self.assertTrue(glass, "glass object missing")
        self.assertTrue(any(o["geometry"]["type"] == "torus" for o in glass),
                        "glass torus missing")

        gold_objs = [o for o in objs if mats[o["material"]]["metalness"] == 1.0
                     and mats[o["material"]]["roughness"] >= 0.2]
        self.assertTrue(any(o["geometry"]["type"] == "box" for o in gold_objs),
                        "brushed-gold box missing")

        overhead = [lt for lt in scene["lights"] if lt["type"] == "rect_area"
                    and lt["position"][1] > 3.0 and lt["width"] > 0 and lt["height"] > 0]
        self.assertEqual(len(overhead), 1, "expected overhead rect_area softbox")

        self.assertLess(red_walls[0]["position"][0], 0)
        self.assertGreater(green_walls[0]["position"][0], 0)

    def test_hierarchical_rig_scene(self):
        scene = self.require_scene("hierarchical_rig.json")
        rnd = scene["render"]
        self.assertEqual((rnd["width"], rnd["height"]), (540, 540))
        self.assertEqual(rnd["frames"], 60)
        self.assertEqual(rnd["fps"], 30)
        self.assertEqual(rnd["spp"], 24)
        self.assertTrue(rnd["denoise"])

        objs = {o["name"]: o for o in scene["objects"]}
        parent_map = {o["name"]: o["parent"] for o in scene["objects"]}

        def depth(name: str) -> int:
            d = 0
            cur = parent_map[name]
            while cur is not None:
                d += 1
                cur = parent_map[cur]
            return d

        self.assertGreaterEqual(max(depth(n) for n in objs), 3,
                                "expected base -> arm -> torus -> satellite hierarchy")

        rot_targets = {a["target"] for a in scene["animations"] if a["property"] == "rotation"}
        self.assertTrue(any(t in parent_map and parent_map[t] is None for t in rot_targets),
                        "rotating base track missing")

        self.assertTrue(any(
            a["target"] in objs and objs[a["target"]]["geometry"]["type"] == "torus"
            and a["property"] == "rotation"
            for a in scene["animations"]), "spinning torus track missing")

        mats = {m["name"]: m for m in scene["materials"]}
        emissive_spheres = [
            o for o in scene["objects"]
            if o["geometry"]["type"] == "sphere"
            and any(c > 0 for c in mats[o["material"]]["emissive"])
        ]
        self.assertGreaterEqual(len(emissive_spheres), 3,
                                "expected glowing satellite spheres")

        cam_tracks = [a for a in scene["animations"]
                      if a["property"] == "camera_pos" and a["target"] == "camera"]
        self.assertTrue(cam_tracks, "orbiting camera camera_pos track missing")
        cam_track = cam_tracks[0]
        self.assertGreaterEqual(len(cam_track["times"]), 5)
        positions = cam_track["values"]
        radii = [math.hypot(p[0], p[2]) for p in positions]
        self.assertGreater(min(radii), 1.0)
        self.assertLess(max(radii) - min(radii), 0.5,
                        "orbiting camera should keep a stable radius")
        angles = [math.atan2(p[0], p[2]) for p in positions]
        sweep = 0.0
        for a0, a1 in zip(angles, angles[1:]):
            sweep += (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        self.assertGreaterEqual(abs(sweep), 2 * math.pi - 0.1,
                                "camera track does not complete an orbit")

    def test_foodtech_hero_scene(self):
        scene = self.require_scene("foodtech_hero.json")
        rnd = scene["render"]
        self.assertEqual((rnd["width"], rnd["height"]), (540, 960))
        self.assertAlmostEqual(rnd["width"] / rnd["height"], 9 / 16, places=4)
        self.assertEqual(rnd["frames"], 60)
        self.assertEqual(rnd["fps"], 30)
        self.assertEqual(rnd["spp"], 24)
        self.assertTrue(rnd["denoise"])

        mats = {m["name"]: m for m in scene["materials"]}
        self.assertGreater(scene["camera"]["aperture"], 0.0, "thin-lens DOF aperture missing")

        bowl_objs = [o for o in scene["objects"] if mats[o["material"]]["transmission"] >= 0.9]
        self.assertTrue(bowl_objs, "glass bowl object missing")
        self.assertTrue(any(o["geometry"]["type"] == "sphere" for o in bowl_objs))

        marble = [o for o in scene["objects"]
                  if mats[o["material"]]["texture"] == "marble"
                  and o["geometry"]["type"] in {"box", "plane"}
                  and o["position"][1] <= 0.0]
        self.assertTrue(marble, "warm marble counter missing")

        glow_names = {o["name"] for o in scene["objects"]
                      if o["geometry"]["type"] == "sphere"
                      and any(c > 0 for c in mats[o["material"]]["emissive"])
                      and o not in bowl_objs}
        self.assertGreaterEqual(len(glow_names), 5,
                                "expected glowing probiotic/crystal spheres inside bowl")

        animated_pos = {a["target"] for a in scene["animations"] if a["property"] == "position"}
        self.assertTrue(glow_names.issubset(animated_pos),
                        "all crystal spheres should orbit/rise via position tracks")

        focus_tracks = [a for a in scene["animations"]
                        if a["target"] == "camera" and a["property"] == "focus_dist"]
        self.assertTrue(focus_tracks, "camera rack-focus focus_dist track missing")
        focus_values = focus_tracks[0]["values"]
        self.assertGreater(max(focus_values) - min(focus_values), 0.3,
                           "rack-focus should move focus meaningfully")

        rect_lights = [lt for lt in scene["lights"] if lt["type"] == "rect_area"]
        self.assertTrue(any(is_warm(lt["color"]) for lt in rect_lights),
                        "warm key softbox missing")
        self.assertTrue(any(is_cool(lt["color"]) for lt in rect_lights),
                        "cool rim softbox missing")


# ---------------------------------------------------------------------------
# Rattle crate structural verifier
# ---------------------------------------------------------------------------

class RattleSyntaxError(ValueError):
    pass


def strip_and_check_delimiters(text: str, filename: str, *,
                               hash_comments: bool = False) -> None:
    """Verify strings/comments terminate and (), [], {} are balanced."""
    stack: list[tuple[str, int]] = []
    pairs = {")": "(", "]": "[", "}": "{"}
    i = 0
    n = len(text)
    line = 1

    def fail(msg: str) -> None:
        raise RattleSyntaxError(f"{filename}:{line}: {msg}")

    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""

        if ch == "\x00":
            fail("NUL byte in source")
        if ord(ch) < 0x20 and ch not in "\t\r\n":
            fail(f"invalid control character U+{ord(ch):04X}")

        if ch == "\n":
            line += 1
            i += 1
            continue

        if ch == "/" and nxt == "/":
            end = text.find("\n", i + 2)
            i = n if end == -1 else end
            continue
        if ch == "/" and nxt == "*":
            depth = 1
            i += 2
            while i < n and depth > 0:
                if text[i] == "\n":
                    line += 1
                if text.startswith("/*", i):
                    depth += 1
                    i += 2
                elif text.startswith("*/", i):
                    depth -= 1
                    i += 2
                else:
                    i += 1
            if depth != 0:
                fail("unterminated block comment")
            continue
        if hash_comments and ch == "#":
            end = text.find("\n", i + 1)
            i = n if end == -1 else end
            continue

        if ch in {"'", '"', "`"}:
            if ch == "'":
                # Rust lifetime/label ('static, 'a) vs char quote ('a').
                m = re.match(r"'([A-Za-z_]\w*)", text[i:])
                if m:
                    end = i + m.end()
                    if not (end < n and text[end] == "'"):
                        i = end
                        continue
            quote = ch
            triple = text.startswith(quote * 3, i)
            if triple:
                i += 3
                closed = False
                while i < n:
                    if text[i] == "\n":
                        line += 1
                    if text.startswith(quote * 3, i):
                        i += 3
                        closed = True
                        break
                    if text[i] == "\\":
                        i += 2
                        continue
                    i += 1
                if not closed:
                    fail("unterminated triple-quoted string")
                continue
            i += 1
            closed = False
            while i < n:
                c = text[i]
                if c == "\\":
                    i += 2
                    if i - 1 < n and text[i - 1] == "\n":
                        line += 1
                    continue
                if c == "\n":
                    fail("unterminated string literal")
                if c == quote:
                    i += 1
                    closed = True
                    break
                i += 1
            if not closed:
                fail("unterminated string literal")
            continue

        if ch in "([{":
            stack.append((ch, line))
            i += 1
            continue
        if ch in ")]}":
            if not stack:
                fail(f"unmatched closing '{ch}'")
            open_ch, open_line = stack.pop()
            if open_ch != pairs[ch]:
                fail(f"mismatched '{open_ch}' (line {open_line}) closed by '{ch}'")
            i += 1
            continue

        i += 1

    if stack:
        open_ch, open_line = stack[-1]
        raise RattleSyntaxError(
            f"{filename}:{open_line}: unclosed '{open_ch}' at end of file")


def extract_exported_symbols(text: str) -> list[str]:
    """Best-effort extraction of public exports from JS/TS/Rust-style Rattle."""
    symbols: list[str] = []

    patterns = [
        r"\bexport\s+(?:default\s+)?(?:declare\s+)?(?:abstract\s+)?(?:async\s+)?"
        r"(?:function|class|const|let|var|type|interface|enum|struct|fn)\s+([A-Za-z_]\w*)",
        r"\bexport\s+(?:const\s+)?([A-Za-z_]\w*)\s*[:=]",
        r"\bexport\s+default\s+([A-Za-z_]\w*)",
        r"\bpub(?:\([^)]*\))?\s+(?:unsafe\s+)?(?:async\s+)?"
        r"(?:extern\s+\"[^\"]*\"\s+)?"
        r"(?:fn|struct|enum|trait|type|const|static|mod|class|function)\s+([A-Za-z_]\w*)",
        r"@export\s+(?:fn|function|class|struct|const)\s+([A-Za-z_]\w*)",
    ]
    for pat in patterns:
        symbols.extend(re.findall(pat, text))

    for block in re.findall(r"\bexport\s*\{([^}]*)\}", text, flags=re.S):
        for item in block.split(","):
            item = re.sub(r"//.*", "", item).strip()
            if not item:
                continue
            item = re.sub(r"^type\s+", "", item)
            m = re.match(r"([A-Za-z_]\w*)(?:\s+as\s+([A-Za-z_]\w*))?$", item)
            if m:
                symbols.append(m.group(2) or m.group(1))

    for use_path in re.findall(r"\bpub(?:\([^)]*\))?\s+use\s+([^;]+);", text):
        for part in use_path.split(","):
            m = re.search(r"([A-Za-z_]\w*)\s*$", part.strip())
            if m and m.group(1) not in {"self", "super", "crate", "*"}:
                symbols.append(m.group(1))

    seen: set[str] = set()
    out: list[str] = []
    for sym in symbols:
        if sym not in seen:
            seen.add(sym)
            out.append(sym)
    return out


def exported_identifiers_fallback(text: str) -> list[str]:
    keywords = ("fn", "function", "class", "struct", "enum", "trait",
                "interface", "const", "let", "var", "type")
    pat = r"\b(?:" + "|".join(keywords) + r")\s+([A-Za-z_]\w*)"
    seen: set[str] = set()
    out: list[str] = []
    for name in re.findall(pat, text):
        if name not in seen:
            seen.add(name)
            out.append(name)
    return out


def validate_rattle_source(text: str, filename: str) -> list[str]:
    errors: list[str] = []
    if not text.strip():
        return [f"{filename}: Rattle source is empty"]

    try:
        strip_and_check_delimiters(text, filename)
    except RattleSyntaxError as exc:
        errors.append(str(exc))

    if not re.search(
            r"\b(?:fn|function|class|struct|enum|trait|interface|const|let|var|type|impl|mod|use|crate)\b",
            text):
        errors.append(f"{filename}: no declarations found")
    if not re.search(r"(?:\bexport\b|\bpub\b|@export\b|module\.exports\b|\bexports\.)", text):
        errors.append(f"{filename}: no public/export declaration found")
    return errors


def validate_build_file(text: str, filename: str) -> list[str]:
    errors: list[str] = []
    if not text.strip():
        return [f"{filename}: BUILD.bazel is empty"]
    try:
        strip_and_check_delimiters(text, filename, hash_comments=True)
    except RattleSyntaxError as exc:
        errors.append(str(exc))
    if not re.search(r"\b[a-z_][a-z0-9_]*\s*\(", text):
        errors.append(f"{filename}: no Bazel rule/starlark call found")
    if not re.search(r"\bname\s*=", text):
        errors.append(f"{filename}: no target name attribute found")
    return errors


def discover_crates() -> list[Path]:
    if not RATTLE_DIR.is_dir():
        return []
    crates: list[Path] = []
    for entry in sorted(RATTLE_DIR.iterdir()):
        if not entry.is_dir() or entry.name.startswith("."):
            continue
        if entry.name.startswith("bazel-"):
            continue
        # `examples/` holds independent example packages, not a library crate.
        if entry.name in ("examples", "real_demo"):
            continue
        has_crate_evidence = (
            (entry / "BUILD.bazel").is_file()
            or any(entry.rglob("*.rt"))
            or any(path.is_file() for path in entry.rglob("*"))
        )
        if has_crate_evidence:
            crates.append(entry)
    return crates


class RattleCrateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.crates = discover_crates()

    def test_every_crate_has_required_layout(self):
        for crate in self.crates:
            with self.subTest(crate=crate.name):
                self.assertTrue((crate / "BUILD.bazel").is_file(),
                                f"{crate.name}: missing BUILD.bazel")
                self.assertTrue((crate / "src" / "lib.rt").is_file(),
                                f"{crate.name}: missing src/lib.rt")

    def test_every_crate_build_file_valid(self):
        for crate in self.crates:
            build_path = crate / "BUILD.bazel"
            with self.subTest(crate=crate.name):
                if not build_path.is_file():
                    self.fail(f"{crate.name}: missing BUILD.bazel")
                text = build_path.read_text(encoding="utf-8")
                errors = validate_build_file(text, str(build_path.relative_to(ROOT)))
                self.assertEqual(errors, [], "\n".join(errors))

    def test_every_rattle_file_valid_syntax(self):
        for crate in self.crates:
            rt_files = sorted(crate.rglob("*.rt"))
            with self.subTest(crate=crate.name):
                self.assertTrue(rt_files, f"{crate.name}: no .rt files found")
            for rt in rt_files:
                rel = rt.relative_to(ROOT)
                with self.subTest(crate=crate.name, file=str(rel)):
                    text = rt.read_text(encoding="utf-8")
                    self.assertTrue(text.strip(), f"{rel}: empty Rattle source")
                    try:
                        strip_and_check_delimiters(text, str(rel))
                    except RattleSyntaxError as exc:
                        self.fail(str(exc))

    def test_every_crate_lib_rt_valid_rattle_and_exports(self):
        for crate in self.crates:
            lib = crate / "src" / "lib.rt"
            with self.subTest(crate=crate.name):
                if not lib.is_file():
                    self.fail(f"{crate.name}: missing src/lib.rt")
                text = lib.read_text(encoding="utf-8")
                errors = validate_rattle_source(text, str(lib.relative_to(ROOT)))
                self.assertEqual(errors, [], "\n".join(errors))

                symbols = extract_exported_symbols(text)
                if not symbols and re.search(r"\b(?:export|pub)\b", text):
                    symbols = exported_identifiers_fallback(text)
                if not symbols:
                    crate_symbols: list[str] = []
                    for rt in crate.rglob("*.rt"):
                        crate_symbols.extend(extract_exported_symbols(
                            rt.read_text(encoding="utf-8")))
                    self.assertTrue(
                        crate_symbols or re.search(
                            r"\bexport\s+\*|\bpub\s+use\b|\bpub\s+mod\b", text),
                        f"{crate.name}: src/lib.rt exports no public symbols")

    def test_threejs_parity_exports_across_crates(self):
        if not self.crates:
            return
        all_symbols: set[str] = set()
        for crate in self.crates:
            syms: set[str] = set()
            facade_reexport = False
            for rt in crate.rglob("*.rt"):
                text = rt.read_text(encoding="utf-8")
                syms.update(extract_exported_symbols(text))
                if re.search(r"\bpub\s+use\b|\bpub\s+mod\b|\bexport\s+\*", text):
                    facade_reexport = True
                if not syms and re.search(r"\b(?:export|pub|@export)\b", text):
                    syms.update(exported_identifiers_fallback(text))
            all_symbols.update(syms)
            with self.subTest(crate=crate.name):
                self.assertTrue(syms or facade_reexport,
                                f"{crate.name}: no Three.js parity exports detected")
        lowered = {s.lower() for s in all_symbols}
        parity_hits = lowered & THREEJS_PARITY_SYMBOLS
        self.assertGreaterEqual(
            len(parity_hits), 3,
            f"expected Three.js parity exports across crates; found {sorted(parity_hits)}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
