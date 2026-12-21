#ifndef ANIMERATTLE_AR_PATHTRACER_H
#define ANIMERATTLE_AR_PATHTRACER_H

#include "ar_math.h"
#include "ar_geometry.h"
#include "ar_bvh.h"
#include "ar_textures.h"
#include "ar_denoiser.h"
#include "ar_tonemap.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

#ifndef AR_PT_EPS
#define AR_PT_EPS 1e-4f
#endif

#define AR_PT_ATTEN_SCALE 1.5f
#define AR_PT_EMISSIVE_SCALE 2.5f
#define AR_PT_COAT_ROUGH 0.12f

typedef enum {
    AR_TEX_NONE = 0,
    AR_TEX_CHECKER,
    AR_TEX_MARBLE,
    AR_TEX_WOOD,
    AR_TEX_NOISE
} ArTextureType;

typedef struct {
    Color3 color;
    float roughness;
    float metalness;
    Color3 emissive;
    float transmission;
    float ior;
    float clearcoat;
    Color3 attenuation;
    ArTextureType texture;
    float bump;
} ArMaterial;

typedef enum {
    AR_LIGHT_RECT_AREA = 0,
    AR_LIGHT_DIRECTIONAL,
    AR_LIGHT_POINT,
    AR_LIGHT_SPOT
} ArLightType;

typedef struct {
    ArLightType type;
    Vec3 position;
    Vec3 target;
    Vec3 direction;
    Vec3 axis_u;
    Vec3 axis_v;
    Vec3 normal;
    float area;
    Color3 color;
    float intensity;
    float width;
    float height;
    float radius;
    float inner_angle;
    float outer_angle;
} ArLight;

typedef struct {
    Color3 sky_top;
    Color3 sky_bottom;
} ArEnvironment;

typedef struct {
    int orthographic;
    Vec3 position;
    Vec3 target;
    Vec3 up;
    float fov_deg;
    float aperture;
    float focus_dist;
} ArCamera;

typedef struct {
    int width;
    int height;
    int spp;
    int bounces;
    int denoise;
    float exposure;
    float firefly_clamp;
    uint32_t seed;
} ArRenderOptions;

typedef struct {
    int width;
    int height;
    float *color;
    float *albedo;
    float *normal;
    float *depth;
} ArRenderBuffers;

typedef struct {
    Color3 albedo;
    float roughness;
    float metalness;
    float transmission;
    float ior;
    float clearcoat;
    Color3 attenuation;
    Color3 emission;
    float bump;
} ArSurface;

/* ---------------------------------------------------------------------- */
/* Defaults and small color helpers                                       */
/* ---------------------------------------------------------------------- */

static inline Color3 ar_pt_c3_mul(Color3 a, Color3 b)
{
    return ar_color3_make(a.r * b.r, a.g * b.g, a.b * b.b);
}

static inline float ar_pt_c3_lum(Color3 c)
{
    return 0.2126f * c.r + 0.7152f * c.g + 0.0722f * c.b;
}

static inline float ar_pt_max_component(Color3 c)
{
    float m = c.r > c.g ? c.r : c.g;
    return m > c.b ? m : c.b;
}

static inline Color3 ar_pt_c3_nonneg(Color3 c)
{
    if (!(c.r > 0.0f) || !isfinite(c.r)) c.r = 0.0f;
    if (!(c.g > 0.0f) || !isfinite(c.g)) c.g = 0.0f;
    if (!(c.b > 0.0f) || !isfinite(c.b)) c.b = 0.0f;
    return c;
}

static inline Color3 ar_pt_c3_firefly(Color3 c, float threshold)
{
    if (threshold <= 0.0f) return c;
    return ar_color3_make(ar_firefly_clamp(c.r, threshold),
                          ar_firefly_clamp(c.g, threshold),
                          ar_firefly_clamp(c.b, threshold));
}

static inline Color3 ar_pt_c3_pow(Color3 c, float e)
{
    float r = fmaxf(c.r, 1e-5f);
    float g = fmaxf(c.g, 1e-5f);
    float b = fmaxf(c.b, 1e-5f);
    return ar_color3_make(powf(r, e), powf(g, e), powf(b, e));
}

static inline ArMaterial ar_material_default(void)
{
    ArMaterial m;
    memset(&m, 0, sizeof(m));
    m.color = ar_color3_make(0.8f, 0.8f, 0.8f);
    m.roughness = 0.5f;
    m.metalness = 0.0f;
    m.emissive = ar_color3_make(0.0f, 0.0f, 0.0f);
    m.transmission = 0.0f;
    m.ior = 1.45f;
    m.clearcoat = 0.0f;
    m.attenuation = ar_color3_make(1.0f, 1.0f, 1.0f);
    m.texture = AR_TEX_NONE;
    m.bump = 0.0f;
    return m;
}

static inline ArLight ar_light_default(void)
{
    ArLight l;
    memset(&l, 0, sizeof(l));
    l.type = AR_LIGHT_RECT_AREA;
    l.position = ar_vec3_make(0.0f, 4.0f, 0.0f);
    l.target = ar_vec3_make(0.0f, 0.0f, 0.0f);
    l.direction = ar_vec3_make(0.0f, -1.0f, 0.0f);
    l.axis_u = ar_vec3_make(1.0f, 0.0f, 0.0f);
    l.axis_v = ar_vec3_make(0.0f, 0.0f, 1.0f);
    l.normal = ar_vec3_make(0.0f, -1.0f, 0.0f);
    l.area = 1.0f;
    l.color = ar_color3_make(1.0f, 1.0f, 1.0f);
    l.intensity = 1.0f;
    l.width = 1.0f;
    l.height = 1.0f;
    l.radius = 0.0f;
    l.inner_angle = 0.35f;
    l.outer_angle = 0.5f;
    return l;
}

static inline ArEnvironment ar_environment_default(void)
{
    ArEnvironment e;
    e.sky_top = ar_color3_make(0.07f, 0.09f, 0.13f);
    e.sky_bottom = ar_color3_make(0.2f, 0.165f, 0.133f);
    return e;
}

static inline ArCamera ar_camera_default(void)
{
    ArCamera c;
    memset(&c, 0, sizeof(c));
    c.orthographic = 0;
    c.position = ar_vec3_make(0.0f, 1.6f, 6.0f);
    c.target = ar_vec3_make(0.0f, 0.8f, 0.0f);
    c.up = ar_vec3_make(0.0f, 1.0f, 0.0f);
    c.fov_deg = 38.0f;
    c.aperture = 0.0f;
    c.focus_dist = 6.0f;
    return c;
}

