#ifndef AR_TEXTURES_H
#define AR_TEXTURES_H

#include <math.h>

#ifndef AR_VEC3_DEFINED
#define AR_VEC3_DEFINED
typedef struct ar_vec3 {
    float x, y, z;
} ar_vec3;
#endif

static inline float ar_tex_clampf(float v, float lo, float hi) {
    return v < lo ? lo : (v > hi ? hi : v);
}

static inline float ar_tex_lerp(float a, float b, float t) {
    return a + (b - a) * t;
}

static inline float ar_tex_fade(float t) {
    return t * t * t * (t * (t * 6.0f - 15.0f) + 10.0f);
}

static inline unsigned int ar_tex_hash3(int x, int y, int z, unsigned int seed) {
    unsigned int h = seed;
    h ^= (unsigned int)x * 0x8da6b343u;
    h ^= (unsigned int)y * 0xd8163841u;
    h ^= (unsigned int)z * 0xcb1ab31fu;
    h ^= h >> 15;
    h *= 0x2c1b3c6du;
    h ^= h >> 12;
    h *= 0x297a2d39u;
    h ^= h >> 15;
    return h;
}

static inline float ar_tex_hash_unit(int x, int y, int z, unsigned int seed) {
    return (float)(ar_tex_hash3(x, y, z, seed) >> 8) * (1.0f / 16777216.0f);
}

static inline float ar_tex_value_noise3(ar_vec3 p, unsigned int seed) {
    int xi = (int)floorf(p.x);
    int yi = (int)floorf(p.y);
    int zi = (int)floorf(p.z);
    float fx = p.x - (float)xi;
    float fy = p.y - (float)yi;
    float fz = p.z - (float)zi;
    float u = ar_tex_fade(fx);
    float v = ar_tex_fade(fy);
    float w = ar_tex_fade(fz);

    float c000 = ar_tex_hash_unit(xi, yi, zi, seed) * 2.0f - 1.0f;
    float c100 = ar_tex_hash_unit(xi + 1, yi, zi, seed) * 2.0f - 1.0f;
    float c010 = ar_tex_hash_unit(xi, yi + 1, zi, seed) * 2.0f - 1.0f;
    float c110 = ar_tex_hash_unit(xi + 1, yi + 1, zi, seed) * 2.0f - 1.0f;
    float c001 = ar_tex_hash_unit(xi, yi, zi + 1, seed) * 2.0f - 1.0f;
    float c101 = ar_tex_hash_unit(xi + 1, yi, zi + 1, seed) * 2.0f - 1.0f;
    float c011 = ar_tex_hash_unit(xi, yi + 1, zi + 1, seed) * 2.0f - 1.0f;
    float c111 = ar_tex_hash_unit(xi + 1, yi + 1, zi + 1, seed) * 2.0f - 1.0f;

    float x00 = ar_tex_lerp(c000, c100, u);
    float x10 = ar_tex_lerp(c010, c110, u);
    float x01 = ar_tex_lerp(c001, c101, u);
    float x11 = ar_tex_lerp(c011, c111, u);
    float y0 = ar_tex_lerp(x00, x10, v);
    float y1 = ar_tex_lerp(x01, x11, v);
    return ar_tex_clampf(ar_tex_lerp(y0, y1, w), -1.0f, 1.0f);
}

static inline float ar_tex_grad_dot(int ix, int iy, int iz, unsigned int seed,
                                    float fx, float fy, float fz) {
    static const float grads[12][3] = {
        { 1.0f,  1.0f,  0.0f}, {-1.0f,  1.0f,  0.0f},
        { 1.0f, -1.0f,  0.0f}, {-1.0f, -1.0f,  0.0f},
        { 1.0f,  0.0f,  1.0f}, {-1.0f,  0.0f,  1.0f},
        { 1.0f,  0.0f, -1.0f}, {-1.0f,  0.0f, -1.0f},
        { 0.0f,  1.0f,  1.0f}, { 0.0f, -1.0f,  1.0f},
        { 0.0f,  1.0f, -1.0f}, { 0.0f, -1.0f, -1.0f}
    };
    unsigned int idx = ar_tex_hash3(ix, iy, iz, seed) % 12u;
    return (grads[idx][0] * fx + grads[idx][1] * fy + grads[idx][2] * fz) * 0.70710678f;
}

