#ifndef ANIMERATTLE_AR_ANIMATION_H
#define ANIMERATTLE_AR_ANIMATION_H

#include "ar_math.h"
#include <stdlib.h>
#include <string.h>

typedef enum {
    AR_EASE_LINEAR = 0,
    AR_EASE_IN_OUT_CUBIC = 1,
    AR_EASE_OUT_BACK = 2,
    AR_EASE_SPRING = 3,
    AR_EASE_CATMULL_ROM = 4
} ArEasing;

static inline float ar_easing_apply(ArEasing easing, float t)
{
    if (t <= 0.0f) return 0.0f;
    if (t >= 1.0f) return 1.0f;

    switch (easing) {
    case AR_EASE_LINEAR:
        return t;
    case AR_EASE_IN_OUT_CUBIC: {
        if (t < 0.5f) {
            return 4.0f * t * t * t;
        }
        float u = -2.0f * t + 2.0f;
        return 1.0f - (u * u * u) * 0.5f;
    }
    case AR_EASE_OUT_BACK: {
        const float c1 = 1.70158f;
        const float c3 = c1 + 1.0f;
        float u = t - 1.0f;
        return 1.0f + c3 * u * u * u + c1 * u * u;
    }
    case AR_EASE_SPRING: {
        float raw = 1.0f - expf(-7.0f * t) * cosf(9.0f * t);
        float norm = 1.0f - expf(-7.0f) * cosf(9.0f);
        if (fabsf(norm) < 1e-6f) return t;
        return raw / norm;
    }
    case AR_EASE_CATMULL_ROM:
        return t;
    default:
        return t;
    }
}

typedef struct {
    float time;
    float value;
} ArScalarKeyframe;

typedef struct {
    float time;
    Vec3 value;
} ArVec3Keyframe;

typedef enum {
    AR_TRACK_SCALAR = 0,
    AR_TRACK_VEC3 = 1
} ArTrackType;

typedef struct {
    ArTrackType type;
    ArEasing easing;
    const void *keys;
    size_t key_count;
    int target_node;
    int property;
    const char *name;
} ArKeyframeTrack;

static inline float ar_catmull_rom_f(float p0, float p1, float p2, float p3, float t)
{
    float t2 = t * t;
    float t3 = t2 * t;
    return 0.5f * ((2.0f * p1) +
                   (-p0 + p2) * t +
                   (2.0f * p0 - 5.0f * p1 + 4.0f * p2 - p3) * t2 +
                   (-p0 + 3.0f * p1 - 3.0f * p2 + p3) * t3);
}

static inline Vec3 ar_catmull_rom_v3(Vec3 p0, Vec3 p1, Vec3 p2, Vec3 p3, float t)
{
    Vec3 r;
    r.x = ar_catmull_rom_f(p0.x, p1.x, p2.x, p3.x, t);
    r.y = ar_catmull_rom_f(p0.y, p1.y, p2.y, p3.y, t);
    r.z = ar_catmull_rom_f(p0.z, p1.z, p2.z, p3.z, t);
    return r;
}

static inline int ar_track_eval_scalar(const ArKeyframeTrack *track, float t, float *out)
{
    if (!track || !out || track->type != AR_TRACK_SCALAR ||
        !track->keys || track->key_count == 0) {
        return 0;
    }

    const ArScalarKeyframe *k = (const ArScalarKeyframe *)track->keys;
    size_t count = track->key_count;

    if (t <= k[0].time) {
        *out = k[0].value;
        return 1;
    }
    if (t >= k[count - 1].time) {
        *out = k[count - 1].value;
        return 1;
    }

    size_t lo = 0;
    size_t hi = count - 1;
    while (hi - lo > 1) {
        size_t mid = lo + (hi - lo) / 2;
        if (k[mid].time <= t) {
            lo = mid;
        } else {
            hi = mid;
        }
    }

    float t0 = k[lo].time;
    float t1 = k[hi].time;
    float dt = t1 - t0;
    float alpha = (dt > 1e-9f) ? (t - t0) / dt : 0.0f;
    alpha = ar_clampf(alpha, 0.0f, 1.0f);

    float val;
    if (track->easing == AR_EASE_CATMULL_ROM) {
        float p1 = k[lo].value;
        float p2 = k[hi].value;
        float p0 = (lo > 0) ? k[lo - 1].value : p1;
        float p3 = (hi + 1 < count) ? k[hi + 1].value : p2;
        val = ar_catmull_rom_f(p0, p1, p2, p3, alpha);
    } else {
        float e = ar_easing_apply(track->easing, alpha);
        val = k[lo].value + (k[hi].value - k[lo].value) * e;
    }
    *out = val;
    return 1;
}

