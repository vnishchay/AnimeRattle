#include "ar_pathtracer.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

static int g_checks = 0;
static int g_failures = 0;

#define CHECK(cond, msg)                                                       \
    do {                                                                       \
        g_checks++;                                                            \
        if (!(cond)) {                                                         \
            printf("  FAIL: %s (%s:%d)\n", msg, __FILE__, __LINE__);           \
            g_failures++;                                                      \
        }                                                                      \
    } while (0)

static void append_mesh(Mesh *dst, Mesh src, Mat4 xf, int mat_id)
{
    ar_mesh_transform(&src, xf);
    for (size_t i = 0; i < src.count; ++i) {
        src.tris[i].mat_id = mat_id;
        (void)ar_mesh_push_triangle(dst, &src.tris[i]);
    }
    ar_mesh_free(&src);
}

static float luma_of(const float *color, size_t pixel)
{
    return 0.2126f * color[pixel * 3u + 0u] +
           0.7152f * color[pixel * 3u + 1u] +
           0.0722f * color[pixel * 3u + 2u];
}

static int count_non_finite(const float *buf, size_t count)
{
    int bad = 0;
    for (size_t i = 0; i < count; ++i) {
        if (!isfinite(buf[i])) bad++;
    }
    return bad;
}

/* ---------------------------------------------------------------------- */

