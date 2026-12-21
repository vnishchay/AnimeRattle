import json
import sys
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from shot_diagnostics import diagnose_shot


def textured_scene(size=96, cell=4):
    image = Image.new("RGB", (size, size), (24, 28, 36))
    draw = ImageDraw.Draw(image)
    for y in range(0, size, cell):
        for x in range(0, size, cell):
            if (x // cell + y // cell) % 2 == 0:
                draw.rectangle([x, y, x + cell - 1, y + cell - 1], fill=(230, 224, 210))
    return image


def striped_scene(offset=0, size=96):
    image = Image.new("RGB", (size, size), (20, 20, 20))
    draw = ImageDraw.Draw(image)
    for x in range(-8, size + 8, 8):
        draw.rectangle([x + offset, 0, x + offset + 3, size - 1], fill=(225, 225, 225))
    return image


def masking_scene(offset=0):
    image = striped_scene(offset, 96)
    subject = textured_scene(48, 6)
    image.paste(subject, (24, 24))
    return image


class ShotDiagnosticsTests(unittest.TestCase):
    def test_single_textured_frame_is_clean_and_json_safe(self):
        result = diagnose_shot([textured_scene()])
        json.dumps(result)
        metrics = result["metrics"]
        self.assertEqual(metrics["frame_count"], 1)
        self.assertEqual((metrics["width"], metrics["height"]), (96, 96))
        self.assertEqual(metrics["whole_motion"], 0.0)
        self.assertEqual(metrics["center_motion"], 0.0)
        self.assertGreater(metrics["center_local_contrast"], 0.01)
        self.assertGreater(metrics["center_edge_strength"], 0.01)
        self.assertEqual(result["warnings"], [])
        self.assertIsInstance(result["warnings"], list)

    def test_low_central_detail_is_advisory(self):
        scene = textured_scene()
        ImageDraw.Draw(scene).rectangle([16, 16, 79, 79], fill=(120, 120, 120))
        result = diagnose_shot([scene])
        metrics = result["metrics"]
        self.assertLess(metrics["center_local_contrast"], 0.001)
        self.assertLess(metrics["center_edge_strength"], 0.001)
        self.assertTrue(
            any(
                "central subject detail" in warning.lower()
                for warning in result["warnings"]
            )
        )

    def test_highlight_and_shadow_clipping_fractions(self):
        scene = Image.new("RGB", (96, 96), (0, 0, 0))
        ImageDraw.Draw(scene).rectangle([0, 0, 47, 95], fill=(255, 255, 255))
        result = diagnose_shot([scene])
        metrics = result["metrics"]
        self.assertAlmostEqual(metrics["highlight_clip_fraction"], 0.5, places=3)
        self.assertAlmostEqual(metrics["shadow_clip_fraction"], 0.5, places=3)
        warnings = " ".join(result["warnings"]).lower()
        self.assertIn("highlight clipping", warnings)
        self.assertIn("shadow clipping", warnings)

    def test_mild_clipping_does_not_warn(self):
        scene = textured_scene()
        ImageDraw.Draw(scene).rectangle([0, 0, 23, 23], fill=(255, 255, 255))
        result = diagnose_shot([scene])
        self.assertLess(result["metrics"]["highlight_clip_fraction"], 0.1)
        self.assertEqual(result["warnings"], [])

    def test_moving_background_masking_frozen_subject_warns(self):
        result = diagnose_shot([masking_scene(0), masking_scene(4)])
        metrics = result["metrics"]
        self.assertGreater(metrics["whole_motion"], 2.0)
        self.assertLess(metrics["center_motion"], 0.1)
        self.assertLess(metrics["center_motion_ratio"], 0.1)
        self.assertTrue(
            any(
                "background motion" in warning.lower() for warning in result["warnings"]
            )
        )

    def test_uniform_motion_and_static_sequence_do_not_trigger_masking_warning(self):
        uniform = diagnose_shot([striped_scene(0), striped_scene(4)])
        self.assertGreater(uniform["metrics"]["center_motion_ratio"], 0.8)
        self.assertFalse(
            any(
                "background motion" in warning.lower()
                for warning in uniform["warnings"]
            )
        )
        static = diagnose_shot([textured_scene(), textured_scene()])
        self.assertEqual(static["metrics"]["whole_motion"], 0.0)
        self.assertEqual(static["metrics"]["center_motion_ratio"], 0.0)
        self.assertEqual(static["warnings"], [])

    def test_tiny_frames_and_empty_input_are_safe(self):
        for size in (1, 2, 3, 4):
            frame = Image.new("RGB", (size, size), (128, 128, 128))
            result = diagnose_shot([frame, frame.copy()])
            json.dumps(result)
            self.assertEqual(result["metrics"]["frame_count"], 2)
            self.assertEqual(result["warnings"], [])
        empty = diagnose_shot([])
        json.dumps(empty)
        self.assertEqual(empty["metrics"]["frame_count"], 0)
        self.assertEqual(empty["warnings"], [])

    def test_mismatched_frame_sizes_raise(self):
        with self.assertRaisesRegex(ValueError, "share one size"):
            diagnose_shot(
                [
                    Image.new("RGB", (8, 8), (128, 128, 128)),
                    Image.new("RGB", (8, 9), (128, 128, 128)),
                ]
            )


if __name__ == "__main__":
    unittest.main()
