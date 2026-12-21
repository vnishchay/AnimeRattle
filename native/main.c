#include "ar_pathtracer.h"
#include "ar_animation.h"
#include "ar_json.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

/* ---------------------------------------------------------------------- */
/* Small CLI / JSON helpers                                               */
/* ---------------------------------------------------------------------- */

typedef struct {
    const char *scene_path;
    const char *ppm_path;
    int raw_flag;
    int spp_override;
    int frames_override;
    int width_override;
    int height_override;
} ArCli;

static void ar_print_usage(FILE *f)
{
    fprintf(f,
            "Usage: animerattle <scene.json> [--out-ppm <file.ppm> | --raw-rgb24]\n"
            "                  [--spp N] [--frames N] [--width W] [--height H]\n");
}

static char *ar_dup_str(const char *s)
{
    if (!s) return NULL;
    size_t len = strlen(s);
    char *out = (char *)malloc(len + 1u);
    if (!out) return NULL;
    memcpy(out, s, len + 1u);
    return out;
}

static char *ar_read_file(const char *path)
{
    FILE *f = fopen(path, "rb");
    if (!f) return NULL;
    if (fseek(f, 0, SEEK_END) != 0) {
        fclose(f);
        return NULL;
    }
    long sz = ftell(f);
    if (sz < 0) {
        fclose(f);
        return NULL;
    }
    if (fseek(f, 0, SEEK_SET) != 0) {
        fclose(f);
        return NULL;
    }
    char *buf = (char *)malloc((size_t)sz + 1u);
    if (!buf) {
        fclose(f);
        return NULL;
    }
    size_t rd = fread(buf, 1, (size_t)sz, f);
    fclose(f);
    if (rd != (size_t)sz) {
        free(buf);
        return NULL;
    }
    buf[sz] = '\0';
    return buf;
}

static float arj_float(const ar_json *obj, const char *key, float fallback)
{
    const ar_json *v = ar_json_get(obj, key);
    if (!v || v->type != AR_JSON_NUMBER) return fallback;
    return (float)v->u.number;
}

static int arj_int(const ar_json *obj, const char *key, int fallback)
{
    const ar_json *v = ar_json_get(obj, key);
    if (!v || v->type != AR_JSON_NUMBER) return fallback;
    double d = v->u.number;
    return (int)(d >= 0.0 ? d + 0.5 : d - 0.5);
}

static Vec3 arj_vec3(const ar_json *v, Vec3 fallback)
{
    if (!v || v->type != AR_JSON_ARRAY || ar_json_array_len(v) < 3) return fallback;
    return ar_vec3_make((float)ar_json_as_double(ar_json_array_get(v, 0), fallback.x),
                        (float)ar_json_as_double(ar_json_array_get(v, 1), fallback.y),
                        (float)ar_json_as_double(ar_json_array_get(v, 2), fallback.z));
}

static Color3 arj_color3(const ar_json *v, Color3 fallback)
{
    if (!v || v->type != AR_JSON_ARRAY || ar_json_array_len(v) < 3) return fallback;
    return ar_color3_make((float)ar_json_as_double(ar_json_array_get(v, 0), fallback.r),
                          (float)ar_json_as_double(ar_json_array_get(v, 1), fallback.g),
                          (float)ar_json_as_double(ar_json_array_get(v, 2), fallback.b));
}

static int ar_parse_texture(const char *s)
{
    if (!s) return AR_TEX_NONE;
    if (strcmp(s, "checker") == 0) return AR_TEX_CHECKER;
    if (strcmp(s, "marble") == 0) return AR_TEX_MARBLE;
    if (strcmp(s, "wood") == 0) return AR_TEX_WOOD;
    if (strcmp(s, "noise") == 0) return AR_TEX_NOISE;
    return AR_TEX_NONE;
}

static ArEasing ar_parse_easing(const char *s)
{
    if (!s) return AR_EASE_LINEAR;
    if (strcmp(s, "ease_in_out") == 0) return AR_EASE_IN_OUT_CUBIC;
    if (strcmp(s, "ease_in_out_cubic") == 0) return AR_EASE_IN_OUT_CUBIC;
    if (strcmp(s, "out_back") == 0) return AR_EASE_OUT_BACK;
    if (strcmp(s, "spring") == 0) return AR_EASE_SPRING;
    if (strcmp(s, "catmull_rom") == 0) return AR_EASE_CATMULL_ROM;
    if (strcmp(s, "linear") == 0) return AR_EASE_LINEAR;
    return AR_EASE_LINEAR;
}

