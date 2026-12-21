#ifndef ANIMERATTLE_AR_MATH_H
#define ANIMERATTLE_AR_MATH_H

#include <math.h>
#include <stdint.h>
#include <stddef.h>

#define AR_PI 3.14159265358979323846f
#define AR_TWO_PI 6.28318530717958647692f
#define AR_HALF_PI 1.57079632679489661923f
#define AR_QUARTER_PI 0.78539816339744830962f
#define AR_DEG_TO_RAD (AR_PI / 180.0f)
#define AR_RAD_TO_DEG (180.0f / AR_PI)
#define AR_EPSILON 1e-6f

static inline float ar_clampf(float x, float lo, float hi)
{
    if (x < lo) return lo;
    if (x > hi) return hi;
    return x;
}

static inline float ar_lerpf(float a, float b, float t)
{
    return a + (b - a) * t;
}

typedef struct {
    float x, y;
} Vec2;

typedef struct {
    float x, y, z;
} Vec3;

typedef struct {
    float x, y, z, w;
} Vec4;

typedef struct {
    float r, g, b;
} Color3;

static inline Vec2 ar_vec2_make(float x, float y)
{
    Vec2 v = { x, y };
    return v;
}

static inline Vec2 ar_vec2_add(Vec2 a, Vec2 b)
{
    return ar_vec2_make(a.x + b.x, a.y + b.y);
}

static inline Vec2 ar_vec2_sub(Vec2 a, Vec2 b)
{
    return ar_vec2_make(a.x - b.x, a.y - b.y);
}

static inline Vec2 ar_vec2_scale(Vec2 a, float s)
{
    return ar_vec2_make(a.x * s, a.y * s);
}

static inline float ar_vec2_dot(Vec2 a, Vec2 b)
{
    return a.x * b.x + a.y * b.y;
}

static inline float ar_vec2_length_sq(Vec2 a)
{
    return ar_vec2_dot(a, a);
}

static inline float ar_vec2_length(Vec2 a)
{
    return sqrtf(ar_vec2_length_sq(a));
}

static inline Vec2 ar_vec2_normalize(Vec2 a)
{
    float len = ar_vec2_length(a);
    if (len < 1e-12f) return ar_vec2_make(0.0f, 0.0f);
    float inv = 1.0f / len;
    return ar_vec2_scale(a, inv);
}

static inline Vec2 ar_vec2_lerp(Vec2 a, Vec2 b, float t)
{
    return ar_vec2_make(ar_lerpf(a.x, b.x, t), ar_lerpf(a.y, b.y, t));
}

static inline Vec3 ar_vec3_make(float x, float y, float z)
{
    Vec3 v = { x, y, z };
    return v;
}

static inline Vec3 ar_vec3_add(Vec3 a, Vec3 b)
{
    return ar_vec3_make(a.x + b.x, a.y + b.y, a.z + b.z);
}

static inline Vec3 ar_vec3_sub(Vec3 a, Vec3 b)
{
    return ar_vec3_make(a.x - b.x, a.y - b.y, a.z - b.z);
}

static inline Vec3 ar_vec3_scale(Vec3 a, float s)
{
    return ar_vec3_make(a.x * s, a.y * s, a.z * s);
}

static inline Vec3 ar_vec3_neg(Vec3 a)
{
    return ar_vec3_make(-a.x, -a.y, -a.z);
}