static inline int ar_track_eval_vec3(const ArKeyframeTrack *track, float t, Vec3 *out)
{
    if (!track || !out || track->type != AR_TRACK_VEC3 ||
        !track->keys || track->key_count == 0) {
        return 0;
    }

    const ArVec3Keyframe *k = (const ArVec3Keyframe *)track->keys;
    size_t count = track->key_count;

    if (t <= k[0].time) {
        *out = k[0].value;
        return 1;
    }
    if (t >= k[count - 1].time) {
        *out = k[count - 1].value;
        return 1;
    }

    size_t lo = 0;
    size_t hi = count - 1;
    while (hi - lo > 1) {
        size_t mid = lo + (hi - lo) / 2;
        if (k[mid].time <= t) {
            lo = mid;
        } else {
            hi = mid;
        }
    }

    float t0 = k[lo].time;
    float t1 = k[hi].time;
    float dt = t1 - t0;
    float alpha = (dt > 1e-9f) ? (t - t0) / dt : 0.0f;
    alpha = ar_clampf(alpha, 0.0f, 1.0f);

    Vec3 val;
    if (track->easing == AR_EASE_CATMULL_ROM) {
        Vec3 p1 = k[lo].value;
        Vec3 p2 = k[hi].value;
        Vec3 p0 = (lo > 0) ? k[lo - 1].value : p1;
        Vec3 p3 = (hi + 1 < count) ? k[hi + 1].value : p2;
        val = ar_catmull_rom_v3(p0, p1, p2, p3, alpha);
    } else {
        float e = ar_easing_apply(track->easing, alpha);
        val = ar_vec3_lerp(k[lo].value, k[hi].value, e);
    }
    *out = val;
    return 1;
}

typedef struct {
    const char *name;
    float duration;
    ArKeyframeTrack *tracks;
    size_t track_count;
    size_t track_capacity;
} ArAnimationClip;

static inline void ar_animation_clip_init(ArAnimationClip *clip, const char *name, float duration)
{
    if (!clip) return;
    clip->name = name;
    clip->duration = duration > 0.0f ? duration : 0.0f;
    clip->tracks = NULL;
    clip->track_count = 0;
    clip->track_capacity = 0;
}

static inline void ar_animation_clip_free(ArAnimationClip *clip)
{
    if (!clip) return;
    free(clip->tracks);
    clip->tracks = NULL;
    clip->track_count = 0;
    clip->track_capacity = 0;
}

static inline int ar_animation_clip_reserve(ArAnimationClip *clip, size_t cap)
{
    if (cap <= clip->track_capacity) return 1;
    size_t new_cap = clip->track_capacity ? clip->track_capacity : 4u;
    while (new_cap < cap) new_cap *= 2u;
    ArKeyframeTrack *nt = (ArKeyframeTrack *)realloc(clip->tracks,
                                                     new_cap * sizeof(ArKeyframeTrack));
    if (!nt) return 0;
    clip->tracks = nt;
    clip->track_capacity = new_cap;
    return 1;
}

static inline int ar_animation_clip_add_track(ArAnimationClip *clip, ArKeyframeTrack track)
{
    if (!clip) return 0;
    if (!ar_animation_clip_reserve(clip, clip->track_count + 1u)) return 0;
    clip->tracks[clip->track_count++] = track;
    return 1;
}

static inline int ar_animation_clip_add_scalar(ArAnimationClip *clip, const char *name,
                                               const ArScalarKeyframe *keys, size_t key_count,
                                               ArEasing easing, int target_node, int property)
{
    if (!clip || !keys || key_count == 0) return 0;
    ArKeyframeTrack t;
    memset(&t, 0, sizeof(t));
    t.type = AR_TRACK_SCALAR;
    t.easing = easing;
    t.keys = keys;
    t.key_count = key_count;
    t.target_node = target_node;
    t.property = property;
    t.name = name;
    if (!ar_animation_clip_add_track(clip, t)) return 0;
    float last = keys[key_count - 1].time;
    if (last > clip->duration) clip->duration = last;
    return 1;
}

