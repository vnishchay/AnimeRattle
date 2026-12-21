#!/usr/bin/env python3
"""Parametric sculpted 3D hero OBJ generator for AnimeRattle.

Pure Python (math only). Emits watertight closed-shell triangle meshes with
vertex normals in Wavefront OBJ (v, vn, triangulated f v//vn) compatible with
studio_engine::load_obj_file.

Coordinates: right-handed, +Y up, ground plane y=0.
Facing / layout:
  locomotive_hero.obj    front (cowcatcher, smokebox, smokestack) faces -Z; cab at +Z
  canyon_boulder.obj     irregular boulder, long axis along X, flat base on y=0
  pine_tree_hero.obj     vertical conifer along +Y, flat trunk base on y=0
  lantern_hero.obj       vertical hexagonal lantern along +Y, flat plinth base on y=0
  rail_track_section.obj 4 m straight track along Z (-2..+2), rails along Z, base on y=0
"""

import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "assets", "obj")
TAU = 2.0 * math.pi
BOX_FACES = (
    (0, 3, 2, 1), (4, 5, 6, 7), (0, 4, 7, 3),
    (1, 2, 6, 5), (0, 1, 5, 4), (3, 7, 6, 2),
)


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _len(a):
    return math.sqrt(_dot(a, a))


def _norm(a):
    ln = _len(a)
    if ln < 1e-12:
        raise ValueError("zero-length vector")
    return (a[0] / ln, a[1] / ln, a[2] / ln)


def hash01(i, j, k=0):
    x = (int(i) * 374761393 + int(j) * 668265263 + int(k) * 2147483647 + 1274126177) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    x ^= x >> 16
    return (x & 0xFFFFFF) / float(0x1000000)


class Part:
    """One closed triangle shell."""

    def __init__(self):
        self.verts = []
        self.tris = []

    def v(self, p):
        self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.verts) - 1

    def tri(self, a, b, c):
        self.tris.append((a, b, c))

    def quad(self, a, b, c, d):
        self.tris.append((a, b, c))
        self.tris.append((a, c, d))


class Mesh:
    def __init__(self, name, crease_deg, meta):
        self.name = name
        self.crease_deg = crease_deg
        self.meta = list(meta)
        self.parts = []

    def add(self, part):
        if not part.tris:
            raise ValueError("%s: empty part" % self.name)
        fix_winding(part)
        verify_closed_part(part)
        self.parts.append(part)


def signed_volume(part):
    vol = 0.0
    for i, j, k in part.tris:
        vol += _dot(part.verts[i], _cross(part.verts[j], part.verts[k]))
    return vol / 6.0


def fix_winding(part):
    vol = signed_volume(part)
    if abs(vol) < 1e-12:
        raise ValueError("zero-volume closed part")
    if vol < 0.0:
        part.tris = [(a, c, b) for a, b, c in part.tris]


def verify_closed_part(part):
    for a, b, c in part.tris:
        if a == b or b == c or c == a:
            raise ValueError("degenerate index face")
    directed = {}
    for a, b, c in part.tris:
        for u, v in ((a, b), (b, c), (c, a)):
            key = (u, v)
            directed[key] = directed.get(key, 0) + 1
    for (u, v), cnt in directed.items():
        if cnt != 1 or directed.get((v, u), 0) != 1:
            raise ValueError("part is not a closed orientable shell")


def append_transformed(dst, src, fn):
    base = len(dst.verts)
    for p in src.verts:
        dst.verts.append(fn(p))
    for a, b, c in src.tris:
        dst.tris.append((a + base, b + base, c + base))


def ring_xy(n, rx, ry, z, cx=0.0, cy=0.0, phase=0.0):
    out = []
    for j in range(n):
        a = phase + TAU * j / n
        out.append((cx + rx * math.cos(a), cy + ry * math.sin(a), z))
    return out


def ring_xz(n, rx, rz, y, cx=0.0, cz=0.0, phase=0.0):
    out = []
    for j in range(n):
        a = phase + TAU * j / n
        out.append((cx + rx * math.cos(a), y, cz - rz * math.sin(a)))
    return out


