#ifndef ANIMERATTLE_AR_GEOMETRY_H
#define ANIMERATTLE_AR_GEOMETRY_H

#include "ar_math.h"
#include <stdlib.h>

typedef struct {
    Vec3 pos;
    Vec3 normal;
    Vec2 uv;
} Vertex;

typedef struct {
    Vec3 v0, v1, v2;
    Vec3 n0, n1, n2;
    Vec2 uv0, uv1, uv2;
    int mat_id;
} Triangle;

typedef struct {
    Triangle *tris;
    size_t count;
    size_t capacity;
} Mesh;

static inline void ar_mesh_init(Mesh *mesh)
{
    mesh->tris = NULL;
    mesh->count = 0;
    mesh->capacity = 0;
}

static inline void ar_mesh_free(Mesh *mesh)
{
    if (!mesh) return;
    free(mesh->tris);
    mesh->tris = NULL;
    mesh->count = 0;
    mesh->capacity = 0;
}

static inline int ar_mesh_reserve(Mesh *mesh, size_t cap)
{
    if (cap <= mesh->capacity) return 1;
    size_t new_cap = mesh->capacity ? mesh->capacity : 64u;
    while (new_cap < cap) {
        if (new_cap > SIZE_MAX / 2u) {
            new_cap = cap;
            break;
        }
        new_cap *= 2u;
    }
    Triangle *nt = (Triangle *)realloc(mesh->tris, new_cap * sizeof(Triangle));
    if (!nt) return 0;
    mesh->tris = nt;
    mesh->capacity = new_cap;
    return 1;
}

static inline int ar_mesh_push_triangle(Mesh *mesh, const Triangle *tri)
{
    if (!mesh || !tri) return 0;
    if (mesh->count >= mesh->capacity) {
        size_t want = mesh->capacity ? mesh->capacity * 2u : 64u;
        if (!ar_mesh_reserve(mesh, want)) return 0;
    }
    mesh->tris[mesh->count++] = *tri;
    return 1;
}

static inline int ar_mesh_add_triangle(Mesh *mesh, Vertex a, Vertex b, Vertex c, int mat_id)
{
    Triangle t;
    t.v0 = a.pos;
    t.v1 = b.pos;
    t.v2 = c.pos;
    t.n0 = a.normal;
    t.n1 = b.normal;
    t.n2 = c.normal;
    t.uv0 = a.uv;
    t.uv1 = b.uv;
    t.uv2 = c.uv;
    t.mat_id = mat_id;
    return ar_mesh_push_triangle(mesh, &t);
}

static inline Vec3 ar_mesh__normal_mul(const float c[9], Vec3 n)
{
    Vec3 out;
    out.x = c[0] * n.x + c[1] * n.y + c[2] * n.z;
    out.y = c[3] * n.x + c[4] * n.y + c[5] * n.z;
    out.z = c[6] * n.x + c[7] * n.y + c[8] * n.z;
    float len = ar_vec3_length(out);
    if (len > 1e-12f) {
        out = ar_vec3_scale(out, 1.0f / len);
    } else {
        out = ar_vec3_make(0.0f, 0.0f, 0.0f);
    }
    return out;
}

static inline void ar_mesh_transform(Mesh *mesh, Mat4 mat)
{
    if (!mesh || !mesh->tris) return;

    float r00 = mat.m[0], r01 = mat.m[4], r02 = mat.m[8];
    float r10 = mat.m[1], r11 = mat.m[5], r12 = mat.m[9];
    float r20 = mat.m[2], r21 = mat.m[6], r22 = mat.m[10];

    /* Cofactor matrix (inverse-transpose times determinant) preserves normals under scale. */
    float c[9];
    c[0] = r11 * r22 - r12 * r21;
    c[1] = r12 * r20 - r10 * r22;
    c[2] = r10 * r21 - r11 * r20;
    c[3] = r02 * r21 - r01 * r22;
    c[4] = r00 * r22 - r02 * r20;
    c[5] = r01 * r20 - r00 * r21;
    c[6] = r01 * r12 - r02 * r11;
    c[7] = r02 * r10 - r00 * r12;
    c[8] = r00 * r11 - r01 * r10;

    for (size_t i = 0; i < mesh->count; i++) {
        Triangle *t = &mesh->tris[i];
        t->v0 = ar_mat4_transform_point(mat, t->v0);
        t->v1 = ar_mat4_transform_point(mat, t->v1);
        t->v2 = ar_mat4_transform_point(mat, t->v2);
        t->n0 = ar_mesh__normal_mul(c, t->n0);
        t->n1 = ar_mesh__normal_mul(c, t->n1);
        t->n2 = ar_mesh__normal_mul(c, t->n2);
    }
}