/* ---------------------------------------------------------------------- */
/* Geometry construction                                                  */
/* ---------------------------------------------------------------------- */

static int ar_build_geometry(const ar_json *geom, Mesh *out)
{
    const char *type = ar_json_as_string(ar_json_get(geom, "type"), "box");
    if (strcmp(type, "sphere") == 0) {
        float radius = arj_float(geom, "radius", 0.5f);
        int ws = arj_int(geom, "width_segments", 32);
        int hs = arj_int(geom, "height_segments", 16);
        *out = ar_geo_sphere(radius, ws, hs);
        return 1;
    }
    if (strcmp(type, "box") == 0) {
        float w = arj_float(geom, "width", 1.0f);
        float h = arj_float(geom, "height", 1.0f);
        float d = arj_float(geom, "depth", 1.0f);
        *out = ar_geo_box(w, h, d);
        return 1;
    }
    if (strcmp(type, "torus") == 0) {
        float radius = arj_float(geom, "radius", 0.5f);
        float tube = arj_float(geom, "tube", 0.2f);
        int rs = arj_int(geom, "radial_segments", 32);
        int ts = arj_int(geom, "tubular_segments", 16);
        *out = ar_geo_torus(radius, tube, rs, ts);
        return 1;
    }
    if (strcmp(type, "plane") == 0) {
        float w = arj_float(geom, "width", 1.0f);
        float h = arj_float(geom, "height", 1.0f);
        *out = ar_geo_plane(w, h);
        return 1;
    }
    if (strcmp(type, "cylinder") == 0) {
        float r_top = arj_float(geom, "radius_top", 0.5f);
        float r_bot = arj_float(geom, "radius_bottom", 0.5f);
        float h = arj_float(geom, "height", 1.0f);
        int rs = arj_int(geom, "radial_segments", 32);
        *out = ar_geo_cylinder(r_top, r_bot, h, rs);
        return 1;
    }
    if (strcmp(type, "cone") == 0) {
        float radius = arj_float(geom, "radius", 0.5f);
        float h = arj_float(geom, "height", 1.0f);
        int rs = arj_int(geom, "radial_segments", 32);
        *out = ar_geo_cone(radius, h, rs);
        return 1;
    }
    if (strcmp(type, "capsule") == 0) {
        float radius = arj_float(geom, "radius", 0.25f);
        float length = arj_float(geom, "length", 1.0f);
        int rs = arj_int(geom, "radial_segments", 24);
        int cs = arj_int(geom, "cap_segments", 8);
        *out = ar_geo_capsule(radius, length, rs, cs);
        return 1;
    }
    if (strcmp(type, "icosahedron") == 0) {
        float radius = arj_float(geom, "radius", 0.5f);
        int detail = arj_int(geom, "detail", 1);
        if (detail < 0) detail = 0;
        *out = ar_geo_icosahedron(radius, detail);
        return 1;
    }
    return 0;
}

/* ---------------------------------------------------------------------- */
/* Scene data                                                             */
/* ---------------------------------------------------------------------- */

enum {
    AR_ANIM_POSITION = 0,
    AR_ANIM_ROTATION = 1,
    AR_ANIM_SCALE = 2,
    AR_ANIM_CAMERA_POS = 3,
    AR_ANIM_CAMERA_TARGET = 4,
    AR_ANIM_FOCUS_DIST = 5
};

typedef struct {
    char *name;
    int parent_idx;
    Vec3 base_pos;
    Vec3 base_rot;
    Vec3 base_scale;
    Mesh mesh;
    int mat_id;
} ArObjDef;

typedef struct {
    ArRenderOptions opts;
    int fps;
    int scene_frames;
    ArCamera base_camera;
    ArEnvironment env;
    ArMaterial *materials;
    size_t material_count;
    ArLight *lights;
    size_t light_count;
    ArObjDef *objects;
    int object_count;
    ArObject3D *nodes;
    ArAnimationClip clip;
    ArAnimationMixer mixer;
    void **anim_key_buffers;
    size_t anim_key_count;
} ArSceneData;