static void test_basic_scene_and_aovs(void)
{
    printf("test_basic_scene_and_aovs\n");

    Mesh scene_mesh;
    ar_mesh_init(&scene_mesh);

    append_mesh(&scene_mesh, ar_geo_box(10.0f, 0.2f, 10.0f),
                ar_mat4_translate(0.0f, -0.1f, 0.0f), 0);
    append_mesh(&scene_mesh, ar_geo_sphere(0.5f, 32, 24),
                ar_mat4_translate(0.0f, 0.5f, 0.0f), 1);

    ArMaterial mats[2];
    mats[0] = ar_material_default();
    mats[0].color = ar_color3_make(0.80f, 0.80f, 0.75f);
    mats[0].roughness = 0.7f;

    mats[1] = ar_material_default();
    mats[1].color = ar_color3_make(0.86f, 0.24f, 0.12f);
    mats[1].roughness = 0.4f;
    mats[1].metalness = 0.15f;

    ArLight light = ar_light_default();
    light.type = AR_LIGHT_RECT_AREA;
    light.position = ar_vec3_make(-1.5f, 3.0f, 2.0f);
    light.target = ar_vec3_make(0.0f, 0.5f, 0.0f);
    light.color = ar_color3_make(1.0f, 0.92f, 0.80f);
    light.intensity = 30.0f;
    light.width = 1.6f;
    light.height = 1.2f;
    light.radius = 0.1f;
    ar_light_prepare(&light);

    ArEnvironment env = ar_environment_default();

    ArCamera cam = ar_camera_default();
    cam.position = ar_vec3_make(0.0f, 1.6f, 4.5f);
    cam.target = ar_vec3_make(0.0f, 0.5f, 0.0f);
    cam.fov_deg = 42.0f;
    cam.aperture = 0.04f;
    cam.focus_dist = 4.6f;

    ArBVH bvh = ar_bvh_build(scene_mesh.tris, scene_mesh.count);
    CHECK(bvh.root >= 0, "basic scene BVH builds");

    ArRenderOptions opt = ar_render_options_default();
    opt.width = 80;
    opt.height = 56;
    opt.spp = 8;
    opt.bounces = 4;
    opt.denoise = 0;

    ArRenderBuffers buf;
    CHECK(ar_render_buffers_init(&buf, opt.width, opt.height) != 0, "buffers allocate");
    ar_pathtracer_render(&bvh, mats, 2, &light, 1, &env, &cam, &opt, &buf);

    size_t pixels = (size_t)opt.width * (size_t)opt.height;
    size_t n3 = pixels * 3u;
    CHECK(count_non_finite(buf.color, n3) == 0, "color buffer finite");
    CHECK(count_non_finite(buf.albedo, n3) == 0, "albedo AOV finite");
    CHECK(count_non_finite(buf.normal, n3) == 0, "normal AOV finite");
    CHECK(count_non_finite(buf.depth, pixels) == 0, "depth AOV finite");

    double sum_luma = 0.0;
    int nonblack = 0;
    for (size_t i = 0; i < pixels; ++i) {
        float l = luma_of(buf.color, i);
        sum_luma += l;
        if (l > 1e-4f) nonblack++;
    }
    double mean_luma = sum_luma / (double)pixels;
    printf("  mean luma = %.4f, nonblack = %d/%zu\n", mean_luma, nonblack, pixels);
    CHECK(mean_luma > 0.01, "rendered image is not black");
    CHECK(nonblack > (int)(pixels / 20), "a meaningful fraction of pixels is lit");

    int albedo_sane = 1;
    int reddish = 0;
    int normal_unit = 1;
    float min_ny = 1e9f, max_ny = -1e9f;
    float min_depth = 1e9f, max_depth = -1e9f;
    for (size_t i = 0; i < pixels; ++i) {
        float ar = buf.albedo[i * 3u + 0u];
        float ag = buf.albedo[i * 3u + 1u];
        float ab = buf.albedo[i * 3u + 2u];
        if (ar < -1e-4f || ar > 1.05f || ag < -1e-4f || ag > 1.05f ||
            ab < -1e-4f || ab > 1.05f) {
            albedo_sane = 0;
        }
        if (ar > 0.6f && ag < 0.35f && ab < 0.3f) reddish++;
        float nx = buf.normal[i * 3u + 0u];
        float ny = buf.normal[i * 3u + 1u];
        float nz = buf.normal[i * 3u + 2u];
        float nl = sqrtf(nx * nx + ny * ny + nz * nz);
        if (fabsf(nl - 1.0f) > 0.05f) normal_unit = 0;
        if (ny < min_ny) min_ny = ny;
        if (ny > max_ny) max_ny = ny;
        float d = buf.depth[i];
        if (d < min_depth) min_depth = d;
        if (d > max_depth) max_depth = d;
    }
    CHECK(albedo_sane, "albedo AOV stays in [0,1]");
    CHECK(reddish > 10, "albedo AOV captures colored sphere albedo");
    CHECK(normal_unit, "normal AOV vectors are unit length");
    CHECK(max_ny - min_ny > 0.3f, "normal AOV varies across surfaces");
    CHECK(max_depth - min_depth > 0.3f, "depth AOV varies across scene");
    CHECK(min_depth >= 0.0f, "depth AOV non-negative");

    /* Full pipeline: denoise + ACES + sRGB */
    opt.denoise = 1;
    unsigned char *rgb = (unsigned char *)malloc(pixels * 3u);
    CHECK(rgb != NULL, "rgb buffer allocated");
    if (rgb) {
        CHECK(ar_pathtracer_render_frame(&bvh, mats, 2, &light, 1, &env, &cam, &opt, rgb) != 0,
              "render_frame succeeds");
        long rgb_sum = 0;
        for (size_t i = 0; i < pixels * 3u; ++i) rgb_sum += rgb[i];
        CHECK(rgb_sum > 0, "render_frame output is non-black");
        free(rgb);
    }

    ar_render_buffers_free(&buf);
    ar_bvh_free(&bvh);
    ar_mesh_free(&scene_mesh);
}

/* ---------------------------------------------------------------------- */

static void render_glass_case(const ArMaterial *sphere_mat, int width, int height,
                              ArRenderBuffers *out)
{
    Mesh scene_mesh;
    ar_mesh_init(&scene_mesh);

    /* Bright emissive backdrop */
    append_mesh(&scene_mesh, ar_geo_box(6.0f, 6.0f, 0.2f),
                ar_mat4_translate(0.0f, 0.0f, -1.5f), 0);
    append_mesh(&scene_mesh, ar_geo_sphere(0.7f, 40, 28),
                ar_mat4_translate(0.0f, 0.0f, 0.0f), 1);

    ArMaterial mats[2];
    mats[0] = ar_material_default();
    mats[0].color = ar_color3_make(1.0f, 1.0f, 1.0f);
    mats[0].emissive = ar_color3_make(1.0f, 1.0f, 1.0f);
    mats[0].roughness = 0.9f;
    mats[1] = *sphere_mat;

    ArEnvironment env;
    env.sky_top = ar_color3_make(0.0f, 0.0f, 0.0f);
    env.sky_bottom = ar_color3_make(0.0f, 0.0f, 0.0f);

    ArCamera cam = ar_camera_default();
    cam.position = ar_vec3_make(0.0f, 0.0f, 5.0f);
    cam.target = ar_vec3_make(0.0f, 0.0f, 0.0f);
    cam.fov_deg = 40.0f;
    cam.aperture = 0.0f;
    cam.focus_dist = 5.0f;

    ArBVH bvh = ar_bvh_build(scene_mesh.tris, scene_mesh.count);

    ArRenderOptions opt = ar_render_options_default();
    opt.width = width;
    opt.height = height;
    opt.spp = 16;
    opt.bounces = 6;
    opt.denoise = 0;

    (void)ar_render_buffers_init(out, width, height);
    ar_pathtracer_render(&bvh, mats, 2, NULL, 0, &env, &cam, &opt, out);

    ar_bvh_free(&bvh);
    ar_mesh_free(&scene_mesh);
}

