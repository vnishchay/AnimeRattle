#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>

#include "ar_math.h"
#include "ar_geometry.h"
#include "ar_bvh.h"
#include "ar_animation.h"

static int g_test_count = 0;
static int g_failure_count = 0;
static const char *g_current_test = "";

#define CHECK(cond) do { \
    if (!(cond)) { \
        fprintf(stderr, "  FAIL %s:%d [%s]: %s\n", __FILE__, __LINE__, g_current_test, #cond); \
        g_failure_count++; \
    } \
} while (0)

#define CHECK_NEAR(a, b, eps) do { \
    double _va = (double)(a); \
    double _vb = (double)(b); \
    if (!(fabs(_va - _vb) <= (double)(eps))) { \
        fprintf(stderr, "  FAIL %s:%d [%s]: %s (%.9g) != %s (%.9g), eps=%.3g\n", \
                __FILE__, __LINE__, g_current_test, #a, _va, #b, _vb, (double)(eps)); \
        g_failure_count++; \
    } \
} while (0)

#define RUN_TEST(fn) do { \
    g_current_test = #fn; \
    int _before = g_failure_count; \
    g_test_count++; \
    fn(); \
    printf("[%s] %s\n", g_failure_count == _before ? "PASS" : "FAIL", #fn); \
} while (0)

static void check_vec3_near(Vec3 a, Vec3 b, float eps, int line)
{
    if (!(fabsf(a.x - b.x) <= eps && fabsf(a.y - b.y) <= eps && fabsf(a.z - b.z) <= eps)) {
        fprintf(stderr, "  FAIL %s:%d [%s]: vec3 (%.7g, %.7g, %.7g) != (%.7g, %.7g, %.7g)\n",
                __FILE__, line, g_current_test, a.x, a.y, a.z, b.x, b.y, b.z);
        g_failure_count++;
    }
}
#define CHECK_VEC3_NEAR(a, b, eps) check_vec3_near((a), (b), (eps), __LINE__)

static int is_finite_vec3(Vec3 v)
{
    return isfinite(v.x) && isfinite(v.y) && isfinite(v.z);
}

static void test_vec3_ops(void)
{
    Vec3 a = ar_vec3_make(1.0f, 2.0f, 3.0f);
    Vec3 b = ar_vec3_make(4.0f, -5.0f, 6.0f);

    CHECK_NEAR(ar_vec3_dot(a, b), 4.0f - 10.0f + 18.0f, 1e-5);
    CHECK_VEC3_NEAR(ar_vec3_add(a, b), ar_vec3_make(5.0f, -3.0f, 9.0f), 1e-6f);
    CHECK_VEC3_NEAR(ar_vec3_sub(a, b), ar_vec3_make(-3.0f, 7.0f, -3.0f), 1e-6f);
    CHECK_VEC3_NEAR(ar_vec3_scale(a, 2.0f), ar_vec3_make(2.0f, 4.0f, 6.0f), 1e-6f);

    Vec3 x = ar_vec3_make(1.0f, 0.0f, 0.0f);
    Vec3 y = ar_vec3_make(0.0f, 1.0f, 0.0f);
    Vec3 z = ar_vec3_cross(x, y);
    CHECK_VEC3_NEAR(z, ar_vec3_make(0.0f, 0.0f, 1.0f), 1e-6f);
    CHECK_NEAR(ar_vec3_length_sq(ar_vec3_make(3.0f, 4.0f, 0.0f)), 25.0f, 1e-5);
    CHECK_NEAR(ar_vec3_length(ar_vec3_make(3.0f, 4.0f, 0.0f)), 5.0f, 1e-5);

    Vec3 n = ar_vec3_normalize(ar_vec3_make(3.0f, 4.0f, 0.0f));
    CHECK_VEC3_NEAR(n, ar_vec3_make(0.6f, 0.8f, 0.0f), 1e-6f);
    Vec3 zero_n = ar_vec3_normalize(ar_vec3_make(0.0f, 0.0f, 0.0f));
    CHECK(is_finite_vec3(zero_n));
    CHECK_NEAR(ar_vec3_length(zero_n), 0.0f, 1e-6f);

    Vec3 l = ar_vec3_lerp(a, b, 0.25f);
    CHECK_VEC3_NEAR(l, ar_vec3_make(1.75f, 0.25f, 3.75f), 1e-5f);

    Vec2 p2 = ar_vec2_make(1.0f, 2.0f);
    Vec2 q2 = ar_vec2_make(3.0f, 4.0f);
    CHECK_NEAR(ar_vec2_dot(p2, q2), 11.0f, 1e-5);

    Vec4 p4 = ar_vec4_make(1.0f, 2.0f, 3.0f, 4.0f);
    Vec4 q4 = ar_vec4_make(5.0f, 6.0f, 7.0f, 8.0f);
    CHECK_NEAR(ar_vec4_dot(p4, q4), 70.0f, 1e-5);

    Color3 c0 = ar_color3_make(0.0f, 0.5f, 1.0f);
    Color3 c1 = ar_color3_make(1.0f, 1.0f, 0.0f);
    Color3 cm = ar_color3_lerp(c0, c1, 0.5f);
    CHECK_NEAR(cm.r, 0.5f, 1e-6);
    CHECK_NEAR(cm.g, 0.75f, 1e-6);
    CHECK_NEAR(cm.b, 0.5f, 1e-6);
}