static inline ArRenderOptions ar_render_options_default(void)
{
    ArRenderOptions o;
    memset(&o, 0, sizeof(o));
    o.width = 640;
    o.height = 400;
    o.spp = 32;
    o.bounces = 8;
    o.denoise = 1;
    o.exposure = 1.0f;
    o.firefly_clamp = 6.0f;
    o.seed = 0x5eed1234u;
    return o;
}

static inline void ar_light_prepare(ArLight *l)
{
    if (!l) return;
    Vec3 d = ar_vec3_sub(l->target, l->position);
    if (ar_vec3_length_sq(d) < 1e-12f) {
        if (l->type == AR_LIGHT_RECT_AREA) {
            d = ar_vec3_make(0.0f, -1.0f, 0.0f);
        } else {
            d = ar_vec3_make(0.0f, 0.0f, -1.0f);
        }
    }
    l->direction = ar_vec3_normalize(d);

    if (l->type == AR_LIGHT_RECT_AREA) {
        l->normal = l->direction;
        Vec3 up_hint = (fabsf(l->normal.y) < 0.99f)
                           ? ar_vec3_make(0.0f, 1.0f, 0.0f)
                           : ar_vec3_make(0.0f, 0.0f, 1.0f);
        Vec3 u = ar_vec3_cross(up_hint, l->normal);
        if (ar_vec3_length_sq(u) < 1e-10f) {
            u = ar_vec3_cross(ar_vec3_make(1.0f, 0.0f, 0.0f), l->normal);
        }
        l->axis_u = ar_vec3_normalize(u);
        l->axis_v = ar_vec3_normalize(ar_vec3_cross(l->normal, l->axis_u));
        l->area = l->width * l->height;
    }
    if (l->outer_angle <= 0.0f) l->outer_angle = 0.5f;
    if (l->outer_angle > AR_HALF_PI - 1e-3f) l->outer_angle = AR_HALF_PI - 1e-3f;
    if (l->inner_angle <= 0.0f || l->inner_angle >= l->outer_angle) {
        l->inner_angle = l->outer_angle * 0.7f;
    }
}

/* ---------------------------------------------------------------------- */
/* Procedural material evaluation                                         */
/* ---------------------------------------------------------------------- */

typedef struct {
    int texture;
    float scale;
    unsigned int seed;
} ArBumpContext;

static inline float ar_pt_bump_height(ar_vec3 p, void *user)
{
    const ArBumpContext *ctx = (const ArBumpContext *)user;
    ar_vec3 q;
    q.x = p.x * ctx->scale;
    q.y = p.y * ctx->scale;
    q.z = p.z * ctx->scale;
    switch (ctx->texture) {
    case AR_TEX_CHECKER:
        return ar_tex_checker(q);
    case AR_TEX_MARBLE:
        return ar_tex_marble(q, 4, ctx->seed);
    case AR_TEX_WOOD:
        return ar_tex_wood(q, 4, ctx->seed);
    case AR_TEX_NOISE:
    default:
        return ar_tex_fbm3(q, 3, 2.0f, 0.5f, ctx->seed) * 0.5f + 0.5f;
    }
}

static inline float ar_pt_texture_scale(ArTextureType t)
{
    switch (t) {
    case AR_TEX_CHECKER: return 1.5f;
    case AR_TEX_MARBLE: return 1.2f;
    case AR_TEX_WOOD: return 1.6f;
    case AR_TEX_NOISE: return 3.0f;
    default: return 1.0f;
    }
}

static inline ArSurface ar_pt_eval_material(const ArMaterial *mat, Vec3 world_p, Vec3 *normal_io, Vec2 uv)
{
    (void)uv;
    ArSurface s;
    memset(&s, 0, sizeof(s));

    Color3 base = ar_color3_clamp(mat->color);
    if (!isfinite(base.r) || !isfinite(base.g) || !isfinite(base.b)) {
        base = ar_color3_make(0.5f, 0.5f, 0.5f);
    }
    float rough = ar_clampf(mat->roughness, 0.02f, 1.0f);
    float scale = ar_pt_texture_scale(mat->texture);
    unsigned int seed = 1337u;

    ar_vec3 tp = { world_p.x, world_p.y, world_p.z };
    ar_vec3 tsp = { world_p.x * scale, world_p.y * scale, world_p.z * scale };

    switch (mat->texture) {
    case AR_TEX_CHECKER: {
        float c = ar_tex_checker(tsp);
        float f = 0.25f + 0.75f * c;
        base = ar_color3_clamp(ar_color3_scale(base, f));
        break;
    }
    case AR_TEX_MARBLE: {
        float m = ar_tex_marble(tsp, 4, seed);
        Color3 lo = ar_color3_scale(base, 0.55f);
        Color3 hi = ar_color3_scale(base, 1.15f);
        base = ar_color3_clamp(ar_color3_lerp(lo, hi, m));
        break;
    }
    case AR_TEX_WOOD: {
        float w = ar_tex_wood(tsp, 4, seed);
        Color3 dark = ar_color3_make(base.r * 0.42f, base.g * 0.34f, base.b * 0.26f);
        Color3 light = ar_color3_scale(base, 1.1f);
        base = ar_color3_clamp(ar_color3_lerp(dark, light, w));
        break;
    }
    case AR_TEX_NOISE: {
        float nz = ar_tex_fbm3(tsp, 3, 2.0f, 0.5f, seed);
        float rmod = 0.5f + 0.5f * nz;
        if (mat->metalness > 0.5f) {
            ar_vec3 sp = { world_p.x * 1.5f, world_p.y * 1.5f, world_p.z * 1.5f };
            float br = ar_tex_brushed_metal_roughness(sp, seed + 17u);
            rough = ar_clampf(rough * (0.7f + 0.6f * br), 0.02f, 1.0f);
        } else {
            rough = ar_clampf(rough * (0.85f + 0.3f * rmod), 0.02f, 1.0f);
        }
        float tone = 0.88f + 0.12f * rmod;
        base = ar_color3_clamp(ar_color3_scale(base, tone));
        break;
    }
    default:
        break;
    }

    if (mat->bump > 1e-5f) {
        ArBumpContext bctx;
        bctx.texture = (int)mat->texture;
        bctx.scale = scale;
        bctx.seed = seed;
        ar_vec3 tn = { normal_io->x, normal_io->y, normal_io->z };
        ar_vec3 bn = ar_tex_bump_normal(tp, tn, ar_pt_bump_height, &bctx, 0.01f, mat->bump * 1.5f);
        Vec3 bnv = ar_vec3_make(bn.x, bn.y, bn.z);
        if (ar_vec3_length_sq(bnv) > 1e-10f) {
            *normal_io = ar_vec3_normalize(bnv);
        }
    }

    s.albedo = base;
    s.roughness = rough;
    s.metalness = ar_clampf(mat->metalness, 0.0f, 1.0f);
    s.transmission = ar_clampf(mat->transmission, 0.0f, 1.0f);
    s.ior = mat->ior > 1.0001f ? mat->ior : 1.0001f;
    s.clearcoat = ar_clampf(mat->clearcoat, 0.0f, 1.0f);
    s.attenuation = ar_color3_make(ar_clampf(mat->attenuation.r, 1e-4f, 1.0f),
                                   ar_clampf(mat->attenuation.g, 1e-4f, 1.0f),
                                   ar_clampf(mat->attenuation.b, 1e-4f, 1.0f));
    s.emission = ar_pt_c3_nonneg(ar_color3_scale(mat->emissive, AR_PT_EMISSIVE_SCALE));
    s.bump = mat->bump;
    return s;
}

