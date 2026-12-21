#ifndef AR_TONEMAP_H
#define AR_TONEMAP_H

#include <math.h>
#include <stdio.h>

#ifndef AR_VEC3_DEFINED
#define AR_VEC3_DEFINED
typedef struct ar_vec3 {
    float x, y, z;
} ar_vec3;
#endif

static inline float ar_firefly_clamp(float x, float threshold) {
    if (threshold <= 0.0f || !(x > threshold)) return x;
    if (!isfinite(x)) return threshold * 5.0f;
    float d = x - threshold;
    return threshold + d / (1.0f + d / (4.0f * threshold));
}

static inline ar_vec3 ar_tonemap_expose(ar_vec3 hdr, float exposure) {
    ar_vec3 out;
    out.x = hdr.x * exposure;
    out.y = hdr.y * exposure;
    out.z = hdr.z * exposure;
    return out;
}

static inline ar_vec3 ar_tonemap_firefly(ar_vec3 c, float threshold) {
    if (threshold <= 0.0f) return c;
    ar_vec3 out;
    out.x = ar_firefly_clamp(c.x, threshold);
    out.y = ar_firefly_clamp(c.y, threshold);
    out.z = ar_firefly_clamp(c.z, threshold);
    return out;
}

static inline float ar_aces_rrt_odt_fit(float v) {
    float a = v * (v + 0.0245786f) - 0.000090537f;
    float b = v * (0.983729f * v + 0.4329510f) + 0.238081f;
    if (fabsf(b) < 1e-8f) return 0.0f;
    return a / b;
}

/* Fitted ACES RRT+ODT (Stephen Hill fit), input linear sRGB, output linear [0,1]. */
static inline ar_vec3 ar_aces_tonemap(ar_vec3 c) {
    if (!isfinite(c.x) || c.x < 0.0f) c.x = 0.0f;
    if (!isfinite(c.y) || c.y < 0.0f) c.y = 0.0f;
    if (!isfinite(c.z) || c.z < 0.0f) c.z = 0.0f;

    float r = 0.59719f * c.x + 0.35458f * c.y + 0.04823f * c.z;
    float g = 0.07600f * c.x + 0.90834f * c.y + 0.01566f * c.z;
    float b = 0.02840f * c.x + 0.13383f * c.y + 0.83777f * c.z;

    r = ar_aces_rrt_odt_fit(r);
    g = ar_aces_rrt_odt_fit(g);
    b = ar_aces_rrt_odt_fit(b);

    float orr =  1.60475f * r - 0.53108f * g - 0.07367f * b;
    float og  = -0.10208f * r + 1.10813f * g - 0.00605f * b;
    float ob  = -0.00327f * r - 0.07276f * g + 1.07602f * b;

    ar_vec3 out;
    out.x = orr < 0.0f ? 0.0f : (orr > 1.0f ? 1.0f : orr);
    out.y = og  < 0.0f ? 0.0f : (og  > 1.0f ? 1.0f : og);
    out.z = ob  < 0.0f ? 0.0f : (ob  > 1.0f ? 1.0f : ob);
    return out;
}

static inline ar_vec3 ar_tonemap_aces(ar_vec3 hdr, float exposure) {
    ar_vec3 c = ar_tonemap_expose(hdr, exposure);
    return ar_aces_tonemap(c);
}

static inline ar_vec3 ar_tonemap_pixel(ar_vec3 hdr, float exposure, float firefly_threshold) {
    ar_vec3 c = ar_tonemap_expose(hdr, exposure);
    if (firefly_threshold > 0.0f) c = ar_tonemap_firefly(c, firefly_threshold);
    return ar_aces_tonemap(c);
}

static inline float ar_srgb_encode_channel(float linear) {
    if (!(linear > 0.0f)) return 0.0f;
    if (linear >= 1.0f) return 1.0f;
    if (linear <= 0.0031308f) return 12.92f * linear;
    return 1.055f * powf(linear, 1.0f / 2.4f) - 0.055f;
}

static inline float ar_srgb_decode_channel(float srgb) {
    if (!(srgb > 0.0f)) return 0.0f;
    if (srgb >= 1.0f) return 1.0f;
    if (srgb <= 0.04045f) return srgb / 12.92f;
    return powf((srgb + 0.055f) / 1.055f, 2.4f);
}

static inline unsigned char ar_linear_to_srgb_byte(float linear) {
    float s = ar_srgb_encode_channel(linear);
    int b = (int)floorf(s * 255.0f + 0.5f);
    if (b < 0) b = 0;
    else if (b > 255) b = 255;
    return (unsigned char)b;
}

/* Convert linear RGB float[width*height*3] to sRGB-encoded RGB24 bytes. */
static inline void ar_linear_to_rgb24(const float *linear_rgb, int width, int height,
                                      unsigned char *out) {
    if (!linear_rgb || !out || width <= 0 || height <= 0) return;
    size_t count = (size_t)width * (size_t)height * 3u;
    for (size_t i = 0; i < count; ++i) {
        out[i] = ar_linear_to_srgb_byte(linear_rgb[i]);
    }
}

static inline int ar_write_rgb24(const char *path, const unsigned char *rgb,
                                 int width, int height) {
    if (!path || !rgb || width <= 0 || height <= 0) return -1;
    FILE *f = fopen(path, "wb");
    if (!f) return -1;
    size_t n = (size_t)width * (size_t)height * 3u;
    size_t wrote = fwrite(rgb, 1, n, f);
    int rc = (wrote == n) ? 0 : -1;
    if (fclose(f) != 0) rc = -1;
    return rc;
}

static inline int ar_write_ppm(const char *path, const unsigned char *rgb,
                               int width, int height) {
    if (!path || !rgb || width <= 0 || height <= 0) return -1;
    FILE *f = fopen(path, "wb");
    if (!f) return -1;
    int rc = 0;
    if (fprintf(f, "P6\n%d %d\n255\n", width, height) < 0) rc = -1;
    size_t n = (size_t)width * (size_t)height * 3u;
    if (rc == 0) {
        size_t wrote = fwrite(rgb, 1, n, f);
        if (wrote != n) rc = -1;
    }
    if (fclose(f) != 0) rc = -1;
    return rc;
}

#endif /* AR_TONEMAP_H */