static void test_glass_transmission(void)
{
    printf("test_glass_transmission\n");
    int w = 80;
    int h = 64;

    ArMaterial glass = ar_material_default();
    glass.color = ar_color3_make(1.0f, 1.0f, 1.0f);
    glass.roughness = 0.02f;
    glass.metalness = 0.0f;
    glass.transmission = 0.98f;
    glass.ior = 1.5f;
    glass.clearcoat = 0.0f;
    glass.attenuation = ar_color3_make(0.15f, 1.0f, 0.15f);

    ArRenderBuffers glass_buf;
    render_glass_case(&glass, w, h, &glass_buf);

    ArMaterial opaque = ar_material_default();
    opaque.color = ar_color3_make(0.0f, 0.0f, 0.0f);
    opaque.roughness = 0.9f;
    opaque.transmission = 0.0f;
    opaque.metalness = 0.0f;

    ArRenderBuffers opaque_buf;
    render_glass_case(&opaque, w, h, &opaque_buf);

    double gr = 0.0, gg = 0.0, gb = 0.0, gcount = 0.0;
    double ol = 0.0;
    for (int y = h / 2 - 5; y <= h / 2 + 5; ++y) {
        for (int x = w / 2 - 5; x <= w / 2 + 5; ++x) {
            size_t idx = (size_t)y * (size_t)w + (size_t)x;
            gr += glass_buf.color[idx * 3u + 0u];
            gg += glass_buf.color[idx * 3u + 1u];
            gb += glass_buf.color[idx * 3u + 2u];
            ol += luma_of(opaque_buf.color, idx);
            gcount += 1.0;
        }
    }
    gr /= gcount;
    gg /= gcount;
    gb /= gcount;
    ol /= gcount;
    printf("  glass center RGB = (%.4f, %.4f, %.4f), opaque luma = %.4f\n",
           gr, gg, gb, ol);
    (void)gb;
    CHECK(count_non_finite(glass_buf.color, (size_t)w * (size_t)h * 3u) == 0,
          "glass render finite");
    CHECK(gg > 0.1, "glass transmits backlight");
    CHECK(gg > gr * 2.0, "Beer-Lambert attenuation tints transmitted light green");
    CHECK(ol < gg * 0.1 + 1e-4, "opaque sphere blocks transmitted light");

    /* Verify total internal reflection path does not crash / produce NaN:
     * a glass sphere with high IOR and grazing angles. */
    ArMaterial tir = glass;
    tir.ior = 2.4f;
    tir.attenuation = ar_color3_make(0.6f, 0.8f, 1.0f);
    ArRenderBuffers tir_buf;
    render_glass_case(&tir, w, h, &tir_buf);
    CHECK(count_non_finite(tir_buf.color, (size_t)w * (size_t)h * 3u) == 0,
          "high-IOR glass (TIR) render finite");

    ar_render_buffers_free(&glass_buf);
    ar_render_buffers_free(&opaque_buf);
    ar_render_buffers_free(&tir_buf);
}

/* ---------------------------------------------------------------------- */