static inline void ar_transform_mesh(Mesh *mesh, Mat4 mat)
{
    ar_mesh_transform(mesh, mat);
}

static inline Vertex ar_geo__vertex(Vec3 pos, Vec3 normal, Vec2 uv)
{
    Vertex v;
    v.pos = pos;
    v.normal = normal;
    v.uv = uv;
    return v;
}

static inline void ar_geo__push_quad(Mesh *mesh, Vertex a, Vertex b, Vertex c, Vertex d)
{
    (void)ar_mesh_add_triangle(mesh, a, b, c, 0);
    (void)ar_mesh_add_triangle(mesh, a, c, d, 0);
}

static inline Vertex ar_geo__sphere_vertex(float radius, int ix, int iy, int width_segs, int height_segs)
{
    float u = (float)ix / (float)width_segs;
    float v = (float)iy / (float)height_segs;
    float phi = AR_TWO_PI * u;
    float theta = AR_PI * v;
    float cp = cosf(phi), sp = sinf(phi);
    float ct = cosf(theta), st = sinf(theta);
    Vec3 n = ar_vec3_make(-cp * st, ct, sp * st);
    Vec3 pos = ar_vec3_scale(n, radius);
    return ar_geo__vertex(pos, n, ar_vec2_make(u, 1.0f - v));
}

static inline Mesh ar_geo_sphere(float radius, int width_segs, int height_segs)
{
    Mesh mesh;
    ar_mesh_init(&mesh);
    if (width_segs < 3) width_segs = 3;
    if (height_segs < 2) height_segs = 2;
    size_t expected = 2u * (size_t)width_segs * (size_t)(height_segs - 1);
    if (!ar_mesh_reserve(&mesh, expected)) return mesh;

    for (int iy = 0; iy < height_segs; iy++) {
        for (int ix = 0; ix < width_segs; ix++) {
            Vertex a = ar_geo__sphere_vertex(radius, ix + 1, iy, width_segs, height_segs);
            Vertex b = ar_geo__sphere_vertex(radius, ix, iy, width_segs, height_segs);
            Vertex c = ar_geo__sphere_vertex(radius, ix, iy + 1, width_segs, height_segs);
            Vertex d = ar_geo__sphere_vertex(radius, ix + 1, iy + 1, width_segs, height_segs);
            if (iy != 0) {
                (void)ar_mesh_add_triangle(&mesh, a, b, d, 0);
            }
            if (iy != height_segs - 1) {
                (void)ar_mesh_add_triangle(&mesh, b, c, d, 0);
            }
        }
    }
    return mesh;
}

static inline void ar_geo__box_face(Mesh *mesh, Vec3 p0, Vec3 p1, Vec3 p2, Vec3 p3, Vec3 normal)
{
    Vertex a = ar_geo__vertex(p0, normal, ar_vec2_make(0.0f, 0.0f));
    Vertex b = ar_geo__vertex(p1, normal, ar_vec2_make(1.0f, 0.0f));
    Vertex c = ar_geo__vertex(p2, normal, ar_vec2_make(1.0f, 1.0f));
    Vertex d = ar_geo__vertex(p3, normal, ar_vec2_make(0.0f, 1.0f));
    ar_geo__push_quad(mesh, a, b, c, d);
}

