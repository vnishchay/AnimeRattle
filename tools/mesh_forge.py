#!/usr/bin/env python3
"""AnimeRattle Fast Pure-Python Mesh Forge (Zero Blender, ~0.15s execution!).

Implements native Catmull-Clark Subdivision Surface + Edge Beveling + Smooth
Vertex Normals + Multi-Material .OBJ/.MTL export directly in AnimeRattle's
native coordinate space (+Z forward, +Y up, grounded at y = 0.0).

Exports studio-grade assets into assets/obj/ (gitignored, regenerated on demand):
  1. assets/obj/muscle_car_forge.obj/.mtl      — SubSurf Level-2 crimson coupe + 5-spoke rims + brake calipers
  2. assets/obj/sedan_forge.obj/.mtl           — SubSurf Level-2 dark slate sedan
  3. assets/obj/storefront_corner_forge.obj/.mtl — Detailed 2-story emerald corner building + HVAC + awnings + sign
  4. assets/obj/street_tree_forge.obj/.mtl     — Organic displaced multi-canopy city street tree
"""

import math
import time
from pathlib import Path

ROOT = Path("/home/alfred/AnimeRattle")
OBJ_DIR = ROOT / "assets" / "obj"
OBJ_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Core Geometry Engine: Catmull-Clark Subdivision Surface + Bevel + Normals
# ---------------------------------------------------------------------------
def v_add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def v_sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def v_scl(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def v_avg(pts):
    n = float(len(pts))
    return (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n, sum(p[2] for p in pts) / n)


def catmull_clark(verts, faces, levels=1):
    """Pure-Python Catmull-Clark subdivision on quad/ngon meshes (~15ms/level)."""
    for _ in range(levels):
        # 1. Face points
        f_pts = [v_avg([verts[i] for i in f]) for f in faces]
        # 2. Edge -> adjacent faces & edge midpoints
        edge_faces = {}
        v_faces = [[] for _ in range(len(verts))]
        v_edges = [set() for _ in range(len(verts))]
        for fi, f in enumerate(faces):
            m = len(f)
            for k in range(m):
                a, b = f[k], f[(k + 1) % m]
                ek = (a, b) if a < b else (b, a)
                edge_faces.setdefault(ek, []).append(fi)
                v_faces[a].append(fi)
                v_edges[a].add(ek)
                v_edges[b].add(ek)

        # 3. Edge points
        new_verts = list(verts)
        f_idx_start = len(new_verts)
        new_verts.extend(f_pts)
        e_idx = {}
        for ek, flist in edge_faces.items():
            a, b = ek
            mid = v_scl(v_add(verts[a], verts[b]), 0.5)
            if len(flist) == 2:
                ep = v_scl(v_add(v_add(verts[a], verts[b]), v_add(f_pts[flist[0]], f_pts[flist[1]])), 0.25)
            else:
                ep = mid
            e_idx[ek] = len(new_verts)
            new_verts.append(ep)

        # 4. Move original vertices
        for vi in range(len(verts)):
            fl = v_faces[vi]
            el = v_edges[vi]
            if not fl:
                continue
            boundary_edges = [ek for ek in el if len(edge_faces[ek]) == 1]
            if boundary_edges:
                pts = [verts[vi]]
                for a, b in boundary_edges:
                    pts.append(verts[b if a == vi else a])
                new_verts[vi] = v_scl(v_add(v_scl(verts[vi], 2.0), v_avg(pts[1:])), 1.0 / 3.0)
            else:
                n = float(len(fl))
                F = v_avg([f_pts[fi] for fi in fl])
                R = v_avg([v_scl(v_add(verts[a], verts[b]), 0.5) for a, b in el])
                P = verts[vi]
                new_verts[vi] = v_scl(v_add(v_add(F, v_scl(R, 2.0)), v_scl(P, n - 3.0)), 1.0 / n)

        # 5. Build subdivided quads
        new_faces = []
        for fi, f in enumerate(faces):
            fp_i = f_idx_start + fi
            m = len(f)
            for k in range(m):
                v_cur = f[k]
                v_nxt = f[(k + 1) % m]
                v_prv = f[(k - 1) % m]
                e1 = e_idx[(v_cur, v_nxt) if v_cur < v_nxt else (v_nxt, v_cur)]
                e2 = e_idx[(v_prv, v_cur) if v_prv < v_cur else (v_cur, v_prv)]
                new_faces.append((v_cur, e1, fp_i, e2))

        verts, faces = new_verts, new_faces
    return verts, faces


class MeshBuilder:
    def __init__(self, mtl_name):
        self.mtl_name = mtl_name
        self.verts = []
        self.uvs = []
        self.groups = {}  # mat -> list of (va, vb, vc, ua, ub, uc)
        self.mats = []

    def add_mat(self, name, kd, pr=0.4, pm=0.0, ke=None, d=1.0, map_kd=""):
        self.mats.append((name, kd, pr, pm, ke or (0.0, 0.0, 0.0), d, map_kd))

    def add_v(self, x, y, z):
        self.verts.append((float(x), float(y), float(z)))
        return len(self.verts) - 1

    def add_uv(self, u, v):
        self.uvs.append((float(u), float(v)))
        return len(self.uvs) - 1

    def add_tri(self, mat, a, b, c, ua=-1, ub=-1, uc=-1):
        self.groups.setdefault(mat, []).append((a, b, c, ua, ub, uc))

    def add_quad(self, mat, a, b, c, d, ua=-1, ub=-1, uc=-1, ud=-1):
        self.add_tri(mat, a, b, c, ua, ub, uc)
        self.add_tri(mat, a, c, d, ua, uc, ud)

    def add_subsurf_mesh(self, mat, local_verts, local_faces, levels=2):
        sv, sf = catmull_clark(local_verts, local_faces, levels=levels)
        base = len(self.verts)
        self.verts.extend(sv)
        for f in sf:
            for k in range(1, len(f) - 1):
                self.add_tri(mat, base + f[0], base + f[k], base + f[k + 1])

    def add_box(self, mat, cx, cy, cz, sx, sy, sz, uv_scale=0.0):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        v = [
            self.add_v(cx - hx, cy - hy, cz - hz), self.add_v(cx + hx, cy - hy, cz - hz),
            self.add_v(cx + hx, cy + hy, cz - hz), self.add_v(cx - hx, cy + hy, cz - hz),
            self.add_v(cx - hx, cy - hy, cz + hz), self.add_v(cx + hx, cy - hy, cz + hz),
            self.add_v(cx + hx, cy + hy, cz + hz), self.add_v(cx - hx, cy + hy, cz + hz),
        ]
        faces = [
            (v[0], v[3], v[2], v[1], sx, sy),
            (v[4], v[5], v[6], v[7], sx, sy),
            (v[0], v[1], v[5], v[4], sx, sz),
            (v[2], v[3], v[7], v[6], sx, sz),
            (v[0], v[4], v[7], v[3], sz, sy),
            (v[1], v[2], v[6], v[5], sz, sy),
        ]
        for a, b, c, d, w, h in faces:
            if uv_scale > 0.0:
                u0 = self.add_uv(0.0, 0.0)
                u1 = self.add_uv(w * uv_scale, 0.0)
                u2 = self.add_uv(w * uv_scale, h * uv_scale)
                u3 = self.add_uv(0.0, h * uv_scale)
                self.add_quad(mat, a, b, c, d, u0, u1, u2, u3)
            else:
                self.add_quad(mat, a, b, c, d)

    def add_bevel_box(self, mat, cx, cy, cz, sx, sy, sz, bev=0.02, rot_x=0.0, uv_scale=0.0):
        b = min(bev, sx * 0.25, sy * 0.25, sz * 0.25)
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        # Subdivide a slightly inset cage 1 level or chamfer corners via 3-slab cross
        if abs(rot_x) < 1e-6 and b <= 0.001:
            self.add_box(mat, cx, cy, cz, sx, sy, sz, uv_scale)
            return
        # Clean rotated beveled box via 2-step chamfered loft along Y
        cr, sr = math.cos(rot_x), math.sin(rot_x)
        def xform(x, y, z):
            ry = y * cr - z * sr
            rz = y * sr + z * cr
            return (cx + x, cy + ry, cz + rz)
        def ring(rx, ry, rz):
            return [
                xform(-rx + b, ry, -rz), xform(rx - b, ry, -rz),
                xform(rx, ry, -rz + b),  xform(rx, ry, rz - b),
                xform(rx - b, ry, rz),   xform(-rx + b, ry, rz),
                xform(-rx, ry, rz - b),  xform(-rx, ry, -rz + b),
            ]
        rings = [
            ring(hx - b, -hy, hz - b),
            ring(hx, -hy + b, hz),
            ring(hx,  hy - b, hz),
            ring(hx - b,  hy, hz - b),
        ]
        r_idx = [[self.add_v(*p) for p in r] for r in rings]
        n = 8
        for i in range(len(r_idx) - 1):
            ra, rb = r_idx[i], r_idx[i + 1]
            for j in range(n):
                jn = (j + 1) % n
                self.add_quad(mat, ra[j], ra[jn], rb[jn], rb[j])
        # Caps
        for r, idx, flip in ((rings[0], r_idx[0], True), (rings[-1], r_idx[-1], False)):
            ci = self.add_v(*v_avg(r))
            for j in range(n):
                jn = (j + 1) % n
                if flip:
                    self.add_tri(mat, ci, idx[jn], idx[j])
                else:
                    self.add_tri(mat, ci, idx[j], idx[jn])

    def add_cyl_x(self, mat, cx, cy, cz, r, w, segs=24):
        rings = []
        for s in (-0.5, 0.5):
            rings.append([
                self.add_v(cx + s * w, cy + math.cos(2 * math.pi * k / segs) * r, cz + math.sin(2 * math.pi * k / segs) * r)
                for k in range(segs)
            ])
        for j in range(segs):
            jn = (j + 1) % segs
            self.add_quad(mat, rings[0][j], rings[1][j], rings[1][jn], rings[0][jn])
        c0 = self.add_v(cx - 0.5 * w, cy, cz)
        c1 = self.add_v(cx + 0.5 * w, cy, cz)
        for j in range(segs):
            jn = (j + 1) % segs
            self.add_tri(mat, c0, rings[0][jn], rings[0][j])
            self.add_tri(mat, c1, rings[1][j], rings[1][jn])

    def add_cyl_z(self, mat, cx, cy, cz, r, l, segs=16):
        rings = []
        for s in (-0.5, 0.5):
            rings.append([
                self.add_v(cx + math.cos(2 * math.pi * k / segs) * r, cy + math.sin(2 * math.pi * k / segs) * r, cz + s * l)
                for k in range(segs)
            ])
        for j in range(segs):
            jn = (j + 1) % segs
            self.add_quad(mat, rings[0][j], rings[0][jn], rings[1][jn], rings[1][j])

    def add_torus_x(self, mat, cx, cy, cz, r_maj, r_min, seg_u=28, seg_v=10, x_scale=1.0):
        rings = []
        for u in range(seg_u):
            au = 2 * math.pi * u / seg_u
            ring = []
            for v in range(seg_v):
                av = 2 * math.pi * v / seg_v
                rr = r_maj + r_min * math.cos(av)
                ring.append(self.add_v(cx + r_min * math.sin(av) * x_scale, cy + rr * math.cos(au), cz + rr * math.sin(au)))
            rings.append(ring)
        for u in range(seg_u):
            ra, rb = rings[u], rings[(u + 1) % seg_u]
            for v in range(seg_v):
                vn = (v + 1) % seg_v
                self.add_quad(mat, ra[v], rb[v], rb[vn], ra[vn])

    def add_displaced_icosphere(self, mat, cx, cy, cz, radius, subdiv=2):
        phi = (1.0 + math.sqrt(5.0)) * 0.5
        base_v = [
            (-1, phi, 0), (1, phi, 0), (-1, -phi, 0), (1, -phi, 0),
            (0, -1, phi), (0, 1, phi), (0, -1, -phi), (0, 1, -phi),
            (phi, 0, -1), (phi, 0, 1), (-phi, 0, -1), (-phi, 0, 1),
        ]
        def norm(p):
            l = math.sqrt(p[0]*p[0] + p[1]*p[1] + p[2]*p[2])
            return (p[0]/l, p[1]/l, p[2]/l)
        vs = [norm(p) for p in base_v]
        fs = [
            (0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),
            (1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),
            (3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),
            (4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1),
        ]
        for _ in range(subdiv):
            cache = {}
            def mid(i, j):
                k = (i, j) if i < j else (j, i)
                if k not in cache:
                    cache[k] = len(vs)
                    vs.append(norm(v_scl(v_add(vs[i], vs[j]), 0.5)))
                return cache[k]
            nfs = []
            for a, b, c in fs:
                ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
                nfs.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])
            fs = nfs
        base = len(self.verts)
        for p in vs:
            n = math.sin(p[0]*4.8 + p[1]*3.7 + cx) * math.cos(p[2]*4.3 + cz)
            r = radius * (1.0 + 0.16 * n)
            self.verts.append((cx + p[0]*r, cy + p[1]*r, cz + p[2]*r))
        for a, b, c in fs:
            self.add_tri(mat, base + a, base + b, base + c)

    def write(self, obj_path: Path):
        # Write clean MTL
        mtl_lines = [f"# AnimeRattle Mesh Forge MTL ({self.mtl_name})"]
        for name, kd, pr, pm, ke, d, mkd in self.mats:
            mtl_lines.append(f"\nnewmtl {name}")
            mtl_lines.append(f"Kd {kd[0]:.4f} {kd[1]:.4f} {kd[2]:.4f}")
            mtl_lines.append(f"Pr {pr:.4f}")
            mtl_lines.append(f"Pm {pm:.4f}")
            if ke[0] > 0 or ke[1] > 0 or ke[2] > 0:
                mtl_lines.append(f"Ke {ke[0]:.4f} {ke[1]:.4f} {ke[2]:.4f}")
            if d < 0.99:
                mtl_lines.append(f"d {d:.4f}")
            if mkd:
                mtl_lines.append(f"map_Kd {mkd}")
        obj_path.with_suffix(".mtl").write_text("\n".join(mtl_lines) + "\n", encoding="utf-8")

        # Area-weighted smooth vertex normals
        norms = [[0.0, 0.0, 0.0] for _ in self.verts]
        total_tris = 0
        for tris in self.groups.values():
            total_tris += len(tris)
            for a, b, c, *_ in tris:
                va, vb, vc = self.verts[a], self.verts[b], self.verts[c]
                e1 = v_sub(vb, va)
                e2 = v_sub(vc, va)
                nx = e1[1]*e2[2] - e1[2]*e2[1]
                ny = e1[2]*e2[0] - e1[0]*e2[2]
                nz = e1[0]*e2[1] - e1[1]*e2[0]
                for idx in (a, b, c):
                    norms[idx][0] += nx
                    norms[idx][1] += ny
                    norms[idx][2] += nz

        lines = [f"mtllib {self.mtl_name}"]
        for x, y, z in self.verts:
            lines.append(f"v {x:.5f} {y:.5f} {z:.5f}")
        for u, v in self.uvs:
            lines.append(f"vt {u:.5f} {v:.5f}")
        for nx, ny, nz in norms:
            l = math.sqrt(nx*nx + ny*ny + nz*nz)
            nx, ny, nz = (0.0, 1.0, 0.0) if l < 1e-9 else (nx/l, ny/l, nz/l)
            lines.append(f"vn {nx:.5f} {ny:.5f} {nz:.5f}")
        for mat_name, tris in self.groups.items():
            lines.append(f"usemtl {mat_name}")
            for a, b, c, ua, ub, uc in tris:
                if ua >= 0 and ub >= 0 and uc >= 0:
                    lines.append(f"f {a+1}/{ua+1}/{a+1} {b+1}/{ub+1}/{b+1} {c+1}/{uc+1}/{c+1}")
                else:
                    lines.append(f"f {a+1}//{a+1} {b+1}//{b+1} {c+1}//{c+1}")
        obj_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"[MeshForge] {obj_path.name}: {len(self.verts)} verts, {total_tris} tris, {len(self.groups)} materials")


