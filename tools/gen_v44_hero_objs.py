#!/usr/bin/env python3
"""
Generate 6 smooth, curved, watertight sculpted .OBJ hero meshes with smooth
vertex normals for AnimeRattle v4.4 (replacing blocky primitive cars, ships,
vault doors, chairs, and curved banked highway overpasses):
  1. assets/obj/sedan_hero.obj
  2. assets/obj/taxi_hero.obj
  3. assets/obj/spacecraft_hero.obj
  4. assets/obj/vault_door_hero.obj
  5. assets/obj/office_chair_hero.obj
  6. assets/obj/curved_highway_hero.obj
"""
import math
from pathlib import Path

OUT_DIR = Path("/home/alfred/AnimeRattle/assets/obj")


class ObjBuilder:
    def __init__(self):
        self.verts = []
        self.faces = []  # 0-indexed triples

    def add_v(self, x, y, z):
        self.verts.append((float(x), float(y), float(z)))
        return len(self.verts) - 1

    def add_tri(self, a, b, c):
        self.faces.append((a, b, c))

    def add_quad(self, a, b, c, d):
        self.faces.append((a, b, c))
        self.faces.append((a, c, d))

    def add_loft(self, rings, cap_start=True, cap_end=True):
        """Loft a sequence of closed rings (each ring is a list of (x,y,z) of equal len)."""
        r_idx = [[self.add_v(*p) for p in ring] for ring in rings]
        n = len(rings[0])
        for i in range(len(r_idx) - 1):
            a, b = r_idx[i], r_idx[i + 1]
            for j in range(n):
                jn = (j + 1) % n
                self.add_quad(a[j], b[j], b[jn], a[jn])
        if cap_start:
            cx = sum(p[0] for p in rings[0]) / n
            cy = sum(p[1] for p in rings[0]) / n
            cz = sum(p[2] for p in rings[0]) / n
            ci = self.add_v(cx, cy, cz)
            for j in range(n):
                jn = (j + 1) % n
                self.add_tri(ci, r_idx[0][jn], r_idx[0][j])
        if cap_end:
            cx = sum(p[0] for p in rings[-1]) / n
            cy = sum(p[1] for p in rings[-1]) / n
            cz = sum(p[2] for p in rings[-1]) / n
            ci = self.add_v(cx, cy, cz)
            for j in range(n):
                jn = (j + 1) % n
                self.add_tri(ci, r_idx[-1][j], r_idx[-1][jn])

    def add_box(self, cx, cy, cz, sx, sy, sz):
        hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
        v = [
            self.add_v(cx - hx, cy - hy, cz - hz),
            self.add_v(cx + hx, cy - hy, cz - hz),
            self.add_v(cx + hx, cy + hy, cz - hz),
            self.add_v(cx - hx, cy + hy, cz - hz),
            self.add_v(cx - hx, cy - hy, cz + hz),
            self.add_v(cx + hx, cy - hy, cz + hz),
            self.add_v(cx + hx, cy + hy, cz + hz),
            self.add_v(cx - hx, cy + hy, cz + hz),
        ]
        self.add_quad(v[0], v[3], v[2], v[1])
        self.add_quad(v[4], v[5], v[6], v[7])
        self.add_quad(v[0], v[1], v[5], v[4])
        self.add_quad(v[2], v[3], v[7], v[6])
        self.add_quad(v[0], v[4], v[7], v[3])
        self.add_quad(v[1], v[2], v[6], v[5])

    def add_cylinder(self, cx, cy, cz, r, h, segs=16, axis="y"):
        rings = []
        for s in (-0.5, 0.5):
            ring = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                ca, sa = math.cos(a) * r, math.sin(a) * r
                if axis == "y":
                    ring.append((cx + ca, cy + s * h, cz + sa))
                elif axis == "z":
                    ring.append((cx + ca, cy + sa, cz + s * h))
                else:
                    ring.append((cx + s * h, cy + ca, cz + sa))
            rings.append(ring)
        self.add_loft(rings, True, True)

    def write(self, path: Path):
        # Compute smooth area-weighted vertex normals
        norms = [[0.0, 0.0, 0.0] for _ in self.verts]
        for a, b, c in self.faces:
            va, vb, vc = self.verts[a], self.verts[b], self.verts[c]
            e1 = (vb[0] - va[0], vb[1] - va[1], vb[2] - va[2])
            e2 = (vc[0] - va[0], vc[1] - va[1], vc[2] - va[2])
            nx = e1[1] * e2[2] - e1[2] * e2[1]
            ny = e1[2] * e2[0] - e1[0] * e2[2]
            nz = e1[0] * e2[1] - e1[1] * e2[0]
            for idx in (a, b, c):
                norms[idx][0] += nx
                norms[idx][1] += ny
                norms[idx][2] += nz

        lines = [f"# AnimeRattle v4.4 Sculpted Hero OBJ: {path.name}"]
        for x, y, z in self.verts:
            lines.append(f"v {x:.5f} {y:.5f} {z:.5f}")
        for nx, ny, nz in norms:
            l = math.sqrt(nx * nx + ny * ny + nz * nz)
            if l < 1e-9:
                nx, ny, nz = 0.0, 1.0, 0.0
            else:
                nx, ny, nz = nx / l, ny / l, nz / l
            lines.append(f"vn {nx:.5f} {ny:.5f} {nz:.5f}")
        for a, b, c in self.faces:
            lines.append(f"f {a+1}//{a+1} {b+1}//{b+1} {c+1}//{c+1}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"WROTE {path.name}: {len(self.verts)} verts, {len(self.faces)} tris")


def build_sedan(with_taxi_sign=False):
    b = ObjBuilder()
    # Sleek longitudinal profile stations (z from rear -2.1 to front +2.1):
    # (z, half_w_bottom, half_w_top, y_bottom, y_top)
    stations = [
        (-2.12, 0.72, 0.62, 0.34, 0.72),
        (-1.85, 0.90, 0.80, 0.24, 0.88),
        (-1.35, 0.94, 0.74, 0.24, 1.00),
        (-0.82, 0.94, 0.66, 0.24, 1.38),  # rear C-pillar sloped fastback
        ( 0.05, 0.94, 0.66, 0.24, 1.42),  # curved roof crown
        ( 0.78, 0.94, 0.76, 0.24, 0.96),  # raked windshield base
        ( 1.68, 0.90, 0.78, 0.24, 0.84),  # sculpted sloped hood
        ( 2.12, 0.70, 0.58, 0.30, 0.66),  # rounded nose bumper
    ]
    rings = []
    for z, hwb, hwt, yb, yt in stations:
        ym = yb + (yt - yb) * 0.54
        hwm = max(hwb, hwt) + 0.04
        ring = [
            (-hwb * 0.88, yb, z),
            (-hwm, ym, z),
            (-hwt, yt - 0.06, z),
            (0.0, yt + 0.03, z),
            (hwt, yt - 0.06, z),
            (hwm, ym, z),
            (hwb * 0.88, yb, z),
            (0.0, yb - 0.02, z),
        ]
        rings.append(ring)
    b.add_loft(rings, True, True)
    # 4 smooth wheel arches / wheels
    for sx in (-0.90, 0.90):
        for sz in (-1.28, 1.28):
            b.add_cylinder(sx, 0.34, sz, 0.34, 0.24, segs=16, axis="x")
    if with_taxi_sign:
        b.add_box(0.0, 1.54, -0.10, 0.58, 0.20, 0.24)
    return b


def build_spacecraft():
    b = ObjBuilder()
    # Sleek tapered aerodynamic LODESTAR fuselage along Z (-4.5 rear -> +4.5 nose)
    stations = [
        (-4.5, 0.52, 0.42),
        (-3.6, 0.95, 0.78),
        (-1.8, 1.18, 0.92),
        ( 1.4, 1.12, 0.88),
        ( 2.8, 0.76, 0.62),
        ( 3.9, 0.32, 0.28),
        ( 4.5, 0.05, 0.05),
    ]
    rings = []
    segs = 16
    for z, rx, ry in stations:
        ring = []
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            ring.append((math.cos(a) * rx, math.sin(a) * ry, z))
        rings.append(ring)
    b.add_loft(rings, True, True)
    # Swept delta wings & dorsal tail fin
    for s in (-1.0, 1.0):
        b.add_box(s * 1.65, -0.12, -2.4, 1.85, 0.14, 2.2)
    b.add_box(0.0, 1.15, -3.1, 0.14, 1.25, 1.8)
    # Engine bell nozzle
    b.add_cylinder(0.0, 0.0, -4.85, 0.62, 0.72, segs=16, axis="z")
    return b


def build_vault_door():
    b = ObjBuilder()
    # Massive circular vault face + 24 radial locking gear teeth + central spoked wheel
    b.add_cylinder(0.0, 0.0, 0.0, 2.35, 0.42, segs=32, axis="z")
    b.add_cylinder(0.0, 0.0, 0.24, 1.92, 0.16, segs=28, axis="z")
    for k in range(24):
        a = 2.0 * math.pi * k / 24.0
        tx, ty = math.cos(a) * 2.46, math.sin(a) * 2.46
        b.add_cylinder(tx, ty, 0.05, 0.14, 0.32, segs=8, axis="z")
    # Spoked wheel hub + 8 spokes + outer rim ring segments
    b.add_cylinder(0.0, 0.0, 0.46, 0.26, 0.32, segs=14, axis="z")
    for k in range(8):
        a = 2.0 * math.pi * k / 8.0
        for r in (0.45, 0.75):
            b.add_cylinder(math.cos(a) * r, math.sin(a) * r, 0.56, 0.06, 0.14, segs=8, axis="z")
    return b


def build_office_chair():
    b = ObjBuilder()
    # Curved ergonomic backrest + seat cushion + pneumatic column + 5-star caster base
    b.add_box(0.0, 0.52, 0.0, 0.58, 0.10, 0.54)
    b.add_box(0.0, 0.98, -0.25, 0.54, 0.82, 0.09)
    b.add_cylinder(0.0, 0.28, 0.0, 0.045, 0.42, segs=12, axis="y")
    for k in range(5):
        a = 2.0 * math.pi * k / 5.0
        b.add_box(math.cos(a) * 0.20, 0.08, math.sin(a) * 0.20, 0.34, 0.04, 0.06)
        b.add_cylinder(math.cos(a) * 0.34, 0.04, math.sin(a) * 0.34, 0.04, 0.04, segs=8, axis="x")
    return b


def build_curved_highway():
    b = ObjBuilder()
    # Smoothly curving banked 3D highway overpass (24 spline segments along a 90-deg sweeping arc!)
    rings = []
    segs = 24
    R = 14.0
    for i in range(segs + 1):
        u = i / float(segs)
        ang = -0.65 + u * 1.30
        cx = (math.cos(ang) - 1.0) * R
        cz = math.sin(ang) * R
        cy = 1.6 + math.sin(u * math.pi) * 1.8
        # Radial normal (nx, 0, nz)
        nx, nz = math.cos(ang), math.sin(ang)
        w = 3.2
        bank = 0.22
        # Cross-section with concrete jersey side barriers
        pts = [
            (cx - nx * (w + 0.35), cy - 0.55 - bank, cz - nz * (w + 0.35)),
            (cx - nx * (w + 0.35), cy + 0.52 - bank, cz - nz * (w + 0.35)),
            (cx - nx * w,          cy + 0.52 - bank, cz - nz * w),
            (cx - nx * w,          cy - bank,        cz - nz * w),
            (cx + nx * w,          cy + bank,        cz + nz * w),
            (cx + nx * w,          cy + 0.52 + bank, cz + nz * w),
            (cx + nx * (w + 0.35), cy + 0.52 + bank, cz + nz * (w + 0.35)),
            (cx + nx * (w + 0.35), cy - 0.55 + bank, cz + nz * (w + 0.35)),
        ]
        rings.append(pts)
    b.add_loft(rings, True, True)
    return b


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_sedan(False).write(OUT_DIR / "sedan_hero.obj")
    build_sedan(True).write(OUT_DIR / "taxi_hero.obj")
    build_spacecraft().write(OUT_DIR / "spacecraft_hero.obj")
    build_vault_door().write(OUT_DIR / "vault_door_hero.obj")
    build_office_chair().write(OUT_DIR / "office_chair_hero.obj")
    build_curved_highway().write(OUT_DIR / "curved_highway_hero.obj")


if __name__ == "__main__":
    main()