def add_box(part, center, size, rot_y=0.0):
    hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    local = (
        (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
        (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
    )
    cs, sn = math.cos(rot_y), math.sin(rot_y)
    ids = []
    for x, y, z in local:
        rx_ = x * cs + z * sn
        rz_ = -x * sn + z * cs
        ids.append(part.v((center[0] + rx_, center[1] + y, center[2] + rz_)))
    for a, b, c, d in BOX_FACES:
        part.quad(ids[a], ids[b], ids[c], ids[d])


def add_beam(part, p0, p1, width, height, up_hint=(0.0, 1.0, 0.0)):
    axis_vec = _sub(p1, p0)
    length = _len(axis_vec)
    if length < 1e-9:
        raise ValueError("zero-length beam")
    axis = _mul(axis_vec, 1.0 / length)
    ref = up_hint
    if abs(_dot(axis, ref)) > 0.95:
        ref = (0.0, 0.0, 1.0)
        if abs(_dot(axis, ref)) > 0.95:
            ref = (1.0, 0.0, 0.0)
    side = _norm(_cross(axis, ref))
    up2 = _cross(axis, side)
    mid = _mul(_add(p0, p1), 0.5)
    hw, hh, hl = width * 0.5, height * 0.5, length * 0.5
    local = (
        (-hw, -hh, -hl), (hw, -hh, -hl), (hw, hh, -hl), (-hw, hh, -hl),
        (-hw, -hh, hl), (hw, -hh, hl), (hw, hh, hl), (-hw, hh, hl),
    )
    ids = []
    for lx, ly, lz in local:
        p = _add(mid, _add(_mul(side, lx), _add(_mul(up2, ly), _mul(axis, lz))))
        ids.append(part.v(p))
    for a, b, c, d in BOX_FACES:
        part.quad(ids[a], ids[b], ids[c], ids[d])


def add_tri_prism(part, p0, p1, radius, up_hint=(0.0, 0.0, 1.0)):
    axis_vec = _sub(p1, p0)
    length = _len(axis_vec)
    if length < 1e-9:
        raise ValueError("zero-length prism")
    axis = _mul(axis_vec, 1.0 / length)
    ref = up_hint
    if abs(_dot(axis, ref)) > 0.95:
        ref = (1.0, 0.0, 0.0)
        if abs(_dot(axis, ref)) > 0.95:
            ref = (0.0, 1.0, 0.0)
    side = _norm(_cross(axis, ref))
    up2 = _cross(axis, side)
    a_ids, b_ids = [], []
    for k in range(3):
        ang = TAU * k / 3.0 + math.pi * 0.5
        off = _add(_mul(side, radius * math.cos(ang)), _mul(up2, radius * math.sin(ang)))
        a_ids.append(part.v(_add(p0, off)))
        b_ids.append(part.v(_add(p1, off)))
    part.tri(a_ids[0], a_ids[2], a_ids[1])
    part.tri(b_ids[0], b_ids[1], b_ids[2])
    for k in range(3):
        k2 = (k + 1) % 3
        part.quad(a_ids[k], a_ids[k2], b_ids[k2], b_ids[k])


def add_rivet(part, pos, normal, half, height):
    n = _norm(normal)
    ref = (0.0, 0.0, 1.0) if abs(n[2]) < 0.9 else (1.0, 0.0, 0.0)
    t1 = _norm(_cross(n, ref))
    t2 = _cross(n, t1)
    base = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        base.append(part.v(_add(pos, _add(_mul(t1, sx * half), _mul(t2, sy * half)))))
    apex = part.v(_add(pos, _mul(n, height)))
    for k in range(4):
        k2 = (k + 1) % 4
        part.tri(base[k], base[k2], apex)
    part.tri(base[0], base[2], base[1])
    part.tri(base[0], base[3], base[2])


def loft_z(part, rings, cap_start=True, cap_end=True):
    rid = [[part.v(p) for p in ring] for ring in rings]
    n = len(rid[0])
    for a in range(len(rid) - 1):
        r0, r1 = rid[a], rid[a + 1]
        for j in range(n):
            j2 = (j + 1) % n
            part.quad(r0[j], r0[j2], r1[j2], r1[j])
    if cap_start:
        r = rid[0]
        for j in range(1, n - 1):
            part.tri(r[0], r[j + 1], r[j])
    if cap_end:
        r = rid[-1]
        for j in range(1, n - 1):
            part.tri(r[0], r[j], r[j + 1])
    return rid


def loft_y(part, rings, cap_start=True, cap_end=True, bottom_center=None, top_center=None):
    rid = [[part.v(p) for p in ring] for ring in rings]
    n = len(rid[0])
    for a in range(len(rid) - 1):
        r0, r1 = rid[a], rid[a + 1]
        for j in range(n):
            j2 = (j + 1) % n
            part.quad(r0[j], r0[j2], r1[j2], r1[j])
    if cap_start:
        r = rid[0]
        if bottom_center is not None:
            c = part.v(bottom_center)
            for j in range(n):
                part.tri(r[(j + 1) % n], r[j], c)
        else:
            for j in range(1, n - 1):
                part.tri(r[0], r[j + 1], r[j])
    if cap_end:
        r = rid[-1]
        if top_center is not None:
            c = part.v(top_center)
            for j in range(n):
                part.tri(r[j], r[(j + 1) % n], c)
        else:
            for j in range(1, n - 1):
                part.tri(r[0], r[j], r[j + 1])
    return rid


def add_ngon_prism(part, n, r, y0, y1, phase=0.0, cx=0.0, cz=0.0):
    rings = [ring_xz(n, r, r, y0, cx, cz, phase), ring_xz(n, r, r, y1, cx, cz, phase)]
    loft_y(part, rings, True, True)


def add_revolved_profile(part, n, profile):
    rid = []
    for dz, r in profile:
        rid.append([part.v(p) for p in ring_xy(n, r, r, dz)])
    m = len(profile)
    for a in range(m):
        b = (a + 1) % m
        ra, rb = rid[a], rid[b]
        for j in range(n):
            j2 = (j + 1) % n
            part.quad(ra[j], ra[j2], rb[j2], rb[j])


def add_torus(part, center, R, r, major_seg, minor_seg):
    cx, cy, cz = center
    rid = []
    for i in range(major_seg):
        th = TAU * i / major_seg
        ring = []
        for j in range(minor_seg):
            ph = TAU * j / minor_seg
            rad = R + r * math.cos(ph)
            ring.append(part.v((
                cx + rad * math.cos(th),
                cy + rad * math.sin(th),
                cz + r * math.sin(ph),
            )))
        rid.append(ring)
    for i in range(major_seg):
        i2 = (i + 1) % major_seg
        for j in range(minor_seg):
            j2 = (j + 1) % minor_seg
            part.quad(rid[i][j], rid[i2][j], rid[i2][j2], rid[i][j2])


def ear_clip(poly):
    n = len(poly)
    if n < 3:
        raise ValueError("polygon needs at least 3 points")
    area_sum = 0.0
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        area_sum += x1 * y2 - x2 * y1
    if area_sum <= 0.0:
        raise ValueError("ear_clip expects a CCW polygon")

    def cross2(ia, ib, ic):
        ax, ay = poly[ia]
        bx, by = poly[ib]
        cx, cy = poly[ic]
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    idx = list(range(n))
    tris = []
    guard = 0
    while len(idx) > 3:
        guard += 1
        if guard > 10000:
            raise ValueError("ear clipping failed")
        m = len(idx)
        clipped = False
        for k in range(m):
            ia = idx[(k - 1) % m]
            ib = idx[k]
            ic = idx[(k + 1) % m]
            if cross2(ia, ib, ic) <= 1e-12:
                continue
            a, b, c = poly[ia], poly[ib], poly[ic]
            inside = False
            for im in idx:
                if im == ia or im == ib or im == ic:
                    continue
                px, py = poly[im]
                d1 = (b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])
                d2 = (c[0] - b[0]) * (py - b[1]) - (c[1] - b[1]) * (px - b[0])
                d3 = (a[0] - c[0]) * (py - c[1]) - (a[1] - c[1]) * (px - c[0])
                if d1 >= -1e-12 and d2 >= -1e-12 and d3 >= -1e-12:
                    inside = True
                    break
            if not inside:
                tris.append((ia, ib, ic))
                idx.pop(k)
                clipped = True
                break
        if not clipped:
            raise ValueError("ear clipping stuck")
    tris.append((idx[0], idx[1], idx[2]))
    return tris


def extrude_polygon_z(part, profile, stations, scale_center=(0.0, 0.0), offset=(0.0, 0.0)):
    cx, cy = scale_center
    ox, oy = offset
    rid = []
    for z, s in stations:
        ring = []
        for px, py in profile:
            ring.append(part.v((
                ox + cx + (px - cx) * s,
                oy + cy + (py - cy) * s,
                z,
            )))
        rid.append(ring)
    tris2d = ear_clip(profile)
    n = len(profile)
    for a in range(len(rid) - 1):
        r0, r1 = rid[a], rid[a + 1]
        for j in range(n):
            j2 = (j + 1) % n
            part.quad(r0[j], r0[j2], r1[j2], r1[j])
    first, last = rid[0], rid[-1]
    for i, j, k in tris2d:
        part.tri(last[i], last[j], last[k])
        part.tri(first[i], first[k], first[j])


def build_locomotive():
    mesh = Mesh("locomotive_hero", 50.0, [
        "Facing: front (cowcatcher, smokebox, smokestack, headlamp) faces -Z; cab at +Z.",
        "Up: +Y. Grounded at y=0 (flanged wheel rims touch ground).",
        "Features: cylindrical boiler, 3 riveted bands, flared smokestack, brass steam dome,",
        "triangular cowcatcher grille, rear cab with overhanging roof, 6 spoked flanged wheels.",
    ])
    by = 1.60
    # Main horizontal boiler cylinder along Z.
    p = Part()
    loft_z(p, [
        ring_xy(12, 0.68, 0.68, -2.05, 0.0, by),
        ring_xy(12, 0.68, 0.68, 1.42, 0.0, by),
    ])
    mesh.add(p)
    # Smokebox front drum.
    p = Part()
    loft_z(p, [
        ring_xy(12, 0.72, 0.72, -2.38, 0.0, by),
        ring_xy(12, 0.72, 0.72, -1.95, 0.0, by),
    ])
    mesh.add(p)
    # Three riveted bands around the boiler.
    for bi, zb in enumerate((-1.10, 0.05, 1.16)):
        p = Part()
        loft_z(p, [
            ring_xy(12, 0.725, 0.725, zb - 0.085, 0.0, by),
            ring_xy(12, 0.725, 0.725, zb + 0.085, 0.0, by),
        ])
        mesh.add(p)
        for j in range(5):
            ang = TAU * j / 5.0 + 0.55 * bi
            nx, ny = math.cos(ang), math.sin(ang)
            p = Part()
            add_rivet(p, (0.715 * nx, by + 0.715 * ny, zb), (nx, ny, 0.0), 0.048, 0.075)
            mesh.add(p)
    # Tapered smokestack with flared rim.
    p = Part()
    loft_y(p, [ring_xz(10, r, r, y, 0.0, -1.62) for y, r in (
        (2.12, 0.27), (2.35, 0.24), (3.02, 0.20), (3.20, 0.31), (3.30, 0.36),
    )])
    mesh.add(p)
    # Brass steam dome.
    p = Part()
    loft_y(p, [ring_xz(10, r, r, y, 0.0, -0.40) for y, r in (
        (2.08, 0.30), (2.48, 0.30), (2.80, 0.25), (2.98, 0.14), (3.06, 0.05),
    )])
    mesh.add(p)
    # Triangular cowcatcher grille (top beam, bottom beam, side rails, 6 slats).
    top_y, top_z, top_hw = 1.04, -2.45, 0.68
    bot_y, bot_z, bot_hw = 0.17, -3.14, 0.34
    p = Part()
    add_beam(p, (-top_hw, top_y, top_z), (top_hw, top_y, top_z), 0.09, 0.07, (0.0, 1.0, 0.0))
    mesh.add(p)
    p = Part()
    add_beam(p, (-bot_hw, bot_y, bot_z), (bot_hw, bot_y, bot_z), 0.09, 0.07, (0.0, 1.0, 0.0))
    mesh.add(p)
    for sx in (-1.0, 1.0):
        p = Part()
        add_beam(p, (sx * top_hw, top_y, top_z), (sx * bot_hw, bot_y, bot_z),
                 0.07, 0.06, (0.0, 0.0, 1.0))
        mesh.add(p)
    for i in range(6):
        t = (i + 0.5) / 6.0
        tx = -0.60 + 1.20 * t
        bx = -0.29 + 0.58 * t
        p = Part()
        add_beam(p, (tx, top_y - 0.01, top_z), (bx, bot_y + 0.01, bot_z),
                 0.05, 0.045, (1.0, 0.0, 0.0))
        mesh.add(p)
    # Rear cab with overhanging roof and side window panels.
    p = Part()
    add_box(p, (0.0, 1.75, 2.06), (1.40, 1.55, 1.30))
    mesh.add(p)
    p = Part()
    add_box(p, (0.0, 2.59, 2.04), (1.88, 0.13, 1.78))
    mesh.add(p)
    for sx in (-1.0, 1.0):
        p = Part()
        add_box(p, (sx * 0.695, 2.02, 2.06), (0.04, 0.52, 0.62))
        mesh.add(p)
    # Frame, running board, front buffer beam, rear coupler.
    p = Part()
    add_box(p, (0.0, 0.74, 0.0), (1.12, 0.30, 5.0))
    mesh.add(p)
    p = Part()
    add_box(p, (0.0, 1.20, 0.25), (1.80, 0.06, 4.60))
    mesh.add(p)
    p = Part()
    add_box(p, (0.0, 0.86, -2.42), (1.56, 0.26, 0.14))
    mesh.add(p)
    p = Part()
    add_box(p, (0.0, 0.62, 2.62), (0.26, 0.15, 0.36))
    mesh.add(p)
    # Headlamp drum and mounting bracket.
    p = Part()
    loft_z(p, [
        ring_xy(8, 0.14, 0.14, -2.44, 0.0, 2.50),
        ring_xy(8, 0.14, 0.14, -2.24, 0.0, 2.50),
    ])
    mesh.add(p)
    p = Part()
    add_box(p, (0.0, 2.33, -2.30), (0.22, 0.14, 0.16))
    mesh.add(p)
    # 6 spoked flanged wheels (3 per side): rim+flange, hub, 6 triangular spokes.
    wheel_y = 0.58
    wheel_x = 0.82
    wheel_profile = (
        (-0.10, 0.38), (-0.10, 0.58), (-0.04, 0.55), (0.07, 0.55), (0.07, 0.38),
    )
    for wz in (-1.25, 0.05, 1.35):
        for side in (-1.0, 1.0):
            wx = side * wheel_x
            sgn = 1.0 if side > 0 else -1.0
            temp = Part()
            add_revolved_profile(temp, 10, [(sgn * dz, r) for dz, r in wheel_profile])
            p = Part()
            append_transformed(p, temp, lambda q, wx=wx, wz=wz: (wx + q[2], wheel_y + q[0], wz + q[1]))
            mesh.add(p)
            temp = Part()
            loft_z(temp, [ring_xy(6, 0.13, 0.13, -0.11), ring_xy(6, 0.13, 0.13, 0.11)])
            p = Part()
            append_transformed(p, temp, lambda q, wx=wx, wz=wz: (wx + q[2], wheel_y + q[0], wz + q[1]))
            mesh.add(p)
            for si in range(6):
                ang = TAU * si / 6.0 + (0.0 if wz < 0 else 0.17)
                p0 = (wx, wheel_y + 0.05 * math.cos(ang), wz + 0.05 * math.sin(ang))
                p1 = (wx, wheel_y + 0.44 * math.cos(ang), wz + 0.44 * math.sin(ang))
                p = Part()
                add_tri_prism(p, p0, p1, 0.038, (1.0, 0.0, 0.0))
                mesh.add(p)
    return mesh


def build_boulder():
    mesh = Mesh("canyon_boulder", 28.0, [
        "Orientation: jagged stratified boulder, longest axis along X.",
        "Up: +Y. Flat grounded base lies exactly on y=0.",
    ])
    seg = 16
    rx, rz = 1.15, 0.95
    specs = (
        (0.00, 0.86), (0.19, 0.99), (0.27, 1.06), (0.62, 0.93), (0.70, 1.03),
        (1.04, 0.88), (1.12, 0.97), (1.44, 0.78), (1.66, 0.60), (1.86, 0.34),
    )
    rings = []
    for k, (y0, f) in enumerate(specs):
        cx = 0.09 * math.sin(k * 0.62) + 0.03 * math.sin(k * 1.7)
        cz = 0.06 * math.cos(k * 0.55) - 0.04
        ring = []
        for j in range(seg):
            th = TAU * j / seg
            wob = (1.0 + 0.10 * math.sin(3.0 * th + 0.8) + 0.055 * math.sin(6.0 * th + 1.9)
                   + 0.04 * math.sin(9.0 * th + 0.3))
            jag = (hash01(k, j, 3) - 0.5) * (0.11 if k > 0 else 0.07)
            shelf = 0.035 * math.sin(4.0 * th + 2.1 * k) if k > 0 else 0.0
            rm = wob + jag + shelf
            dy = 0.0 if k == 0 else (hash01(k, j, 17) - 0.5) * 0.05
            ring.append((
                cx + rx * f * rm * math.cos(th),
                y0 + dy,
                cz - rz * f * rm * math.sin(th),
            ))
        rings.append(ring)
    p = Part()
    loft_y(p, rings, cap_start=True, cap_end=True,
           bottom_center=(0.0, 0.0, 0.0), top_center=(0.10, 1.99, -0.08))
    mesh.add(p)
    return mesh


def build_pine_tree():
    mesh = Mesh("pine_tree_hero", 55.0, [
        "Orientation: vertical conifer along +Y; bough tiers radiate in the XZ plane.",
        "Up: +Y. Flat trunk base lies exactly on y=0.",
        "Features: tapered 12-sided trunk, 5 irregular conical bough tiers with drooping tips.",
    ])
    p = Part()
    trunk_specs = ((0.0, 0.28), (0.90, 0.23), (2.00, 0.17), (3.00, 0.12), (4.15, 0.075))
    loft_y(p, [ring_xz(12, r, r, y) for y, r in trunk_specs], True, True)
    mesh.add(p)
    n = 14
    tier_specs = (
        (1.42, 0.90, 2.30, 1.15),
        (1.18, 1.52, 2.95, 1.77),
        (0.94, 2.12, 3.56, 2.37),
        (0.70, 2.72, 4.12, 2.97),
        (0.46, 3.30, 4.74, 3.55),
    )
    for k, (R, y_rim, y_top, y_under) in enumerate(tier_specs):
        phase = 0.37 + 0.61 * k
        p = Part()
        rim_ids, mid_ids = [], []
        for j in range(n):
            th = phase + TAU * j / n
            rf = (1.0 + 0.16 * math.sin(3.0 * th + 1.3 * k)
                  + 0.09 * math.sin(5.0 * th + 0.7 * k + 0.6)
                  + (hash01(k, j, 21) - 0.5) * 0.12)
            rr = R * rf
            droop = (0.08 + 0.22 * (0.5 + 0.5 * math.sin(2.0 * th + 1.1 * k + 0.4))
                     + (hash01(k, j, 22) - 0.5) * 0.08)
            rim_ids.append(p.v((rr * math.cos(th), y_rim - droop, -rr * math.sin(th))))
            mr = R * 0.56 * (1.0 + 0.10 * math.sin(2.0 * th + 0.8 * k + 1.0)
                             + (hash01(k, j, 23) - 0.5) * 0.07)
            my = y_rim + 0.42 * (y_top - y_rim) + 0.03 * math.sin(3.0 * th + k)
            mid_ids.append(p.v((mr * math.cos(th), my, -mr * math.sin(th))))
        apex = p.v((0.0, y_top, 0.0))
        under = p.v((0.0, y_under, 0.0))
        for j in range(n):
            j2 = (j + 1) % n
            p.quad(rim_ids[j], rim_ids[j2], mid_ids[j2], mid_ids[j])
            p.tri(mid_ids[j], mid_ids[j2], apex)
            p.tri(rim_ids[j2], rim_ids[j], under)
        mesh.add(p)
    return mesh


def build_lantern():
    mesh = Mesh("lantern_hero", 42.0, [
        "Orientation: hexagonal vintage iron lantern standing upright; top hanging ring is in the XY plane.",
        "Up: +Y. Flat plinth base lies exactly on y=0.",
        "Features: 3-step hexagonal plinth, 6 corner ribs, top collar, tapered hexagonal roof cap, top ring.",
    ])
    for r, y0, y1 in ((0.38, 0.0, 0.09), (0.345, 0.09, 0.18), (0.31, 0.18, 0.27)):
        p = Part()
        add_ngon_prism(p, 6, r, y0, y1, phase=0.0)
        mesh.add(p)
    for i in range(6):
        th = TAU * i / 6.0
        p = Part()
        add_box(p, (0.285 * math.cos(th), 0.60, -0.285 * math.sin(th)),
                (0.065, 0.66, 0.065), rot_y=th)
        mesh.add(p)
    p = Part()
    add_ngon_prism(p, 6, 0.33, 0.86, 0.94, phase=0.0)
    mesh.add(p)
    p = Part()
    loft_y(p, [
        ring_xz(6, 0.40, 0.40, 0.94),
        ring_xz(6, 0.24, 0.24, 1.10),
        ring_xz(6, 0.075, 0.075, 1.21),
    ], True, True)
    mesh.add(p)
    p = Part()
    add_torus(p, (0.0, 1.30, 0.0), 0.085, 0.022, 10, 4)
    mesh.add(p)
    return mesh


def build_rail_track():
    mesh = Mesh("rail_track_section", 15.0, [
        "Orientation: straight 4 m track section running along Z (z=-2..+2), centered on X=0.",
        "Up: +Y. Ballast bed base lies exactly on y=0; rails centered at x=-0.58 and x=+0.58.",
        "Features: beveled ballast bed, 6 wooden crossties, 2 flanged I-beam steel rails.",
    ])
    ballast_profile = (
        (-1.22, 0.00), (1.22, 0.00), (1.13, 0.10), (1.02, 0.19),
        (0.90, 0.24), (-0.90, 0.24), (-1.02, 0.19), (-1.13, 0.10),
    )
    p = Part()
    extrude_polygon_z(
        p, ballast_profile,
        ((-2.0, 0.92), (-1.84, 1.0), (1.84, 1.0), (2.0, 0.92)),
        scale_center=(0.0, 0.0), offset=(0.0, 0.0),
    )
    mesh.add(p)
    for i in range(6):
        tz = -1.65 + i * 0.66
        rot = 0.025 * (1.0 if i % 2 == 0 else -1.0)
        p = Part()
        add_box(p, (0.0, 0.255, tz), (2.00, 0.13, 0.24), rot_y=rot)
        mesh.add(p)
    rail_profile = (
        (-0.08, 0.000), (0.08, 0.000), (0.08, 0.035), (0.02, 0.035),
        (0.02, 0.125), (0.06, 0.125), (0.06, 0.150), (0.045, 0.160),
        (-0.045, 0.160), (-0.06, 0.150), (-0.06, 0.125), (-0.02, 0.125),
        (-0.02, 0.035), (-0.08, 0.035),
    )
    stations = ((-2.0, 0.88), (-1.86, 1.0), (1.86, 1.0), (2.0, 0.88))
    for x0 in (-0.58, 0.58):
        p = Part()
        extrude_polygon_z(
            p, rail_profile, stations,
            scale_center=(0.0, 0.08), offset=(x0, 0.315),
        )
        mesh.add(p)
    return mesh


def _fmt(x):
    if abs(x) < 5e-7:
        x = 0.0
    return "%.6f" % x


def build_obj_text(mesh):
    ntri = sum(len(p.tris) for p in mesh.parts)
    lines = ["# AnimeRattle hero asset: %s" % mesh.name]
    for m in mesh.meta:
        lines.append("# " + m)
    lines.append("# triangles: %d; vertex normals: crease angle %.1f deg" % (ntri, mesh.crease_deg))
    verts_out = []
    normals_out = []
    normal_map = {}
    faces_out = []
    cos_c = math.cos(math.radians(mesh.crease_deg))
    for part in mesh.parts:
        fnorm = []
        for i, j, k in part.tris:
            n = _cross(_sub(part.verts[j], part.verts[i]), _sub(part.verts[k], part.verts[i]))
            if _len(n) < 1e-12:
                raise ValueError("%s: degenerate triangle" % mesh.name)
            fnorm.append(n)
        unit = [_norm(n) for n in fnorm]
        incident = [[] for _ in part.verts]
        for fi, (i, j, k) in enumerate(part.tris):
            incident[i].append(fi)
            incident[j].append(fi)
            incident[k].append(fi)
        base = len(verts_out)
        for p in part.verts:
            if not all(math.isfinite(x) for x in p):
                raise ValueError("%s: non-finite vertex" % mesh.name)
            verts_out.append(p)
        for fi, (i, j, k) in enumerate(part.tris):
            nf = unit[fi]
            tokens = []
            for v in (i, j, k):
                acc = (0.0, 0.0, 0.0)
                for gi in incident[v]:
                    if _dot(nf, unit[gi]) >= cos_c - 1e-9:
                        acc = _add(acc, fnorm[gi])
                n = _norm(acc) if _len(acc) > 1e-20 else nf
                key = (round(n[0], 5), round(n[1], 5), round(n[2], 5))
                ni = normal_map.get(key)
                if ni is None:
                    normals_out.append(n)
                    ni = len(normals_out)
                    normal_map[key] = ni
                tokens.append("%d//%d" % (base + v + 1, ni))
            faces_out.append("f " + " ".join(tokens))
    for p in verts_out:
        lines.append("v %s %s %s" % (_fmt(p[0]), _fmt(p[1]), _fmt(p[2])))
    for n in normals_out:
        lines.append("vn %s %s %s" % (_fmt(n[0]), _fmt(n[1]), _fmt(n[2])))
    lines.extend(faces_out)
    lines.append("")
    return "\n".join(lines)


def parse_obj_text(text):
    verts, norms, faces = [], [], []
    for ln, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        toks = line.split()
        if toks[0] == "v":
            if len(toks) != 4:
                raise ValueError("line %d: malformed v" % ln)
            vals = [float(t) for t in toks[1:]]
            if not all(math.isfinite(x) for x in vals):
                raise ValueError("line %d: non-finite vertex" % ln)
            verts.append(tuple(vals))
        elif toks[0] == "vn":
            if len(toks) != 4:
                raise ValueError("line %d: malformed vn" % ln)
            vals = [float(t) for t in toks[1:]]
            if not all(math.isfinite(x) for x in vals):
                raise ValueError("line %d: non-finite normal" % ln)
            norms.append(tuple(vals))
        elif toks[0] == "f":
            if len(toks) != 4:
                raise ValueError("line %d: face is not triangulated" % ln)
            fv, fn = [], []
            for tok in toks[1:]:
                if tok.count("/") != 2:
                    raise ValueError("line %d: face token must be v//vn" % ln)
                a, mid, b = tok.split("/")
                if mid != "" or a == "" or b == "":
                    raise ValueError("line %d: face token must be v//vn" % ln)
                vi, ni = int(a), int(b)
                if vi < 1 or vi > len(verts):
                    raise ValueError("line %d: vertex index out of range" % ln)
                if ni < 1 or ni > len(norms):
                    raise ValueError("line %d: normal index out of range" % ln)
                fv.append(vi - 1)
                fn.append(ni - 1)
            faces.append((tuple(fv), tuple(fn)))
        else:
            raise ValueError("line %d: unexpected token %s" % (ln, toks[0]))
    return verts, norms, faces


def validate_obj_file(path, tri_lo, tri_hi):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    verts, norms, faces = parse_obj_text(text)
    if not verts or not norms or not faces:
        raise ValueError("empty OBJ content")
    for n in norms:
        ln = math.sqrt(_dot(n, n))
        if not math.isfinite(ln) or abs(ln - 1.0) > 1e-3:
            raise ValueError("non-unit vertex normal length %.6f" % ln)
    ntri = len(faces)
    if not (tri_lo <= ntri <= tri_hi):
        raise ValueError("triangle count %d outside [%d, %d]" % (ntri, tri_lo, tri_hi))
    directed = {}
    degenerate = 0
    for fv, fnv in faces:
        if len(set(fv)) != 3:
            raise ValueError("repeated vertex index in face")
        a, b, c = verts[fv[0]], verts[fv[1]], verts[fv[2]]
        cr = _cross(_sub(b, a), _sub(c, a))
        area = 0.5 * _len(cr)
        if not math.isfinite(area) or area < 1e-9:
            degenerate += 1
        for u, v in ((fv[0], fv[1]), (fv[1], fv[2]), (fv[2], fv[0])):
            directed[(u, v)] = directed.get((u, v), 0) + 1
    if degenerate != 0:
        raise ValueError("degenerate faces: %d" % degenerate)
    open_edges = 0
    for (u, v), cnt in directed.items():
        if cnt != 1 or directed.get((v, u), 0) != 1:
            open_edges += 1
    if open_edges != 0:
        raise ValueError("not watertight: %d unmatched directed edges" % open_edges)
    xs = [p[0] for p in verts]
    ys = [p[1] for p in verts]
    zs = [p[2] for p in verts]
    mn = (min(xs), min(ys), min(zs))
    mx = (max(xs), max(ys), max(zs))
    if any(not math.isfinite(v) for v in mn + mx):
        raise ValueError("non-finite bounding box")
    if abs(mn[1]) > 1e-6:
        raise ValueError("not grounded at y=0: min_y=%.6f" % mn[1])
    if mx[1] - mn[1] < 0.2 or mx[2] - mn[2] < 0.2 or mx[0] - mn[0] < 0.2:
        raise ValueError("degenerate bounding box")
    return {
        "tris": ntri,
        "verts": len(verts),
        "normals": len(norms),
        "min": mn,
        "max": mx,
        "degenerate": degenerate,
        "open_edges": open_edges,
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    assets = (
        ("locomotive_hero.obj", build_locomotive, 800, 1800, -1),
        ("canyon_boulder.obj", build_boulder, 250, 500, 0),
        ("pine_tree_hero.obj", build_pine_tree, 300, 600, 0),
        ("lantern_hero.obj", build_lantern, 200, 400, 0),
        ("rail_track_section.obj", build_rail_track, 300, 600, 0),
    )
    try:
        for filename, builder, lo, hi, _facing in assets:
            mesh = builder()
            text = build_obj_text(mesh)
            path = os.path.join(OUT_DIR, filename)
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            rep = validate_obj_file(path, lo, hi)
            mn, mx = rep["min"], rep["max"]
            print(
                "[OK] %s tris=%d (range %d-%d) verts=%d vn=%d "
                "bbox=(%.3f,%.3f,%.3f)..(%.3f,%.3f,%.3f) size=(%.3f,%.3f,%.3f) "
                "watertight=yes degenerate=%d nan=0"
                % (
                    filename, rep["tris"], lo, hi, rep["verts"], rep["normals"],
                    mn[0], mn[1], mn[2], mx[0], mx[1], mx[2],
                    mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2],
                    rep["degenerate"],
                )
            )
    except Exception as exc:
        print("HERO_OBJS_FAIL: %s" % exc)
        return 1
    print("Output directory: %s" % OUT_DIR)
    print("locomotive_hero.obj faces -Z (front at -Z, cab at +Z); all assets up +Y, grounded y=0.")
    print("HERO_OBJS_ALL_PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