# ---------------------------------------------------------------------------
# 1. SUBSURF MODERN MUSCLE CAR & SEDAN (Native AnimeRattle +Z forward, +Y up)
# ---------------------------------------------------------------------------
def build_car(stem: str, paint_kd, tail_ke):
    mb = MeshBuilder(f"{stem}.mtl")
    mb.add_mat("car_paint", paint_kd, pr=0.07, pm=0.45)
    mb.add_mat("car_glass", (0.07, 0.12, 0.19), pr=0.02, pm=0.25, d=0.32)
    mb.add_mat("car_tire", (0.07, 0.07, 0.08), pr=0.80, pm=0.02)
    mb.add_mat("car_rim", (0.90, 0.92, 0.96), pr=0.08, pm=0.98)
    mb.add_mat("car_barrel", (0.05, 0.05, 0.06), pr=0.50, pm=0.45)
    mb.add_mat("car_caliper", (0.88, 0.08, 0.08), pr=0.25, pm=0.30)
    mb.add_mat("car_trim", (0.10, 0.11, 0.13), pr=0.34, pm=0.40)
    mb.add_mat("car_taillight", (0.98, 0.08, 0.06), pr=0.08, pm=0.0, ke=tail_ke)
    mb.add_mat("car_headlight", (1.0, 0.96, 0.86), pr=0.08, pm=0.0, ke=(3.8, 3.6, 3.0))

    # A. Catmull-Clark Level-2 SubSurf lower body (flared fenders, sculpted waist!)
    stations = [
        (-2.30, 0.80, 0.88, 0.82, 0.34, 0.64, 0.88),
        (-2.06, 0.90, 0.97, 0.91, 0.25, 0.64, 0.97),
        (-1.40, 0.96, 1.03, 0.95, 0.24, 0.66, 1.01),
        (-0.65, 0.91, 0.95, 0.90, 0.24, 0.64, 0.96),
        ( 0.25, 0.91, 0.95, 0.90, 0.24, 0.64, 0.95),
        ( 1.00, 0.93, 0.98, 0.91, 0.24, 0.63, 0.94),
        ( 1.50, 0.95, 1.01, 0.90, 0.24, 0.61, 0.91),
        ( 2.04, 0.88, 0.92, 0.83, 0.26, 0.56, 0.81),
        ( 2.30, 0.78, 0.82, 0.72, 0.30, 0.52, 0.68),
    ]
    lv, lf = [], []
    n_ring = 10
    for z, wb, wm, wt, yb, ym, yt in stations:
        lv.extend([
            (-wb, yb, z), (-wm, ym, z), (-wt, yt, z), (-wt*0.45, yt+0.03, z), (0.0, yt+0.045, z),
            (wt*0.45, yt+0.03, z), (wt, yt, z), (wm, ym, z), (wb, yb, z), (0.0, yb, z),
        ])
    for i in range(len(stations) - 1):
        a, b = i * n_ring, (i + 1) * n_ring
        for j in range(n_ring):
            jn = (j + 1) % n_ring
            lf.append((a + j, b + j, b + jn, a + jn))
    lf.append(tuple(reversed(range(n_ring))))
    last = (len(stations) - 1) * n_ring
    lf.append(tuple(range(last, last + n_ring)))
    mb.add_subsurf_mesh("car_paint", lv, lf, levels=2)

    # B. Catmull-Clark Level-2 Fastback Cabin Roof
    rst = [
        (-1.55, 0.76, 0.98, 1.02),
        (-0.96, 0.72, 1.04, 1.38),
        ( 0.38, 0.71, 1.04, 1.39),
        ( 0.64, 0.73, 1.00, 1.32),
    ]
    rv, rf = [], []
    for z, hw, yb, yt in rst:
        rv.extend([(-hw, yt-0.05, z), (-hw*0.82, yt, z), (0.0, yt+0.035, z), (hw*0.82, yt, z), (hw, yt-0.05, z), (0.0, yt-0.05, z)])
    for i in range(len(rst) - 1):
        a, b = i * 6, (i + 1) * 6
        for j in range(6):
            jn = (j + 1) % 6
            rf.append((a + j, b + j, b + jn, a + jn))
    mb.add_subsurf_mesh("car_paint", rv, rf, levels=2)

    # C. Smooth SubSurf Fastback Glasshouse
    gst = [
        (-1.66, 0.85, 0.72, 0.93, 1.00),
        (-0.98, 0.86, 0.68, 0.93, 1.35),
        ( 0.42, 0.86, 0.68, 0.93, 1.36),
        ( 1.12, 0.84, 0.74, 0.91, 0.96),
    ]
    gv, gf = [], []
    for z, wb, wt, yb, yt in gst:
        gv.extend([(-wb, yb, z), (-wt, yt, z), (wt, yt, z), (wb, yb, z)])
    for i in range(len(gst) - 1):
        a, b = i * 4, (i + 1) * 4
        for j in range(4):
            jn = (j + 1) % 4
            gf.append((a + j, b + j, b + jn, a + jn))
    mb.add_subsurf_mesh("car_glass", gv, gf, levels=1)

    # D. Deep-Dish 5-Spoke Chrome Alloy Wheels + Rounded Torus Tires + Red Brake Calipers!
    for sx in (-0.93, 0.93):
        out = 1.0 if sx > 0 else -1.0
        for sz in (-1.40, 1.40):
            mb.add_cyl_x("car_barrel", sx - out * 0.08, 0.40, sz, 0.44, 0.25, segs=24)
            mb.add_torus_x("car_tire", sx, 0.38, sz, 0.30, 0.085, seg_u=28, seg_v=10, x_scale=1.52)
            mb.add_cyl_x("car_barrel", sx + out * 0.01, 0.38, sz, 0.255, 0.23, segs=24)
            mb.add_box("car_caliper", sx + out * 0.07, 0.42, sz - 0.11, 0.05, 0.12, 0.07)
            mb.add_torus_x("car_rim", sx + out * 0.125, 0.38, sz, 0.245, 0.022, seg_u=28, seg_v=8)
            mb.add_cyl_x("car_rim", sx + out * 0.125, 0.38, sz, 0.068, 0.045, segs=18)
            for sp in range(5):
                ang = 2 * math.pi * sp / 5.0 + 0.18
                dy, dz = math.cos(ang), math.sin(ang)
                py, pz = -dz * 0.022, dy * 0.022
                x0, x1 = sx + out * 0.105, sx + out * 0.142
                r0, r1 = 0.055, 0.235
                p = [
                    mb.add_v(x0, 0.38 + dy*r0 - py, sz + dz*r0 - pz),
                    mb.add_v(x0, 0.38 + dy*r0 + py, sz + dz*r0 + pz),
                    mb.add_v(x0, 0.38 + dy*r1 + py, sz + dz*r1 + pz),
                    mb.add_v(x0, 0.38 + dy*r1 - py, sz + dz*r1 - pz),
                    mb.add_v(x1, 0.38 + dy*r0 - py, sz + dz*r0 - pz),
                    mb.add_v(x1, 0.38 + dy*r0 + py, sz + dz*r0 + pz),
                    mb.add_v(x1, 0.38 + dy*r1 + py, sz + dz*r1 + pz),
                    mb.add_v(x1, 0.38 + dy*r1 - py, sz + dz*r1 - pz),
                ]
                mb.add_quad("car_rim", p[4], p[5], p[6], p[7])
                mb.add_quad("car_rim", p[0], p[3], p[2], p[1])
                mb.add_quad("car_rim", p[0], p[4], p[7], p[3])
                mb.add_quad("car_rim", p[1], p[2], p[6], p[5])

    # E. Beveled Diffuser, Dual Chrome Exhausts, Mirrors, Shark-Fin, Spoiler & LED Taillights
    mb.add_bevel_box("car_trim", 0.0, 0.26, -2.28, 1.66, 0.18, 0.18, 0.02)
    mb.add_bevel_box("car_trim", 0.0, 0.60, -2.30, 1.56, 0.24, 0.06, 0.01)
    mb.add_bevel_box("car_trim", 0.0, 0.54,  2.29, 1.38, 0.22, 0.08, 0.015)
    mb.add_bevel_box("car_trim", 0.0, 0.22,  0.00, 1.90, 0.08, 2.20, 0.01)
    mb.add_bevel_box("car_paint", -1.04, 1.03, 0.50, 0.18, 0.10, 0.14, 0.02)
    mb.add_bevel_box("car_paint",  1.04, 1.03, 0.50, 0.18, 0.10, 0.14, 0.02)
    mb.add_bevel_box("car_trim",   0.00, 1.43,-0.80, 0.04, 0.09, 0.18, 0.01)
    mb.add_bevel_box("car_trim",   0.00, 0.94,-2.22, 1.64, 0.04, 0.12, 0.01)
    for ex in (-0.54, 0.54):
        mb.add_cyl_z("car_rim", ex, 0.24, -2.34, 0.055, 0.14, segs=16)
    mb.add_box("car_taillight",  0.00, 0.80, -2.31, 1.58, 0.042, 0.04)
    mb.add_box("car_taillight",  0.00, 0.73, -2.31, 1.52, 0.032, 0.04)
    mb.add_box("car_taillight", -0.82, 0.80, -2.21, 0.04, 0.042, 0.20)
    mb.add_box("car_taillight",  0.82, 0.80, -2.21, 0.04, 0.042, 0.20)
    mb.add_box("car_headlight", -0.60, 0.62,  2.30, 0.36, 0.09, 0.05)
    mb.add_box("car_headlight",  0.60, 0.62,  2.30, 0.36, 0.09, 0.05)

    mb.write(OBJ_DIR / f"{stem}.obj")