static inline int ar_animation_clip_add_vec3(ArAnimationClip *clip, const char *name,
                                             const ArVec3Keyframe *keys, size_t key_count,
                                             ArEasing easing, int target_node, int property)
{
    if (!clip || !keys || key_count == 0) return 0;
    ArKeyframeTrack t;
    memset(&t, 0, sizeof(t));
    t.type = AR_TRACK_VEC3;
    t.easing = easing;
    t.keys = keys;
    t.key_count = key_count;
    t.target_node = target_node;
    t.property = property;
    t.name = name;
    if (!ar_animation_clip_add_track(clip, t)) return 0;
    float last = keys[key_count - 1].time;
    if (last > clip->duration) clip->duration = last;
    return 1;
}

typedef struct {
    const ArAnimationClip *clip;
    float time;
    float speed;
    int loop;
} ArAnimationMixer;

static inline void ar_mixer_init(ArAnimationMixer *mixer, const ArAnimationClip *clip)
{
    if (!mixer) return;
    mixer->clip = clip;
    mixer->time = 0.0f;
    mixer->speed = 1.0f;
    mixer->loop = 1;
}

static inline float ar_mixer__wrap_time(const ArAnimationMixer *mixer, float t)
{
    float duration = (mixer->clip) ? mixer->clip->duration : 0.0f;
    if (duration <= 1e-8f) return 0.0f;
    if (mixer->loop) {
        t = fmodf(t, duration);
        if (t < 0.0f) t += duration;
        return t;
    }
    if (t < 0.0f) return 0.0f;
    if (t > duration) return duration;
    return t;
}

static inline void ar_mixer_set_time(ArAnimationMixer *mixer, float time)
{
    if (!mixer) return;
    mixer->time = ar_mixer__wrap_time(mixer, time);
}

static inline void ar_mixer_update(ArAnimationMixer *mixer, float delta_time)
{
    if (!mixer) return;
    ar_mixer_set_time(mixer, mixer->time + delta_time * mixer->speed);
}

static inline int ar_mixer_sample_scalar(const ArAnimationMixer *mixer, size_t track_index,
                                         float t, float *out)
{
    if (!mixer || !mixer->clip || track_index >= mixer->clip->track_count) return 0;
    return ar_track_eval_scalar(&mixer->clip->tracks[track_index], t, out);
}

static inline int ar_mixer_sample_vec3(const ArAnimationMixer *mixer, size_t track_index,
                                       float t, Vec3 *out)
{
    if (!mixer || !mixer->clip || track_index >= mixer->clip->track_count) return 0;
    return ar_track_eval_vec3(&mixer->clip->tracks[track_index], t, out);
}

typedef struct ArObject3D {
    int id;
    int parent_idx;
    Vec3 pos;
    Vec3 rot_euler;
    Vec3 scale;
    Mat4 local_mat;
    Mat4 world_mat;
    int mesh_id;
    int mat_id;
} ArObject3D;

typedef ArObject3D Object3D;

static inline void ar_object3d_init(ArObject3D *node, int id, int parent_idx)
{
    if (!node) return;
    node->id = id;
    node->parent_idx = parent_idx;
    node->pos = ar_vec3_make(0.0f, 0.0f, 0.0f);
    node->rot_euler = ar_vec3_make(0.0f, 0.0f, 0.0f);
    node->scale = ar_vec3_make(1.0f, 1.0f, 1.0f);
    node->local_mat = ar_mat4_identity();
    node->world_mat = ar_mat4_identity();
    node->mesh_id = -1;
    node->mat_id = 0;
}

static inline Mat4 ar_scene__world_recursive(const ArObject3D *nodes, int count,
                                             int idx, int depth)
{
    if (idx < 0 || idx >= count) return ar_mat4_identity();
    int parent = nodes[idx].parent_idx;
    if (parent < 0 || parent >= count) return nodes[idx].local_mat;
    if (depth >= count) return nodes[idx].local_mat;
    Mat4 parent_world = ar_scene__world_recursive(nodes, count, parent, depth + 1);
    return ar_mat4_mul(parent_world, nodes[idx].local_mat);
}

static inline void ar_scene_update_matrices(ArObject3D *nodes, int count)
{
    if (!nodes || count <= 0) return;
    for (int i = 0; i < count; i++) {
        Quat q = ar_quat_from_euler(nodes[i].rot_euler.x,
                                    nodes[i].rot_euler.y,
                                    nodes[i].rot_euler.z);
        nodes[i].local_mat = ar_mat4_compose_trs(nodes[i].pos, q, nodes[i].scale);
    }
    for (int i = 0; i < count; i++) {
        nodes[i].world_mat = ar_scene__world_recursive(nodes, count, i, 0);
    }
}

#endif /* ANIMERATTLE_AR_ANIMATION_H */