static inline Mesh ar_geo_box(float w, float h, float d)
{
    Mesh mesh;
    ar_mesh_init(&mesh);
    if (!ar_mesh_reserve(&mesh, 12u)) return mesh;
    float hx = w * 0.5f;
    float hy = h * 0.5f;
    float hz = d * 0.5f;

    ar_geo__box_face(&mesh,
        ar_vec3_make(-hx, -hy, hz), ar_vec3_make(hx, -hy, hz),
        ar_vec3_make(hx, hy, hz), ar_vec3_make(-hx, hy, hz),
        ar_vec3_make(0.0f, 0.0f, 1.0f));
    ar_geo__box_face(&mesh,
        ar_vec3_make(hx, -hy, -hz), ar_vec3_make(-hx, -hy, -hz),
        ar_vec3_make(-hx, hy, -hz), ar_vec3_make(hx, hy, -hz),
        ar_vec3_make(0.0f, 0.0f, -1.0f));
    ar_geo__box_face(&mesh,
        ar_vec3_make(hx, -hy, hz), ar_vec3_make(hx, -hy, -hz),
        ar_vec3_make(hx, hy, -hz), ar_vec3_make(hx, hy, hz),
        ar_vec3_make(1.0f, 0.0f, 0.0f));
    ar_geo__box_face(&mesh,
        ar_vec3_make(-hx, -hy, -hz), ar_vec3_make(-hx, -hy, hz),
        ar_vec3_make(-hx, hy, hz), ar_vec3_make(-hx, hy, -hz),
        ar_vec3_make(-1.0f, 0.0f, 0.0f));
    ar_geo__box_face(&mesh,
        ar_vec3_make(-hx, hy, hz), ar_vec3_make(hx, hy, hz),
        ar_vec3_make(hx, hy, -hz), ar_vec3_make(-hx, hy, -hz),
        ar_vec3_make(0.0f, 1.0f, 0.0f));
    ar_geo__box_face(&mesh,
        ar_vec3_make(-hx, -hy, -hz), ar_vec3_make(hx, -hy, -hz),
        ar_vec3_make(hx, -hy, hz), ar_vec3_make(-hx, -hy, hz),
        ar_vec3_make(0.0f, -1.0f, 0.0f));
    return mesh;
}

