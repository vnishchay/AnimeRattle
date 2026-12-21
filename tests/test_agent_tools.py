#!/usr/bin/env python3
"""Tests for agent-compatibility tooling: autofix, linter, scene_compiler, frame_qa, import_asset, produce_short."""
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import frame_qa
import import_asset
import lint_rattle_module
import rattle_autofix
import scene_compiler


class TestRattleAutofixAndLint(unittest.TestCase):
    def test_autofix_rewrites_all_common_rustisms(self):
        broken_rust = """
fn build_frame(t: f64) -> (Scene, Camera) {
    let mut scene = Scene::new();
    scene.set_sky_preset(SKY_SUNSET);
    add_box(&mut scene, xf_at(Vec3::new(0, 0, -6), 0, 0, 0), 20.0, 0.4, 20.0,
        pbr(Color::new(1, 0, 0), 0.5, 0.0, 1));
    for i in 0..3 {
        let x = (i as f64) * 2.5 - 2.5;
        lego_car_hero(&mut scene, Vec3::new(x, 0, -5), 0.0, 0.8, 0, Color::new(0, 1, 0));
    }
    let aspect = (WIDTH as f64) / (HEIGHT as f64);
    let cam = Camera::perspective(48, aspect)
        .with_position(Vec3::new(0, 3, 6))
        .with_target(Vec3::new(0, 1, -5));
    (scene, cam)
}
fn main() {
    render_movie(24, 4, build_frame);
}
"""
        fixed, changes = rattle_autofix.autofix_source(broken_rust)
        self.assertTrue(fixed.startswith("#![dialect(Rust)]"))
        self.assertIn("while i < 3", fixed)
        self.assertIn("i += 1;", fixed)
        self.assertNotIn("for i in 0..3", fixed)
        self.assertIn("Vec3::new(0.0, 0.0, -6.0)", fixed)
        self.assertIn("Color::new(1.0, 0.0, 0.0)", fixed)
        self.assertIn("Camera::perspective(48.0, aspect)", fixed)
        self.assertIn("use lego_cars_bikes::lego_car_hero;", fixed)
        self.assertIn("use studio_engine::{", fixed)
        self.assertGreaterEqual(len(changes), 4)

    def test_lint_accepts_v38_patterns_and_flags_for_loops(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sample.rt"
            p.write_text(
                "#![dialect(Rust)]\n"
                "fn f() { let _ = m.with_pattern(15); for i in 0..5 {} }\n",
                encoding="utf-8",
            )
            issues = lint_rattle_module.lint_file(p, is_lib=False)
            self.assertFalse(any("invalid pattern id 15" in x for x in issues))
            self.assertTrue(any("for .. in .." in x for x in issues))


class TestSceneCompiler(unittest.TestCase):
    def test_compile_full_featured_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            words_file = Path(td) / "words.json"
            words_file.write_text(
                json.dumps([
                    {"word": "Hello", "start": 0.1, "end": 0.4},
                    {"word": "world", "start": 0.5, "end": 0.9},
                ]),
                encoding="utf-8",
            )
            manifest = {
                "title": "Full Feature Unit Test",
                "fps": 24,
                "threads": 4,
                "words_json": str(words_file),
                "shots": [
                    {
                        "name": "biomes_vfx_fluids",
                        "duration": 1.0,
                        "sky": "sunset",
                        "biome": "alpine_lake",
                        "vfx": [
                            {"type": "fireflies", "pos": [0.0, 2.0, -5.0], "spread": 4.0, "count": 12},
                            {"type": "aurora", "y_base": 9.0, "z_pos": -20.0},
                        ],
                        "fluids": [
                            {"type": "wave_grid", "pos": [0.0, 0.3, -4.0], "width": 3.0, "depth": 3.0},
                        ],
                        "assets": [
                            {"id": "car.sedan.crimson", "pos": [-2.0, 0.0, -4.0], "pos_end": [2.0, 0.0, -4.0], "easing": "ease_in_out", "yaw": 1.57}
                        ],
                        "characters": [
                            {"role": "scientist", "pos": [1.5, 0.0, -3.0], "mood": "happy", "pose": "wave", "pose_end": "celebrate", "gaze": [0.1, 0.0], "speaking": True}
                        ],
                        "camera": {"fov": 48.0, "pos": [0.0, 3.0, 6.0], "target": [0.0, 1.5, -5.0], "easing": "smoothstep", "orbit_angle": 0.3, "handheld": 0.03},
                    },
                ],
            }
            rt_code = scene_compiler.compile_manifest(manifest)
            self.assertIn("#![dialect(Rust)]", rt_code)
            self.assertIn("fn synced_viseme(t: f64) -> i32", rt_code)
            self.assertIn("use biomes_clean::build_alpine_lake;", rt_code)
            self.assertIn("use vfx_clean::{add_aurora_borealis, add_fireflies};", rt_code)
            self.assertIn("use fluid_v4::FluidGrid;", rt_code)
            self.assertIn(".with_pose_blend(POSE_WAVE, POSE_CELEBRATE, cu)", rt_code)
            self.assertIn("Orbit camera around target", rt_code)

    def test_unknown_asset_gives_helpful_suggestion(self):
        manifest = {"shots": [{"duration": 1.0, "assets": [{"id": "car.sedan.crimsn"}]}]}
        with self.assertRaises(ValueError) as ctx:
            scene_compiler.compile_manifest(manifest)
        self.assertIn("Closest matches", str(ctx.exception))


class TestAssetImporterAndFrameQA(unittest.TestCase):
    def test_import_binary_stl_and_glb_to_obj(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            # Build a minimal 1-triangle binary STL
            stl_path = td_path / "tri.stl"
            header = b"AnimeRattleTestSTL".ljust(80, b"\x00")
            tri = struct.pack("<3f3f3f3fH", 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 2.0, 0.0, 0.0, 1.0, 4.0, 0.0, 0)
            stl_path.write_bytes(header + struct.pack("<I", 1) + tri)

            obj_out = td_path / "tri.obj"
            verts, faces = import_asset.parse_stl(stl_path)
            norm = import_asset.normalize_mesh(verts, target_height=2.0)
            import_asset.write_obj(obj_out, norm, faces, "tri")
            self.assertTrue(obj_out.exists())
            ys = [v[1] for v in norm]
            self.assertAlmostEqual(min(ys), 0.0, places=5)
            self.assertAlmostEqual(max(ys), 2.0, places=5)

            # Build a minimal 1-triangle GLB
            bin_data = struct.pack("<9f3H", 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.5, 2.0, 0.0, 0, 1, 2)
            while len(bin_data) % 4 != 0:
                bin_data += b"\x00"
            gltf = {
                "asset": {"version": "2.0"},
                "bufferViews": [
                    {"buffer": 0, "byteOffset": 0, "byteLength": 36},
                    {"buffer": 0, "byteOffset": 36, "byteLength": 6},
                ],
                "accessors": [
                    {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3"},
                    {"bufferView": 1, "componentType": 5123, "count": 3, "type": "SCALAR"},
                ],
                "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "indices": 1}]}],
            }
            json_bytes = json.dumps(gltf).encode("utf-8")
            while len(json_bytes) % 4 != 0:
                json_bytes += b" "
            total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_data)
            glb_path = td_path / "tri.glb"
            glb_path.write_bytes(
                struct.pack("<4sII", b"glTF", 2, total_len)
                + struct.pack("<I4s", len(json_bytes), b"JSON") + json_bytes
                + struct.pack("<I4s", len(bin_data), b"BIN\x00") + bin_data
            )
            gverts, gfaces = import_asset.parse_glb(glb_path)
            self.assertEqual(len(gverts), 3)
            self.assertEqual(len(gfaces), 1)

    def test_frame_qa_detects_black_and_passes_varied_image(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            black = td_path / "black.png"
            Image.new("RGB", (64, 64), (0, 0, 0)).save(black)
            rep_bad = frame_qa.analyze_image(black)
            self.assertFalse(rep_bad["pass"])

            good = td_path / "good.png"
            im = Image.new("RGB", (64, 64), (40, 80, 140))
            for y in range(32, 64):
                for x in range(64):
                    im.putpixel((x, y), (200, 150, 80))
            im.save(good)
            rep_good = frame_qa.analyze_image(good)
            self.assertTrue(rep_good["pass"])


class TestLiveCompileAndRender(unittest.TestCase):
    def test_live_autofix_and_produce_short_storyboard(self):
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)

            # 1. Deliberately broken Rust-style .rt -> fixed, linted, rendered & QA'd
            broken_rt = td_path / "broken_agent.rt"
            broken_rt.write_text(
                """
fn build_frame(t: f64) -> (Scene, Camera) {
    let mut scene = Scene::new();
    scene.set_sky_preset(SKY_SUNSET);
    add_box(&mut scene, xf_at(Vec3::new(0, 0, -6), 0, 0, 0), 24.0, 0.4, 24.0,
        pbr(Color::new(0.8, 0.7, 0.6), 0.5, 0.0, 1));
    for i in 0..2 {
        let x = (i as f64) * 3.0 - 1.5;
        lego_car_hero(&mut scene, Vec3::new(x, 0, -5), 0.4, 0.8, 0, Color::new(1, 0, 0));
    }
    let aspect = (WIDTH as f64) / (HEIGHT as f64);
    let cam = Camera::perspective(48, aspect)
        .with_position(Vec3::new(0, 3, 6))
        .with_target(Vec3::new(0, 1, -5));
    (scene, cam)
}
fn main() {
    render_movie(24, 4, build_frame);
}
""",
                encoding="utf-8",
            )
            out_autofix_png = td_path / "autofix_still.png"
            r1 = subprocess.run(
                [
                    str(REPO_ROOT / "rattle_ai" / "build_and_render.sh"),
                    str(broken_rt),
                    str(out_autofix_png),
                    "180", "320", "24",
                    "--still", "0", "--spp", "1", "--no-scale", "--autofix", "--lint", "--qa",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r1.returncode, 0, f"autofix render failed:\n{r1.stderr}")
            self.assertTrue(out_autofix_png.exists() and out_autofix_png.stat().st_size > 1000)

            # 2. Full produce_short.py pipeline: JSON manifest (with VFX + easing + orbit + Char2D) -> storyboard + QA
            manifest_path = td_path / "demo_manifest.json"
            manifest_path.write_text(
                json.dumps({
                    "title": "Live Pipeline Smoke Test",
                    "fps": 24,
                    "threads": 4,
                    "shots": [
                        {
                            "name": "hero",
                            "duration": 1.0,
                            "sky": "alpine_noon",
                            "ground": {"color": [0.3, 0.55, 0.25], "pattern": 6},
                            "vfx": [{"type": "fireflies", "pos": [0.0, 2.0, -4.5], "spread": 3.0, "count": 10}],
                            "assets": [
                                {"id": "car.sedan.crimson", "pos": [-1.8, 0.0, -5.0], "pos_end": [-0.5, 0.0, -5.0], "easing": "ease_out", "yaw": 0.4}
                            ],
                            "characters": [
                                {"role": "scientist", "pos": [1.6, 0.0, -4.0], "mood": "happy", "pose": "wave", "pose_end": "celebrate"}
                            ],
                            "camera": {"fov": 48.0, "pos": [0.0, 2.8, 5.5], "target": [0.0, 1.2, -5.0], "easing": "smoothstep", "orbit_angle": 0.2, "handheld": 0.02},
                        }
                    ],
                }),
                encoding="utf-8",
            )
            out_dir = td_path / "short_out"
            r2 = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "tools" / "produce_short.py"),
                    "--manifest", str(manifest_path),
                    "--out-dir", str(out_dir),
                    "--storyboard", "2",
                    "--width", "180",
                    "--height", "320",
                    "--spp", "1",
                    "--threads", "4",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r2.returncode, 0, f"produce_short failed:\n{r2.stderr}")
            self.assertTrue((out_dir / "demo_manifest_storyboard.jpg").exists())
            self.assertTrue((out_dir / "qa_report.json").exists())

            # 3. Deep 3D World Integration Test:
            #    Instanced Prefabs (TLAS BVH) + PNG->PPM Triplanar Texture + Height Fog +
            #    Volumetric God-Rays + Multi-Mip Bloom + Articulated 3D Characters (Char3D) + Orbit Camera
            tex_png = td_path / "cobble.png"
            tim = Image.new("RGB", (32, 32), (160, 140, 120))
            for y in range(32):
                for x in range(32):
                    if ((x // 8) + (y // 8)) % 2 == 0:
                        tim.putpixel((x, y), (195, 175, 150))
            tim.save(tex_png)

            deep_manifest = td_path / "deep_world.json"
            deep_manifest.write_text(
                json.dumps({
                    "title": "Deep 3D World Full-Gap Verification",
                    "fps": 24,
                    "threads": 4,
                    "shots": [
                        {
                            "name": "deep_world_hero",
                            "duration": 1.0,
                            "sky": "sunset",
                            "sun": {"direction": [0.45, 0.35, -0.82], "color": [1.0, 0.78, 0.45], "intensity": 3.2},
                            "fog": {"density": 0.022, "height_falloff": 0.09, "color": [0.85, 0.65, 0.48], "aerial_perspective": 0.75},
                            "god_rays": {"strength": 0.65, "max_dist": 24.0, "steps": 8},
                            "bloom": {"strength": 0.38, "threshold": 0.80, "knee": 0.35},
                            "ground": {
                                "color": [0.95, 0.92, 0.88],
                                "roughness": 0.55,
                                "pattern": 0,
                                "texture": str(tex_png),
                                "triplanar_scale": 0.5,
                                "bump": 0.4,
                            },
                            "prefab_instances": [
                                {
                                    "id": "car.sedan.crimson",
                                    "placements": [
                                        {"pos": [-4.5, 0.0, -7.0], "yaw": 0.4, "scale": 0.8},
                                        {"pos": [4.5, 0.0, -9.0], "yaw": -0.5, "scale": 0.8},
                                        {"pos": [-2.5, 0.0, -13.0], "yaw": 0.9, "scale": 0.85},
                                        {"pos": [3.0, 0.0, -14.0], "yaw": -0.8, "scale": 0.85},
                                    ],
                                }
                            ],
                            "characters_3d": [
                                {
                                    "role": "scientist",
                                    "pos": [-0.8, 0.0, -3.6],
                                    "yaw": 0.25,
                                    "mood": "happy",
                                    "pose": "wave",
                                    "pose_end": "celebrate",
                                    "prop": "flashlight",
                                    "glasses": True,
                                },
                                {
                                    "role": "worker",
                                    "pos": [1.1, 0.0, -4.2],
                                    "yaw": -0.35,
                                    "mood": "calm",
                                    "pose": "walk",
                                    "prop": "crowbar",
                                },
                            ],
                            "camera": {
                                "fov": 48.0,
                                "pos": [0.0, 2.3, 4.5],
                                "target": [0.0, 1.2, -5.0],
                                "easing": "smoothstep",
                                "orbit_angle": 0.45,
                                "handheld": 0.02,
                            },
                        }
                    ],
                }),
                encoding="utf-8",
            )
            deep_out_dir = td_path / "deep_out"
            r3 = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "tools" / "produce_short.py"),
                    "--manifest", str(deep_manifest),
                    "--out-dir", str(deep_out_dir),
                    "--storyboard", "2",
                    "--width", "180",
                    "--height", "320",
                    "--spp", "1",
                    "--threads", "4",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r3.returncode, 0, f"deep 3D world render failed:\n{r3.stderr}")
            self.assertTrue((deep_out_dir / "deep_world_storyboard.jpg").exists())
            self.assertTrue((deep_out_dir / "qa_report.json").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