/* ---------------------------------------------------------------------- */
/* GGX / Fresnel BSDF                                                     */
/* ---------------------------------------------------------------------- */

static inline float ar_pt_pow5(float x)
{
    float x2 = x * x;
    return x2 * x2 * x;
}

static inline float ar_pt_fresnel_schlick(float cos_theta, float f0)
{
    float c = ar_clampf(cos_theta, 0.0f, 1.0f);
    return f0 + (1.0f - f0) * ar_pt_pow5(1.0f - c);
}

static inline Color3 ar_pt_fresnel_schlick_c(float cos_theta, Color3 f0)
{
    float t = ar_pt_pow5(1.0f - ar_clampf(cos_theta, 0.0f, 1.0f));
    return ar_color3_make(f0.r + (1.0f - f0.r) * t,
                          f0.g + (1.0f - f0.g) * t,
                          f0.b + (1.0f - f0.b) * t);
}

static inline float ar_pt_ggx_d(float NoH, float alpha)
{
    float a2 = alpha * alpha;
    float d = NoH * NoH * (a2 - 1.0f) + 1.0f;
    if (fabsf(d) < 1e-12f) d = d < 0.0f ? -1e-12f : 1e-12f;
    return a2 / (AR_PI * d * d);
}

static inline float ar_pt_ggx_g1(float NoX, float alpha)
{
    if (NoX <= 0.0f) return 0.0f;
    float a2 = alpha * alpha;
    float denom = NoX + sqrtf(a2 + (1.0f - a2) * NoX * NoX);
    if (denom < 1e-8f) denom = 1e-8f;
    return (2.0f * NoX) / denom;
}

static inline void ar_pt_basis(Vec3 n, Vec3 *t, Vec3 *b)
{
    Vec3 up = (fabsf(n.y) < 0.999f) ? ar_vec3_make(0.0f, 1.0f, 0.0f)
                                    : ar_vec3_make(1.0f, 0.0f, 0.0f);
    Vec3 tv = ar_vec3_cross(up, n);
    if (ar_vec3_length_sq(tv) < 1e-10f) {
        tv = ar_vec3_cross(ar_vec3_make(0.0f, 0.0f, 1.0f), n);
    }
    tv = ar_vec3_normalize(tv);
    *t = tv;
    *b = ar_vec3_cross(n, tv);
}

static inline Vec3 ar_pt_sample_cosine(Vec3 n, ArRng *rng)
{
    float u1 = ar_clampf(ar_rng_f32(rng), 0.0f, 1.0f);
    float u2 = ar_rng_f32(rng);
    float r = sqrtf(u1);
    float phi = AR_TWO_PI * u2;
    float x = r * cosf(phi);
    float y = r * sinf(phi);
    float z = sqrtf(fmaxf(0.0f, 1.0f - u1));
    Vec3 t, b;
    ar_pt_basis(n, &t, &b);
    Vec3 d = ar_vec3_add(ar_vec3_scale(t, x),
                         ar_vec3_add(ar_vec3_scale(b, y), ar_vec3_scale(n, z)));
    return ar_vec3_normalize(d);
}

static inline Vec3 ar_pt_sample_ggx_half(Vec3 n, float alpha, ArRng *rng)
{
    float u1 = ar_rng_f32(rng);
    float u2 = ar_clampf(ar_rng_f32(rng), 1e-5f, 1.0f - 1e-5f);
    float a2 = alpha * alpha;
    float cos_theta = sqrtf((1.0f - u2) / (1.0f + (a2 - 1.0f) * u2));
    cos_theta = ar_clampf(cos_theta, 1e-4f, 1.0f);
    float sin_theta = sqrtf(fmaxf(0.0f, 1.0f - cos_theta * cos_theta));
    float phi = AR_TWO_PI * u1;
    Vec3 t, b;
    ar_pt_basis(n, &t, &b);
    Vec3 h = ar_vec3_add(ar_vec3_scale(t, sin_theta * cosf(phi)),
                         ar_vec3_add(ar_vec3_scale(b, sin_theta * sinf(phi)),
                                     ar_vec3_scale(n, cos_theta)));
    return ar_vec3_normalize(h);
}

static inline Vec3 ar_pt_reflect(Vec3 d, Vec3 n)
{
    return ar_vec3_sub(d, ar_vec3_scale(n, 2.0f * ar_vec3_dot(d, n)));
}

static inline int ar_pt_refract(Vec3 d, Vec3 n, float eta, Vec3 *out)
{
    float cosi = -ar_vec3_dot(n, d);
    if (cosi < 0.0f) {
        n = ar_vec3_neg(n);
        cosi = -cosi;
    }
    float k = 1.0f - eta * eta * (1.0f - cosi * cosi);
    if (k < 0.0f) return 0; /* total internal reflection */
    float cost = sqrtf(k);
    *out = ar_vec3_normalize(ar_vec3_add(ar_vec3_scale(d, eta),
                                         ar_vec3_scale(n, eta * cosi - cost)));
    return 1;
}