static void ar_scene_free(ArSceneData *sd)
{
    if (!sd) return;
    if (sd->objects) {
        for (int i = 0; i < sd->object_count; ++i) {
            free(sd->objects[i].name);
            ar_mesh_free(&sd->objects[i].mesh);
        }
    }
    free(sd->objects);
    free(sd->nodes);
    free(sd->materials);
    free(sd->lights);
    ar_animation_clip_free(&sd->clip);
    if (sd->anim_key_buffers) {
        for (size_t i = 0; i < sd->anim_key_count; ++i) {
            free(sd->anim_key_buffers[i]);
        }
    }
    free(sd->anim_key_buffers);
    memset(sd, 0, sizeof(*sd));
}

static int ar_anim_prop_code(const char *prop, int *is_scalar)
{
    if (!prop) return -1;
    if (strcmp(prop, "position") == 0) { *is_scalar = 0; return AR_ANIM_POSITION; }
    if (strcmp(prop, "rotation") == 0) { *is_scalar = 0; return AR_ANIM_ROTATION; }
    if (strcmp(prop, "scale") == 0) { *is_scalar = 0; return AR_ANIM_SCALE; }
    if (strcmp(prop, "camera_pos") == 0) { *is_scalar = 0; return AR_ANIM_CAMERA_POS; }
    if (strcmp(prop, "camera_target") == 0) { *is_scalar = 0; return AR_ANIM_CAMERA_TARGET; }
    if (strcmp(prop, "focus_dist") == 0) { *is_scalar = 1; return AR_ANIM_FOCUS_DIST; }
    return -1;
}

static int ar_find_object(const ArSceneData *sd, const char *name)
{
    if (!name) return -1;
    for (int i = 0; i < sd->object_count; ++i) {
        if (sd->objects[i].name && strcmp(sd->objects[i].name, name) == 0) return i;
    }
    return -1;
}

static int ar_find_material(const char **names, size_t count, const char *name)
{
    if (!name) return -1;
    for (size_t i = 0; i < count; ++i) {
        if (names[i] && strcmp(names[i], name) == 0) return (int)i;
    }
    return -1;
}