static void test_mat4_transforms(void)
{
    Vec3 p = ar_vec3_make(1.0f, 2.0f, 3.0f);
    Mat4 id = ar_mat4_identity();
    CHECK_VEC3_NEAR(ar_mat4_transform_point(id, p), p, 1e-6f);
    CHECK_VEC3_NEAR(ar_mat4_transform_dir(id, p), p, 1e-6f);

    Mat4 t = ar_mat4_translate(10.0f, -2.0f, 0.5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(t, p), ar_vec3_make(11.0f, 0.0f, 3.5f), 1e-5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_dir(t, p), p, 1e-6f);

    Mat4 s = ar_mat4_scale(2.0f, 3.0f, 4.0f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(s, p), ar_vec3_make(2.0f, 6.0f, 12.0f), 1e-5f);

    Mat4 rx = ar_mat4_rotate_x(AR_PI * 0.5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(rx, ar_vec3_make(0.0f, 1.0f, 0.0f)),
                    ar_vec3_make(0.0f, 0.0f, 1.0f), 1e-5f);
    Mat4 ry = ar_mat4_rotate_y(AR_PI * 0.5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(ry, ar_vec3_make(1.0f, 0.0f, 0.0f)),
                    ar_vec3_make(0.0f, 0.0f, -1.0f), 1e-5f);
    Mat4 rz = ar_mat4_rotate_z(AR_PI * 0.5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(rz, ar_vec3_make(1.0f, 0.0f, 0.0f)),
                    ar_vec3_make(0.0f, 1.0f, 0.0f), 1e-5f);

    Quat qz = ar_quat_from_euler(0.0f, 0.0f, AR_PI * 0.5f);
    Mat4 mq = ar_mat4_from_quat(qz);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(mq, ar_vec3_make(1.0f, 0.0f, 0.0f)),
                    ar_vec3_make(0.0f, 1.0f, 0.0f), 1e-5f);

    Mat4 trs = ar_mat4_compose_trs(ar_vec3_make(5.0f, 0.0f, 0.0f), qz,
                                   ar_vec3_make(2.0f, 3.0f, 1.0f));
    CHECK_VEC3_NEAR(ar_mat4_transform_point(trs, ar_vec3_make(1.0f, 0.0f, 0.0f)),
                    ar_vec3_make(5.0f, 2.0f, 0.0f), 1e-5f);

    Mat4 tr = ar_mat4_mul(t, rz);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(tr, ar_vec3_make(1.0f, 0.0f, 0.0f)),
                    ar_vec3_make(10.0f, -1.0f, 0.5f), 1e-5f);

    Mat4 view = ar_mat4_look_at(ar_vec3_make(0.0f, 0.0f, 5.0f),
                                ar_vec3_make(0.0f, 0.0f, 0.0f),
                                ar_vec3_make(0.0f, 1.0f, 0.0f));
    CHECK_VEC3_NEAR(ar_mat4_transform_point(view, ar_vec3_make(0.0f, 0.0f, 5.0f)),
                    ar_vec3_make(0.0f, 0.0f, 0.0f), 1e-4f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(view, ar_vec3_make(0.0f, 0.0f, 0.0f)),
                    ar_vec3_make(0.0f, 0.0f, -5.0f), 1e-4f);

    Mat4 proj = ar_mat4_perspective(AR_PI * 0.5f, 2.0f, 0.1f, 100.0f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(proj, ar_vec3_make(0.0f, 0.0f, -0.1f)),
                    ar_vec3_make(0.0f, 0.0f, -1.0f), 1e-4f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(proj, ar_vec3_make(0.0f, 0.0f, -100.0f)),
                    ar_vec3_make(0.0f, 0.0f, 1.0f), 1e-4f);
    Vec3 ndc = ar_mat4_transform_point(proj, ar_vec3_make(1.0f, 1.0f, -1.0f));
    CHECK_NEAR(ndc.x, 0.5f, 1e-4);
    CHECK_NEAR(ndc.y, 1.0f, 1e-4);

    Mat4 rigid = ar_mat4_mul(ar_mat4_translate(3.0f, -2.0f, 5.0f),
                             ar_mat4_mul(ar_mat4_rotate_z(0.7f), ar_mat4_rotate_y(-0.4f)));
    Mat4 inv = ar_mat4_inverse_rigid(rigid);
    Mat4 prod = ar_mat4_mul(rigid, inv);
    for (int col = 0; col < 4; col++) {
        for (int row = 0; row < 4; row++) {
            float expected = (row == col) ? 1.0f : 0.0f;
            CHECK_NEAR(prod.m[col * 4 + row], expected, 1e-4);
        }
    }
    Vec3 q = ar_vec3_make(-1.5f, 4.0f, 2.5f);
    Vec3 round = ar_mat4_transform_point(rigid, q);
    Vec3 back = ar_mat4_transform_point(inv, round);
    CHECK_VEC3_NEAR(back, q, 1e-4f);
}

static void test_quat_ops(void)
{
    Quat id = ar_quat_identity();
    Quat qz = ar_quat_from_euler(0.0f, 0.0f, AR_PI * 0.5f);
    Quat qn = ar_quat_normalize(ar_quat_mul(qz, ar_quat_make(0.0f, 0.0f, 0.0f, 2.0f)));
    CHECK_NEAR(ar_quat_length(qz), 1.0f, 1e-5);
    CHECK_NEAR(ar_quat_length(qn), 1.0f, 1e-5);

    Vec3 v = ar_vec3_make(1.0f, 0.0f, 0.0f);
    Vec3 rv = ar_quat_rotate_vec3(qz, v);
    CHECK_VEC3_NEAR(rv, ar_vec3_make(0.0f, 1.0f, 0.0f), 1e-5f);

    Quat qy = ar_quat_from_euler(0.0f, AR_PI * 0.5f, 0.0f);
    Mat4 m_mul = ar_mat4_mul(ar_mat4_from_quat(qz), ar_mat4_from_quat(qy));
    Mat4 m_q = ar_mat4_from_quat(ar_quat_mul(qz, qy));
    for (int i = 0; i < 16; i++) {
        CHECK_NEAR(m_mul.m[i], m_q.m[i], 1e-5);
    }

    Quat half = ar_quat_slerp(id, qz, 0.5f);
    CHECK_NEAR(ar_quat_length(half), 1.0f, 1e-5);
    Vec3 hv = ar_quat_rotate_vec3(half, v);
    CHECK_VEC3_NEAR(hv, ar_vec3_make(cosf(AR_PI * 0.25f), sinf(AR_PI * 0.25f), 0.0f), 1e-5f);

    Quat a = ar_quat_slerp(id, qz, 0.0f);
    Quat b = ar_quat_slerp(id, qz, 1.0f);
    CHECK_NEAR(a.w, 1.0f, 1e-6);
    CHECK_VEC3_NEAR(ar_quat_rotate_vec3(b, v), ar_vec3_make(0.0f, 1.0f, 0.0f), 1e-5f);

    Quat neg = ar_quat_make(-qz.x, -qz.y, -qz.z, -qz.w);
    Quat shortest = ar_quat_slerp(id, neg, 0.5f);
    CHECK_VEC3_NEAR(ar_quat_rotate_vec3(shortest, v),
                    ar_vec3_make(cosf(AR_PI * 0.25f), sinf(AR_PI * 0.25f), 0.0f), 1e-5f);
}