static inline Color3 ar_pt_eval_bsdf(const ArSurface *s, Vec3 wo, Vec3 wi, Vec3 n)
{
    float NoL = ar_vec3_dot(n, wi);
    float NoV = ar_vec3_dot(n, wo);
    if (NoL <= 1e-5f || NoV <= 1e-5f) {
        return ar_color3_make(0.0f, 0.0f, 0.0f);
    }
    Vec3 h = ar_vec3_normalize(ar_vec3_add(wo, wi));
    float NoH = ar_clampf(ar_vec3_dot(n, h), 0.0f, 1.0f);
    float VoH = ar_clampf(ar_vec3_dot(wo, h), 0.0f, 1.0f);

    float opaque = 1.0f - s->transmission;
    Color3 result = ar_color3_make(0.0f, 0.0f, 0.0f);

    float diff_w = opaque * (1.0f - s->metalness) / AR_PI;
    result = ar_color3_add(result, ar_color3_scale(s->albedo, diff_w));

    float alpha = s->roughness * s->roughness;
    float D = ar_pt_ggx_d(NoH, alpha);
    float G = ar_pt_ggx_g1(NoV, alpha) * ar_pt_ggx_g1(NoL, alpha);
    Color3 F0 = ar_color3_make(ar_lerpf(0.04f, s->albedo.r, s->metalness) * opaque,
                               ar_lerpf(0.04f, s->albedo.g, s->metalness) * opaque,
                               ar_lerpf(0.04f, s->albedo.b, s->metalness) * opaque);
    Color3 F = ar_pt_fresnel_schlick_c(VoH, F0);
    float denom = 4.0f * NoV * NoL;
    if (denom < 1e-8f) denom = 1e-8f;
    float spec_scalar = D * G / denom;
    result = ar_color3_add(result, ar_color3_scale(F, spec_scalar));

    if (s->clearcoat > 1e-4f) {
        float ca = AR_PT_COAT_ROUGH * AR_PT_COAT_ROUGH;
        float Dc = ar_pt_ggx_d(NoH, ca);
        float Gc = ar_pt_ggx_g1(NoV, ca) * ar_pt_ggx_g1(NoL, ca);
        float sc = Dc * Gc / denom;
        float fc0 = 0.04f * s->clearcoat;
        float Fc = ar_pt_fresnel_schlick(VoH, fc0);
        result = ar_color3_add(result, ar_color3_make(Fc * sc, Fc * sc, Fc * sc));
    }

    return ar_pt_c3_nonneg(result);
}

typedef struct {
    Vec3 wi;
    Color3 weight;
    int specular;
    int transmitted;
    int entered;
    int exited;
} ArBsdfSample;

static inline ArBsdfSample ar_pt_sample_bsdf(const ArSurface *s, Vec3 wo, Vec3 n,
                                             int front_face, ArRng *rng)
{
    ArBsdfSample out;
    memset(&out, 0, sizeof(out));
    out.weight = ar_color3_make(0.0f, 0.0f, 0.0f);
    out.wi = n;

    float NoV = ar_vec3_dot(n, wo);
    if (NoV <= 1e-6f) return out;

    float opaque = 1.0f - s->transmission;
    Color3 diffuse_c = ar_color3_scale(s->albedo, opaque * (1.0f - s->metalness));
    Color3 F0 = ar_color3_make(ar_lerpf(0.04f, s->albedo.r, s->metalness) * opaque,
                               ar_lerpf(0.04f, s->albedo.g, s->metalness) * opaque,
                               ar_lerpf(0.04f, s->albedo.b, s->metalness) * opaque);

    float wd = ar_pt_c3_lum(diffuse_c);
    float ws = ar_pt_c3_lum(F0);
    float wc = 0.15f * s->clearcoat;
    float glass_tint = ar_pt_c3_lum(s->albedo) * 0.5f + 0.5f;
    glass_tint = ar_clampf(glass_tint, 0.1f, 1.0f);
    float wg = s->transmission * glass_tint;

    float total = wd + ws + wc + wg;
    if (total <= 1e-8f) return out;

    float pick = ar_rng_f32(rng) * total;

    if (pick < wg && wg > 0.0f) {
        float ior = s->ior;
        float f0d = (ior - 1.0f) / (ior + 1.0f);
        f0d *= f0d;
        float alpha = s->roughness * s->roughness;

        Vec3 d = ar_vec3_neg(wo);
        Vec3 nf = n; /* faces the incident direction */
        Vec3 h = nf;
        if (alpha > 1e-4f) {
            Vec3 hs = ar_pt_sample_ggx_half(nf, alpha, rng);
            if (ar_vec3_dot(hs, d) > -1e-4f) hs = ar_vec3_neg(hs);
            if (ar_vec3_dot(hs, nf) > 1e-4f) h = hs;
        }

        float cosi = ar_clampf(-ar_vec3_dot(h, d), 0.0f, 1.0f);
        float Fmicro = ar_pt_fresnel_schlick(fmaxf(cosi, fmaxf(NoV, 0.0f)), f0d);
        float eta = front_face ? (1.0f / ior) : ior;

        int do_reflect = (ar_rng_f32(rng) < Fmicro);
        Vec3 wi = nf;
        int ok_refract = 0;
        if (!do_reflect) {
            ok_refract = ar_pt_refract(d, h, eta, &wi);
        }
        if (!ok_refract) {
            wi = ar_pt_reflect(d, h);
            if (ar_vec3_dot(wi, nf) < 1e-4f) wi = ar_pt_reflect(d, nf);
            out.transmitted = 0;
        } else {
            out.transmitted = 1;
            out.entered = front_face;
            out.exited = !front_face;
        }

        out.wi = ar_vec3_normalize(wi);
        out.specular = 1;
        float p_glass = wg / total;
        float invp = 1.0f / fmaxf(p_glass, 1e-5f);
        /* glass layer carries its transmission weight and base tint */
        float gain = s->transmission * invp;
        out.weight = ar_color3_make(s->albedo.r * gain,
                                    s->albedo.g * gain,
                                    s->albedo.b * gain);
        return out;
    }

    if (pick < wg + wc && wc > 0.0f) {
        float alpha_c = AR_PT_COAT_ROUGH * AR_PT_COAT_ROUGH;
        Vec3 h = ar_pt_sample_ggx_half(n, alpha_c, rng);
        float VoH = ar_vec3_dot(wo, h);
        if (VoH <= 1e-5f) return out;
        Vec3 wi = ar_vec3_sub(ar_vec3_scale(h, 2.0f * VoH), wo);
        float NoL = ar_vec3_dot(n, wi);
        if (NoL <= 1e-5f) return out;
        float NoH = ar_clampf(ar_vec3_dot(n, h), 0.0f, 1.0f);
        float G = ar_pt_ggx_g1(NoV, alpha_c) * ar_pt_ggx_g1(NoL, alpha_c);
        float fc0 = 0.04f * s->clearcoat;
        float Fc = ar_pt_fresnel_schlick(VoH, fc0);
        float denom = fmaxf(NoV * NoH, 1e-7f);
        float p_coat = wc / total;
        float w = Fc * G * fmaxf(VoH, 0.0f) / denom / fmaxf(p_coat, 1e-5f);
        w = ar_clampf(w, 0.0f, 64.0f);
        out.wi = ar_vec3_normalize(wi);
        out.weight = ar_color3_make(w, w, w);
        out.specular = 1;
        return out;
    }

    if (pick < wg + wc + ws && ws > 0.0f) {
        float alpha = s->roughness * s->roughness;
        Vec3 h = ar_pt_sample_ggx_half(n, alpha, rng);
        float VoH = ar_vec3_dot(wo, h);
        if (VoH <= 1e-5f) return out;
        Vec3 wi = ar_vec3_sub(ar_vec3_scale(h, 2.0f * VoH), wo);
        float NoL = ar_vec3_dot(n, wi);
        if (NoL <= 1e-5f) return out;
        float NoH = ar_clampf(ar_vec3_dot(n, h), 0.0f, 1.0f);
        float G = ar_pt_ggx_g1(NoV, alpha) * ar_pt_ggx_g1(NoL, alpha);
        Color3 F = ar_pt_fresnel_schlick_c(VoH, F0);
        float denom = fmaxf(NoV * NoH, 1e-7f);
        float p_spec = ws / total;
        float geom = G * fmaxf(VoH, 0.0f) / denom / fmaxf(p_spec, 1e-5f);
        geom = ar_clampf(geom, 0.0f, 64.0f);
        out.wi = ar_vec3_normalize(wi);
        out.weight = ar_color3_scale(F, geom);
        out.specular = 1;
        return out;
    }

    /* diffuse */
    Vec3 wi = ar_pt_sample_cosine(n, rng);
    float NoL = ar_vec3_dot(n, wi);
    if (NoL <= 1e-5f) return out;
    float p_diff = wd / total;
    out.wi = wi;
    out.weight = ar_color3_scale(diffuse_c, 1.0f / fmaxf(p_diff, 1e-5f));
    out.specular = 0;
    return out;
}