static inline Mesh ar_geo_cylinder(float r_top, float r_bot, float h, int radial_segs)
{
    Mesh mesh;
    ar_mesh_init(&mesh);
    if (radial_segs < 3) radial_segs = 3;
    if (r_top < 0.0f) r_top = 0.0f;
    if (r_bot < 0.0f) r_bot = 0.0f;
    size_t expected = (size_t)radial_segs * 4u;
    if (!ar_mesh_reserve(&mesh, expected)) return mesh;

    float half_h = h * 0.5f;
    float safe_h = fabsf(h) > 1e-6f ? h : 1e-6f;
    float slope = (r_bot - r_top) / safe_h;
    float inv_n = 1.0f / sqrtf(1.0f + slope * slope);

    for (int i = 0; i < radial_segs; i++) {
        float u0 = (float)i / (float)radial_segs;
        float u1 = (float)(i + 1) / (float)radial_segs;
        float th0 = AR_TWO_PI * u0;
        float th1 = AR_TWO_PI * u1;
        float c0 = cosf(th0), s0 = sinf(th0);
        float c1 = cosf(th1), s1 = sinf(th1);

        Vec3 n0 = ar_vec3_make(c0 * inv_n, slope * inv_n, s0 * inv_n);
        Vec3 n1 = ar_vec3_make(c1 * inv_n, slope * inv_n, s1 * inv_n);

        Vertex b0 = ar_geo__vertex(ar_vec3_make(r_bot * c0, -half_h, r_bot * s0), n0,
                                   ar_vec2_make(u0, 0.0f));
        Vertex b1 = ar_geo__vertex(ar_vec3_make(r_bot * c1, -half_h, r_bot * s1), n1,
                                   ar_vec2_make(u1, 0.0f));
        Vertex t0 = ar_geo__vertex(ar_vec3_make(r_top * c0, half_h, r_top * s0), n0,
                                   ar_vec2_make(u0, 1.0f));
        Vertex t1 = ar_geo__vertex(ar_vec3_make(r_top * c1, half_h, r_top * s1), n1,
                                   ar_vec2_make(u1, 1.0f));

        (void)ar_mesh_add_triangle(&mesh, b0, t0, t1, 0);
        (void)ar_mesh_add_triangle(&mesh, b0, t1, b1, 0);

        if (r_top > 0.0f) {
            Vec3 top_n = ar_vec3_make(0.0f, 1.0f, 0.0f);
            Vertex center = ar_geo__vertex(ar_vec3_make(0.0f, half_h, 0.0f), top_n,
                                           ar_vec2_make(0.5f, 0.5f));
            Vertex p0 = ar_geo__vertex(ar_vec3_make(r_top * c0, half_h, r_top * s0), top_n,
                                       ar_vec2_make(0.5f + 0.5f * c0, 0.5f + 0.5f * s0));
            Vertex p1 = ar_geo__vertex(ar_vec3_make(r_top * c1, half_h, r_top * s1), top_n,
                                       ar_vec2_make(0.5f + 0.5f * c1, 0.5f + 0.5f * s1));
            (void)ar_mesh_add_triangle(&mesh, center, p1, p0, 0);
        }
        if (r_bot > 0.0f) {
            Vec3 bot_n = ar_vec3_make(0.0f, -1.0f, 0.0f);
            Vertex center = ar_geo__vertex(ar_vec3_make(0.0f, -half_h, 0.0f), bot_n,
                                           ar_vec2_make(0.5f, 0.5f));
            Vertex p0 = ar_geo__vertex(ar_vec3_make(r_bot * c0, -half_h, r_bot * s0), bot_n,
                                       ar_vec2_make(0.5f + 0.5f * c0, 0.5f + 0.5f * s0));
            Vertex p1 = ar_geo__vertex(ar_vec3_make(r_bot * c1, -half_h, r_bot * s1), bot_n,
                                       ar_vec2_make(0.5f + 0.5f * c1, 0.5f + 0.5f * s1));
            (void)ar_mesh_add_triangle(&mesh, center, p0, p1, 0);
        }
    }
    return mesh;
}

static inline Vertex ar_geo__torus_vertex(float major_r, float minor_r,
                                          float u, float v, float uf, float vf)
{
    float cu = cosf(u), su = sinf(u);
    float cv = cosf(v), sv = sinf(v);
    float rr = major_r + minor_r * cv;
    Vec3 pos = ar_vec3_make(rr * cu, rr * su, minor_r * sv);
    Vec3 n = ar_vec3_make(cv * cu, cv * su, sv);
    return ar_geo__vertex(pos, n, ar_vec2_make(uf, vf));
}

static inline Mesh ar_geo_torus(float major_r, float minor_r, int radial_segs, int tubular_segs)
{
    Mesh mesh;
    ar_mesh_init(&mesh);
    if (radial_segs < 3) radial_segs = 3;
    if (tubular_segs < 3) tubular_segs = 3;
    size_t expected = 2u * (size_t)radial_segs * (size_t)tubular_segs;
    if (!ar_mesh_reserve(&mesh, expected)) return mesh;

    for (int i = 0; i < tubular_segs; i++) {
        float uf0 = (float)i / (float)tubular_segs;
        float uf1 = (float)(i + 1) / (float)tubular_segs;
        float u0 = AR_TWO_PI * uf0;
        float u1 = AR_TWO_PI * uf1;
        for (int j = 0; j < radial_segs; j++) {
            float vf0 = (float)j / (float)radial_segs;
            float vf1 = (float)(j + 1) / (float)radial_segs;
            float v0 = AR_TWO_PI * vf0;
            float v1 = AR_TWO_PI * vf1;

            Vertex a = ar_geo__torus_vertex(major_r, minor_r, u0, v0, uf0, vf0);
            Vertex b = ar_geo__torus_vertex(major_r, minor_r, u1, v0, uf1, vf0);
            Vertex c = ar_geo__torus_vertex(major_r, minor_r, u0, v1, uf0, vf1);
            Vertex d = ar_geo__torus_vertex(major_r, minor_r, u1, v1, uf1, vf1);

            (void)ar_mesh_add_triangle(&mesh, a, b, c, 0);
            (void)ar_mesh_add_triangle(&mesh, b, d, c, 0);
        }
    }
    return mesh;
}