static void test_softbox_shadows(void)
{
    printf("test_softbox_shadows\n");

    Mesh scene_mesh;
    ar_mesh_init(&scene_mesh);
    append_mesh(&scene_mesh, ar_geo_box(12.0f, 0.2f, 12.0f),
                ar_mat4_translate(0.0f, -0.1f, 0.0f), 0);
    append_mesh(&scene_mesh, ar_geo_box(0.8f, 0.6f, 0.8f),
                ar_mat4_translate(0.0f, 2.3f, 0.0f), 1);

    ArMaterial mats[2];
    mats[0] = ar_material_default();
    mats[0].color = ar_color3_make(0.85f, 0.85f, 0.85f);
    mats[0].roughness = 0.8f;
    mats[1] = ar_material_default();
    mats[1].color = ar_color3_make(0.1f, 0.1f, 0.1f);
    mats[1].roughness = 0.9f;

    ArLight light = ar_light_default();
    light.type = AR_LIGHT_RECT_AREA;
    light.position = ar_vec3_make(0.0f, 4.0f, 0.0f);
    light.target = ar_vec3_make(0.0f, 0.0f, 0.0f);
    light.color = ar_color3_make(1.0f, 0.96f, 0.9f);
    light.intensity = 36.0f;
    light.width = 1.4f;
    light.height = 1.4f;
    ar_light_prepare(&light);

    ArEnvironment env = ar_environment_default();
    env.sky_top = ar_color3_make(0.0f, 0.0f, 0.0f);
    env.sky_bottom = ar_color3_make(0.0f, 0.0f, 0.0f);

    ArCamera cam = ar_camera_default();
    cam.position = ar_vec3_make(0.0f, 0.5f, 3.2f);
    cam.target = ar_vec3_make(0.0f, 0.15f, 0.0f);
    cam.fov_deg = 50.0f;
    cam.aperture = 0.0f;
    cam.focus_dist = 3.2f;

    ArBVH bvh = ar_bvh_build(scene_mesh.tris, scene_mesh.count);

    ArRenderOptions opt = ar_render_options_default();
    opt.width = 96;
    opt.height = 72;
    opt.spp = 12;
    opt.bounces = 3;
    opt.denoise = 0;

    ArRenderBuffers buf;
    (void)ar_render_buffers_init(&buf, opt.width, opt.height);
    ar_pathtracer_render(&bvh, mats, 2, &light, 1, &env, &cam, &opt, &buf);

    size_t pixels = (size_t)opt.width * (size_t)opt.height;
    float min_l = 1e9f, max_l = -1e9f;
    for (size_t i = 0; i < pixels; ++i) {
        if (buf.depth[i] <= 0.0f) continue; /* skip sky pixels */
        float l = luma_of(buf.color, i);
        if (l < min_l) min_l = l;
        if (l > max_l) max_l = l;
    }
    float lo_band = min_l + 0.15f * (max_l - min_l);
    float hi_band = max_l - 0.15f * (max_l - min_l);
    int floor_pixels = 0;
    int penumbra_pixels = 0;
    for (size_t i = 0; i < pixels; ++i) {
        if (buf.depth[i] <= 0.0f) continue;
        floor_pixels++;
        float l = luma_of(buf.color, i);
        if (l > lo_band && l < hi_band) penumbra_pixels++;
    }
    double penumbra_frac = floor_pixels > 0 ? (double)penumbra_pixels / (double)floor_pixels : 0.0;
    printf("  shadow luma min=%.4f max=%.4f penumbra=%.3f of %d floor px\n",
           min_l, max_l, penumbra_frac, floor_pixels);
    CHECK(floor_pixels > 100, "shadow scene has visible floor pixels");
    CHECK(max_l > 0.05f, "floor is lit by softbox");
    CHECK(min_l < max_l * 0.8f, "occluder casts a shadow");
    CHECK(penumbra_frac > 0.05, "softbox produces a smooth penumbra gradient");

    ar_render_buffers_free(&buf);
    ar_bvh_free(&bvh);
    ar_mesh_free(&scene_mesh);
}

/* ---------------------------------------------------------------------- */