/* ---------------------------------------------------------------------- */
/* Lights and environment                                                 */
/* ---------------------------------------------------------------------- */

static inline Color3 ar_pt_env_radiance(const ArEnvironment *env, Vec3 dir)
{
    float t = ar_clampf(dir.y * 0.5f + 0.5f, 0.0f, 1.0f);
    t = t * t * (3.0f - 2.0f * t);
    return ar_color3_lerp(env->sky_bottom, env->sky_top, t);
}

static inline int ar_pt_sample_light(const ArLight *l, Vec3 p, ArRng *rng,
                                     Vec3 *out_wi, float *out_dist,
                                     Color3 *out_li, float *out_pdf)
{
    switch (l->type) {
    case AR_LIGHT_RECT_AREA: {
        float area = l->width * l->height;
        if (area <= 1e-8f || l->intensity <= 0.0f) return 0;
        float u = ar_rng_f32(rng);
        float v = ar_rng_f32(rng);
        Vec3 lp = ar_vec3_add(l->position,
                              ar_vec3_add(ar_vec3_scale(l->axis_u, (u - 0.5f) * l->width),
                                          ar_vec3_scale(l->axis_v, (v - 0.5f) * l->height)));
        Vec3 d = ar_vec3_sub(lp, p);
        float dist2 = ar_vec3_length_sq(d);
        if (dist2 < 1e-8f) return 0;
        float dist = sqrtf(dist2);
        Vec3 wi = ar_vec3_scale(d, 1.0f / dist);
        float cos_light = ar_vec3_dot(l->normal, ar_vec3_neg(wi));
        if (cos_light <= 1e-4f) return 0;
        *out_wi = wi;
        *out_dist = dist;
        *out_pdf = dist2 / (area * cos_light);
        *out_li = ar_color3_scale(l->color, l->intensity / area);
        return 1;
    }
    case AR_LIGHT_DIRECTIONAL: {
        if (l->intensity <= 0.0f) return 0;
        *out_wi = ar_vec3_normalize(ar_vec3_neg(l->direction));
        *out_dist = 1e5f;
        *out_pdf = 1.0f;
        *out_li = ar_color3_scale(l->color, l->intensity);
        return 1;
    }
    case AR_LIGHT_POINT:
    case AR_LIGHT_SPOT: {
        if (l->intensity <= 0.0f) return 0;
        Vec3 lp = l->position;
        if (l->radius > 0.0f) {
            float z = 2.0f * ar_rng_f32(rng) - 1.0f;
            float phi = AR_TWO_PI * ar_rng_f32(rng);
            float rr = sqrtf(fmaxf(0.0f, 1.0f - z * z));
            float rad = l->radius * cbrtf(ar_rng_f32(rng));
            lp = ar_vec3_add(lp, ar_vec3_make(rr * cosf(phi) * rad, z * rad, rr * sinf(phi) * rad));
        }
        Vec3 d = ar_vec3_sub(lp, p);
        float dist2 = ar_vec3_length_sq(d);
        if (dist2 < 1e-8f) return 0;
        float dist = sqrtf(dist2);
        Vec3 wi = ar_vec3_scale(d, 1.0f / dist);
        Color3 li = ar_color3_scale(l->color, l->intensity / fmaxf(dist2, 1e-4f));
        if (l->type == AR_LIGHT_SPOT) {
            /* direction from light toward the shading point */
            Vec3 from_light = ar_vec3_scale(ar_vec3_neg(d), 1.0f / dist);
            float cosang = ar_vec3_dot(l->direction, from_light);
            float cos_outer = cosf(l->outer_angle);
            float cos_inner = cosf(l->inner_angle);
            if (cosang < cos_outer) return 0;
            float span = cos_inner - cos_outer;
            float t = (span > 1e-6f) ? ar_clampf((cosang - cos_outer) / span, 0.0f, 1.0f) : 1.0f;
            t = t * t * (3.0f - 2.0f * t);
            li = ar_color3_scale(li, t);
        }
        *out_wi = wi;
        *out_dist = dist;
        *out_pdf = 1.0f;
        *out_li = li;
        return 1;
    }
    default:
        return 0;
    }
}

/* ---------------------------------------------------------------------- */
/* Camera ray generation                                                  */
/* ---------------------------------------------------------------------- */