static inline Mesh ar_geo_plane(float w, float h)
{
    Mesh mesh;
    ar_mesh_init(&mesh);
    if (!ar_mesh_reserve(&mesh, 2u)) return mesh;
    float hx = w * 0.5f;
    float hy = h * 0.5f;
    Vec3 n = ar_vec3_make(0.0f, 0.0f, 1.0f);
    Vertex a = ar_geo__vertex(ar_vec3_make(-hx, -hy, 0.0f), n, ar_vec2_make(0.0f, 0.0f));
    Vertex b = ar_geo__vertex(ar_vec3_make(hx, -hy, 0.0f), n, ar_vec2_make(1.0f, 0.0f));
    Vertex c = ar_geo__vertex(ar_vec3_make(hx, hy, 0.0f), n, ar_vec2_make(1.0f, 1.0f));
    Vertex d = ar_geo__vertex(ar_vec3_make(-hx, hy, 0.0f), n, ar_vec2_make(0.0f, 1.0f));
    ar_geo__push_quad(&mesh, a, b, c, d);
    return mesh;
}

static inline Mesh ar_geo_cone(float r, float h, int radial_segs)
{
    Mesh mesh;
    ar_mesh_init(&mesh);
    if (radial_segs < 3) radial_segs = 3;
    if (r < 0.0f) r = 0.0f;
    if (!ar_mesh_reserve(&mesh, (size_t)radial_segs * 2u)) return mesh;

    float half_h = h * 0.5f;
    float base_y = -half_h;
    float apex_y = half_h;
    float len = sqrtf(h * h + r * r);
    if (len < 1e-12f) len = 1.0f;
    float inv_len = 1.0f / len;

    for (int i = 0; i < radial_segs; i++) {
        float u0 = (float)i / (float)radial_segs;
        float u1 = (float)(i + 1) / (float)radial_segs;
        float th0 = AR_TWO_PI * u0;
        float th1 = AR_TWO_PI * u1;
        float thm = (th0 + th1) * 0.5f;
        float c0 = cosf(th0), s0 = sinf(th0);
        float c1 = cosf(th1), s1 = sinf(th1);
        float cm = cosf(thm), sm = sinf(thm);

        Vec3 n0 = ar_vec3_make(h * c0 * inv_len, r * inv_len, h * s0 * inv_len);
        Vec3 n1 = ar_vec3_make(h * c1 * inv_len, r * inv_len, h * s1 * inv_len);
        Vec3 nm = ar_vec3_make(h * cm * inv_len, r * inv_len, h * sm * inv_len);

        Vertex b0 = ar_geo__vertex(ar_vec3_make(r * c0, base_y, r * s0), n0,
                                   ar_vec2_make(u0, 0.0f));
        Vertex b1 = ar_geo__vertex(ar_vec3_make(r * c1, base_y, r * s1), n1,
                                   ar_vec2_make(u1, 0.0f));
        Vertex apex = ar_geo__vertex(ar_vec3_make(0.0f, apex_y, 0.0f), nm,
                                     ar_vec2_make((u0 + u1) * 0.5f, 1.0f));
        (void)ar_mesh_add_triangle(&mesh, b0, apex, b1, 0);

        Vec3 bn = ar_vec3_make(0.0f, -1.0f, 0.0f);
        Vertex center = ar_geo__vertex(ar_vec3_make(0.0f, base_y, 0.0f), bn,
                                       ar_vec2_make(0.5f, 0.5f));
        Vertex cap0 = ar_geo__vertex(ar_vec3_make(r * c0, base_y, r * s0), bn,
                                     ar_vec2_make(0.5f + 0.5f * c0, 0.5f + 0.5f * s0));
        Vertex cap1 = ar_geo__vertex(ar_vec3_make(r * c1, base_y, r * s1), bn,
                                     ar_vec2_make(0.5f + 0.5f * c1, 0.5f + 0.5f * s1));
        (void)ar_mesh_add_triangle(&mesh, center, cap0, cap1, 0);
    }
    return mesh;
}