static inline float ar_tex_gradient_noise3(ar_vec3 p, unsigned int seed) {
    int xi = (int)floorf(p.x);
    int yi = (int)floorf(p.y);
    int zi = (int)floorf(p.z);
    float fx = p.x - (float)xi;
    float fy = p.y - (float)yi;
    float fz = p.z - (float)zi;
    float u = ar_tex_fade(fx);
    float v = ar_tex_fade(fy);
    float w = ar_tex_fade(fz);

    float n000 = ar_tex_grad_dot(xi,     yi,     zi,     seed, fx,     fy,     fz);
    float n100 = ar_tex_grad_dot(xi + 1, yi,     zi,     seed, fx - 1, fy,     fz);
    float n010 = ar_tex_grad_dot(xi,     yi + 1, zi,     seed, fx,     fy - 1, fz);
    float n110 = ar_tex_grad_dot(xi + 1, yi + 1, zi,     seed, fx - 1, fy - 1, fz);
    float n001 = ar_tex_grad_dot(xi,     yi,     zi + 1, seed, fx,     fy,     fz - 1);
    float n101 = ar_tex_grad_dot(xi + 1, yi,     zi + 1, seed, fx - 1, fy,     fz - 1);
    float n011 = ar_tex_grad_dot(xi,     yi + 1, zi + 1, seed, fx,     fy - 1, fz - 1);
    float n111 = ar_tex_grad_dot(xi + 1, yi + 1, zi + 1, seed, fx - 1, fy - 1, fz - 1);

    float x00 = ar_tex_lerp(n000, n100, u);
    float x10 = ar_tex_lerp(n010, n110, u);
    float x01 = ar_tex_lerp(n001, n101, u);
    float x11 = ar_tex_lerp(n011, n111, u);
    float y0 = ar_tex_lerp(x00, x10, v);
    float y1 = ar_tex_lerp(x01, x11, v);
    return ar_tex_clampf(ar_tex_lerp(y0, y1, w), -1.0f, 1.0f);
}

static inline float ar_tex_fbm3(ar_vec3 p, int octaves, float lacunarity,
                                float gain, unsigned int seed) {
    if (octaves < 1) octaves = 1;
    float sum = 0.0f;
    float amp = 1.0f;
    float norm = 0.0f;
    float freq = 1.0f;
    for (int i = 0; i < octaves; ++i) {
        ar_vec3 q;
        q.x = p.x * freq;
        q.y = p.y * freq;
        q.z = p.z * freq;
        sum += amp * ar_tex_gradient_noise3(q, seed + (unsigned int)i * 131u);
        norm += amp;
        amp *= gain;
        freq *= lacunarity;
    }
    if (norm <= 0.0f) return 0.0f;
    return ar_tex_clampf(sum / norm, -1.0f, 1.0f);
}

static inline float ar_tex_marble(ar_vec3 p, int octaves, unsigned int seed) {
    float n = ar_tex_fbm3(p, octaves, 2.0f, 0.5f, seed);
    float phase = (p.x * 1.7f + p.y * 0.6f + p.z * 0.35f) * 2.0f + n * 4.5f;
    float m = 0.5f + 0.5f * sinf(phase);
    m = m * m * (3.0f - 2.0f * m);
    return ar_tex_clampf(m, 0.0f, 1.0f);
}