static void test_ray_aabb_rng(void)
{
    AABB empty = ar_aabb_empty();
    CHECK(ar_aabb_is_empty(empty));
    CHECK_NEAR(ar_aabb_surface_area(empty), 0.0f, 1e-6);

    AABB box = ar_aabb_empty();
    ar_aabb_expand_pt(&box, ar_vec3_make(0.0f, 0.0f, 0.0f));
    ar_aabb_expand_pt(&box, ar_vec3_make(2.0f, 3.0f, 4.0f));
    CHECK(!ar_aabb_is_empty(box));
    CHECK_VEC3_NEAR(box.min, ar_vec3_make(0.0f, 0.0f, 0.0f), 1e-6f);
    CHECK_VEC3_NEAR(box.max, ar_vec3_make(2.0f, 3.0f, 4.0f), 1e-6f);
    CHECK_NEAR(ar_aabb_surface_area(box), 52.0f, 1e-4);

    AABB other = ar_aabb_empty();
    ar_aabb_expand_pt(&other, ar_vec3_make(-1.0f, 1.0f, 1.0f));
    ar_aabb_expand_box(&box, other);
    CHECK_VEC3_NEAR(box.min, ar_vec3_make(-1.0f, 0.0f, 0.0f), 1e-6f);
    CHECK_VEC3_NEAR(box.max, ar_vec3_make(2.0f, 3.0f, 4.0f), 1e-6f);

    Ray hit_ray = ar_ray_make(ar_vec3_make(-1.0f, 1.0f, 1.0f), ar_vec3_make(1.0f, 0.0f, 0.0f));
    float tmin = 0.0f, tmax = 0.0f;
    CHECK(ar_aabb_intersect_slab(box, hit_ray, 0.0f, 100.0f, &tmin, &tmax));
    CHECK_NEAR(tmin, 0.0f, 1e-5);
    CHECK_NEAR(tmax, 3.0f, 1e-5);

    AABB unit = ar_aabb_empty();
    ar_aabb_expand_pt(&unit, ar_vec3_make(0.0f, 0.0f, 0.0f));
    ar_aabb_expand_pt(&unit, ar_vec3_make(2.0f, 2.0f, 2.0f));
    Ray miss_ray = ar_ray_make(ar_vec3_make(-1.0f, 5.0f, 0.0f), ar_vec3_make(1.0f, 0.0f, 0.0f));
    CHECK(!ar_aabb_intersect_slab(unit, miss_ray, 0.0f, 100.0f, NULL, NULL));
    Ray parallel_inside = ar_ray_make(ar_vec3_make(1.0f, 1.0f, 1.0f), ar_vec3_make(0.0f, 1.0f, 0.0f));
    CHECK(ar_aabb_intersect_slab(unit, parallel_inside, 0.0f, 10.0f, &tmin, &tmax));
    CHECK_NEAR(tmin, 0.0f, 1e-5);
    CHECK_NEAR(tmax, 1.0f, 1e-5);
    Ray too_late = ar_ray_make(ar_vec3_make(-5.0f, 1.0f, 1.0f), ar_vec3_make(1.0f, 0.0f, 0.0f));
    CHECK(!ar_aabb_intersect_slab(unit, too_late, 0.0f, 4.0f, &tmin, &tmax));

    ArRng r1 = ar_rng_seed(12345u);
    ArRng r2 = ar_rng_seed(12345u);
    ArRng r3 = ar_rng_seed(54321u);
    int same = 1;
    int different = 0;
    for (int i = 0; i < 16; i++) {
        uint32_t a = ar_rng_next_u32(&r1);
        uint32_t b = ar_rng_next_u32(&r2);
        uint32_t c = ar_rng_next_u32(&r3);
        float f1 = ar_rng_f32(&r1);
        float f2 = ar_rng_f32(&r2);
        if (a != b || f1 != f2) same = 0;
        if (a != c) different = 1;
        CHECK(f1 >= 0.0f && f1 < 1.0f);
    }
    CHECK(same);
    CHECK(different);
    uint64_t xs1 = 0x9e3779b97f4a7c15ULL;
    uint64_t xs2 = xs1;
    CHECK(ar_xorshift64(&xs1) == ar_xorshift64(&xs2));
    CHECK(xs1 != 0);
}

static void validate_mesh(const Mesh *m, const char *name, size_t expected_tris,
                          int check_bounds, Vec3 exp_min, Vec3 exp_max, float eps)
{
    int errors = 0;
    if (m == NULL || m->tris == NULL || m->count != expected_tris) {
        fprintf(stderr, "  FAIL [%s]: expected %zu tris, got %zu\n",
                name, expected_tris, m ? m->count : (size_t)0);
        g_failure_count++;
        return;
    }

    AABB bounds = ar_aabb_empty();
    for (size_t i = 0; i < m->count; i++) {
        const Triangle *t = &m->tris[i];
        Vec3 pos[3] = { t->v0, t->v1, t->v2 };
        Vec3 nrm[3] = { t->n0, t->n1, t->n2 };
        Vec2 uvs[3] = { t->uv0, t->uv1, t->uv2 };
        for (int k = 0; k < 3; k++) {
            if (!is_finite_vec3(pos[k]) || !is_finite_vec3(nrm[k]) ||
                !isfinite(uvs[k].x) || !isfinite(uvs[k].y)) {
                errors++;
                if (errors <= 4) fprintf(stderr, "  FAIL [%s]: non-finite attribute in tri %zu\n", name, i);
            }
            float nlen = ar_vec3_length(nrm[k]);
            if (fabsf(nlen - 1.0f) > 2e-3f) {
                errors++;
                if (errors <= 4) fprintf(stderr, "  FAIL [%s]: non-unit normal in tri %zu (len=%g)\n", name, i, nlen);
            }
            if (uvs[k].x < -1e-4f || uvs[k].x > 1.0001f ||
                uvs[k].y < -1e-4f || uvs[k].y > 1.0001f) {
                errors++;
                if (errors <= 4) fprintf(stderr, "  FAIL [%s]: uv out of range in tri %zu\n", name, i);
            }
            ar_aabb_expand_pt(&bounds, pos[k]);
        }

        Vec3 e1 = ar_vec3_sub(t->v1, t->v0);
        Vec3 e2 = ar_vec3_sub(t->v2, t->v0);
        Vec3 gn = ar_vec3_cross(e1, e2);
        float area2 = ar_vec3_length(gn);
        if (area2 < 1e-8f) {
            errors++;
            if (errors <= 4) fprintf(stderr, "  FAIL [%s]: degenerate tri %zu (area*2=%g)\n", name, i, area2);
            continue;
        }
        gn = ar_vec3_scale(gn, 1.0f / area2);
        Vec3 avg_n = ar_vec3_scale(ar_vec3_add(ar_vec3_add(t->n0, t->n1), t->n2), 1.0f / 3.0f);
        if (ar_vec3_dot(gn, avg_n) <= 0.0f) {
            errors++;
            if (errors <= 4) fprintf(stderr, "  FAIL [%s]: inward winding in tri %zu (dot=%g)\n",
                                     name, i, ar_vec3_dot(gn, avg_n));
        }
        if (t->mat_id != 0) {
            errors++;
            if (errors <= 4) fprintf(stderr, "  FAIL [%s]: expected mat_id 0 in tri %zu\n", name, i);
        }
    }

    if (ar_aabb_is_empty(bounds) || ar_aabb_surface_area(bounds) <= 1e-6f) {
        errors++;
        fprintf(stderr, "  FAIL [%s]: degenerate AABB\n", name);
    }
    if (check_bounds) {
        Vec3 got_min = bounds.min;
        Vec3 got_max = bounds.max;
        if (fabsf(got_min.x - exp_min.x) > eps || fabsf(got_min.y - exp_min.y) > eps ||
            fabsf(got_min.z - exp_min.z) > eps || fabsf(got_max.x - exp_max.x) > eps ||
            fabsf(got_max.y - exp_max.y) > eps || fabsf(got_max.z - exp_max.z) > eps) {
            errors++;
            fprintf(stderr, "  FAIL [%s]: bounds min(%.4f,%.4f,%.4f) max(%.4f,%.4f,%.4f) "
                            "expected min(%.4f,%.4f,%.4f) max(%.4f,%.4f,%.4f)\n",
                    name, got_min.x, got_min.y, got_min.z, got_max.x, got_max.y, got_max.z,
                    exp_min.x, exp_min.y, exp_min.z, exp_max.x, exp_max.y, exp_max.z);
        }
    }
    g_failure_count += errors;
}