static inline Vertex ar_geo__capsule_vertex(float radius, float length, int cap_segs,
                                            int row, float theta, float u)
{
    float alpha;
    float y;
    float rad;

    if (row <= cap_segs) {
        alpha = ((float)row / (float)cap_segs) * AR_HALF_PI;
        y = length * 0.5f + radius * cosf(alpha);
        rad = radius * sinf(alpha);
    } else if (length > 0.0f && row == cap_segs + 1) {
        alpha = AR_HALF_PI;
        y = -length * 0.5f;
        rad = radius;
    } else {
        int k = row - cap_segs - (length > 0.0f ? 1 : 0);
        alpha = AR_HALF_PI + ((float)k / (float)cap_segs) * AR_HALF_PI;
        y = -length * 0.5f + radius * cosf(alpha);
        rad = radius * sinf(alpha);
    }

    float sa = sinf(alpha);
    float ca = cosf(alpha);
    float ct = cosf(theta);
    float st = sinf(theta);
    Vec3 pos = ar_vec3_make(rad * ct, y, rad * st);
    Vec3 n = ar_vec3_make(sa * ct, ca, sa * st);
    int total_rows = 2 * cap_segs + (length > 0.0f ? 2 : 1);
    float v = (total_rows > 1) ? (float)row / (float)(total_rows - 1) : 0.0f;
    return ar_geo__vertex(pos, n, ar_vec2_make(u, v));
}

static inline Mesh ar_geo_capsule(float r, float length, int radial_segs, int cap_segs)
{
    Mesh mesh;
    ar_mesh_init(&mesh);
    if (radial_segs < 3) radial_segs = 3;
    if (cap_segs < 1) cap_segs = 1;
    if (r < 0.0f) r = 0.0f;
    if (length < 0.0f) length = 0.0f;

    int total_rows = 2 * cap_segs + (length > 0.0f ? 2 : 1);
    size_t tris_per_seg = (size_t)(2 * total_rows - 4);
    if (!ar_mesh_reserve(&mesh, tris_per_seg * (size_t)radial_segs)) return mesh;

    for (int row = 0; row < total_rows - 1; row++) {
        int top_pole_band = (row == 0);
        int bottom_pole_band = (row == total_rows - 2);
        for (int i = 0; i < radial_segs; i++) {
            float uf0 = (float)i / (float)radial_segs;
            float uf1 = (float)(i + 1) / (float)radial_segs;
            float th0 = AR_TWO_PI * uf0;
            float th1 = AR_TWO_PI * uf1;

            Vertex a0 = ar_geo__capsule_vertex(r, length, cap_segs, row, th0, uf0);
            Vertex a1 = ar_geo__capsule_vertex(r, length, cap_segs, row, th1, uf1);
            Vertex b0 = ar_geo__capsule_vertex(r, length, cap_segs, row + 1, th0, uf0);
            Vertex b1 = ar_geo__capsule_vertex(r, length, cap_segs, row + 1, th1, uf1);

            if (top_pole_band) {
                (void)ar_mesh_add_triangle(&mesh, b0, a0, b1, 0);
            } else if (bottom_pole_band) {
                (void)ar_mesh_add_triangle(&mesh, b0, a0, a1, 0);
            } else {
                (void)ar_mesh_add_triangle(&mesh, b0, a0, a1, 0);
                (void)ar_mesh_add_triangle(&mesh, b0, a1, b1, 0);
            }
        }
    }
    return mesh;
}