static inline float ar_tex_wood(ar_vec3 p, int octaves, unsigned int seed) {
    ar_vec3 warp_p;
    warp_p.x = p.x * 0.5f;
    warp_p.y = p.y * 0.15f;
    warp_p.z = p.z * 0.5f;
    float warp = ar_tex_fbm3(warp_p, octaves, 2.0f, 0.5f, seed);
    float r = sqrtf(p.x * p.x + p.z * p.z);
    float rings = 0.5f + 0.5f * sinf(r * 10.0f + warp * 3.0f + p.y * 0.4f);
    float grain = 0.85f * rings + 0.15f * (0.5f + 0.5f * ar_tex_value_noise3(
        (ar_vec3){p.x * 24.0f, p.y * 3.0f, p.z * 24.0f}, seed + 71u));
    return ar_tex_clampf(grain, 0.0f, 1.0f);
}

static inline float ar_tex_checker(ar_vec3 p) {
    int sx = (int)floorf(p.x);
    int sy = (int)floorf(p.y);
    int sz = (int)floorf(p.z);
    int sum = sx + sy + sz;
    int parity = sum % 2;
    if (parity < 0) parity += 2;
    return parity ? 1.0f : 0.0f;
}

static inline float ar_tex_brushed_metal_roughness(ar_vec3 p, unsigned int seed) {
    ar_vec3 streak_p;
    streak_p.x = p.x * 8.0f;
    streak_p.y = p.y * 1.5f;
    streak_p.z = p.z * 1.5f;
    ar_vec3 fine_p;
    fine_p.x = p.x * 40.0f;
    fine_p.y = p.y * 4.0f;
    fine_p.z = p.z * 4.0f;
    float streak = ar_tex_value_noise3(streak_p, seed);
    float fine = ar_tex_value_noise3(fine_p, seed + 17u);
    float r = 0.5f + 0.5f * (0.7f * streak + 0.3f * fine);
    return ar_tex_clampf(r, 0.0f, 1.0f);
}

typedef float (*ar_height_fn)(ar_vec3 p, void *user);

static inline ar_vec3 ar_tex_bump_normal(ar_vec3 p, ar_vec3 n, ar_height_fn height,
                                         void *user, float eps, float strength) {
    if (eps <= 0.0f) eps = 1e-4f;
    float inv = 1.0f / (2.0f * eps);

    ar_vec3 ppx = {p.x + eps, p.y, p.z};
    ar_vec3 pmx = {p.x - eps, p.y, p.z};
    ar_vec3 ppy = {p.x, p.y + eps, p.z};
    ar_vec3 pmy = {p.x, p.y - eps, p.z};
    ar_vec3 ppz = {p.x, p.y, p.z + eps};
    ar_vec3 pmz = {p.x, p.y, p.z - eps};

    float gx = (height(ppx, user) - height(pmx, user)) * inv;
    float gy = (height(ppy, user) - height(pmy, user)) * inv;
    float gz = (height(ppz, user) - height(pmz, user)) * inv;

    float nlen = sqrtf(n.x * n.x + n.y * n.y + n.z * n.z);
    ar_vec3 nn;
    if (nlen > 1e-8f) {
        nn.x = n.x / nlen;
        nn.y = n.y / nlen;
        nn.z = n.z / nlen;
    } else {
        nn.x = 0.0f;
        nn.y = 0.0f;
        nn.z = 1.0f;
    }

    float ndg = gx * nn.x + gy * nn.y + gz * nn.z;
    gx -= ndg * nn.x;
    gy -= ndg * nn.y;
    gz -= ndg * nn.z;

    ar_vec3 out;
    out.x = nn.x - strength * gx;
    out.y = nn.y - strength * gy;
    out.z = nn.z - strength * gz;

    float olen = sqrtf(out.x * out.x + out.y * out.y + out.z * out.z);
    if (olen > 1e-8f) {
        out.x /= olen;
        out.y /= olen;
        out.z /= olen;
    } else {
        out = nn;
    }
    return out;
}

#endif /* AR_TEXTURES_H */