# ---------------------------------------------------------------------------
# 2. DETAILED 2-STORY EMERALD CORNER STOREFRONT (Sills, Lintels, HVAC, Awnings, Sign!)
# ---------------------------------------------------------------------------
def build_storefront():
    mb = MeshBuilder("storefront_corner_forge.mtl")
    mb.add_mat("sf_brick", (1.0, 1.0, 1.0), pr=0.58, pm=0.0, map_kd="../tex/tex_green_brick.arx")
    mb.add_mat("sf_trim", (0.95, 0.96, 0.97), pr=0.35, pm=0.02)
    mb.add_mat("sf_glass", (0.14, 0.28, 0.40), pr=0.04, pm=0.22, d=0.45)
    mb.add_mat("sf_dark", (0.11, 0.14, 0.17), pr=0.25, pm=0.35)
    mb.add_mat("sf_awning", (0.07, 0.42, 0.30), pr=0.52, pm=0.0)
    mb.add_mat("sf_sign", (0.94, 0.92, 0.84), pr=0.38, pm=0.0)
    mb.add_mat("sf_hvac", (0.64, 0.66, 0.70), pr=0.42, pm=0.55)

    # Main 2-story corner masonry mass with crisp UVs for painted emerald brick!
    mb.add_box("sf_brick", 0.0, 3.0, 0.0, 11.6, 6.0, 7.2, uv_scale=0.38)
    # Stepped beveled rooftop cornice + mid-floor stringcourse + corner pilasters
    mb.add_bevel_box("sf_trim", 0.0, 6.18, 0.0, 12.05, 0.36, 7.65, 0.04)
    mb.add_bevel_box("sf_trim", 0.0, 5.92, 0.0, 11.82, 0.16, 7.42, 0.02)
    mb.add_bevel_box("sf_trim", 0.0, 3.16, 0.0, 11.84, 0.18, 7.44, 0.02)
    for px in (-5.78, 5.78):
        for pz in (-3.58, 3.58):
            mb.add_bevel_box("sf_trim", px, 3.0, pz, 0.32, 6.0, 0.32, 0.02)
    # Rooftop HVAC units
    mb.add_bevel_box("sf_hvac", -2.2, 6.65, 0.4, 1.6, 0.65, 1.3, 0.03)
    mb.add_bevel_box("sf_hvac",  2.4, 6.55,-0.8, 1.2, 0.48, 1.0, 0.03)

    # 7 narrow 2nd-floor windows with projecting sills, lintels, mullions & reflective glass!
    for wi in range(7):
        wx = -4.2 + wi * 1.40
        wz = 3.62
        mb.add_bevel_box("sf_trim", wx, 4.66, wz, 0.76, 1.52, 0.16, 0.015)
        mb.add_bevel_box("sf_trim", wx, 3.86, wz + 0.05, 0.88, 0.10, 0.22, 0.015)
        mb.add_bevel_box("sf_trim", wx, 5.46, wz + 0.04, 0.86, 0.12, 0.20, 0.015)
        mb.add_box("sf_glass", wx, 4.66, wz + 0.05, 0.58, 1.32, 0.08)
        mb.add_box("sf_trim",  wx, 4.66, wz + 0.09, 0.60, 0.05, 0.04)

    # Central mounted storefront signboard (like @ricksclips3000!)
    mb.add_bevel_box("sf_awning", 0.0, 3.42, 3.74, 3.1, 0.92, 0.22, 0.03)
    mb.add_box("sf_sign", 0.0, 3.42, 3.84, 2.7, 0.68, 0.08)
    for lx in (-0.72, 0.0, 0.72):
        mb.add_box("sf_dark", lx, 3.42, 3.89, 0.48, 0.34, 0.04)

    # 3 ground-floor shopfront bays with mullions, recessed glass, kickplates & sloped awnings!
    for si in range(3):
        sx = -3.5 + si * 3.5
        sz = 3.62
        mb.add_bevel_box("sf_trim", sx, 1.48, sz, 2.88, 2.52, 0.16, 0.015)
        mb.add_box("sf_glass", sx, 1.62, sz + 0.04, 2.64, 1.98, 0.08)
        mb.add_box("sf_dark",  sx, 0.36, sz + 0.04, 2.72, 0.56, 0.14)
        mb.add_box("sf_trim",  sx - 0.88, 1.62, sz + 0.08, 0.06, 1.98, 0.06)
        mb.add_box("sf_trim",  sx + 0.88, 1.62, sz + 0.08, 0.06, 1.98, 0.06)
        mb.add_bevel_box("sf_awning", sx, 2.74, sz + 0.36, 2.94, 0.12, 0.72, 0.015, rot_x=0.35)

    mb.write(OBJ_DIR / "storefront_corner_forge.obj")