static inline Vec2 ar_geo__ico_uv(Vec3 n)
{
    float u = atan2f(n.z, n.x) / AR_TWO_PI + 0.5f;
    float v = asinf(ar_clampf(n.y, -1.0f, 1.0f)) / AR_PI + 0.5f;
    return ar_vec2_make(u, v);
}

static inline void ar_geo__ico_emit(Mesh *mesh, Vec3 a, Vec3 b, Vec3 c,
                                    float radius, int depth)
{
    if (depth > 0) {
        Vec3 ab = ar_vec3_normalize(ar_vec3_add(a, b));
        Vec3 bc = ar_vec3_normalize(ar_vec3_add(b, c));
        Vec3 ca = ar_vec3_normalize(ar_vec3_add(c, a));
        ar_geo__ico_emit(mesh, a, ab, ca, radius, depth - 1);
        ar_geo__ico_emit(mesh, ab, b, bc, radius, depth - 1);
        ar_geo__ico_emit(mesh, ca, bc, c, radius, depth - 1);
        ar_geo__ico_emit(mesh, ab, bc, ca, radius, depth - 1);
        return;
    }
    Vertex va = ar_geo__vertex(ar_vec3_scale(a, radius), a, ar_geo__ico_uv(a));
    Vertex vb = ar_geo__vertex(ar_vec3_scale(b, radius), b, ar_geo__ico_uv(b));
    Vertex vc = ar_geo__vertex(ar_vec3_scale(c, radius), c, ar_geo__ico_uv(c));
    (void)ar_mesh_add_triangle(mesh, va, vb, vc, 0);
}

static inline Mesh ar_geo_icosahedron(float radius, int subdivisions)
{
    Mesh mesh;
    ar_mesh_init(&mesh);
    if (subdivisions < 0) subdivisions = 0;
    size_t tris = 20u;
    for (int i = 0; i < subdivisions; i++) tris *= 4u;
    if (!ar_mesh_reserve(&mesh, tris)) return mesh;

    const float phi = (1.0f + sqrtf(5.0f)) * 0.5f;
    Vec3 raw[12] = {
        { -1.0f, phi, 0.0f }, { 1.0f, phi, 0.0f },
        { -1.0f, -phi, 0.0f }, { 1.0f, -phi, 0.0f },
        { 0.0f, -1.0f, phi }, { 0.0f, 1.0f, phi },
        { 0.0f, -1.0f, -phi }, { 0.0f, 1.0f, -phi },
        { phi, 0.0f, -1.0f }, { phi, 0.0f, 1.0f },
        { -phi, 0.0f, -1.0f }, { -phi, 0.0f, 1.0f }
    };
    Vec3 v[12];
    for (int i = 0; i < 12; i++) v[i] = ar_vec3_normalize(raw[i]);

    static const int faces[20][3] = {
        { 0, 11, 5 }, { 0, 5, 1 }, { 0, 1, 7 }, { 0, 7, 10 }, { 0, 10, 11 },
        { 1, 5, 9 }, { 5, 11, 4 }, { 11, 10, 2 }, { 10, 7, 6 }, { 7, 1, 8 },
        { 3, 9, 4 }, { 3, 4, 2 }, { 3, 2, 6 }, { 3, 6, 8 }, { 3, 8, 9 },
        { 4, 9, 5 }, { 2, 4, 11 }, { 6, 2, 10 }, { 8, 6, 7 }, { 9, 8, 1 }
    };
    for (int i = 0; i < 20; i++) {
        ar_geo__ico_emit(&mesh, v[faces[i][0]], v[faces[i][1]], v[faces[i][2]],
                         radius, subdivisions);
    }
    return mesh;
}

#endif /* ANIMERATTLE_AR_GEOMETRY_H */
