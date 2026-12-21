#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "ar_textures.h"
#include "ar_denoiser.h"
#include "ar_tonemap.h"
#include "ar_json.h"

static int g_checks = 0;
static int g_failures = 0;

#define CHECK(cond, msg) do { \
    g_checks++; \
    if (!(cond)) { \
        g_failures++; \
        printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, (msg)); \
    } \
} while (0)

static int nearf(float a, float b, float eps) {
    return fabsf(a - b) <= eps;
}

static int finite_vec3(ar_vec3 v) {
    return isfinite(v.x) && isfinite(v.y) && isfinite(v.z);
}

/* ---------------- Textures ---------------- */

static float bump_height(ar_vec3 p, void *user) {
    float freq = *(const float *)user;
    return sinf(p.x * freq) + 0.5f * cosf(p.y * freq) + 0.25f * sinf(p.z * freq);
}

static void test_textures(void) {
    int all_ok = 1;
    int range_ok = 1;
    int checker_ok = 1;
    unsigned int seed = 1337u;

    for (int iz = 0; iz < 6; ++iz) {
        for (int iy = 0; iy < 6; ++iy) {
            for (int ix = 0; ix < 6; ++ix) {
                ar_vec3 p;
                p.x = -2.3f + (float)ix * 0.91f;
                p.y = 1.7f + (float)iy * 0.73f;
                p.z = -0.9f + (float)iz * 1.13f;

                float vn = ar_tex_value_noise3(p, seed);
                float gn = ar_tex_gradient_noise3(p, seed + 7u);
                float fb = ar_tex_fbm3(p, 5, 2.0f, 0.5f, seed + 11u);
                float mb = ar_tex_marble(p, 5, seed + 19u);
                float wd = ar_tex_wood(p, 5, seed + 23u);
                float ck = ar_tex_checker(p);
                float br = ar_tex_brushed_metal_roughness(p, seed + 29u);

                if (!isfinite(vn) || !isfinite(gn) || !isfinite(fb) ||
                    !isfinite(mb) || !isfinite(wd) || !isfinite(ck) || !isfinite(br)) {
                    all_ok = 0;
                }
                if (vn < -1.0f || vn > 1.0f || gn < -1.0f || gn > 1.0f ||
                    fb < -1.0f || fb > 1.0f || mb < 0.0f || mb > 1.0f ||
                    wd < 0.0f || wd > 1.0f || br < 0.0f || br > 1.0f) {
                    range_ok = 0;
                }
                if (ck != 0.0f && ck != 1.0f) checker_ok = 0;
            }
        }
    }
    CHECK(all_ok, "procedural textures produce finite values");
    CHECK(range_ok, "procedural textures stay in bounded ranges");
    CHECK(checker_ok, "checkerboard outputs only 0 or 1");

    CHECK(ar_tex_checker((ar_vec3){0.5f, 0.5f, 0.5f}) == 0.0f, "checker cell (0,0,0) is 0");
    CHECK(ar_tex_checker((ar_vec3){1.5f, 0.5f, 0.5f}) == 1.0f, "checker cell (1,0,0) is 1");
    CHECK(ar_tex_checker((ar_vec3){-0.5f, 0.5f, 0.5f}) == 1.0f, "checker negative cell parity");

    float freq = 3.0f;
    ar_vec3 p0 = {0.37f, -0.52f, 0.81f};
    ar_vec3 n0 = {0.0f, 0.0f, 1.0f};
    ar_vec3 bumped = ar_tex_bump_normal(p0, n0, bump_height, &freq, 1e-3f, 0.35f);
    float len = sqrtf(bumped.x * bumped.x + bumped.y * bumped.y + bumped.z * bumped.z);
    CHECK(finite_vec3(bumped), "bump normal is finite");
    CHECK(nearf(len, 1.0f, 1e-4f), "bump normal is unit length");
    CHECK(!(nearf(bumped.x, n0.x, 1e-5f) && nearf(bumped.y, n0.y, 1e-5f) &&
            nearf(bumped.z, n0.z, 1e-5f)),
          "bump normal perturbs the base normal");

    ar_vec3 n_tilted = {0.3f, -0.4f, 0.8f};
    ar_vec3 bumped2 = ar_tex_bump_normal(p0, n_tilted, bump_height, &freq, 1e-3f, 0.8f);
    float len2 = sqrtf(bumped2.x * bumped2.x + bumped2.y * bumped2.y + bumped2.z * bumped2.z);
    CHECK(nearf(len2, 1.0f, 1e-4f), "bump normal stays unit length for tilted base normal");
}