typedef struct {
    Vec3 position;
    Vec3 forward;
    Vec3 right;
    Vec3 up;
    float tan_half_fov;
    float aspect;
    float ortho_half_h;
    int orthographic;
    float aperture;
    float focus_dist;
    int width;
    int height;
} ArPreparedCamera;

static inline void ar_pt_prepare_camera(const ArCamera *cam, int width, int height, ArPreparedCamera *pc)
{
    memset(pc, 0, sizeof(*pc));
    pc->position = cam->position;
    pc->forward = ar_vec3_sub(cam->target, cam->position);
    if (ar_vec3_length_sq(pc->forward) < 1e-12f) {
        pc->forward = ar_vec3_make(0.0f, 0.0f, -1.0f);
    }
    pc->forward = ar_vec3_normalize(pc->forward);

    Vec3 up_hint = cam->up;
    if (ar_vec3_length_sq(up_hint) < 1e-12f) up_hint = ar_vec3_make(0.0f, 1.0f, 0.0f);
    Vec3 right = ar_vec3_cross(pc->forward, up_hint);
    if (ar_vec3_length_sq(right) < 1e-10f) {
        Vec3 alt = (fabsf(pc->forward.y) > 0.999f) ? ar_vec3_make(0.0f, 0.0f, 1.0f)
                                                    : ar_vec3_make(0.0f, 1.0f, 0.0f);
        right = ar_vec3_cross(pc->forward, alt);
    }
    right = ar_vec3_normalize(right);
    pc->right = right;
    pc->up = ar_vec3_normalize(ar_vec3_cross(right, pc->forward));

    float fov = ar_clampf(cam->fov_deg, 0.1f, 179.9f) * AR_DEG_TO_RAD;
    pc->tan_half_fov = tanf(fov * 0.5f);
    pc->aspect = (height > 0) ? (float)width / (float)height : 1.0f;
    pc->orthographic = cam->orthographic;
    pc->aperture = cam->aperture > 0.0f ? cam->aperture : 0.0f;
    pc->focus_dist = cam->focus_dist;
    pc->ortho_half_h = pc->tan_half_fov * (pc->focus_dist > 1e-3f ? pc->focus_dist : 1.0f);
    pc->width = width;
    pc->height = height;
}

static inline Ray ar_pt_generate_ray(const ArPreparedCamera *pc, int px, int py, ArRng *rng)
{
    float jx = ar_rng_f32(rng);
    float jy = ar_rng_f32(rng);
    float ndc_x = 2.0f * ((float)px + jx) / (float)pc->width - 1.0f;
    float ndc_y = 1.0f - 2.0f * ((float)py + jy) / (float)pc->height;

    if (pc->orthographic) {
        float half_w = pc->ortho_half_h * pc->aspect;
        Vec3 origin = pc->position;
        origin = ar_vec3_add(origin, ar_vec3_scale(pc->right, ndc_x * half_w));
        origin = ar_vec3_add(origin, ar_vec3_scale(pc->up, ndc_y * pc->ortho_half_h));
        if (pc->aperture > 0.0f) {
            float r = sqrtf(ar_rng_f32(rng)) * pc->aperture;
            float th = AR_TWO_PI * ar_rng_f32(rng);
            origin = ar_vec3_add(origin, ar_vec3_scale(pc->right, r * cosf(th)));
            origin = ar_vec3_add(origin, ar_vec3_scale(pc->up, r * sinf(th)));
        }
        return ar_ray_make(origin, pc->forward);
    }

    Vec3 dir = ar_vec3_add(pc->forward,
                           ar_vec3_add(ar_vec3_scale(pc->right, ndc_x * pc->aspect * pc->tan_half_fov),
                                       ar_vec3_scale(pc->up, ndc_y * pc->tan_half_fov)));
    dir = ar_vec3_normalize(dir);

    if (pc->aperture > 0.0f) {
        float r = sqrtf(ar_rng_f32(rng)) * pc->aperture;
        float th = AR_TWO_PI * ar_rng_f32(rng);
        Vec3 lens_off = ar_vec3_add(ar_vec3_scale(pc->right, r * cosf(th)),
                                    ar_vec3_scale(pc->up, r * sinf(th)));
        Vec3 lens_pos = ar_vec3_add(pc->position, lens_off);
        float denom = ar_vec3_dot(dir, pc->forward);
        if (fabsf(denom) < 1e-5f) denom = 1e-5f;
        float fd = pc->focus_dist > 1e-4f ? pc->focus_dist : 1.0f;
        Vec3 focus_pt = ar_vec3_add(pc->position, ar_vec3_scale(dir, fd / denom));
        Vec3 new_dir = ar_vec3_normalize(ar_vec3_sub(focus_pt, lens_pos));
        return ar_ray_make(lens_pos, new_dir);
    }

    return ar_ray_make(pc->position, dir);
}

/* ---------------------------------------------------------------------- */
/* Path tracing core                                                      */
/* ---------------------------------------------------------------------- */

typedef struct {
    const ArBVH *bvh;
    const ArMaterial *materials;
    size_t material_count;
    const ArLight *lights;
    size_t light_count;
    ArEnvironment env;
    int max_bounces;
    float firefly_clamp;
} ArTraceContext;

typedef struct {
    Color3 albedo;
    Vec3 normal;
    float depth;
} ArAOVSample;