# ---------------------------------------------------------------------------
# 3. ORGANIC DISPLACED MULTI-CANOPY CITY STREET TREE
# ---------------------------------------------------------------------------
def build_tree():
    mb = MeshBuilder("street_tree_forge.mtl")
    mb.add_mat("tree_bark", (0.24, 0.17, 0.12), pr=0.86, pm=0.0)
    mb.add_mat("tree_leaf_a", (0.14, 0.42, 0.12), pr=0.68, pm=0.0)
    mb.add_mat("tree_leaf_b", (0.22, 0.52, 0.16), pr=0.64, pm=0.0)

    # Tapered trunk
    segs = 12
    r0 = [mb.add_v(math.cos(2*math.pi*k/segs)*0.20, 0.0, math.sin(2*math.pi*k/segs)*0.20) for k in range(segs)]
    r1 = [mb.add_v(math.cos(2*math.pi*k/segs)*0.10, 2.5, math.sin(2*math.pi*k/segs)*0.10) for k in range(segs)]
    for j in range(segs):
        jn = (j + 1) % segs
        mb.add_quad("tree_bark", r0[j], r0[jn], r1[jn], r1[j])

    for loc, rad, mat in (
        (( 0.00, 3.05,  0.00), 1.05, "tree_leaf_a"),
        (( 0.68, 2.72,  0.35), 0.78, "tree_leaf_b"),
        ((-0.65, 2.78,  0.28), 0.82, "tree_leaf_a"),
        (( 0.22, 2.68, -0.62), 0.76, "tree_leaf_b"),
        ((-0.35, 2.95, -0.55), 0.72, "tree_leaf_b"),
        (( 0.05, 3.25,  0.58), 0.68, "tree_leaf_a"),
    ):
        mb.add_displaced_icosphere(mat, loc[0], loc[1], loc[2], rad, subdiv=2)

    mb.write(OBJ_DIR / "street_tree_forge.obj")


def main():
    t0 = time.perf_counter()
    build_car("muscle_car_forge", (0.84, 0.05, 0.11), (3.8, 0.20, 0.12))
    build_car("sedan_forge", (0.18, 0.27, 0.30), (1.5, 0.08, 0.06))
    build_storefront()
    build_tree()
    print(f"[MeshForge] ALL STUDIO ASSETS FORGED IN {time.perf_counter() - t0:.2f}s (ZERO Blender!)")


if __name__ == "__main__":
    main()