static void test_geometry_builders(void)
{
    Mesh sphere = ar_geo_sphere(2.0f, 16, 12);
    validate_mesh(&sphere, "sphere", 2u * 16u * 11u, 1,
                  ar_vec3_make(-2.0f, -2.0f, -2.0f),
                  ar_vec3_make(2.0f, 2.0f, 2.0f), 2e-3f);
    ar_mesh_free(&sphere);

    Mesh box = ar_geo_box(2.0f, 4.0f, 6.0f);
    validate_mesh(&box, "box", 12, 1,
                  ar_vec3_make(-1.0f, -2.0f, -3.0f),
                  ar_vec3_make(1.0f, 2.0f, 3.0f), 2e-3f);
    ar_mesh_free(&box);

    Mesh cyl = ar_geo_cylinder(1.0f, 2.0f, 3.0f, 16);
    validate_mesh(&cyl, "cylinder", 4u * 16u, 1,
                  ar_vec3_make(-2.0f, -1.5f, -2.0f),
                  ar_vec3_make(2.0f, 1.5f, 2.0f), 2e-3f);
    ar_mesh_free(&cyl);

    Mesh torus = ar_geo_torus(2.0f, 0.5f, 12, 32);
    validate_mesh(&torus, "torus", 2u * 12u * 32u, 1,
                  ar_vec3_make(-2.5f, -2.5f, -0.5f),
                  ar_vec3_make(2.5f, 2.5f, 0.5f), 2e-3f);
    ar_mesh_free(&torus);

    Mesh plane = ar_geo_plane(4.0f, 2.0f);
    validate_mesh(&plane, "plane", 2, 1,
                  ar_vec3_make(-2.0f, -1.0f, 0.0f),
                  ar_vec3_make(2.0f, 1.0f, 0.0f), 2e-3f);
    ar_mesh_free(&plane);

    Mesh cone = ar_geo_cone(1.5f, 4.0f, 24);
    validate_mesh(&cone, "cone", 2u * 24u, 1,
                  ar_vec3_make(-1.5f, -2.0f, -1.5f),
                  ar_vec3_make(1.5f, 2.0f, 1.5f), 2e-3f);
    ar_mesh_free(&cone);

    Mesh capsule = ar_geo_capsule(1.0f, 2.0f, 16, 4);
    validate_mesh(&capsule, "capsule", 16u * 4u * 4u, 1,
                  ar_vec3_make(-1.0f, -2.0f, -1.0f),
                  ar_vec3_make(1.0f, 2.0f, 1.0f), 2e-3f);
    ar_mesh_free(&capsule);

    Mesh ico0 = ar_geo_icosahedron(1.5f, 0);
    validate_mesh(&ico0, "ico0", 20u, 0, ar_vec3_make(0, 0, 0), ar_vec3_make(0, 0, 0), 0.0f);
    for (size_t i = 0; i < ico0.count; i++) {
        CHECK_NEAR(ar_vec3_length(ico0.tris[i].v0), 1.5f, 2e-3);
    }
    ar_mesh_free(&ico0);

    Mesh ico1 = ar_geo_icosahedron(1.5f, 1);
    validate_mesh(&ico1, "ico1", 80u, 0, ar_vec3_make(0, 0, 0), ar_vec3_make(0, 0, 0), 0.0f);
    for (size_t i = 0; i < ico1.count; i++) {
        CHECK_NEAR(ar_vec3_length(ico1.tris[i].v0), 1.5f, 2e-3);
        CHECK_NEAR(ar_vec3_length(ico1.tris[i].v1), 1.5f, 2e-3);
        CHECK_NEAR(ar_vec3_length(ico1.tris[i].v2), 1.5f, 2e-3);
    }
    ar_mesh_free(&ico1);

    Mesh ico2 = ar_geo_icosahedron(1.0f, 2);
    validate_mesh(&ico2, "ico2", 320u, 0, ar_vec3_make(0, 0, 0), ar_vec3_make(0, 0, 0), 0.0f);
    ar_mesh_free(&ico2);
}