static int ar_scene_parse(const ar_json *root, ArSceneData *sd)
{
    memset(sd, 0, sizeof(*sd));
    if (!root || root->type != AR_JSON_OBJECT) return 0;

    /* render ------------------------------------------------------------ */
    sd->opts = ar_render_options_default();
    const ar_json *render = ar_json_get(root, "render");
    if (render && render->type == AR_JSON_OBJECT) {
        sd->opts.width = arj_int(render, "width", sd->opts.width);
        sd->opts.height = arj_int(render, "height", sd->opts.height);
        sd->fps = arj_int(render, "fps", 30);
        sd->scene_frames = arj_int(render, "frames", 1);
        sd->opts.spp = arj_int(render, "spp", sd->opts.spp);
        sd->opts.bounces = arj_int(render, "bounces", sd->opts.bounces);
        const ar_json *dn = ar_json_get(render, "denoise");
        if (dn && dn->type == AR_JSON_BOOL) sd->opts.denoise = dn->u.boolean ? 1 : 0;
        sd->opts.exposure = arj_float(render, "exposure", 1.0f);
    } else {
        sd->fps = 30;
        sd->scene_frames = 1;
    }
    if (sd->fps <= 0) sd->fps = 30;
    if (sd->scene_frames <= 0) sd->scene_frames = 1;
    if (sd->opts.width <= 0) sd->opts.width = 640;
    if (sd->opts.height <= 0) sd->opts.height = 400;
    if (sd->opts.spp <= 0) sd->opts.spp = 32;
    if (sd->opts.bounces <= 0) sd->opts.bounces = 8;
    if (sd->opts.firefly_clamp <= 0.0f) sd->opts.firefly_clamp = 16.0f;

    /* camera ------------------------------------------------------------ */
    sd->base_camera = ar_camera_default();
    const ar_json *cam = ar_json_get(root, "camera");
    if (cam && cam->type == AR_JSON_OBJECT) {
        const char *ctype = ar_json_as_string(ar_json_get(cam, "type"), "perspective");
        sd->base_camera.orthographic = (strcmp(ctype, "ortho") == 0 ||
                                        strcmp(ctype, "orthographic") == 0);
        sd->base_camera.fov_deg = arj_float(cam, "fov", 40.0f);
        if (sd->base_camera.fov_deg <= 0.0f || sd->base_camera.fov_deg > 180.0f) {
            sd->base_camera.fov_deg = 40.0f;
        }
        sd->base_camera.position = arj_vec3(ar_json_get(cam, "position"),
                                            sd->base_camera.position);
        sd->base_camera.target = arj_vec3(ar_json_get(cam, "target"),
                                          sd->base_camera.target);
        sd->base_camera.aperture = arj_float(cam, "aperture", 0.0f);
        if (sd->base_camera.aperture < 0.0f) sd->base_camera.aperture = 0.0f;
        float fd = arj_float(cam, "focus_dist", 0.0f);
        if (fd <= 0.0f) {
            fd = ar_vec3_length(ar_vec3_sub(sd->base_camera.target, sd->base_camera.position));
        }
        if (fd <= 0.0f) fd = 1.0f;
        sd->base_camera.focus_dist = fd;
        sd->base_camera.up = ar_vec3_make(0.0f, 1.0f, 0.0f);
    }

    /* environment ------------------------------------------------------- */
    sd->env = ar_environment_default();
    const ar_json *env = ar_json_get(root, "environment");
    if (env && env->type == AR_JSON_OBJECT) {
        sd->env.sky_top = arj_color3(ar_json_get(env, "sky_top"), sd->env.sky_top);
        sd->env.sky_bottom = arj_color3(ar_json_get(env, "sky_bottom"), sd->env.sky_bottom);
    }

    /* materials --------------------------------------------------------- */
    const ar_json *mats = ar_json_get(root, "materials");
    size_t mat_count = ar_json_array_len(mats);
    const char **mat_names = NULL;
    if (mat_count > 0) {
        sd->materials = (ArMaterial *)calloc(mat_count, sizeof(ArMaterial));
        mat_names = (const char **)calloc(mat_count, sizeof(char *));
        if (!sd->materials || !mat_names) {
            free(mat_names);
            ar_scene_free(sd);
            return 0;
        }
        sd->material_count = mat_count;
        for (size_t i = 0; i < mat_count; ++i) {
            const ar_json *mj = ar_json_array_get(mats, i);
            ArMaterial m = ar_material_default();
            if (mj && mj->type == AR_JSON_OBJECT) {
                m.color = arj_color3(ar_json_get(mj, "color"), m.color);
                m.roughness = arj_float(mj, "roughness", m.roughness);
                m.metalness = arj_float(mj, "metalness", m.metalness);
                m.emissive = arj_color3(ar_json_get(mj, "emissive"), m.emissive);
                m.transmission = arj_float(mj, "transmission", m.transmission);
                m.ior = arj_float(mj, "ior", m.ior);
                m.clearcoat = arj_float(mj, "clearcoat", m.clearcoat);
                m.attenuation = arj_color3(ar_json_get(mj, "attenuation"), m.attenuation);
                m.texture = (ArTextureType)ar_parse_texture(
                    ar_json_as_string(ar_json_get(mj, "texture"), "none"));
                m.bump = arj_float(mj, "bump", m.bump);
                mat_names[i] = ar_json_as_string(ar_json_get(mj, "name"), "");
            }
            sd->materials[i] = m;
        }
    }

    /* lights ------------------------------------------------------------ */
    const ar_json *lights = ar_json_get(root, "lights");
    size_t light_count = ar_json_array_len(lights);
    if (light_count > 0) {
        sd->lights = (ArLight *)calloc(light_count, sizeof(ArLight));
        if (!sd->lights) {
            free(mat_names);
            ar_scene_free(sd);
            return 0;
        }
        sd->light_count = light_count;
        for (size_t i = 0; i < light_count; ++i) {
            const ar_json *lj = ar_json_array_get(lights, i);
            ArLight l = ar_light_default();
            if (lj && lj->type == AR_JSON_OBJECT) {
                const char *lt = ar_json_as_string(ar_json_get(lj, "type"), "rect_area");
                if (strcmp(lt, "directional") == 0) l.type = AR_LIGHT_DIRECTIONAL;
                else if (strcmp(lt, "point") == 0) l.type = AR_LIGHT_POINT;
                else if (strcmp(lt, "spot") == 0) l.type = AR_LIGHT_SPOT;
                else l.type = AR_LIGHT_RECT_AREA;
                l.position = arj_vec3(ar_json_get(lj, "position"), l.position);
                l.target = arj_vec3(ar_json_get(lj, "target"), l.target);
                l.color = arj_color3(ar_json_get(lj, "color"), l.color);
                l.intensity = arj_float(lj, "intensity", l.intensity);
                l.width = arj_float(lj, "width", l.width);
                l.height = arj_float(lj, "height", l.height);
                l.radius = arj_float(lj, "radius", l.radius);
                ar_light_prepare(&l);
            }
            sd->lights[i] = l;
        }
    }

    /* objects ----------------------------------------------------------- */
    const ar_json *objs = ar_json_get(root, "objects");
    size_t obj_count = ar_json_array_len(objs);
    char **parent_names = NULL;
    if (obj_count > 0) {
        sd->objects = (ArObjDef *)calloc(obj_count, sizeof(ArObjDef));
        parent_names = (char **)calloc(obj_count, sizeof(char *));
        if (!sd->objects || !parent_names) {
            free(parent_names);
            free(mat_names);
            ar_scene_free(sd);
            return 0;
        }
        sd->object_count = (int)obj_count;
        for (size_t i = 0; i < obj_count; ++i) {
            ArObjDef *od = &sd->objects[i];
            ar_mesh_init(&od->mesh);
            od->parent_idx = -1;
            const ar_json *oj = ar_json_array_get(objs, i);
            if (!oj || oj->type != AR_JSON_OBJECT) {
                od->name = ar_dup_str("");
                od->base_scale = ar_vec3_make(1.0f, 1.0f, 1.0f);
                continue;
            }
            od->name = ar_dup_str(ar_json_as_string(ar_json_get(oj, "name"), "object"));
            const char *pn = ar_json_as_string(ar_json_get(oj, "parent"), NULL);
            parent_names[i] = pn ? ar_dup_str(pn) : NULL;
            od->base_pos = arj_vec3(ar_json_get(oj, "position"), ar_vec3_make(0.0f, 0.0f, 0.0f));
            od->base_rot = arj_vec3(ar_json_get(oj, "rotation"), ar_vec3_make(0.0f, 0.0f, 0.0f));
            od->base_scale = arj_vec3(ar_json_get(oj, "scale"), ar_vec3_make(1.0f, 1.0f, 1.0f));

            const ar_json *geom = ar_json_get(oj, "geometry");
            if (geom && geom->type == AR_JSON_OBJECT) {
                if (!ar_build_geometry(geom, &od->mesh)) {
                    for (size_t k = 0; k < obj_count; ++k) free(parent_names[k]);
                    free(parent_names);
                    free(mat_names);
                    ar_scene_free(sd);
                    return 0;
                }
            }
            const char *mname = ar_json_as_string(ar_json_get(oj, "material"), NULL);
            int mid = ar_find_material(mat_names, mat_count, mname);
            od->mat_id = mid >= 0 ? mid : 0;
        }
        for (size_t i = 0; i < obj_count; ++i) {
            if (parent_names[i]) {
                int pidx = ar_find_object(sd, parent_names[i]);
                sd->objects[i].parent_idx = pidx;
                free(parent_names[i]);
            }
        }
        free(parent_names);
        parent_names = NULL;

        sd->nodes = (ArObject3D *)calloc(sd->object_count > 0 ? (size_t)sd->object_count : 1u,
                                         sizeof(ArObject3D));
        if (!sd->nodes) {
            free(mat_names);
            ar_scene_free(sd);
            return 0;
        }
        for (int i = 0; i < sd->object_count; ++i) {
            ArObjDef *od = &sd->objects[i];
            ArObject3D *nd = &sd->nodes[i];
            ar_object3d_init(nd, i, od->parent_idx);
            nd->pos = od->base_pos;
            nd->rot_euler = od->base_rot;
            nd->scale = od->base_scale;
            nd->mesh_id = i;
            nd->mat_id = od->mat_id;
        }
    }
    free(mat_names);
    mat_names = NULL;

    /* animations -------------------------------------------------------- */
    ar_animation_clip_init(&sd->clip, "scene", 0.0f);
    const ar_json *anims = ar_json_get(root, "animations");
    size_t anim_count = ar_json_array_len(anims);
    if (anim_count > 0) {
        sd->anim_key_buffers = (void **)calloc(anim_count, sizeof(void *));
        if (!sd->anim_key_buffers) {
            ar_scene_free(sd);
            return 0;
        }
        for (size_t i = 0; i < anim_count; ++i) {
            const ar_json *aj = ar_json_array_get(anims, i);
            if (!aj || aj->type != AR_JSON_OBJECT) continue;
            const char *target = ar_json_as_string(ar_json_get(aj, "target"), "");
            const char *prop = ar_json_as_string(ar_json_get(aj, "property"), "");
            const char *ease_s = ar_json_as_string(ar_json_get(aj, "easing"), "linear");
            int is_scalar = 0;
            int pcode = ar_anim_prop_code(prop, &is_scalar);
            if (pcode < 0) continue;
            ArEasing easing = ar_parse_easing(ease_s);
            const ar_json *times = ar_json_get(aj, "times");
            const ar_json *values = ar_json_get(aj, "values");
            size_t n = ar_json_array_len(times);
            if (n == 0 || ar_json_array_len(values) < n) continue;

            int target_node = -1;
            if (pcode == AR_ANIM_POSITION || pcode == AR_ANIM_ROTATION || pcode == AR_ANIM_SCALE) {
                target_node = ar_find_object(sd, target);
            }

            if (is_scalar) {
                ArScalarKeyframe *keys = (ArScalarKeyframe *)malloc(n * sizeof(ArScalarKeyframe));
                if (!keys) { ar_scene_free(sd); return 0; }
                for (size_t k = 0; k < n; ++k) {
                    keys[k].time = (float)ar_json_as_double(ar_json_array_get(times, k), 0.0);
                    keys[k].value = (float)ar_json_as_double(ar_json_array_get(values, k), 0.0);
                }
                sd->anim_key_buffers[sd->anim_key_count++] = keys;
                (void)ar_animation_clip_add_scalar(&sd->clip, "track", keys, n, easing,
                                                   -1, pcode);
            } else {
                ArVec3Keyframe *keys = (ArVec3Keyframe *)malloc(n * sizeof(ArVec3Keyframe));
                if (!keys) { ar_scene_free(sd); return 0; }
                for (size_t k = 0; k < n; ++k) {
                    keys[k].time = (float)ar_json_as_double(ar_json_array_get(times, k), 0.0);
                    keys[k].value = arj_vec3(ar_json_array_get(values, k), ar_vec3_make(0.0f, 0.0f, 0.0f));
                }
                sd->anim_key_buffers[sd->anim_key_count++] = keys;
                (void)ar_animation_clip_add_vec3(&sd->clip, "track", keys, n, easing,
                                                 target_node, pcode);
            }
            /* keep clip duration at least the last animation key time */
            float last_t = (float)ar_json_as_double(
                ar_json_array_get(times, n - 1), 0.0);
            if (last_t > sd->clip.duration) sd->clip.duration = last_t;
        }
    }
    ar_mixer_init(&sd->mixer, &sd->clip);
    return 1;
}