static inline float ar_vec3_dot(Vec3 a, Vec3 b)
{
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

static inline Vec3 ar_vec3_cross(Vec3 a, Vec3 b)
{
    return ar_vec3_make(a.y * b.z - a.z * b.y,
                        a.z * b.x - a.x * b.z,
                        a.x * b.y - a.y * b.x);
}

static inline float ar_vec3_length_sq(Vec3 a)
{
    return ar_vec3_dot(a, a);
}

static inline float ar_vec3_length(Vec3 a)
{
    return sqrtf(ar_vec3_length_sq(a));
}

static inline Vec3 ar_vec3_normalize(Vec3 a)
{
    float len = ar_vec3_length(a);
    if (len < 1e-12f) return ar_vec3_make(0.0f, 0.0f, 0.0f);
    float inv = 1.0f / len;
    return ar_vec3_scale(a, inv);
}

static inline Vec3 ar_vec3_lerp(Vec3 a, Vec3 b, float t)
{
    return ar_vec3_make(ar_lerpf(a.x, b.x, t),
                        ar_lerpf(a.y, b.y, t),
                        ar_lerpf(a.z, b.z, t));
}

static inline Vec3 ar_vec3_min(Vec3 a, Vec3 b)
{
    return ar_vec3_make(fminf(a.x, b.x), fminf(a.y, b.y), fminf(a.z, b.z));
}

static inline Vec3 ar_vec3_max(Vec3 a, Vec3 b)
{
    return ar_vec3_make(fmaxf(a.x, b.x), fmaxf(a.y, b.y), fmaxf(a.z, b.z));
}

static inline Vec4 ar_vec4_make(float x, float y, float z, float w)
{
    Vec4 v = { x, y, z, w };
    return v;
}

static inline Vec4 ar_vec4_add(Vec4 a, Vec4 b)
{
    return ar_vec4_make(a.x + b.x, a.y + b.y, a.z + b.z, a.w + b.w);
}

static inline Vec4 ar_vec4_sub(Vec4 a, Vec4 b)
{
    return ar_vec4_make(a.x - b.x, a.y - b.y, a.z - b.z, a.w - b.w);
}

static inline Vec4 ar_vec4_scale(Vec4 a, float s)
{
    return ar_vec4_make(a.x * s, a.y * s, a.z * s, a.w * s);
}

static inline float ar_vec4_dot(Vec4 a, Vec4 b)
{
    return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w;
}

static inline float ar_vec4_length(Vec4 a)
{
    return sqrtf(ar_vec4_dot(a, a));
}

static inline Vec4 ar_vec4_normalize(Vec4 a)
{
    float len = ar_vec4_length(a);
    if (len < 1e-12f) return ar_vec4_make(0.0f, 0.0f, 0.0f, 0.0f);
    return ar_vec4_scale(a, 1.0f / len);
}

static inline Color3 ar_color3_make(float r, float g, float b)
{
    Color3 c = { r, g, b };
    return c;
}

static inline Color3 ar_color3_add(Color3 a, Color3 b)
{
    return ar_color3_make(a.r + b.r, a.g + b.g, a.b + b.b);
}

static inline Color3 ar_color3_scale(Color3 a, float s)
{
    return ar_color3_make(a.r * s, a.g * s, a.b * s);
}

static inline Color3 ar_color3_lerp(Color3 a, Color3 b, float t)
{
    return ar_color3_make(ar_lerpf(a.r, b.r, t),
                          ar_lerpf(a.g, b.g, t),
                          ar_lerpf(a.b, b.b, t));
}

static inline Color3 ar_color3_clamp(Color3 c)
{
    return ar_color3_make(ar_clampf(c.r, 0.0f, 1.0f),
                          ar_clampf(c.g, 0.0f, 1.0f),
                          ar_clampf(c.b, 0.0f, 1.0f));
}

typedef struct {
    float x, y, z, w;
} Quat;

static inline Quat ar_quat_make(float x, float y, float z, float w)
{
    Quat q = { x, y, z, w };
    return q;
}

static inline Quat ar_quat_identity(void)
{
    return ar_quat_make(0.0f, 0.0f, 0.0f, 1.0f);
}

static inline float ar_quat_dot(Quat a, Quat b)
{
    return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w;
}

static inline float ar_quat_length_sq(Quat q)
{
    return ar_quat_dot(q, q);
}

static inline float ar_quat_length(Quat q)
{
    return sqrtf(ar_quat_length_sq(q));
}

static inline Quat ar_quat_normalize(Quat q)
{
    float len = ar_quat_length(q);
    if (len < 1e-12f) return ar_quat_identity();
    float inv = 1.0f / len;
    return ar_quat_make(q.x * inv, q.y * inv, q.z * inv, q.w * inv);
}

static inline Quat ar_quat_from_euler(float x, float y, float z)
{
    float c1 = cosf(x * 0.5f);
    float c2 = cosf(y * 0.5f);
    float c3 = cosf(z * 0.5f);
    float s1 = sinf(x * 0.5f);
    float s2 = sinf(y * 0.5f);
    float s3 = sinf(z * 0.5f);
    Quat q;
    q.x = s1 * c2 * c3 + c1 * s2 * s3;
    q.y = c1 * s2 * c3 - s1 * c2 * s3;
    q.z = c1 * c2 * s3 + s1 * s2 * c3;
    q.w = c1 * c2 * c3 - s1 * s2 * s3;
    return q;
}

static inline Quat ar_quat_mul(Quat a, Quat b)
{
    Quat q;
    q.x = a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y;
    q.y = a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x;
    q.z = a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w;
    q.w = a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z;
    return q;
}

static inline Quat ar_quat_conjugate(Quat q)
{
    return ar_quat_make(-q.x, -q.y, -q.z, q.w);
}

static inline Vec3 ar_quat_rotate_vec3(Quat q, Vec3 v)
{
    Vec3 qv = ar_vec3_make(q.x, q.y, q.z);
    Vec3 t = ar_vec3_scale(ar_vec3_cross(qv, v), 2.0f);
    return ar_vec3_add(v, ar_vec3_add(ar_vec3_scale(t, q.w), ar_vec3_cross(qv, t)));
}

static inline Quat ar_quat_slerp(Quat a, Quat b, float t)
{
    a = ar_quat_normalize(a);
    b = ar_quat_normalize(b);
    if (t <= 0.0f) return a;
    if (t >= 1.0f) return b;
    float d = ar_quat_dot(a, b);
    if (d < 0.0f) {
        b = ar_quat_make(-b.x, -b.y, -b.z, -b.w);
        d = -d;
    }
    if (d > 0.9995f) {
        Quat r = ar_quat_make(ar_lerpf(a.x, b.x, t),
                              ar_lerpf(a.y, b.y, t),
                              ar_lerpf(a.z, b.z, t),
                              ar_lerpf(a.w, b.w, t));
        return ar_quat_normalize(r);
    }
    d = ar_clampf(d, -1.0f, 1.0f);
    float theta = acosf(d);
    float sin_theta = sinf(theta);
    float s0 = sinf((1.0f - t) * theta) / sin_theta;
    float s1 = sinf(t * theta) / sin_theta;
    Quat r = ar_quat_make(a.x * s0 + b.x * s1,
                          a.y * s0 + b.y * s1,
                          a.z * s0 + b.z * s1,
                          a.w * s0 + b.w * s1);
    return ar_quat_normalize(r);
}

typedef struct {
    Vec3 origin;
    Vec3 dir;
} Ray;

static inline Ray ar_ray_make(Vec3 origin, Vec3 dir)
{
    Ray r = { origin, dir };
    return r;
}

typedef struct {
    Vec3 min;
    Vec3 max;
} AABB;

static inline AABB ar_aabb_empty(void)
{
    AABB b;
    b.min = ar_vec3_make(INFINITY, INFINITY, INFINITY);
    b.max = ar_vec3_make(-INFINITY, -INFINITY, -INFINITY);
    return b;
}

static inline int ar_aabb_is_empty(AABB b)
{
    return b.min.x > b.max.x || b.min.y > b.max.y || b.min.z > b.max.z;
}

static inline void ar_aabb_expand_pt(AABB *b, Vec3 p)
{
    b->min = ar_vec3_min(b->min, p);
    b->max = ar_vec3_max(b->max, p);
}

static inline void ar_aabb_expand_box(AABB *b, AABB other)
{
    if (ar_aabb_is_empty(other)) return;
    b->min = ar_vec3_min(b->min, other.min);
    b->max = ar_vec3_max(b->max, other.max);
}

static inline float ar_aabb_surface_area(AABB b)
{
    if (ar_aabb_is_empty(b)) return 0.0f;
    float dx = b.max.x - b.min.x;
    float dy = b.max.y - b.min.y;
    float dz = b.max.z - b.min.z;
    return 2.0f * (dx * dy + dy * dz + dz * dx);
}

static inline int ar_aabb__slab_axis(float o, float d, float mn, float mx,
                                     float *tmin, float *tmax)
{
    if (fabsf(d) < 1e-12f) {
        return !(o < mn || o > mx);
    }
    float inv = 1.0f / d;
    float t1 = (mn - o) * inv;
    float t2 = (mx - o) * inv;
    if (t1 > t2) {
        float tmp = t1;
        t1 = t2;
        t2 = tmp;
    }
    if (t1 > *tmin) *tmin = t1;
    if (t2 < *tmax) *tmax = t2;
    return *tmin <= *tmax;
}

static inline int ar_aabb_intersect_slab(AABB b, Ray ray, float t_min, float t_max,
                                         float *out_tmin, float *out_tmax)
{
    if (ar_aabb_is_empty(b) || t_min > t_max) return 0;
    float tmin = t_min;
    float tmax = t_max;
    if (!ar_aabb__slab_axis(ray.origin.x, ray.dir.x, b.min.x, b.max.x, &tmin, &tmax)) return 0;
    if (!ar_aabb__slab_axis(ray.origin.y, ray.dir.y, b.min.y, b.max.y, &tmin, &tmax)) return 0;
    if (!ar_aabb__slab_axis(ray.origin.z, ray.dir.z, b.min.z, b.max.z, &tmin, &tmax)) return 0;
    if (tmin > tmax) return 0;
    if (out_tmin) *out_tmin = tmin;
    if (out_tmax) *out_tmax = tmax;
    return 1;
}

typedef struct {
    float m[16];
} Mat4;

static inline Mat4 ar_mat4_identity(void)
{
    Mat4 r;
    for (int i = 0; i < 16; i++) r.m[i] = 0.0f;
    r.m[0] = 1.0f;
    r.m[5] = 1.0f;
    r.m[10] = 1.0f;
    r.m[15] = 1.0f;
    return r;
}

static inline Mat4 ar_mat4_mul(Mat4 a, Mat4 b)
{
    Mat4 r;
    for (int col = 0; col < 4; col++) {
        for (int row = 0; row < 4; row++) {
            float sum = 0.0f;
            for (int k = 0; k < 4; k++) {
                sum += a.m[k * 4 + row] * b.m[col * 4 + k];
            }
            r.m[col * 4 + row] = sum;
        }
    }
    return r;
}

static inline Mat4 ar_mat4_translate(float tx, float ty, float tz)
{
    Mat4 r = ar_mat4_identity();
    r.m[12] = tx;
    r.m[13] = ty;
    r.m[14] = tz;
    return r;
}

static inline Mat4 ar_mat4_scale(float sx, float sy, float sz)
{
    Mat4 r = ar_mat4_identity();
    r.m[0] = sx;
    r.m[5] = sy;
    r.m[10] = sz;
    return r;
}

static inline Mat4 ar_mat4_rotate_x(float radians)
{
    Mat4 r = ar_mat4_identity();
    float c = cosf(radians);
    float s = sinf(radians);
    r.m[5] = c;
    r.m[6] = s;
    r.m[9] = -s;
    r.m[10] = c;
    return r;
}

static inline Mat4 ar_mat4_rotate_y(float radians)
{
    Mat4 r = ar_mat4_identity();
    float c = cosf(radians);
    float s = sinf(radians);
    r.m[0] = c;
    r.m[2] = -s;
    r.m[8] = s;
    r.m[10] = c;
    return r;
}

static inline Mat4 ar_mat4_rotate_z(float radians)
{
    Mat4 r = ar_mat4_identity();
    float c = cosf(radians);
    float s = sinf(radians);
    r.m[0] = c;
    r.m[1] = s;
    r.m[4] = -s;
    r.m[5] = c;
    return r;
}

static inline Mat4 ar_mat4_from_quat(Quat q)
{
    q = ar_quat_normalize(q);
    float x = q.x, y = q.y, z = q.z, w = q.w;
    float x2 = x + x, y2 = y + y, z2 = z + z;
    float xx = x * x2, xy = x * y2, xz = x * z2;
    float yy = y * y2, yz = y * z2, zz = z * z2;
    float wx = w * x2, wy = w * y2, wz = w * z2;

    Mat4 r = ar_mat4_identity();
    r.m[0] = 1.0f - (yy + zz);
    r.m[1] = xy + wz;
    r.m[2] = xz - wy;
    r.m[4] = xy - wz;
    r.m[5] = 1.0f - (xx + zz);
    r.m[6] = yz + wx;
    r.m[8] = xz + wy;
    r.m[9] = yz - wx;
    r.m[10] = 1.0f - (xx + yy);
    return r;
}

static inline Mat4 ar_mat4_compose_trs(Vec3 pos, Quat rot, Vec3 scale)
{
    Quat q = ar_quat_normalize(rot);
    float x = q.x, y = q.y, z = q.z, w = q.w;
    float x2 = x + x, y2 = y + y, z2 = z + z;
    float xx = x * x2, xy = x * y2, xz = x * z2;
    float yy = y * y2, yz = y * z2, zz = z * z2;
    float wx = w * x2, wy = w * y2, wz = w * z2;

    Mat4 r;
    r.m[0] = (1.0f - (yy + zz)) * scale.x;
    r.m[1] = (xy + wz) * scale.x;
    r.m[2] = (xz - wy) * scale.x;
    r.m[3] = 0.0f;
    r.m[4] = (xy - wz) * scale.y;
    r.m[5] = (1.0f - (xx + zz)) * scale.y;
    r.m[6] = (yz + wx) * scale.y;
    r.m[7] = 0.0f;
    r.m[8] = (xz + wy) * scale.z;
    r.m[9] = (yz - wx) * scale.z;
    r.m[10] = (1.0f - (xx + yy)) * scale.z;
    r.m[11] = 0.0f;
    r.m[12] = pos.x;
    r.m[13] = pos.y;
    r.m[14] = pos.z;
    r.m[15] = 1.0f;
    return r;
}

static inline Vec3 ar_mat4_transform_point(Mat4 m, Vec3 p)
{
    float x = m.m[0] * p.x + m.m[4] * p.y + m.m[8] * p.z + m.m[12];
    float y = m.m[1] * p.x + m.m[5] * p.y + m.m[9] * p.z + m.m[13];
    float z = m.m[2] * p.x + m.m[6] * p.y + m.m[10] * p.z + m.m[14];
    float w = m.m[3] * p.x + m.m[7] * p.y + m.m[11] * p.z + m.m[15];
    if (fabsf(w) > 1e-12f) {
        float inv_w = 1.0f / w;
        x *= inv_w;
        y *= inv_w;
        z *= inv_w;
    }
    return ar_vec3_make(x, y, z);
}

static inline Vec3 ar_mat4_transform_dir(Mat4 m, Vec3 d)
{
    float x = m.m[0] * d.x + m.m[4] * d.y + m.m[8] * d.z;
    float y = m.m[1] * d.x + m.m[5] * d.y + m.m[9] * d.z;
    float z = m.m[2] * d.x + m.m[6] * d.y + m.m[10] * d.z;
    return ar_vec3_make(x, y, z);
}

static inline Mat4 ar_mat4_look_at(Vec3 eye, Vec3 target, Vec3 up)
{
    Vec3 forward = ar_vec3_sub(target, eye);
    float flen = ar_vec3_length(forward);
    if (flen < 1e-8f) {
        forward = ar_vec3_make(0.0f, 0.0f, -1.0f);
    } else {
        forward = ar_vec3_scale(forward, 1.0f / flen);
    }

    Vec3 right = ar_vec3_cross(forward, up);
    if (ar_vec3_length_sq(right) < 1e-12f) {
        Vec3 alt_up = (fabsf(forward.y) > 0.999f)
                          ? ar_vec3_make(0.0f, 0.0f, 1.0f)
                          : ar_vec3_make(0.0f, 1.0f, 0.0f);
        right = ar_vec3_cross(forward, alt_up);
    }
    right = ar_vec3_normalize(right);
    Vec3 upv = ar_vec3_normalize(ar_vec3_cross(right, forward));
    Vec3 back = ar_vec3_neg(forward);

    Mat4 r = ar_mat4_identity();
    r.m[0] = right.x;
    r.m[1] = upv.x;
    r.m[2] = back.x;
    r.m[4] = right.y;
    r.m[5] = upv.y;
    r.m[6] = back.y;
    r.m[8] = right.z;
    r.m[9] = upv.z;
    r.m[10] = back.z;
    r.m[12] = -ar_vec3_dot(right, eye);
    r.m[13] = -ar_vec3_dot(upv, eye);
    r.m[14] = -ar_vec3_dot(back, eye);
    return r;
}

static inline Mat4 ar_mat4_perspective(float fovy_rad, float aspect, float near_z, float far_z)
{
    Mat4 r;
    for (int i = 0; i < 16; i++) r.m[i] = 0.0f;
    float tan_half = tanf(fovy_rad * 0.5f);
    if (fabsf(tan_half) < 1e-12f) tan_half = 1e-12f;
    float f = 1.0f / tan_half;
    if (fabsf(aspect) < 1e-12f) aspect = 1.0f;
    r.m[0] = f / aspect;
    r.m[5] = f;
    r.m[10] = (far_z + near_z) / (near_z - far_z);
    r.m[11] = -1.0f;
    r.m[14] = (2.0f * far_z * near_z) / (near_z - far_z);
    return r;
}

static inline Mat4 ar_mat4_inverse_rigid(Mat4 m)
{
    float r00 = m.m[0], r01 = m.m[4], r02 = m.m[8];
    float r10 = m.m[1], r11 = m.m[5], r12 = m.m[9];
    float r20 = m.m[2], r21 = m.m[6], r22 = m.m[10];

    float i00 = r11 * r22 - r12 * r21;
    float i01 = r02 * r21 - r01 * r22;
    float i02 = r01 * r12 - r02 * r11;
    float i10 = r12 * r20 - r10 * r22;
    float i11 = r00 * r22 - r02 * r20;
    float i12 = r02 * r10 - r00 * r12;
    float i20 = r10 * r21 - r11 * r20;
    float i21 = r01 * r20 - r00 * r21;
    float i22 = r00 * r11 - r01 * r10;

    float det = r00 * i00 + r01 * i10 + r02 * i20;
    if (fabsf(det) < 1e-12f) return ar_mat4_identity();
    float inv_det = 1.0f / det;

    Mat4 out = ar_mat4_identity();
    out.m[0] = i00 * inv_det;
    out.m[1] = i10 * inv_det;
    out.m[2] = i20 * inv_det;
    out.m[4] = i01 * inv_det;
    out.m[5] = i11 * inv_det;
    out.m[6] = i21 * inv_det;
    out.m[8] = i02 * inv_det;
    out.m[9] = i12 * inv_det;
    out.m[10] = i22 * inv_det;

    float tx = m.m[12], ty = m.m[13], tz = m.m[14];
    out.m[12] = -(out.m[0] * tx + out.m[4] * ty + out.m[8] * tz);
    out.m[13] = -(out.m[1] * tx + out.m[5] * ty + out.m[9] * tz);
    out.m[14] = -(out.m[2] * tx + out.m[6] * ty + out.m[10] * tz);
    return out;
}

typedef struct {
    uint64_t state;
    uint64_t inc;
} ArRng;

static inline uint32_t ar_rng_next_u32(ArRng *rng)
{
    uint64_t oldstate = rng->state;
    rng->state = oldstate * 6364136223846793005ULL + rng->inc;
    uint32_t xorshifted = (uint32_t)(((oldstate >> 18u) ^ oldstate) >> 27u);
    uint32_t rot = (uint32_t)(oldstate >> 59u);
    return (xorshifted >> rot) | (xorshifted << ((32u - rot) & 31u));
}

static inline ArRng ar_rng_seed(uint64_t seed)
{
    ArRng rng;
    rng.state = 0u;
    rng.inc = ((seed ^ 0xda3e39cb94b95bdbULL) << 1u) | 1u;
    (void)ar_rng_next_u32(&rng);
    rng.state += seed + 0x853c49e6748fea9bULL;
    (void)ar_rng_next_u32(&rng);
    return rng;
}

static inline float ar_rng_f32(ArRng *rng)
{
    return (float)(ar_rng_next_u32(rng) >> 8) * (1.0f / 16777216.0f);
}

static inline float ar_rng_range_f32(ArRng *rng, float lo, float hi)
{
    return lo + (hi - lo) * ar_rng_f32(rng);
}

static inline uint64_t ar_xorshift64(uint64_t *state)
{
    uint64_t x = *state;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    *state = x;
    return x * 2685821657736338717ULL;
}

#endif /* ANIMERATTLE_AR_MATH_H */