static void test_mesh_transform(void)
{
    Mesh box = ar_geo_box(2.0f, 2.0f, 2.0f);
    Mat4 m = ar_mat4_mul(ar_mat4_translate(5.0f, 0.0f, 0.0f),
                         ar_mat4_mul(ar_mat4_rotate_z(AR_PI * 0.5f),
                                     ar_mat4_scale(1.0f, 2.0f, 1.0f)));
    ar_mesh_transform(&box, m);
    validate_mesh(&box, "transformed_box", 12, 1,
                  ar_vec3_make(3.0f, -1.0f, -1.0f),
                  ar_vec3_make(7.0f, 1.0f, 1.0f), 2e-3f);
    ar_mesh_free(&box);

    Mesh plane = ar_geo_plane(2.0f, 2.0f);
    ar_transform_mesh(&plane, ar_mat4_translate(1.0f, 2.0f, 3.0f));
    validate_mesh(&plane, "transformed_plane", 2, 1,
                  ar_vec3_make(0.0f, 1.0f, 3.0f),
                  ar_vec3_make(2.0f, 3.0f, 3.0f), 2e-3f);
    ar_mesh_free(&plane);
}

static Vec3 random_unit_vec(ArRng *rng)
{
    float z = 2.0f * ar_rng_f32(rng) - 1.0f;
    float a = AR_TWO_PI * ar_rng_f32(rng);
    float r = sqrtf(fmaxf(0.0f, 1.0f - z * z));
    return ar_vec3_make(r * cosf(a), z, r * sinf(a));
}

static int brute_force_hit(const Triangle *tris, size_t count, Ray ray,
                           float t_min, float t_max, ArHit *hit)
{
    int found = 0;
    float best_t = t_max;
    ArHit best;
    memset(&best, 0, sizeof(best));
    for (size_t i = 0; i < count; i++) {
        const Triangle *tr = &tris[i];
        Vec3 e1 = ar_vec3_sub(tr->v1, tr->v0);
        Vec3 e2 = ar_vec3_sub(tr->v2, tr->v0);
        Vec3 pvec = ar_vec3_cross(ray.dir, e2);
        float det = ar_vec3_dot(e1, pvec);
        if (fabsf(det) < 1e-12f) continue;
        float inv_det = 1.0f / det;
        Vec3 tvec = ar_vec3_sub(ray.origin, tr->v0);
        float u = ar_vec3_dot(tvec, pvec) * inv_det;
        if (u < 0.0f || u > 1.0f) continue;
        Vec3 qvec = ar_vec3_cross(tvec, e1);
        float v = ar_vec3_dot(ray.dir, qvec) * inv_det;
        if (v < 0.0f || u + v > 1.0f) continue;
        float t = ar_vec3_dot(e2, qvec) * inv_det;
        if (t <= t_min || t >= best_t) continue;
        float w = 1.0f - u - v;
        Vec3 n = ar_vec3_add(ar_vec3_add(ar_vec3_scale(tr->n0, w), ar_vec3_scale(tr->n1, u)),
                             ar_vec3_scale(tr->n2, v));
        if (ar_vec3_length(n) < 1e-12f) {
            n = ar_vec3_normalize(ar_vec3_cross(e1, e2));
        } else {
            n = ar_vec3_normalize(n);
        }
        best.t = t;
        best.u = u;
        best.v = v;
        best.normal = n;
        best.uv = ar_vec2_make(tr->uv0.x * w + tr->uv1.x * u + tr->uv2.x * v,
                               tr->uv0.y * w + tr->uv1.y * u + tr->uv2.y * v);
        best.tri_idx = (int)i;
        best.mat_id = tr->mat_id;
        best_t = t;
        found = 1;
    }
    if (found && hit) *hit = best;
    return found;
}

static int brute_force_occluded(const Triangle *tris, size_t count, Ray ray,
                                float t_min, float t_max)
{
    for (size_t i = 0; i < count; i++) {
        const Triangle *tr = &tris[i];
        Vec3 e1 = ar_vec3_sub(tr->v1, tr->v0);
        Vec3 e2 = ar_vec3_sub(tr->v2, tr->v0);
        Vec3 pvec = ar_vec3_cross(ray.dir, e2);
        float det = ar_vec3_dot(e1, pvec);
        if (fabsf(det) < 1e-12f) continue;
        float inv_det = 1.0f / det;
        Vec3 tvec = ar_vec3_sub(ray.origin, tr->v0);
        float u = ar_vec3_dot(tvec, pvec) * inv_det;
        if (u < 0.0f || u > 1.0f) continue;
        Vec3 qvec = ar_vec3_cross(tvec, e1);
        float v = ar_vec3_dot(ray.dir, qvec) * inv_det;
        if (v < 0.0f || u + v > 1.0f) continue;
        float t = ar_vec3_dot(e2, qvec) * inv_det;
        if (t > t_min && t < t_max) return 1;
    }
    return 0;
}

static void test_bvh_single_triangle(void)
{
    Mesh one;
    ar_mesh_init(&one);
    Triangle tri;
    tri.v0 = ar_vec3_make(0.0f, 0.0f, 0.0f);
    tri.v1 = ar_vec3_make(2.0f, 0.0f, 0.0f);
    tri.v2 = ar_vec3_make(0.0f, 2.0f, 0.0f);
    tri.n0 = tri.n1 = tri.n2 = ar_vec3_make(0.0f, 0.0f, 1.0f);
    tri.uv0 = ar_vec2_make(0.0f, 0.0f);
    tri.uv1 = ar_vec2_make(1.0f, 0.0f);
    tri.uv2 = ar_vec2_make(0.0f, 1.0f);
    tri.mat_id = 77;
    CHECK(ar_mesh_push_triangle(&one, &tri));

    ArBVH bvh = ar_bvh_build(one.tris, one.count);
    CHECK(bvh.root >= 0);
    CHECK(bvh.tri_count == 1);

    ArHit hit;
    memset(&hit, 0, sizeof(hit));
    Ray r = ar_ray_make(ar_vec3_make(0.5f, 1.0f, 5.0f), ar_vec3_make(0.0f, 0.0f, -1.0f));
    CHECK(ar_bvh_intersect(&bvh, r, 1e-4f, 100.0f, &hit));
    CHECK_NEAR(hit.t, 5.0f, 1e-4);
    CHECK_NEAR(hit.u, 0.25f, 1e-4);
    CHECK_NEAR(hit.v, 0.5f, 1e-4);
    CHECK_NEAR(hit.uv.x, 0.25f, 1e-4);
    CHECK_NEAR(hit.uv.y, 0.5f, 1e-4);
    CHECK_VEC3_NEAR(hit.normal, ar_vec3_make(0.0f, 0.0f, 1.0f), 1e-5f);
    CHECK(hit.tri_idx == 0);
    CHECK(hit.mat_id == 77);
    CHECK(ar_bvh_occluded(&bvh, r, 100.0f));

    Ray back = ar_ray_make(ar_vec3_make(0.5f, 1.0f, -5.0f), ar_vec3_make(0.0f, 0.0f, 1.0f));
    CHECK(ar_bvh_intersect(&bvh, back, 1e-4f, 100.0f, &hit));
    CHECK_NEAR(hit.t, 5.0f, 1e-4);
    CHECK_VEC3_NEAR(hit.normal, ar_vec3_make(0.0f, 0.0f, 1.0f), 1e-5f);

    Ray miss = ar_ray_make(ar_vec3_make(5.0f, 5.0f, 5.0f), ar_vec3_make(0.0f, 0.0f, -1.0f));
    CHECK(!ar_bvh_intersect(&bvh, miss, 1e-4f, 100.0f, &hit));
    CHECK(!ar_bvh_occluded(&bvh, miss, 100.0f));

    ar_bvh_free(&bvh);
    ar_mesh_free(&one);

    ArBVH empty = ar_bvh_build(NULL, 0);
    CHECK(empty.root < 0);
    CHECK(!ar_bvh_intersect(&empty, r, 0.0f, 100.0f, &hit));
    CHECK(!ar_bvh_occluded(&empty, r, 100.0f));
    ar_bvh_free(&empty);
}