static void ar_apply_animation(const ArSceneData *sd, float time,
                               ArObject3D *nodes, ArCamera *cam)
{
    ArAnimationMixer mixer = sd->mixer;
    ar_mixer_init(&mixer, &sd->clip);
    ar_mixer_set_time(&mixer, time);

    for (size_t i = 0; i < sd->clip.track_count; ++i) {
        const ArKeyframeTrack *tr = &sd->clip.tracks[i];
        if (tr->type == AR_TRACK_SCALAR) {
            float v = 0.0f;
            if (ar_mixer_sample_scalar(&mixer, i, mixer.time, &v)) {
                if (tr->property == AR_ANIM_FOCUS_DIST) cam->focus_dist = v;
            }
        } else if (tr->type == AR_TRACK_VEC3) {
            Vec3 v;
            if (ar_mixer_sample_vec3(&mixer, i, mixer.time, &v)) {
                if (tr->target_node >= 0 && tr->target_node < sd->object_count) {
                    if (tr->property == AR_ANIM_POSITION) {
                        nodes[tr->target_node].pos = v;
                    } else if (tr->property == AR_ANIM_ROTATION) {
                        nodes[tr->target_node].rot_euler = v;
                    } else if (tr->property == AR_ANIM_SCALE) {
                        nodes[tr->target_node].scale = v;
                    }
                } else {
                    if (tr->property == AR_ANIM_CAMERA_POS) {
                        cam->position = v;
                    } else if (tr->property == AR_ANIM_CAMERA_TARGET) {
                        cam->target = v;
                    }
                }
            }
        }
    }
}

