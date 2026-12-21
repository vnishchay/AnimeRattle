"""Focused unit tests for production_assets OBJ/MTL preflight validation."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import production_assets


class ProductionAssetsPreflightTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write_obj(self, content, name="mesh.obj"):
        path = self.root / name
        path.write_text(content, encoding="utf-8")
        return path

    def inspect_obj(self, path, fn="load_obj_mtl"):
        if fn == "load_obj_file":
            src = f'load_obj_file("{path}", 1.0, offset, mat);'
        else:
            src = f'{fn}(&mut scene, "{path}", 1.0, offset, 0.0);'
        return production_assets.inspect_assets(src)

    def test_valid_negative_indices_and_interleaved_definitions(self):
        obj = self.write_obj(
            "v 0 0 0\n"
            "v 1 0 0\n"
            "v 0 1 0\n"
            "vt 0 0\n"
            "vt 1 0\n"
            "vt 0 1\n"
            "vn 0 0 1\n"
            "f -3/-3/-1 -2/-2/-1 -1/-1/-1 # trailing comment\n"
            "v 1 1 0\n"
            "f -4 2 4 3\n"
        )
        files, objects, notices = self.inspect_obj(obj)
        self.assertEqual(files, {obj.resolve()})
        self.assertEqual(
            objects,
            [{"file": str(obj), "faces": 2, "materials": 0, "maps": 0}],
        )
        self.assertEqual(notices, [f"{obj.name}: no face material assignments"])

    def test_valid_v_double_slash_vn_and_untextured_material(self):
        mtl = self.root / "matte.mtl"
        mtl.write_text("newmtl clay\nKd 0.7 0.5 0.4\n", encoding="utf-8")
        obj = self.write_obj(
            "mtllib matte.mtl\n"
            "v 0 0 0\n"
            "v 1 0 0\n"
            "v 0 1 0\n"
            "vn 0 0 1\n"
            "usemtl clay\n"
            "f 1//1 2//1 3//1\n"
        )
        files, objects, notices = self.inspect_obj(obj)
        self.assertEqual(files, {obj.resolve(), mtl.resolve()})
        self.assertEqual(
            objects,
            [{"file": str(obj), "faces": 1, "materials": 1, "maps": 0}],
        )
        self.assertEqual(notices, [])

    def test_load_obj_file_allows_unloaded_usemtl_and_reports_override_notice(self):
        obj = self.write_obj(
            "v 0 0 0\nv 1 0 0\nv 0 1 0\nusemtl external_override\nf 1 2 3\n"
        )
        files, objects, notices = self.inspect_obj(obj, fn="load_obj_file")
        self.assertEqual(files, {obj.resolve()})
        self.assertEqual(objects[0]["faces"], 1)
        self.assertEqual(
            notices,
            [f"{obj.name}: single-material override discards OBJ surface assignments"],
        )

    def test_rejects_out_of_range_and_zero_vertex_indices_with_path_and_line(self):
        cases = [
            ("zero_v", "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 0 2 3\n", 4, "v index 0"),
            ("pos_oob_v", "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 4\n", 4, "v index 4"),
            ("neg_oob_v", "v 0 0 0\nv 1 0 0\nv 0 1 0\nf -4 -2 -1\n", 4, "v index -4"),
            (
                "forward_ref_v",
                "v 0 0 0\nv 1 0 0\nf 1 2 3\nv 0 1 0\n",
                3,
                "v index 3",
            ),
            (
                "oob_vt",
                "v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nf 1/1 2/2 3/1\n",
                5,
                "vt index 2",
            ),
            (
                "missing_vt_table",
                "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1/1 2/1 3/1\n",
                4,
                "vt index 1",
            ),
            (
                "oob_vn",
                "v 0 0 0\nv 1 0 0\nv 0 1 0\nvn 0 0 1\nf 1//1 2//-2 3//1\n",
                5,
                "vn index -2",
            ),
        ]
        for label, content, line, snippet in cases:
            with self.subTest(label=label):
                obj = self.write_obj(content, f"{label}.obj")
                with self.assertRaises(ValueError) as ctx:
                    self.inspect_obj(obj)
                msg = str(ctx.exception)
                self.assertIn(f"{obj.resolve()}:{line}:", msg)
                self.assertIn(snippet, msg)

    def test_rejects_malformed_faces_with_path_and_line(self):
        cases = [
            ("too_few_verts", "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2\n", 4),
            ("missing_normal", "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1// 2 3\n", 4),
            ("missing_uv", "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1/ 2 3\n", 4),
            ("empty_face", "v 0 0 0\nv 1 0 0\nv 0 1 0\nf\n", 4),
            ("bad_slash_count", "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1/1/1/1 2 3\n", 4),
            ("missing_v_slot", "v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nf /1 2/1 3/1\n", 5),
            ("non_int_index", "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 three\n", 4),
        ]
        for label, content, line in cases:
            with self.subTest(label=label):
                obj = self.write_obj(content, f"{label}.obj")
                with self.assertRaises(ValueError) as ctx:
                    self.inspect_obj(obj)
                self.assertIn(f"{obj.resolve()}:{line}:", str(ctx.exception))

    def test_rejects_malformed_and_non_finite_vertices_uvs_and_normals(self):
        cases = [
            ("short_v", "v 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n", 1, "malformed v"),
            ("bad_v", "v 0 abc 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n", 1, "malformed v"),
            ("nan_v", "v 0 0 0\nv NaN 0 0\nv 0 1 0\nf 1 2 3\n", 2, "non-finite v"),
            ("inf_v", "v 0 0 0\nv 1 -inf 0\nv 0 1 0\nf 1 2 3\n", 2, "non-finite v"),
            (
                "short_vt",
                "v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0.5\nf 1/1 2/1 3/1\n",
                4,
                "malformed vt",
            ),
            (
                "bad_vt",
                "v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0.5 nope\nf 1/1 2/1 3/1\n",
                4,
                "malformed vt",
            ),
            (
                "nan_vt",
                "v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 nan\nf 1/1 2/1 3/1\n",
                4,
                "non-finite vt",
            ),
            (
                "inf_vn",
                "v 0 0 0\nv 1 0 0\nv 0 1 0\nvn 0 0 inf\nf 1//1 2//1 3//1\n",
                4,
                "non-finite vn",
            ),
        ]
        for label, content, line, snippet in cases:
            with self.subTest(label=label):
                obj = self.write_obj(content, f"{label}.obj")
                with self.assertRaises(ValueError) as ctx:
                    self.inspect_obj(obj)
                msg = str(ctx.exception)
                self.assertIn(f"{obj.resolve()}:{line}:", msg)
                self.assertIn(snippet, msg)

    def test_rejects_missing_faces(self):
        obj = self.write_obj("v 0 0 0\nv 1 0 0\nv 0 1 0\n", "no_faces.obj")
        with self.assertRaises(ValueError) as ctx:
            self.inspect_obj(obj)
        msg = str(ctx.exception)
        self.assertIn(str(obj.resolve()), msg)
        self.assertIn("no faces", msg)

    def test_rejects_unknown_and_out_of_order_materials_with_path_and_line(self):
        mtl = self.root / "mats.mtl"
        mtl.write_text("newmtl known\nKd 1 1 1\n", encoding="utf-8")

        unknown = self.write_obj(
            "mtllib mats.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nusemtl ghost\nf 1 2 3\n",
            "unknown_mat.obj",
        )
        with self.assertRaises(ValueError) as ctx:
            self.inspect_obj(unknown)
        msg = str(ctx.exception)
        self.assertIn(f"{unknown.resolve()}:5:", msg)
        self.assertIn("undefined materials", msg)
        self.assertIn("ghost", msg)

        before_mtllib = self.write_obj(
            "usemtl known\nmtllib mats.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n",
            "before_mtllib.obj",
        )
        with self.assertRaises(ValueError) as ctx:
            self.inspect_obj(before_mtllib)
        msg = str(ctx.exception)
        self.assertIn(f"{before_mtllib.resolve()}:1:", msg)
        self.assertIn("undefined materials", msg)


if __name__ == "__main__":
    unittest.main()