static void test_bvh_vs_bruteforce(void)
{
    Mesh mesh = ar_geo_sphere(2.0f, 32, 20);
    CHECK(mesh.count >= 1000);
    for (size_t i = 0; i < mesh.count; i++) {
        mesh.tris[i].mat_id = (int)(i % 7u);
    }

    ArBVH bvh = ar_bvh_build(mesh.tris, mesh.count);
    CHECK(bvh.root >= 0);
    CHECK(bvh.tri_count == mesh.count);
    CHECK(bvh.node_count > 0);
    CHECK(bvh.node_count <= (int)mesh.count * 2 + 1);
    if (bvh.root >= 0) {
        const ArBVHNode *root = &bvh.nodes[bvh.root];
        CHECK_NEAR(root->min.x, -2.0f, 1e-2);
        CHECK_NEAR(root->min.y, -2.0f, 1e-2);
        CHECK_NEAR(root->min.z, -2.0f, 1e-2);
        CHECK_NEAR(root->max.x, 2.0f, 1e-2);
        CHECK_NEAR(root->max.y, 2.0f, 1e-2);
        CHECK_NEAR(root->max.z, 2.0f, 1e-2);
    }

    ArRng rng = ar_rng_seed(0x1234abcdULL);
    int hit_count = 0;
    int miss_count = 0;
    const int N_RAYS = 220;
    for (int ri = 0; ri < N_RAYS; ri++) {
        Vec3 origin;
        Vec3 dir;
        if (ri < 100) {
            origin = ar_vec3_scale(random_unit_vec(&rng), 5.0f);
            Vec3 target = ar_vec3_scale(random_unit_vec(&rng), 1.3f * ar_rng_f32(&rng));
            dir = ar_vec3_normalize(ar_vec3_sub(target, origin));
        } else if (ri < 180) {
            origin = ar_vec3_make(8.0f * ar_rng_f32(&rng) - 4.0f,
                                  8.0f * ar_rng_f32(&rng) - 4.0f,
                                  8.0f * ar_rng_f32(&rng) - 4.0f);
            dir = random_unit_vec(&rng);
        } else {
            origin = ar_vec3_scale(random_unit_vec(&rng), 1.5f * ar_rng_f32(&rng));
            dir = random_unit_vec(&rng);
        }
        Ray ray = ar_ray_make(origin, dir);

        ArHit ref;
        memset(&ref, 0, sizeof(ref));
        int ref_hit = brute_force_hit(mesh.tris, mesh.count, ray, 1e-4f, 100.0f, &ref);
        ArHit got;
        memset(&got, 0, sizeof(got));
        int got_hit = ar_bvh_intersect(&bvh, ray, 1e-4f, 100.0f, &got);

        CHECK(got_hit == ref_hit);
        if (got_hit && ref_hit) {
            hit_count++;
            CHECK_NEAR(got.t, ref.t, 5e-4);
            CHECK(got.tri_idx == ref.tri_idx);
            CHECK(got.mat_id == ref.mat_id);
            CHECK_NEAR(got.u, ref.u, 5e-4);
            CHECK_NEAR(got.v, ref.v, 5e-4);
            CHECK_VEC3_NEAR(got.normal, ref.normal, 5e-3f);
            CHECK_NEAR(got.uv.x, ref.uv.x, 5e-3);
            CHECK_NEAR(got.uv.y, ref.uv.y, 5e-3);
            CHECK_NEAR(ar_vec3_length(got.normal), 1.0f, 1e-3);
        } else {
            miss_count++;
        }
    }
    CHECK(hit_count > 80);
    CHECK(miss_count > 20);
    CHECK(hit_count + miss_count == N_RAYS);

    for (int si = 0; si < 180; si++) {
        Vec3 origin;
        if (si < 90) {
            origin = ar_vec3_make(7.0f * ar_rng_f32(&rng) - 3.5f,
                                  7.0f * ar_rng_f32(&rng) - 3.5f,
                                  7.0f * ar_rng_f32(&rng) - 3.5f);
        } else {
            origin = ar_vec3_scale(random_unit_vec(&rng), 1.5f);
        }
        Vec3 target = ar_vec3_scale(random_unit_vec(&rng), 2.0f * ar_rng_f32(&rng));
        Vec3 dir = ar_vec3_normalize(ar_vec3_sub(target, origin));
        Ray ray = ar_ray_make(origin, dir);
        float tmax = 12.0f;
        int expected = brute_force_occluded(mesh.tris, mesh.count, ray, 1e-5f, tmax);
        int got = ar_bvh_occluded(&bvh, ray, tmax);
        CHECK(got == expected);

        float tmin2 = 0.5f + 2.0f * ar_rng_f32(&rng);
        float tmax2 = tmin2 + 3.0f * ar_rng_f32(&rng);
        int expected2 = brute_force_occluded(mesh.tris, mesh.count, ray, tmin2, tmax2);
        int got2 = ar_bvh_occluded_range(&bvh, ray, tmin2, tmax2);
        CHECK(got2 == expected2);
    }

    Ray through = ar_ray_make(ar_vec3_make(0.0f, 0.0f, 5.0f), ar_vec3_make(0.0f, 0.0f, -1.0f));
    CHECK(ar_bvh_occluded(&bvh, through, 10.0f));
    CHECK(!ar_bvh_occluded(&bvh, through, 2.5f));
    Ray sideways = ar_ray_make(ar_vec3_make(0.0f, 0.0f, 5.0f), ar_vec3_make(0.0f, 1.0f, 0.0f));
    CHECK(!ar_bvh_occluded(&bvh, sideways, 10.0f));

    ar_bvh_free(&bvh);
    ar_mesh_free(&mesh);
}