/* ---------------------------------------------------------------------- */
/* Output helpers                                                         */
/* ---------------------------------------------------------------------- */

static int ar_write_ppm_stream(FILE *f, const unsigned char *rgb, int width, int height)
{
    if (fprintf(f, "P6\n%d %d\n255\n", width, height) < 0) return 0;
    size_t n = (size_t)width * (size_t)height * 3u;
    return fwrite(rgb, 1, n, f) == n;
}

static char *ar_make_frame_path(const char *base, int frame)
{
    if (!base) return NULL;
    size_t len = strlen(base);
    if (len >= 4 && strcmp(base + len - 4, ".ppm") == 0) len -= 4;
    char *out = (char *)malloc(len + 32u);
    if (!out) return NULL;
    snprintf(out, len + 32u, "%.*s_%04d.ppm", (int)len, base, frame);
    return out;
}

/* ---------------------------------------------------------------------- */
/* Main                                                                   */
/* ---------------------------------------------------------------------- */

int main(int argc, char **argv)
{
    ArCli cli;
    memset(&cli, 0, sizeof(cli));

    for (int i = 1; i < argc; ++i) {
        const char *arg = argv[i];
        if (strcmp(arg, "--out-ppm") == 0) {
            if (i + 1 >= argc) {
                fprintf(stderr, "animerattle: --out-ppm requires a path\n");
                return 2;
            }
            cli.ppm_path = argv[++i];
        } else if (strcmp(arg, "--raw-rgb24") == 0) {
            cli.raw_flag = 1;
        } else if (strcmp(arg, "--spp") == 0) {
            if (i + 1 >= argc) { fprintf(stderr, "animerattle: --spp requires N\n"); return 2; }
            cli.spp_override = atoi(argv[++i]);
            if (cli.spp_override <= 0) { fprintf(stderr, "animerattle: invalid --spp\n"); return 2; }
        } else if (strcmp(arg, "--frames") == 0) {
            if (i + 1 >= argc) { fprintf(stderr, "animerattle: --frames requires N\n"); return 2; }
            cli.frames_override = atoi(argv[++i]);
            if (cli.frames_override <= 0) { fprintf(stderr, "animerattle: invalid --frames\n"); return 2; }
        } else if (strcmp(arg, "--width") == 0) {
            if (i + 1 >= argc) { fprintf(stderr, "animerattle: --width requires W\n"); return 2; }
            cli.width_override = atoi(argv[++i]);
            if (cli.width_override <= 0) { fprintf(stderr, "animerattle: invalid --width\n"); return 2; }
        } else if (strcmp(arg, "--height") == 0) {
            if (i + 1 >= argc) { fprintf(stderr, "animerattle: --height requires H\n"); return 2; }
            cli.height_override = atoi(argv[++i]);
            if (cli.height_override <= 0) { fprintf(stderr, "animerattle: invalid --height\n"); return 2; }
        } else if (strcmp(arg, "--help") == 0 || strcmp(arg, "-h") == 0) {
            ar_print_usage(stdout);
            return 0;
        } else if (arg[0] == '-') {
            fprintf(stderr, "animerattle: unknown option '%s'\n", arg);
            ar_print_usage(stderr);
            return 2;
        } else if (!cli.scene_path) {
            cli.scene_path = arg;
        } else {
            fprintf(stderr, "animerattle: unexpected argument '%s'\n", arg);
            ar_print_usage(stderr);
            return 2;
        }
    }

    if (!cli.scene_path) {
        ar_print_usage(stderr);
        return 2;
    }

    char *text = ar_read_file(cli.scene_path);
    if (!text) {
        fprintf(stderr, "animerattle: cannot read scene '%s'\n", cli.scene_path);
        return 1;
    }
    ar_json *root = ar_json_parse(text);
    free(text);
    if (!root) {
        fprintf(stderr, "animerattle: failed to parse JSON scene '%s'\n", cli.scene_path);
        return 1;
    }

    ArSceneData sd;
    if (!ar_scene_parse(root, &sd)) {
        fprintf(stderr, "animerattle: invalid scene structure\n");
        ar_json_free(root);
        ar_scene_free(&sd);
        return 1;
    }
    ar_json_free(root);

    if (cli.spp_override > 0) sd.opts.spp = cli.spp_override;
    if (cli.width_override > 0) sd.opts.width = cli.width_override;
    if (cli.height_override > 0) sd.opts.height = cli.height_override;
    int frames = cli.frames_override > 0 ? cli.frames_override : sd.scene_frames;
    if (frames <= 0) frames = 1;

    int width = sd.opts.width;
    int height = sd.opts.height;
    if (width <= 0 || height <= 0) {
        fprintf(stderr, "animerattle: invalid render dimensions\n");
        ar_scene_free(&sd);
        return 1;
    }
    size_t rgb_bytes = (size_t)width * (size_t)height * 3u;
    unsigned char *rgb = (unsigned char *)malloc(rgb_bytes);
    if (!rgb) {
        fprintf(stderr, "animerattle: out of memory\n");
        ar_scene_free(&sd);
        return 1;
    }

    Mesh frame_mesh;
    ar_mesh_init(&frame_mesh);
    int ok = 1;

    for (int f = 0; f < frames && ok; ++f) {
        for (int i = 0; i < sd.object_count; ++i) {
            ArObject3D *nd = &sd.nodes[i];
            const ArObjDef *od = &sd.objects[i];
            nd->pos = od->base_pos;
            nd->rot_euler = od->base_rot;
            nd->scale = od->base_scale;
            nd->mesh_id = i;
            nd->mat_id = od->mat_id;
        }
        ArCamera cam = sd.base_camera;
        float time = (float)f / (float)sd.fps;
        ar_apply_animation(&sd, time, sd.nodes, &cam);
        ar_scene_update_matrices(sd.nodes, sd.object_count);

        frame_mesh.count = 0;
        for (int i = 0; i < sd.object_count; ++i) {
            const Mesh *lm = &sd.objects[i].mesh;
            if (!lm->tris || lm->count == 0) continue;
            size_t start = frame_mesh.count;
            if (!ar_mesh_reserve(&frame_mesh, start + lm->count)) {
                ok = 0;
                break;
            }
            memcpy(frame_mesh.tris + start, lm->tris, lm->count * sizeof(Triangle));
            frame_mesh.count += lm->count;
            Mesh slice;
            slice.tris = frame_mesh.tris + start;
            slice.count = lm->count;
            slice.capacity = lm->count;
            ar_mesh_transform(&slice, sd.nodes[i].world_mat);
            for (size_t k = start; k < frame_mesh.count; ++k) {
                frame_mesh.tris[k].mat_id = sd.objects[i].mat_id;
            }
        }
        if (!ok) break;

        ArBVH bvh = ar_bvh_build(frame_mesh.tris, frame_mesh.count);
        if (frame_mesh.count > 0 && bvh.root < 0) {
            fprintf(stderr, "animerattle: BVH build failed\n");
            ar_bvh_free(&bvh);
            ok = 0;
            break;
        }
        if (!ar_pathtracer_render_frame(&bvh, sd.materials, sd.material_count,
                                        sd.lights, sd.light_count,
                                        &sd.env, &cam, &sd.opts, rgb)) {
            fprintf(stderr, "animerattle: render failed\n");
            ar_bvh_free(&bvh);
            ok = 0;
            break;
        }
        ar_bvh_free(&bvh);

        if (cli.raw_flag || (!cli.ppm_path && frames > 1)) {
            if (fwrite(rgb, 1, rgb_bytes, stdout) != rgb_bytes) {
                fprintf(stderr, "animerattle: failed to write raw RGB to stdout\n");
                ok = 0;
                break;
            }
        } else if (cli.ppm_path) {
            if (frames == 1) {
                if (ar_write_ppm(cli.ppm_path, rgb, width, height) != 0) {
                    fprintf(stderr, "animerattle: failed to write '%s'\n", cli.ppm_path);
                    ok = 0;
                    break;
                }
            } else {
                char *fp = ar_make_frame_path(cli.ppm_path, f);
                int rc = fp ? ar_write_ppm(fp, rgb, width, height) : -1;
                if (fp) free(fp);
                if (rc != 0) {
                    fprintf(stderr, "animerattle: failed to write frame %d\n", f);
                    ok = 0;
                    break;
                }
            }
        } else {
            if (!ar_write_ppm_stream(stdout, rgb, width, height)) {
                fprintf(stderr, "animerattle: failed to write PPM to stdout\n");
                ok = 0;
                break;
            }
        }
    }

    fflush(stdout);
    free(rgb);
    ar_mesh_free(&frame_mesh);
    ar_scene_free(&sd);
    return ok ? 0 : 1;
}