static inline Color3 ar_pt_trace(const ArTraceContext *ctx, Ray ray, ArRng *rng, ArAOVSample *aov)
{
    Color3 radiance = ar_color3_make(0.0f, 0.0f, 0.0f);
    Color3 throughput = ar_color3_make(1.0f, 1.0f, 1.0f);
    int in_medium = 0;
    Color3 inside_atten = ar_color3_make(1.0f, 1.0f, 1.0f);
    int captured = 0;
    float clamp_threshold = ctx->firefly_clamp;
    int max_bounces = ctx->max_bounces > 0 ? ctx->max_bounces : 1;

    if (aov) {
        aov->albedo = ar_color3_make(0.0f, 0.0f, 0.0f);
        aov->normal = ar_vec3_make(0.0f, 0.0f, 1.0f);
        aov->depth = 0.0f;
    }

    for (int bounce = 0; bounce < max_bounces; ++bounce) {
        ArHit hit;
        if (!ctx->bvh || !ar_bvh_intersect(ctx->bvh, ray, 1e-5f, 1e30f, &hit)) {
            Color3 env_c = ar_pt_c3_nonneg(ar_pt_env_radiance(&ctx->env, ray.dir));
            if (!captured && aov) {
                aov->albedo = ar_color3_clamp(env_c);
                aov->normal = ar_vec3_normalize(ar_vec3_neg(ray.dir));
                aov->depth = 0.0f;
                captured = 1;
            }
            radiance = ar_color3_add(radiance, ar_pt_c3_mul(throughput, env_c));
            break;
        }

        if (in_medium) {
            throughput = ar_pt_c3_mul(throughput,
                                      ar_pt_c3_pow(inside_atten, hit.t * AR_PT_ATTEN_SCALE));
        }

        Vec3 p = ar_vec3_add(ray.origin, ar_vec3_scale(ray.dir, hit.t));
        Vec3 geom_n = hit.normal;
        if (ar_vec3_length_sq(geom_n) < 1e-12f) geom_n = ar_vec3_make(0.0f, 1.0f, 0.0f);
        geom_n = ar_vec3_normalize(geom_n);

        float dn = ar_vec3_dot(geom_n, ray.dir);
        int front_face = dn < 0.0f;
        Vec3 ng = front_face ? geom_n : ar_vec3_neg(geom_n);
        Vec3 ns = ng;

        const ArMaterial *mat = NULL;
        if (ctx->material_count > 0 && ctx->materials) {
            int mi = hit.mat_id;
            if (mi < 0 || (size_t)mi >= ctx->material_count) mi = 0;
            mat = &ctx->materials[mi];
        }
        ArMaterial fallback_mat;
        if (!mat) {
            fallback_mat = ar_material_default();
            mat = &fallback_mat;
        }

        ArSurface surf = ar_pt_eval_material(mat, p, &ns, hit.uv);
        if (ar_vec3_length_sq(ns) < 1e-12f) ns = ng;
        ns = ar_vec3_normalize(ns);
        /* Keep the shading normal on the same side as the incident geometry side. */
        if (ar_vec3_dot(ns, ng) < 0.0f) ns = ar_vec3_neg(ns);

        if (!captured && aov) {
            aov->albedo = ar_color3_clamp(surf.albedo);
            aov->normal = ns;
            aov->depth = hit.t;
            captured = 1;
        }

        if (surf.emission.r > 0.0f || surf.emission.g > 0.0f || surf.emission.b > 0.0f) {
            radiance = ar_color3_add(radiance, ar_pt_c3_mul(throughput, surf.emission));
        }

        Vec3 wo = ar_vec3_neg(ray.dir);

        /* Next-Event Estimation over all analytic lights. */
        if (surf.transmission < 0.999f && ctx->light_count > 0 && ctx->lights) {
            for (size_t li = 0; li < ctx->light_count; ++li) {
                const ArLight *L = &ctx->lights[li];
                Vec3 lwi;
                float ldist = 0.0f;
                float lpdf = 1.0f;
                Color3 lli;
                if (!ar_pt_sample_light(L, p, rng, &lwi, &ldist, &lli, &lpdf)) continue;
                float NoL = ar_vec3_dot(ns, lwi);
                if (NoL <= 1e-5f) continue;
                Color3 f = ar_pt_eval_bsdf(&surf, wo, lwi, ns);
                if (ar_pt_c3_lum(f) <= 1e-9f) continue;
                if (ldist > 2e-3f) {
                    Ray sray = ar_ray_make(ar_vec3_add(p, ar_vec3_scale(ng, AR_PT_EPS)), lwi);
                    if (ar_bvh_occluded_range(ctx->bvh, sray, 1e-4f, ldist - 1e-3f)) continue;
                }
                Color3 contrib = ar_pt_c3_mul(throughput, ar_pt_c3_mul(f, lli));
                contrib = ar_color3_scale(contrib, NoL / fmaxf(lpdf, 1e-8f));
                contrib = ar_pt_c3_firefly(contrib, clamp_threshold);
                radiance = ar_color3_add(radiance, contrib);
            }
        }

        if (bounce + 1 >= max_bounces) break;

        ArBsdfSample sample = ar_pt_sample_bsdf(&surf, wo, ns, front_face, rng);
        if (ar_pt_c3_lum(sample.weight) <= 1e-9f) break;
        if (ar_vec3_length_sq(sample.wi) < 1e-12f) break;

        throughput = ar_pt_c3_mul(throughput, sample.weight);
        throughput = ar_pt_c3_nonneg(throughput);

        if (sample.entered) {
            in_medium = 1;
            inside_atten = surf.attenuation;
        } else if (sample.exited) {
            in_medium = 0;
            inside_atten = ar_color3_make(1.0f, 1.0f, 1.0f);
        }

        /* Russian roulette */
        if (bounce >= 1) {
            float q = ar_clampf(ar_pt_max_component(throughput), 0.05f, 0.95f);
            if (ar_rng_f32(rng) >= q) break;
            throughput = ar_color3_scale(throughput, 1.0f / q);
        }
        float tmax = ar_pt_max_component(throughput);
        if (!(tmax > 0.0f) || !isfinite(tmax)) break;
        if (tmax > 1e3f) throughput = ar_color3_scale(throughput, 1e3f / tmax);

        ray.origin = ar_vec3_add(p, ar_vec3_scale(sample.wi, AR_PT_EPS));
        ray.dir = ar_vec3_normalize(sample.wi);
    }

    radiance = ar_pt_c3_nonneg(radiance);
    return ar_pt_c3_firefly(radiance, clamp_threshold);
}

/* ---------------------------------------------------------------------- */
/* Buffers, render loop, denoise, tonemap                                 */
/* ---------------------------------------------------------------------- */

static inline int ar_render_buffers_init(ArRenderBuffers *b, int width, int height)
{
    if (!b || width <= 0 || height <= 0) return 0;
    memset(b, 0, sizeof(*b));
    b->width = width;
    b->height = height;
    size_t pixels = (size_t)width * (size_t)height;
    b->color = (float *)calloc(pixels * 3u, sizeof(float));
    b->albedo = (float *)calloc(pixels * 3u, sizeof(float));
    b->normal = (float *)calloc(pixels * 3u, sizeof(float));
    b->depth = (float *)calloc(pixels, sizeof(float));
    if (!b->color || !b->albedo || !b->normal || !b->depth) {
        free(b->color);
        free(b->albedo);
        free(b->normal);
        free(b->depth);
        memset(b, 0, sizeof(*b));
        return 0;
    }
    return 1;
}

static inline void ar_render_buffers_free(ArRenderBuffers *b)
{
    if (!b) return;
    free(b->color);
    free(b->albedo);
    free(b->normal);
    free(b->depth);
    memset(b, 0, sizeof(*b));
}