static void test_easing(void)
{
    ArEasing easings[] = {
        AR_EASE_LINEAR, AR_EASE_IN_OUT_CUBIC, AR_EASE_OUT_BACK,
        AR_EASE_SPRING, AR_EASE_CATMULL_ROM
    };
    for (size_t i = 0; i < sizeof(easings) / sizeof(easings[0]); i++) {
        CHECK_NEAR(ar_easing_apply(easings[i], 0.0f), 0.0f, 1e-6);
        CHECK_NEAR(ar_easing_apply(easings[i], 1.0f), 1.0f, 1e-6);
    }
    CHECK_NEAR(ar_easing_apply(AR_EASE_LINEAR, 0.25f), 0.25f, 1e-6);
    CHECK_NEAR(ar_easing_apply(AR_EASE_IN_OUT_CUBIC, 0.25f), 0.0625f, 1e-5);
    CHECK_NEAR(ar_easing_apply(AR_EASE_IN_OUT_CUBIC, 0.5f), 0.5f, 1e-5);
    CHECK(ar_easing_apply(AR_EASE_IN_OUT_CUBIC, 0.75f) > 0.5f);
    CHECK(ar_easing_apply(AR_EASE_OUT_BACK, 0.8f) > 1.0f);
    float spring_mid = ar_easing_apply(AR_EASE_SPRING, 0.35f);
    CHECK(spring_mid > 1.0f && isfinite(spring_mid));
    CHECK_NEAR(ar_easing_apply(AR_EASE_CATMULL_ROM, 0.3f), 0.3f, 1e-6);
}

static void test_animation_tracks_and_mixer(void)
{
    ArScalarKeyframe skeys[] = {
        { 0.0f, 0.0f }, { 1.0f, 10.0f }, { 2.0f, 5.0f }
    };
    ArKeyframeTrack st;
    memset(&st, 0, sizeof(st));
    st.type = AR_TRACK_SCALAR;
    st.easing = AR_EASE_LINEAR;
    st.keys = skeys;
    st.key_count = 3;
    st.target_node = 0;
    st.property = 0;

    float out = -1.0f;
    CHECK(ar_track_eval_scalar(&st, 0.5f, &out));
    CHECK_NEAR(out, 5.0f, 1e-5);
    CHECK(ar_track_eval_scalar(&st, 1.5f, &out));
    CHECK_NEAR(out, 7.5f, 1e-5);
    CHECK(ar_track_eval_scalar(&st, -1.0f, &out));
    CHECK_NEAR(out, 0.0f, 1e-5);
    CHECK(ar_track_eval_scalar(&st, 99.0f, &out));
    CHECK_NEAR(out, 5.0f, 1e-5);

    st.easing = AR_EASE_IN_OUT_CUBIC;
    CHECK(ar_track_eval_scalar(&st, 0.25f, &out));
    CHECK_NEAR(out, 0.625f, 1e-4);
    CHECK(ar_track_eval_scalar(&st, 2.0f, &out));
    CHECK_NEAR(out, 5.0f, 1e-5);

    st.easing = AR_EASE_OUT_BACK;
    CHECK(ar_track_eval_scalar(&st, 0.8f, &out));
    CHECK(out > 10.0f);

    st.key_count = 0;
    CHECK(!ar_track_eval_scalar(&st, 0.5f, &out));
    st.key_count = 3;
    Vec3 dummy_v;
    CHECK(!ar_track_eval_vec3(&st, 0.5f, &dummy_v));

    ArVec3Keyframe vkeys[] = {
        { 0.0f, { 0.0f, 0.0f, 0.0f } },
        { 1.0f, { 10.0f, 0.0f, 0.0f } },
        { 2.0f, { 10.0f, 10.0f, 0.0f } }
    };
    ArKeyframeTrack vt;
    memset(&vt, 0, sizeof(vt));
    vt.type = AR_TRACK_VEC3;
    vt.easing = AR_EASE_LINEAR;
    vt.keys = vkeys;
    vt.key_count = 3;
    Vec3 vout;
    CHECK(ar_track_eval_vec3(&vt, 0.5f, &vout));
    CHECK_VEC3_NEAR(vout, ar_vec3_make(5.0f, 0.0f, 0.0f), 1e-5f);
    CHECK(ar_track_eval_vec3(&vt, 1.5f, &vout));
    CHECK_VEC3_NEAR(vout, ar_vec3_make(10.0f, 5.0f, 0.0f), 1e-5f);
    CHECK(ar_track_eval_vec3(&vt, -5.0f, &vout));
    CHECK_VEC3_NEAR(vout, ar_vec3_make(0.0f, 0.0f, 0.0f), 1e-5f);
    CHECK(ar_track_eval_vec3(&vt, 999.0f, &vout));
    CHECK_VEC3_NEAR(vout, ar_vec3_make(10.0f, 10.0f, 0.0f), 1e-5f);
    CHECK(!ar_track_eval_scalar(&vt, 0.5f, &out));

    ArScalarKeyframe ckeys[] = { { 0.0f, 0.0f }, { 1.0f, 1.0f }, { 2.0f, 0.0f } };
    ArKeyframeTrack ct;
    memset(&ct, 0, sizeof(ct));
    ct.type = AR_TRACK_SCALAR;
    ct.easing = AR_EASE_CATMULL_ROM;
    ct.keys = ckeys;
    ct.key_count = 3;
    CHECK(ar_track_eval_scalar(&ct, 0.5f, &out));
    CHECK_NEAR(out, 0.5625f, 1e-5);
    CHECK(ar_track_eval_scalar(&ct, 1.0f, &out));
    CHECK_NEAR(out, 1.0f, 1e-5);
    CHECK(ar_track_eval_scalar(&ct, 1.5f, &out));
    CHECK_NEAR(out, 0.5625f, 1e-5);

    ArAnimationClip clip;
    ar_animation_clip_init(&clip, "demo", 2.0f);
    CHECK(ar_animation_clip_add_scalar(&clip, "scalar", skeys, 3,
                                       AR_EASE_LINEAR, 0, 0));
    CHECK(ar_animation_clip_add_vec3(&clip, "position", vkeys, 3,
                                     AR_EASE_LINEAR, 0, 1));
    CHECK(clip.track_count == 2);

    ArAnimationMixer mixer;
    ar_mixer_init(&mixer, &clip);
    CHECK(mixer.clip == &clip);
    CHECK_NEAR(mixer.time, 0.0f, 1e-6);
    CHECK_NEAR(mixer.speed, 1.0f, 1e-6);
    CHECK(mixer.loop == 1);

    float sv = 0.0f;
    CHECK(ar_mixer_sample_scalar(&mixer, 0, 0.5f, &sv));
    CHECK_NEAR(sv, 5.0f, 1e-5);
    Vec3 mv;
    CHECK(ar_mixer_sample_vec3(&mixer, 1, 1.5f, &mv));
    CHECK_VEC3_NEAR(mv, ar_vec3_make(10.0f, 5.0f, 0.0f), 1e-5f);
    CHECK(!ar_mixer_sample_scalar(&mixer, 1, 0.5f, &sv));
    CHECK(!ar_mixer_sample_scalar(&mixer, 99, 0.5f, &sv));

    ar_mixer_update(&mixer, 1.25f);
    CHECK_NEAR(mixer.time, 1.25f, 1e-5);
    ar_mixer_update(&mixer, 1.0f);
    CHECK_NEAR(mixer.time, 0.25f, 1e-5);

    mixer.loop = 0;
    ar_mixer_set_time(&mixer, 1.5f);
    CHECK_NEAR(mixer.time, 1.5f, 1e-5);
    ar_mixer_update(&mixer, 1.0f);
    CHECK_NEAR(mixer.time, 2.0f, 1e-5);

    mixer.loop = 1;
    mixer.speed = 2.0f;
    ar_mixer_set_time(&mixer, 0.0f);
    ar_mixer_update(&mixer, 0.6f);
    CHECK_NEAR(mixer.time, 1.2f, 1e-5);

    ar_animation_clip_free(&clip);
    CHECK(clip.tracks == NULL);
    CHECK(clip.track_count == 0);
}