/* ---------------- Denoiser ---------------- */

static unsigned int g_rng = 12345u;

static float rng_unit(void) {
    g_rng = g_rng * 1664525u + 1013904223u;
    return (float)(g_rng >> 8) * (1.0f / 16777216.0f);
}

static float rng_sym(void) {
    return rng_unit() * 2.0f - 1.0f;
}

static void region_mean_var(const float *buf, int W, int x0, int x1, int y0, int y1,
                            int channel, double *mean_out, double *var_out) {
    double sum = 0.0;
    size_t count = 0;
    for (int y = y0; y < y1; ++y) {
        for (int x = x0; x < x1; ++x) {
            sum += (double)buf[((size_t)y * (size_t)W + (size_t)x) * 3u + (size_t)channel];
            count++;
        }
    }
    double mean = count ? sum / (double)count : 0.0;
    double ss = 0.0;
    for (int y = y0; y < y1; ++y) {
        for (int x = x0; x < x1; ++x) {
            double d = (double)buf[((size_t)y * (size_t)W + (size_t)x) * 3u + (size_t)channel] - mean;
            ss += d * d;
        }
    }
    if (mean_out) *mean_out = mean;
    if (var_out) *var_out = count ? ss / (double)count : 0.0;
}

static void test_denoiser_flat(void) {
    const int W = 64;
    const int H = 64;
    size_t npix = (size_t)W * (size_t)H;

    float *color = (float *)malloc(npix * 3u * sizeof(float));
    float *albedo = (float *)malloc(npix * 3u * sizeof(float));
    float *normal = (float *)malloc(npix * 3u * sizeof(float));
    float *depth = (float *)malloc(npix * sizeof(float));
    float *out = (float *)malloc(npix * 3u * sizeof(float));
    float *scratch = (float *)malloc(npix * 3u * sizeof(float));
    CHECK(color && albedo && normal && depth && out && scratch, "denoiser buffers allocated");
    if (!color || !albedo || !normal || !depth || !out || !scratch) {
        free(color); free(albedo); free(normal); free(depth); free(out); free(scratch);
        return;
    }

    const float base[3] = {0.5f, 0.35f, 0.2f};
    const float noise_amp = 0.2f;
    g_rng = 2463534242u;
    for (size_t i = 0; i < npix; ++i) {
        for (int c = 0; c < 3; ++c) {
            color[i * 3u + (size_t)c] = base[c] + noise_amp * rng_sym();
            albedo[i * 3u + (size_t)c] = base[c];
        }
        normal[i * 3u + 0u] = 0.0f;
        normal[i * 3u + 1u] = 0.0f;
        normal[i * 3u + 2u] = 1.0f;
        depth[i] = 1.0f;
    }

    double var_in = 0.0;
    double mean_in[3];
    for (int c = 0; c < 3; ++c) {
        double v = 0.0;
        region_mean_var(color, W, 8, 56, 8, 56, c, &mean_in[c], &v);
        var_in += v;
    }

    ar_denoise_params params = ar_denoise_params_default();
    params.phi_color = 0.75f;
    params.phi_normal = 0.1f;
    params.phi_position = 0.02f;
    params.phi_albedo = 0.1f;
    ar_denoise_atrous(color, albedo, normal, depth, W, H, out, scratch, &params);

    double var_out = 0.0;
    double mean_out[3];
    for (int c = 0; c < 3; ++c) {
        double v = 0.0;
        region_mean_var(out, W, 8, 56, 8, 56, c, &mean_out[c], &v);
        var_out += v;
    }

    int means_ok = 1;
    for (int c = 0; c < 3; ++c) {
        if (fabs(mean_out[c] - base[c]) > 0.05) means_ok = 0;
    }

    printf("  [denoiser flat] variance in=%.6f out=%.6f ratio=%.2fx\n",
           var_in, var_out, var_out > 0.0 ? var_in / var_out : 999.0);
    CHECK(var_in > 0.0, "input noise has nonzero variance");
    CHECK(var_out * 5.0 < var_in, "5-pass A-Trous reduces noise variance by >5x");
    CHECK(means_ok, "denoiser preserves flat-region mean color");

    free(color); free(albedo); free(normal); free(depth); free(out); free(scratch);
}