static inline void ar_pathtracer_render(const ArBVH *bvh,
                                        const ArMaterial *materials, size_t material_count,
                                        const ArLight *lights, size_t light_count,
                                        const ArEnvironment *env,
                                        const ArCamera *camera,
                                        const ArRenderOptions *options,
                                        ArRenderBuffers *out)
{
    if (!env || !camera || !options || !out || !out->color) return;
    int width = options->width;
    int height = options->height;
    if (width <= 0 || height <= 0) return;
    if (out->width != width || out->height != height) return;
    int spp = options->spp > 0 ? options->spp : 1;
    int bounces = options->bounces > 0 ? options->bounces : 1;

    ArTraceContext ctx;
    ctx.bvh = bvh;
    ctx.materials = materials;
    ctx.material_count = material_count;
    ctx.lights = lights;
    ctx.light_count = light_count;
    ctx.env = *env;
    ctx.max_bounces = bounces;
    ctx.firefly_clamp = options->firefly_clamp > 0.0f ? options->firefly_clamp : 6.0f;

    ArPreparedCamera pc;
    ar_pt_prepare_camera(camera, width, height, &pc);

#ifdef _OPENMP
#pragma omp parallel for schedule(dynamic, 4)
#endif
    for (int y = 0; y < height; ++y) {
        for (int x = 0; x < width; ++x) {
            uint64_t seed = (uint64_t)options->seed;
            seed ^= (uint64_t)(x + 1) * 0x9e3779b97f4a7c15ULL;
            seed ^= (uint64_t)(y + 1) * 0xbf58476d1ce4e5b9ULL;
            ArRng rng = ar_rng_seed(seed);

            Color3 sum = ar_color3_make(0.0f, 0.0f, 0.0f);
            Color3 albedo_sum = ar_color3_make(0.0f, 0.0f, 0.0f);
            Vec3 normal_sum = ar_vec3_make(0.0f, 0.0f, 0.0f);
            float depth_sum = 0.0f;

            for (int s = 0; s < spp; ++s) {
                Ray ray = ar_pt_generate_ray(&pc, x, y, &rng);
                ArAOVSample aov;
                Color3 L = ar_pt_trace(&ctx, ray, &rng, &aov);
                L = ar_pt_c3_firefly(L, ctx.firefly_clamp);
                sum = ar_color3_add(sum, L);
                albedo_sum = ar_color3_add(albedo_sum, aov.albedo);
                normal_sum = ar_vec3_add(normal_sum, aov.normal);
                depth_sum += aov.depth;
            }

            float inv_spp = 1.0f / (float)spp;
            size_t idx = (size_t)y * (size_t)width + (size_t)x;
            out->color[idx * 3u + 0u] = sum.r * inv_spp;
            out->color[idx * 3u + 1u] = sum.g * inv_spp;
            out->color[idx * 3u + 2u] = sum.b * inv_spp;

            out->albedo[idx * 3u + 0u] = albedo_sum.r * inv_spp;
            out->albedo[idx * 3u + 1u] = albedo_sum.g * inv_spp;
            out->albedo[idx * 3u + 2u] = albedo_sum.b * inv_spp;

            Vec3 nrm = normal_sum;
            if (ar_vec3_length_sq(nrm) > 1e-12f) {
                nrm = ar_vec3_normalize(nrm);
            } else {
                nrm = ar_vec3_make(0.0f, 0.0f, 1.0f);
            }
            out->normal[idx * 3u + 0u] = nrm.x;
            out->normal[idx * 3u + 1u] = nrm.y;
            out->normal[idx * 3u + 2u] = nrm.z;

            out->depth[idx] = depth_sum * inv_spp;
        }
    }
}

static inline int ar_pathtracer_denoise_buffers(ArRenderBuffers *b, const ar_denoise_params *params)
{
    if (!b || !b->color || !b->albedo || !b->normal || !b->depth) return 0;
    if (b->width <= 0 || b->height <= 0) return 0;
    size_t n = (size_t)b->width * (size_t)b->height * 3u;
    float *out = (float *)malloc(n * sizeof(float));
    float *scratch = (float *)malloc(n * sizeof(float));
    if (!out || !scratch) {
        free(out);
        free(scratch);
        return 0;
    }
    ar_denoise_params dp = params ? *params : ar_denoise_params_default();
    ar_denoise_atrous(b->color, b->albedo, b->normal, b->depth,
                      b->width, b->height, out, scratch, &dp);
    memcpy(b->color, out, n * sizeof(float));
    free(out);
    free(scratch);
    return 1;
}

static inline void ar_pathtracer_tonemap_rgb24(const float *hdr, int width, int height,
                                               float exposure, unsigned char *rgb24)
{
    if (!hdr || !rgb24 || width <= 0 || height <= 0) return;
    size_t pixels = (size_t)width * (size_t)height;
    for (size_t i = 0; i < pixels; ++i) {
        ar_vec3 v;
        v.x = hdr[i * 3u + 0u];
        v.y = hdr[i * 3u + 1u];
        v.z = hdr[i * 3u + 2u];
        ar_vec3 t = ar_tonemap_pixel(v, exposure, 0.0f);
        rgb24[i * 3u + 0u] = ar_linear_to_srgb_byte(t.x);
        rgb24[i * 3u + 1u] = ar_linear_to_srgb_byte(t.y);
        rgb24[i * 3u + 2u] = ar_linear_to_srgb_byte(t.z);
    }
}

static inline int ar_pathtracer_render_frame(const ArBVH *bvh,
                                             const ArMaterial *materials, size_t material_count,
                                             const ArLight *lights, size_t light_count,
                                             const ArEnvironment *env,
                                             const ArCamera *camera,
                                             const ArRenderOptions *options,
                                             unsigned char *out_rgb24)
{
    if (!env || !camera || !options || !out_rgb24) return 0;
    ArRenderBuffers buf;
    if (!ar_render_buffers_init(&buf, options->width, options->height)) return 0;
    ar_pathtracer_render(bvh, materials, material_count, lights, light_count,
                         env, camera, options, &buf);
    if (options->denoise) {
        (void)ar_pathtracer_denoise_buffers(&buf, NULL);
    }
    ar_pathtracer_tonemap_rgb24(buf.color, options->width, options->height,
                                options->exposure, out_rgb24);
    ar_render_buffers_free(&buf);
    return 1;
}

#endif /* ANIMERATTLE_AR_PATHTRACER_H */