static void test_denoiser(void)
{
    printf("test_denoiser\n");

    Mesh scene_mesh;
    ar_mesh_init(&scene_mesh);
    append_mesh(&scene_mesh, ar_geo_box(10.0f, 0.2f, 10.0f),
                ar_mat4_translate(0.0f, -0.1f, 0.0f), 0);
    append_mesh(&scene_mesh, ar_geo_sphere(0.6f, 32, 24),
                ar_mat4_translate(-0.5f, 0.6f, 0.0f), 1);

    ArMaterial mats[2];
    mats[0] = ar_material_default();
    mats[0].color = ar_color3_make(0.8f, 0.8f, 0.8f);
    mats[0].roughness = 0.65f;
    mats[1] = ar_material_default();
    mats[1].color = ar_color3_make(0.3f, 0.55f, 0.85f);
    mats[1].roughness = 0.35f;

    ArLight light = ar_light_default();
    light.position = ar_vec3_make(-1.0f, 3.0f, 2.0f);
    light.target = ar_vec3_make(0.0f, 0.4f, 0.0f);
    light.intensity = 26.0f;
    light.width = 1.5f;
    light.height = 1.5f;
    ar_light_prepare(&light);

    ArEnvironment env = ar_environment_default();
    ArCamera cam = ar_camera_default();
    cam.position = ar_vec3_make(0.0f, 1.5f, 4.0f);
    cam.target = ar_vec3_make(0.0f, 0.4f, 0.0f);
    cam.fov_deg = 42.0f;

    ArBVH bvh = ar_bvh_build(scene_mesh.tris, scene_mesh.count);

    ArRenderOptions opt = ar_render_options_default();
    opt.width = 72;
    opt.height = 52;
    opt.spp = 2; /* deliberately noisy */
    opt.bounces = 3;
    opt.denoise = 0;

    ArRenderBuffers buf;
    (void)ar_render_buffers_init(&buf, opt.width, opt.height);
    ar_pathtracer_render(&bvh, mats, 2, &light, 1, &env, &cam, &opt, &buf);

    int w = opt.width;
    int h = opt.height;
    size_t pixels = (size_t)w * (size_t)h;
    float *before = (float *)malloc(pixels * sizeof(float));
    CHECK(before != NULL, "denoise snapshot allocated");
    if (before) {
        for (size_t i = 0; i < pixels; ++i) before[i] = luma_of(buf.color, i);

        CHECK(ar_pathtracer_denoise_buffers(&buf, NULL) != 0, "A-Trous denoiser runs");
        CHECK(count_non_finite(buf.color, pixels * 3u) == 0, "denoised color finite");

        double mean_b = 0.0, mean_a = 0.0;
        double diff_b = 0.0, diff_a = 0.0;
        int diff_b_n = 0, diff_a_n = 0;
        for (int y = 0; y < h; ++y) {
            for (int x = 0; x < w; ++x) {
                size_t i = (size_t)y * (size_t)w + (size_t)x;
                float la = luma_of(buf.color, i);
                mean_b += before[i];
                mean_a += la;
                if (x + 1 < w) {
                    size_t j = i + 1u;
                    diff_b += fabsf(before[i] - before[j]);
                    diff_a += fabsf(la - luma_of(buf.color, j));
                    diff_b_n++;
                    diff_a_n++;
                }
            }
        }
        mean_b /= (double)pixels;
        mean_a /= (double)pixels;
        diff_b /= (double)(diff_b_n > 0 ? diff_b_n : 1);
        diff_a /= (double)(diff_a_n > 0 ? diff_a_n : 1);
        printf("  mean luma before=%.4f after=%.4f, neighbor diff before=%.5f after=%.5f\n",
               mean_b, mean_a, diff_b, diff_a);
        CHECK(mean_b > 0.005, "noisy render has signal");
        CHECK(fabs(mean_a - mean_b) < fmax(mean_b * 0.25, 0.005),
              "denoiser preserves overall brightness");
        CHECK(diff_a <= diff_b * 1.05 + 1e-6, "denoiser reduces pixel-to-pixel noise");
        CHECK(fabs(diff_a - diff_b) > 1e-7 || diff_b < 1e-6,
              "denoiser actually filters the buffer");
        free(before);
    }

    ar_render_buffers_free(&buf);
    ar_bvh_free(&bvh);
    ar_mesh_free(&scene_mesh);
}

int main(void)
{
    printf("=== AnimeRattle path tracer tests ===\n");
    test_basic_scene_and_aovs();
    test_glass_transmission();
    test_softbox_shadows();
    test_denoiser();
    printf("%d checks, %d failures\n", g_checks, g_failures);
    if (g_failures == 0) {
        printf("ALL TESTS PASSED\n");
        return 0;
    }
    printf("TESTS FAILED\n");
    return 1;
}