static void test_denoiser_edge(void) {
    const int W = 64;
    const int H = 64;
    size_t npix = (size_t)W * (size_t)H;

    float *color = (float *)malloc(npix * 3u * sizeof(float));
    float *albedo = (float *)malloc(npix * 3u * sizeof(float));
    float *normal = (float *)malloc(npix * 3u * sizeof(float));
    float *depth = (float *)malloc(npix * sizeof(float));
    float *out = (float *)malloc(npix * 3u * sizeof(float));
    float *scratch = (float *)malloc(npix * 3u * sizeof(float));
    CHECK(color && albedo && normal && depth && out && scratch, "edge buffers allocated");
    if (!color || !albedo || !normal || !depth || !out || !scratch) {
        free(color); free(albedo); free(normal); free(depth); free(out); free(scratch);
        return;
    }

    const float left_base[3] = {0.85f, 0.10f, 0.10f};
    const float right_base[3] = {0.10f, 0.85f, 0.10f};
    const float noise_amp = 0.15f;
    g_rng = 987654321u;

    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            size_t i = (size_t)y * (size_t)W + (size_t)x;
            const float *b = (x < W / 2) ? left_base : right_base;
            for (int c = 0; c < 3; ++c) {
                color[i * 3u + (size_t)c] = b[c] + noise_amp * rng_sym();
                albedo[i * 3u + (size_t)c] = b[c];
            }
            if (x < W / 2) {
                normal[i * 3u + 0u] = 0.0f;
                normal[i * 3u + 1u] = 0.0f;
                normal[i * 3u + 2u] = 1.0f;
            } else {
                normal[i * 3u + 0u] = 1.0f;
                normal[i * 3u + 1u] = 0.0f;
                normal[i * 3u + 2u] = 0.0f;
            }
            depth[i] = 1.0f;
        }
    }

    double left_vin = 0.0;
    double right_vin = 0.0;
    for (int c = 0; c < 3; ++c) {
        double v = 0.0;
        region_mean_var(color, W, 8, 28, 8, 56, c, NULL, &v);
        left_vin += v;
        v = 0.0;
        region_mean_var(color, W, 36, 56, 8, 56, c, NULL, &v);
        right_vin += v;
    }

    ar_denoise_params params = ar_denoise_params_default();
    params.phi_color = 0.5f;
    params.phi_normal = 0.05f;
    params.phi_position = 0.02f;
    params.phi_albedo = 0.05f;
    ar_denoise_atrous(color, albedo, normal, depth, W, H, out, scratch, &params);

    double left_mean[3];
    double right_mean[3];
    double left_vout = 0.0;
    double right_vout = 0.0;
    for (int c = 0; c < 3; ++c) {
        double v = 0.0;
        region_mean_var(out, W, 8, 28, 8, 56, c, &left_mean[c], &v);
        left_vout += v;
        v = 0.0;
        region_mean_var(out, W, 36, 56, 8, 56, c, &right_mean[c], &v);
        right_vout += v;
    }

    printf("  [denoiser edge] left(R=%.3f,G=%.3f) right(R=%.3f,G=%.3f) "
           "varL %.5f->%.5f varR %.5f->%.5f\n",
           left_mean[0], left_mean[1], right_mean[0], right_mean[1],
           left_vin, left_vout, right_vin, right_vout);

    CHECK(left_mean[0] > 0.70 && left_mean[1] < 0.25, "left side keeps albedo/normal edge");
    CHECK(right_mean[1] > 0.70 && right_mean[0] < 0.25, "right side keeps albedo/normal edge");
    CHECK((left_mean[0] - right_mean[0]) > 0.55, "albedo edge contrast is preserved");
    CHECK(left_vout < left_vin * 0.5, "noise reduced on left side of edge");
    CHECK(right_vout < right_vin * 0.5, "noise reduced on right side of edge");

    free(color); free(albedo); free(normal); free(depth); free(out); free(scratch);
}

