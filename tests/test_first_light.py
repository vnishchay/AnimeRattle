"""First Light regression tests with a small real native render."""

import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import frame_qa
import production_assets
import quality_render
import quality_verify
import scene_compiler


class FirstLightTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.obj = self.root / "sample.obj"
        self.mtl = self.root / "sample.mtl"
        self.tex = self.root / "surface.arx"
        self.obj.write_text(
            "mtllib sample.mtl\nv -1 -1 0\nv 1 -1 0\nv 0 1 0\n"
            "vt 0 0\nvt 1 0\nvt 0.5 1\nusemtl tile\nf 1/1 2/2 3/3\n"
        )
        self.mtl.write_text("newmtl tile\nKd 1 1 1\nmap_Kd surface.arx\n")
        self.tex.write_bytes(
            struct.pack("<4sII", b"ARX1", 1, 1) + bytes([255, 180, 8, 255])
        )
        self.mesh = {"path": "sample.obj", "pos": [0, 0, 0]}
        self.shot = {
            "duration": 1,
            "obj_meshes": [self.mesh],
            "camera": {"pos": [0, 0, 4], "target": [0, 0, 0], "pos_end": [0.2, 0, 4]},
        }
        self.data = {"quality": "first_light", "fps": 6, "shots": [self.shot]}

    def compile(self):
        return scene_compiler.compile_manifest(self.data, self.root)

    def test_materials_and_camera(self):
        self.mesh.update(yaw_end=0.25, pos_end=[1, 0, 0])
        src = self.compile()
        for term in (
            "place_detailed_obj(&mut scene",
            "first_light(&mut scene)",
            "with_dof_at_target(0.0021)",
            "0.57",
            str(self.obj),
        ):
            self.assertIn(term, src)
        self.assertNotIn("load_obj_file(", src)
        files, objects, warnings = production_assets.inspect_assets(src)
        self.assertEqual(files, {self.obj, self.mtl, self.tex})
        self.assertEqual(objects[0]["materials"], 1)
        self.assertFalse(warnings)

    def test_legacy_material_override(self):
        self.mesh["color"] = [1, 0, 0]
        self.assertIn("load_obj_file(", self.compile())
        self.mesh["material"] = "mtl"
        self.assertNotIn("load_obj_file(", self.compile())

    def test_dependencies_invalidate_cache(self):
        files, _, _ = production_assets.inspect_assets(self.compile())
        before = production_assets.fingerprint(files, (1080, 1920, 4))
        self.tex.write_bytes(self.tex.read_bytes()[:-1] + b"X")
        self.assertNotEqual(
            before, production_assets.fingerprint(files, (1080, 1920, 4))
        )
        self.tex.write_bytes(b"ARX1")
        with self.assertRaisesRegex(ValueError, r"sample.mtl:3:.*ARX1"):
            production_assets.inspect_assets(self.compile())
        self.mtl.write_text("newmtl wrong")
        with self.assertRaisesRegex(ValueError, "undefined materials"):
            production_assets.inspect_assets(self.compile())
        self.mtl.unlink()
        with self.assertRaises(FileNotFoundError):
            production_assets.inspect_assets(self.compile())

    def test_explicit_dependency_and_invalid_texture(self):
        files, _, _ = production_assets.inspect_assets(f"// @asset {self.obj}")
        self.assertEqual(files, {self.obj, self.tex, self.mtl})
        self.tex.write_bytes(b"ARX1" + bytes(8))
        with self.assertRaises(ValueError):
            production_assets.inspect_assets(f"// @asset {self.tex}")

    def test_shot_boundaries(self):
        self.data["shots"] = [dict(self.shot, duration=0.23), self.shot]
        total, shots = quality_render.timeline(self.compile(), 6)
        self.assertEqual((total, shots), (7, [(0, 2), (2, 7)]))
        self.assertEqual(quality_render.samples(0, 2, []), [0, 1])
        self.assertIn(74, quality_render.samples(0, 120, [74]))

    def test_local_proof_cues_stay_in_their_shot(self):
        self.data["fps"] = 24
        self.data["shots"] = [
            dict(self.shot, duration=0.27),
            dict(self.shot, duration=0.5, proof_times=[0, 0.499], hero_time=0.23),
        ]
        src = self.compile()
        self.assertIn("// @proof 7", src)
        self.assertIn("// @proof 17", src)
        self.assertIn("// @hero 12", src)
        for bad in (-1, 0.5, float("nan"), "0", True):
            self.data["shots"][1]["hero_time"] = bad
            with self.assertRaisesRegex(ValueError, "Shot 1"):
                self.compile()

    def test_live_lookdev_exports_heroes_and_uncaptioned_metrics(self):
        self.shot["hero_time"] = 0.49
        self.shot["proof_times"] = [0.17]
        manifest = self.root / "beats.json"
        manifest.write_text(json.dumps(self.data))
        out = self.root / "out"
        cmd = [
            sys.executable,
            str(ROOT / "tools/produce_short.py"),
            "--manifest",
            str(manifest),
            "--out-dir",
            str(out),
            "--width",
            "144",
            "--height",
            "256",
            "--lookdev",
            "--hero-frame",
            "5",
            "--hero-frame",
            "3",
        ]
        subprocess.run(cmd, check=True, cwd=ROOT, capture_output=True)
        info = json.loads((out / "beats_lookdev.review.json").read_text())
        self.assertEqual(info["shots"][0]["frames"], [0, 1, 2, 3, 5])
        self.assertEqual(info["shots"][0]["metrics"]["frame_count"], 5)
        self.assertEqual([p["frame"] for p in info["heroes"]], [3, 5])
        for proof in info["heroes"]:
            self.assertEqual(proof["spp"], 8)
            inspected = frame_qa.analyze_image(out / proof["file"])
            self.assertEqual((inspected["width"], inspected["height"]), (144, 256))
        self.assertFalse(list(out.glob("*.mp4")))

    def test_corrupt_frame_and_resume(self):
        pixels = bytes(range(12))
        args = (Path("renderer"), self.root, 0, 2, 2, 24, 4)
        with patch.object(quality_render, "raw", return_value=pixels) as run:
            self.assertEqual(quality_render.cached_frame(*args), pixels)
            self.assertEqual(quality_render.cached_frame(*args), pixels)
            self.assertEqual(run.call_count, 1)
            (self.root / "0000000.png").write_bytes(b"broken")
            self.assertEqual(quality_render.cached_frame(*args), pixels)
            self.assertEqual(run.call_count, 2)

    def test_failed_probe_cannot_pass(self):
        with patch.object(
            frame_qa.subprocess,
            "run",
            side_effect=[
                subprocess.CompletedProcess(
                    [],
                    0,
                    json.dumps(
                        {
                            "format": {"duration": 1},
                            "streams": [{"codec_type": "video"}],
                        }
                    ),
                ),
                subprocess.CompletedProcess([], 1),
            ],
        ):
            self.assertFalse(frame_qa.analyze_video(self.root / "file.mp4", 1)["pass"])

    def test_native_render_and_failed_replacement(self):
        manifest = self.root / "study.json"
        manifest.write_text(json.dumps(self.data))
        out = self.root / "out"
        cmd = [
            sys.executable,
            str(ROOT / "tools/produce_short.py"),
            "--manifest",
            str(manifest),
            "--out-dir",
            str(out),
            "--width",
            "144",
            "--height",
            "256",
            "--threads",
            "2",
        ]
        result = subprocess.run(
            cmd, check=False, cwd=ROOT, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        final = out / "study_final.mp4"
        spec = json.loads((out / "study_final.review.json").read_text())
        self.assertEqual(
            (spec["native_size"], spec["fps"], spec["spp"]), ([144, 256], 6, 4)
        )
        quality_verify.verify(final, spec)
        # Check the central pixel on the gold triangle to catch lost OBJ/UV materials.
        pixel = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(final),
                "-frames:v",
                "1",
                "-vf",
                "format=rgb24,crop=1:1:72:128",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        self.assertGreater(pixel[0], pixel[2] + 30)
        with self.assertRaises(ValueError):
            quality_verify.verify(final, spec, True)
        before = final.read_bytes()
        self.tex.unlink()
        failure = subprocess.run(
            cmd, check=False, cwd=ROOT, capture_output=True, text=True
        )
        self.assertNotEqual(failure.returncode, 0)
        self.assertIn("surface.arx", failure.stderr)
        self.assertEqual(final.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