static void test_scene_hierarchy(void)
{
    ArObject3D nodes[4];
    ar_object3d_init(&nodes[0], 100, 1);  /* grandchild, depends on node 1 */
    ar_object3d_init(&nodes[1], 10, 3);   /* child, depends on node 3 */
    ar_object3d_init(&nodes[2], 20, -1);  /* independent root */
    ar_object3d_init(&nodes[3], 1, -1);   /* root */

    CHECK(nodes[0].id == 100);
    CHECK(nodes[0].parent_idx == 1);
    CHECK_VEC3_NEAR(nodes[0].scale, ar_vec3_make(1.0f, 1.0f, 1.0f), 1e-6f);

    nodes[3].pos = ar_vec3_make(1.0f, 0.0f, 0.0f);
    nodes[1].pos = ar_vec3_make(0.0f, 2.0f, 0.0f);
    nodes[1].rot_euler = ar_vec3_make(0.0f, 0.0f, AR_PI * 0.5f);
    nodes[1].scale = ar_vec3_make(2.0f, 2.0f, 2.0f);
    nodes[0].pos = ar_vec3_make(1.0f, 0.0f, 0.0f);
    nodes[2].pos = ar_vec3_make(0.0f, 5.0f, 0.0f);

    ar_scene_update_matrices(nodes, 4);

    Vec3 zero = ar_vec3_make(0.0f, 0.0f, 0.0f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(nodes[3].world_mat, zero),
                    ar_vec3_make(1.0f, 0.0f, 0.0f), 1e-5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(nodes[1].world_mat, zero),
                    ar_vec3_make(1.0f, 2.0f, 0.0f), 1e-5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(nodes[0].world_mat, zero),
                    ar_vec3_make(1.0f, 4.0f, 0.0f), 1e-5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_dir(nodes[0].world_mat, ar_vec3_make(1.0f, 0.0f, 0.0f)),
                    ar_vec3_make(0.0f, 2.0f, 0.0f), 1e-5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(nodes[2].world_mat, zero),
                    ar_vec3_make(0.0f, 5.0f, 0.0f), 1e-5f);

    Mat4 expected_local = ar_mat4_compose_trs(
        nodes[1].pos, ar_quat_from_euler(nodes[1].rot_euler.x, nodes[1].rot_euler.y, nodes[1].rot_euler.z),
        nodes[1].scale);
    for (int i = 0; i < 16; i++) {
        CHECK_NEAR(nodes[1].local_mat.m[i], expected_local.m[i], 1e-5);
    }

    nodes[1].pos = ar_vec3_make(0.0f, 3.0f, 0.0f);
    ar_scene_update_matrices(nodes, 4);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(nodes[0].world_mat, zero),
                    ar_vec3_make(1.0f, 5.0f, 0.0f), 1e-5f);
    CHECK_VEC3_NEAR(ar_mat4_transform_point(nodes[2].world_mat, zero),
                    ar_vec3_make(0.0f, 5.0f, 0.0f), 1e-5f);
}

int main(void)
{
    RUN_TEST(test_vec3_ops);
    RUN_TEST(test_mat4_transforms);
    RUN_TEST(test_quat_ops);
    RUN_TEST(test_ray_aabb_rng);
    RUN_TEST(test_geometry_builders);
    RUN_TEST(test_mesh_transform);
    RUN_TEST(test_bvh_single_triangle);
    RUN_TEST(test_bvh_vs_bruteforce);
    RUN_TEST(test_easing);
    RUN_TEST(test_animation_tracks_and_mixer);
    RUN_TEST(test_scene_hierarchy);

    printf("\n%d tests run, %d assertion failures\n", g_test_count, g_failure_count);
    if (g_failure_count == 0) {
        printf("ALL TESTS PASSED\n");
        return 0;
    }
    return 1;
}
