#ifndef AR_DENOISER_H
#define AR_DENOISER_H

#include <math.h>
#include <stddef.h>
#include <string.h>

typedef struct ar_denoise_params {
    float phi_color;
    float phi_normal;
    float phi_position;
    float phi_albedo;
} ar_denoise_params;

static inline ar_denoise_params ar_denoise_params_default(void) {
    ar_denoise_params p;
    p.phi_color = 0.5f;
    p.phi_normal = 0.1f;
    p.phi_position = 0.02f;
    p.phi_albedo = 0.2f;
    return p;
}

static inline float ar_denoise_abs_color_diff(const float *a, const float *b) {
    return (fabsf(a[0] - b[0]) + fabsf(a[1] - b[1]) + fabsf(a[2] - b[2])) * (1.0f / 3.0f);
}

static inline void ar_denoise_atrous_pass(const float *src, float *dst,
                                          const float *albedo, const float *normal,
                                          const float *depth, int width, int height,
                                          int step, const ar_denoise_params *params) {
    static const float kernel[5] = {
        1.0f / 16.0f, 4.0f / 16.0f, 6.0f / 16.0f, 4.0f / 16.0f, 1.0f / 16.0f
    };
    const float inv_phi_c = 1.0f / fmaxf(params->phi_color, 1e-6f);
    const float inv_phi_n = 1.0f / fmaxf(params->phi_normal, 1e-6f);
    const float inv_phi_p = 1.0f / fmaxf(params->phi_position, 1e-6f);
    const float inv_phi_a = 1.0f / fmaxf(params->phi_albedo, 1e-6f);

#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
    for (int y = 0; y < height; ++y) {
        for (int x = 0; x < width; ++x) {
            size_t idx = (size_t)y * (size_t)width + (size_t)x;
            const float *cp = src + idx * 3u;
            const float *ap = albedo + idx * 3u;
            const float *np = normal + idx * 3u;
            float dp = depth[idx];

            float sum0 = 0.0f;
            float sum1 = 0.0f;
            float sum2 = 0.0f;
            float wsum = 0.0f;

            for (int ky = -2; ky <= 2; ++ky) {
                for (int kx = -2; kx <= 2; ++kx) {
                    int qx = x + kx * step;
                    int qy = y + ky * step;
                    if (qx < 0) qx = 0;
                    else if (qx >= width) qx = width - 1;
                    if (qy < 0) qy = 0;
                    else if (qy >= height) qy = height - 1;

                    size_t qidx = (size_t)qy * (size_t)width + (size_t)qx;
                    const float *cq = src + qidx * 3u;
                    const float *aq = albedo + qidx * 3u;
                    const float *nq = normal + qidx * 3u;
                    float dq = depth[qidx];

                    float dc = ar_denoise_abs_color_diff(cp, cq);
                    float da = ar_denoise_abs_color_diff(ap, aq);
                    float nd = np[0] * nq[0] + np[1] * nq[1] + np[2] * nq[2];
                    if (nd > 1.0f) nd = 1.0f;
                    else if (nd < -1.0f) nd = -1.0f;
                    float dd = fabsf(dp - dq);
                    float dscale = fmaxf(fabsf(dp), 1e-4f);
                    float rel_d = dd / dscale;

                    float w = kernel[kx + 2] * kernel[ky + 2];
                    w *= expf(-dc * inv_phi_c);
                    w *= expf(-(1.0f - nd) * inv_phi_n);
                    w *= expf(-rel_d * inv_phi_p);
                    w *= expf(-da * inv_phi_a);

                    if (w > 0.0f) {
                        sum0 += w * cq[0];
                        sum1 += w * cq[1];
                        sum2 += w * cq[2];
                        wsum += w;
                    }
                }
            }

            float *dstp = dst + idx * 3u;
            if (wsum > 1e-8f) {
                float inv_w = 1.0f / wsum;
                dstp[0] = sum0 * inv_w;
                dstp[1] = sum1 * inv_w;
                dstp[2] = sum2 * inv_w;
            } else {
                dstp[0] = cp[0];
                dstp[1] = cp[1];
                dstp[2] = cp[2];
            }
        }
    }
}

/* 5-pass A-Trous denoise with step sizes 1, 2, 4, 8, 16.
 * out and scratch must each hold width*height*3 floats and must not alias.
 * albedo/normal are width*height*3, depth is width*height.
 * The guide buffers must stay immutable during the call. */
static inline void ar_denoise_atrous(const float *color, const float *albedo,
                                     const float *normal, const float *depth,
                                     int width, int height,
                                     float *out, float *scratch,
                                     const ar_denoise_params *params) {
    if (width <= 0 || height <= 0) return;
    if (!color || !albedo || !normal || !depth || !out || !scratch) return;

    size_t n = (size_t)width * (size_t)height * 3u;
    if (out != color) memcpy(out, color, n * sizeof(float));

    ar_denoise_params p = params ? *params : ar_denoise_params_default();
    const int steps[5] = {1, 2, 4, 8, 16};

    for (int pass = 0; pass < 5; ++pass) {
        const float *src = (pass % 2 == 0) ? out : scratch;
        float *dst = (pass % 2 == 0) ? scratch : out;
        ar_denoise_atrous_pass(src, dst, albedo, normal, depth,
                               width, height, steps[pass], &p);
    }

    memcpy(out, scratch, n * sizeof(float));
}

#endif /* AR_DENOISER_H */