/* ---------------- Tone mapping ---------------- */

static long read_file_bytes(const char *path, unsigned char *buf, size_t cap) {
    FILE *f = fopen(path, "rb");
    if (!f) return -1;
    size_t n = fread(buf, 1, cap, f);
    fclose(f);
    return (long)n;
}

static void test_tonemap(void) {
    float prev = -1.0f;
    int monotonic = 1;
    int range_ok = 1;
    int finite_ok = 1;
    const int steps = 400;
    for (int i = 0; i <= steps; ++i) {
        float x = ((float)i / (float)steps) * 12.0f;
        ar_vec3 ldr = ar_tonemap_pixel((ar_vec3){x, x, x}, 1.0f, 0.0f);
        if (!finite_vec3(ldr)) finite_ok = 0;
        if (ldr.x < 0.0f || ldr.x > 1.0f ||
            ldr.y < 0.0f || ldr.y > 1.0f ||
            ldr.z < 0.0f || ldr.z > 1.0f) {
            range_ok = 0;
        }
        if (ldr.x + 1e-5f < prev) monotonic = 0;
        prev = ldr.x;
    }
    CHECK(finite_ok, "ACES output is finite");
    CHECK(range_ok, "ACES output stays in [0,1]");
    CHECK(monotonic, "ACES tone-map is monotonic over HDR gray ramp");

    ar_vec3 black = ar_tonemap_aces((ar_vec3){0.0f, 0.0f, 0.0f}, 1.0f);
    CHECK(nearf(black.x, 0.0f, 1e-6f) && nearf(black.y, 0.0f, 1e-6f) &&
          nearf(black.z, 0.0f, 1e-6f), "ACES maps black to black");

    ar_vec3 low = ar_tonemap_pixel((ar_vec3){0.5f, 0.5f, 0.5f}, 0.5f, 0.0f);
    ar_vec3 high = ar_tonemap_pixel((ar_vec3){0.5f, 0.5f, 0.5f}, 2.0f, 0.0f);
    CHECK(high.x > low.x, "exposure control increases output brightness");

    float clamped = ar_firefly_clamp(1000.0f, 4.0f);
    CHECK(isfinite(clamped) && clamped > 4.0f && clamped < 1000.0f,
          "firefly soft-clamp compresses extreme values");
    CHECK(nearf(ar_firefly_clamp(2.0f, 4.0f), 2.0f, 1e-6f),
          "firefly soft-clamp leaves values below threshold untouched");

    ar_vec3 firefly = ar_tonemap_pixel((ar_vec3){1e6f, 1e6f, 1e6f}, 1.0f, 8.0f);
    CHECK(finite_vec3(firefly) && firefly.x <= 1.0f && firefly.x >= 0.0f,
          "tonemap_pixel handles extreme HDR with firefly clamp");

    int srgb_ok = 1;
    int prev_byte = -1;
    for (int i = 0; i <= 255; ++i) {
        float linear = (float)i / 255.0f;
        unsigned char b = ar_linear_to_srgb_byte(linear);
        if ((int)b < prev_byte) srgb_ok = 0;
        prev_byte = (int)b;
    }
    CHECK(srgb_ok, "sRGB encoding is monotonic");
    CHECK(ar_linear_to_srgb_byte(0.0f) == 0, "sRGB black maps to byte 0");
    CHECK(ar_linear_to_srgb_byte(1.0f) == 255, "sRGB white maps to byte 255");
    CHECK(ar_linear_to_srgb_byte(-5.0f) == 0, "negative linear clamps to byte 0");
    CHECK(ar_linear_to_srgb_byte(50.0f) == 255, "overbright linear clamps to byte 255");

    float linear_img[3 * 3 * 3];
    unsigned char rgb24[3 * 3 * 3];
    for (int i = 0; i < 3 * 3 * 3; ++i) linear_img[i] = (float)(i % 4) * 0.25f;
    ar_linear_to_rgb24(linear_img, 3, 3, rgb24);
    int bytes_ok = 1;
    for (int i = 0; i < 3 * 3 * 3; ++i) {
        if (rgb24[i] != ar_linear_to_srgb_byte(linear_img[i])) bytes_ok = 0;
    }
    CHECK(bytes_ok, "ar_linear_to_rgb24 matches per-channel sRGB byte conversion");

    const char *ppm_path = "/tmp/ar_test_render_utils.ppm";
    const char *rgb_path = "/tmp/ar_test_render_utils.rgb";
    const unsigned char pattern[3 * 2 * 3] = {
        0, 1, 2, 3, 4, 5, 6, 7, 8,
        9, 10, 11, 12, 13, 14, 15, 16, 17
    };
    CHECK(ar_write_ppm(ppm_path, pattern, 3, 2) == 0, "PPM writer succeeds");
    CHECK(ar_write_rgb24(rgb_path, pattern, 3, 2) == 0, "RGB24 writer succeeds");

    unsigned char filebuf[256];
    long n = read_file_bytes(ppm_path, filebuf, sizeof(filebuf));
    const char *expected_header = "P6\n3 2\n255\n";
    size_t header_len = strlen(expected_header);
    CHECK(n == (long)(header_len + sizeof(pattern)), "PPM file has expected size");
    CHECK(n > (long)header_len && memcmp(filebuf, expected_header, header_len) == 0,
          "PPM header is correct");
    if (n == (long)(header_len + sizeof(pattern))) {
        CHECK(memcmp(filebuf + header_len, pattern, sizeof(pattern)) == 0,
              "PPM payload matches RGB data");
    }

    long nr = read_file_bytes(rgb_path, filebuf, sizeof(filebuf));
    CHECK(nr == (long)sizeof(pattern), "RGB24 file has expected size");
    if (nr == (long)sizeof(pattern)) {
        CHECK(memcmp(filebuf, pattern, sizeof(pattern)) == 0,
              "RGB24 payload matches input data");
    }

    CHECK(ar_write_ppm("/nonexistent_dir_ar_test/out.ppm", pattern, 3, 2) != 0,
          "PPM writer fails cleanly on bad path");
    CHECK(ar_write_rgb24("/nonexistent_dir_ar_test/out.rgb", pattern, 3, 2) != 0,
          "RGB24 writer fails cleanly on bad path");

    remove(ppm_path);
    remove(rgb_path);
}

/* ---------------- JSON ---------------- */

static void test_json(void) {
    const char *scene_json =
        "{\n"
        "  \"scene\": {\n"
        "    \"name\": \"Test \\\"Scene\\\"\",\n"
        "    \"duration\": 12.5,\n"
        "    \"fps\": 24,\n"
        "    \"active\": true,\n"
        "    \"disabled\": false,\n"
        "    \"missing\": null,\n"
        "    \"exposure\": -1.25e-1,\n"
        "    \"camera\": {\n"
        "      \"position\": [1.0, -2.5, 3e2],\n"
        "      \"fov\": 45.0\n"
        "    },\n"
        "    \"shots\": [\n"
        "      { \"id\": 0, \"label\": \"opening\", \"visible\": true, \"samples\": 64 },\n"
        "      { \"id\": 1, \"label\": \"climax \\u2605\", \"visible\": false, \"samples\": 128 }\n"
        "    ],\n"
        "    \"nested\": [[1, 2], [3, 4, 5], []]\n"
        "  }\n"
        "}\n";

    ar_json *root = ar_json_parse(scene_json);
    CHECK(root != NULL, "JSON parser parses nested scene JSON");
    if (!root) return;

    const ar_json *scene = ar_json_get(root, "scene");
    CHECK(scene != NULL && scene->type == AR_JSON_OBJECT, "scene object found");
    const ar_json *name = ar_json_get(scene, "name");
    CHECK(strcmp(ar_json_as_string(name, ""), "Test \"Scene\"") == 0,
          "escaped string parsed correctly");
    CHECK(nearf((float)ar_json_as_double(ar_json_get(scene, "duration"), 0.0), 12.5f, 1e-6f),
          "floating point duration parsed");
    CHECK(nearf((float)ar_json_as_double(ar_json_get(scene, "fps"), 0.0), 24.0f, 1e-6f),
          "integer fps parsed as number");
    CHECK(nearf((float)ar_json_as_double(ar_json_get(scene, "exposure"), 0.0), -0.125f, 1e-6f),
          "negative exponent number parsed");
    CHECK(ar_json_as_bool(ar_json_get(scene, "active"), 0) == 1, "true parsed as bool");
    CHECK(ar_json_as_bool(ar_json_get(scene, "disabled"), 1) == 0, "false parsed as bool");
    const ar_json *missing = ar_json_get(scene, "missing");
    CHECK(missing != NULL && missing->type == AR_JSON_NULL, "null parsed as null");

    const ar_json *camera = ar_json_get(scene, "camera");
    CHECK(camera != NULL, "camera object found");
    const ar_json *pos = ar_json_get(camera, "position");
    CHECK(ar_json_array_len(pos) == 3, "camera position array length");
    CHECK(nearf((float)ar_json_as_double(ar_json_array_get(pos, 0), 0.0), 1.0f, 1e-6f),
          "array element 0 parsed");
    CHECK(nearf((float)ar_json_as_double(ar_json_array_get(pos, 1), 0.0), -2.5f, 1e-6f),
          "array element 1 parsed");
    CHECK(nearf((float)ar_json_as_double(ar_json_array_get(pos, 2), 0.0), 300.0f, 1e-6f),
          "array element 2 parsed");
    CHECK(ar_json_array_get(pos, 3) == NULL, "out-of-range array access returns NULL");
    CHECK(nearf((float)ar_json_as_double(ar_json_get(camera, "fov"), 0.0), 45.0f, 1e-6f),
          "camera fov parsed");

    const ar_json *shots = ar_json_get(scene, "shots");
    CHECK(ar_json_array_len(shots) == 2, "shots array length");
    const ar_json *shot0 = ar_json_array_get(shots, 0);
    const ar_json *shot1 = ar_json_array_get(shots, 1);
    CHECK(shot0 != NULL && shot1 != NULL, "shot elements retrieved");
    if (shot0 && shot1) {
        CHECK(nearf((float)ar_json_as_double(ar_json_get(shot0, "id"), -1.0), 0.0f, 1e-6f),
              "shot 0 id");
        CHECK(strcmp(ar_json_as_string(ar_json_get(shot0, "label"), ""), "opening") == 0,
              "shot 0 label");
        CHECK(ar_json_as_bool(ar_json_get(shot0, "visible"), 0) == 1, "shot 0 visible");
        CHECK(nearf((float)ar_json_as_double(ar_json_get(shot0, "samples"), 0.0), 64.0f, 1e-6f),
              "shot 0 samples");
        CHECK(nearf((float)ar_json_as_double(ar_json_get(shot1, "id"), -1.0), 1.0f, 1e-6f),
              "shot 1 id");
        const char *label1 = ar_json_as_string(ar_json_get(shot1, "label"), "");
        CHECK(strcmp(label1, "climax \xE2\x98\x85") == 0,
              "unicode escape decoded to UTF-8 in shot 1 label");
        CHECK(ar_json_as_bool(ar_json_get(shot1, "visible"), 1) == 0, "shot 1 visible false");
        CHECK(nearf((float)ar_json_as_double(ar_json_get(shot1, "samples"), 0.0), 128.0f, 1e-6f),
              "shot 1 samples");
    }

    const ar_json *nested = ar_json_get(scene, "nested");
    CHECK(ar_json_array_len(nested) == 3, "nested arrays length");
    const ar_json *sub1 = ar_json_array_get(nested, 1);
    CHECK(ar_json_array_len(sub1) == 3, "nested sub-array length");
    CHECK(nearf((float)ar_json_as_double(ar_json_array_get(sub1, 2), 0.0), 5.0f, 1e-6f),
          "nested array value");
    CHECK(ar_json_array_len(ar_json_array_get(nested, 2)) == 0, "empty nested array length");

    CHECK(ar_json_get(root, "does_not_exist") == NULL, "missing key returns NULL");
    CHECK(ar_json_get(name, "bad") == NULL, "get on non-object returns NULL");
    CHECK(nearf((float)ar_json_as_double(name, -99.0), -99.0f, 1e-6f),
          "as_double fallback on wrong type");
    CHECK(strcmp(ar_json_as_string(ar_json_get(scene, "fps"), "fallback"), "fallback") == 0,
          "as_string fallback on wrong type");
    CHECK(ar_json_as_bool(ar_json_get(scene, "fps"), 1) == 1,
          "as_bool fallback on wrong type");
    CHECK(ar_json_array_len(scene) == 0, "array_len on non-array returns 0");

    ar_json_free(root);
    ar_json_free(NULL);

    const char *bad_inputs[] = {
        "{",
        "{\"a\":}",
        "[1,2,]",
        "{\"a\":1,}",
        "tru",
        "nulll",
        "{\"a\":1} extra",
        "\"unterminated",
        "\"bad \\q escape\"",
        "\"bad \\uXYZ1 escape\"",
        "01",
        "1.",
        "[1 2]",
        "",
        NULL
    };
    int bad_ok = 1;
    for (int i = 0; bad_inputs[i] != NULL; ++i) {
        ar_json *v = ar_json_parse(bad_inputs[i]);
        if (v != NULL) {
            bad_ok = 0;
            ar_json_free(v);
        }
    }
    CHECK(bad_ok, "malformed JSON inputs are rejected");
    CHECK(ar_json_parse(NULL) == NULL, "NULL input rejected");

    ar_json *empty_obj = ar_json_parse("{}");
    ar_json *empty_arr = ar_json_parse("[]");
    CHECK(empty_obj != NULL && ar_json_get(empty_obj, "x") == NULL, "empty object parses");
    CHECK(empty_arr != NULL && ar_json_array_len(empty_arr) == 0, "empty array parses");
    ar_json_free(empty_obj);
    ar_json_free(empty_arr);
}

int main(void) {
    printf("Running render utility tests...\n");
    test_textures();
    test_denoiser_flat();
    test_denoiser_edge();
    test_tonemap();
    test_json();
    printf("%d checks, %d failures\n", g_checks, g_failures);
    if (g_failures == 0) {
        printf("ALL TESTS PASSED\n");
        return 0;
    }
    printf("TESTS FAILED\n");
    return 1;
}
