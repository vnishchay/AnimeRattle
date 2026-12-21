#ifndef ANIMERATTLE_AR_BVH_H
#define ANIMERATTLE_AR_BVH_H

#include "ar_math.h"
#include "ar_geometry.h"
#include <stdlib.h>
#include <string.h>
#include <float.h>
#include <limits.h>

#define AR_BVH_BINS 12
#define AR_BVH_LEAF_MAX 4
#define AR_BVH_STACK_SIZE 128

typedef struct {
    Vec3 min;
    Vec3 max;
    int left;
    int right;
    int first;
    int count;
} ArBVHNode;

typedef struct {
    Triangle *tris;
    int *orig_indices;
    size_t tri_count;
    ArBVHNode *nodes;
    int node_count;
    int node_capacity;
    int root;
} ArBVH;

typedef struct {
    float t;
    float u;
    float v;
    Vec3 normal;
    Vec2 uv;
    int tri_idx;
    int mat_id;
} ArHit;

typedef ArHit ArBVHHit;

static inline ArBVH ar_bvh__empty(void)
{
    ArBVH bvh;
    bvh.tris = NULL;
    bvh.orig_indices = NULL;
    bvh.tri_count = 0;
    bvh.nodes = NULL;
    bvh.node_count = 0;
    bvh.node_capacity = 0;
    bvh.root = -1;
    return bvh;
}

static inline void ar_bvh_free(ArBVH *bvh)
{
    if (!bvh) return;
    free(bvh->tris);
    free(bvh->orig_indices);
    free(bvh->nodes);
    *bvh = ar_bvh__empty();
}

static inline void ar_bvh__tri_bounds(const Triangle *t, Vec3 *out_min, Vec3 *out_max)
{
    *out_min = ar_vec3_min(ar_vec3_min(t->v0, t->v1), t->v2);
    *out_max = ar_vec3_max(ar_vec3_max(t->v0, t->v1), t->v2);
}

static inline float ar_bvh__tri_centroid_axis(const Triangle *t, int axis)
{
    float a, b, c;
    if (axis == 0) {
        a = t->v0.x; b = t->v1.x; c = t->v2.x;
    } else if (axis == 1) {
        a = t->v0.y; b = t->v1.y; c = t->v2.y;
    } else {
        a = t->v0.z; b = t->v1.z; c = t->v2.z;
    }
    float mn = fminf(a, fminf(b, c));
    float mx = fmaxf(a, fmaxf(b, c));
    return (mn + mx) * 0.5f;
}

static inline AABB ar_bvh__node_bounds(const ArBVHNode *node)
{
    AABB b;
    b.min = node->min;
    b.max = node->max;
    return b;
}

static inline int ar_bvh__new_node(ArBVH *bvh, AABB bounds)
{
    if (bvh->node_count >= bvh->node_capacity) {
        int new_cap = bvh->node_capacity ? bvh->node_capacity * 2 : 64;
        if (new_cap < 64) new_cap = 64;
        ArBVHNode *nn = (ArBVHNode *)realloc(bvh->nodes,
                                             (size_t)new_cap * sizeof(ArBVHNode));
        if (!nn) return -1;
        bvh->nodes = nn;
        bvh->node_capacity = new_cap;
    }
    int idx = bvh->node_count++;
    bvh->nodes[idx].min = bounds.min;
    bvh->nodes[idx].max = bounds.max;
    bvh->nodes[idx].left = -1;
    bvh->nodes[idx].right = -1;
    bvh->nodes[idx].first = 0;
    bvh->nodes[idx].count = 0;
    return idx;
}

static inline void ar_bvh__swap_tris(ArBVH *bvh, int a, int b)
{
    if (a == b) return;
    Triangle tmp = bvh->tris[a];
    bvh->tris[a] = bvh->tris[b];
    bvh->tris[b] = tmp;
    int tmpi = bvh->orig_indices[a];
    bvh->orig_indices[a] = bvh->orig_indices[b];
    bvh->orig_indices[b] = tmpi;
}

static inline int ar_bvh__build_node(ArBVH *bvh, int start, int end)
{
    int count = end - start;
    if (count <= 0) return -1;

    AABB bounds = ar_aabb_empty();
    Vec3 cmin = ar_vec3_make(INFINITY, INFINITY, INFINITY);
    Vec3 cmax = ar_vec3_make(-INFINITY, -INFINITY, -INFINITY);
    for (int i = start; i < end; i++) {
        Vec3 tmin, tmax;
        ar_bvh__tri_bounds(&bvh->tris[i], &tmin, &tmax);
        ar_aabb_expand_pt(&bounds, tmin);
        ar_aabb_expand_pt(&bounds, tmax);
        Vec3 c = ar_vec3_scale(ar_vec3_add(tmin, tmax), 0.5f);
        cmin = ar_vec3_min(cmin, c);
        cmax = ar_vec3_max(cmax, c);
    }

    int node_idx = ar_bvh__new_node(bvh, bounds);
    if (node_idx < 0) return -1;

    if (count <= AR_BVH_LEAF_MAX) {
        bvh->nodes[node_idx].first = start;
        bvh->nodes[node_idx].count = count;
        return node_idx;
    }

    Vec3 cext = ar_vec3_sub(cmax, cmin);
    if (cext.x <= 1e-9f && cext.y <= 1e-9f && cext.z <= 1e-9f) {
        bvh->nodes[node_idx].first = start;
        bvh->nodes[node_idx].count = count;
        return node_idx;
    }

    int best_axis = -1;
    int best_split = -1;
    float best_cost = FLT_MAX;
    float best_cmin = 0.0f;
    float best_cmax = 0.0f;

    for (int axis = 0; axis < 3; axis++) {
        float cmin_a = (axis == 0) ? cmin.x : ((axis == 1) ? cmin.y : cmin.z);
        float cmax_a = (axis == 0) ? cmax.x : ((axis == 1) ? cmax.y : cmax.z);
        float extent = cmax_a - cmin_a;
        if (extent <= 1e-9f) continue;

        AABB bin_bounds[AR_BVH_BINS];
        int bin_counts[AR_BVH_BINS];
        float left_area[AR_BVH_BINS] = { 0 };
        int left_cnt[AR_BVH_BINS] = { 0 };
        float right_area[AR_BVH_BINS] = { 0 };
        int right_cnt[AR_BVH_BINS] = { 0 };

        for (int b = 0; b < AR_BVH_BINS; b++) {
            bin_bounds[b] = ar_aabb_empty();
            bin_counts[b] = 0;
        }

        for (int i = start; i < end; i++) {
            float cen = ar_bvh__tri_centroid_axis(&bvh->tris[i], axis);
            int bin = (int)(((cen - cmin_a) / extent) * (float)AR_BVH_BINS);
            if (bin < 0) bin = 0;
            if (bin >= AR_BVH_BINS) bin = AR_BVH_BINS - 1;
            Vec3 tmin, tmax;
            ar_bvh__tri_bounds(&bvh->tris[i], &tmin, &tmax);
            ar_aabb_expand_pt(&bin_bounds[bin], tmin);
            ar_aabb_expand_pt(&bin_bounds[bin], tmax);
            bin_counts[bin]++;
        }

        AABB acc = ar_aabb_empty();
        int cnt = 0;
        for (int s = 0; s < AR_BVH_BINS - 1; s++) {
            ar_aabb_expand_box(&acc, bin_bounds[s]);
            cnt += bin_counts[s];
            left_area[s] = ar_aabb_surface_area(acc);
            left_cnt[s] = cnt;
        }
        acc = ar_aabb_empty();
        cnt = 0;
        for (int s = AR_BVH_BINS - 2; s >= 0; s--) {
            ar_aabb_expand_box(&acc, bin_bounds[s + 1]);
            cnt += bin_counts[s + 1];
            right_area[s] = ar_aabb_surface_area(acc);
            right_cnt[s] = cnt;
        }

        for (int s = 0; s < AR_BVH_BINS - 1; s++) {
            if (left_cnt[s] == 0 || right_cnt[s] == 0) continue;
            float cost = left_area[s] * (float)left_cnt[s] +
                         right_area[s] * (float)right_cnt[s];
            if (cost < best_cost) {
                best_cost = cost;
                best_axis = axis;
                best_split = s;
                best_cmin = cmin_a;
                best_cmax = cmax_a;
            }
        }
    }

    int mid = start + count / 2;
    if (best_axis >= 0) {
        float extent = best_cmax - best_cmin;
        int i = start;
        mid = start;
        while (i < end) {
            float cen = ar_bvh__tri_centroid_axis(&bvh->tris[i], best_axis);
            int bin = (int)(((cen - best_cmin) / extent) * (float)AR_BVH_BINS);
            if (bin < 0) bin = 0;
            if (bin >= AR_BVH_BINS) bin = AR_BVH_BINS - 1;
            if (bin <= best_split) {
                ar_bvh__swap_tris(bvh, i, mid);
                mid++;
            }
            i++;
        }
        if (mid == start || mid == end) mid = start + count / 2;
    } else {
        int axis = 0;
        float extent = cext.x;
        if (cext.y > extent) { axis = 1; extent = cext.y; }
        if (cext.z > extent) { axis = 2; extent = cext.z; }
        if (extent > 1e-12f) {
            float base = (axis == 0) ? cmin.x : ((axis == 1) ? cmin.y : cmin.z);
            float split_val = base + extent * 0.5f;
            int i = start;
            mid = start;
            while (i < end) {
                float cen = ar_bvh__tri_centroid_axis(&bvh->tris[i], axis);
                if (cen <= split_val) {
                    ar_bvh__swap_tris(bvh, i, mid);
                    mid++;
                }
                i++;
            }
            if (mid == start || mid == end) mid = start + count / 2;
        }
    }

    int left = ar_bvh__build_node(bvh, start, mid);
    int right = (left >= 0) ? ar_bvh__build_node(bvh, mid, end) : -1;
    if (left < 0 || right < 0) {
        bvh->nodes[node_idx].left = -1;
        bvh->nodes[node_idx].right = -1;
        bvh->nodes[node_idx].first = start;
        bvh->nodes[node_idx].count = count;
        return node_idx;
    }

    bvh->nodes[node_idx].left = left;
    bvh->nodes[node_idx].right = right;
    bvh->nodes[node_idx].first = 0;
    bvh->nodes[node_idx].count = 0;
    return node_idx;
}

static inline ArBVH ar_bvh_build(const Triangle *tris, size_t tri_count)
{
    ArBVH bvh = ar_bvh__empty();
    if (!tris || tri_count == 0 || tri_count > (size_t)INT_MAX) return bvh;

    bvh.tris = (Triangle *)malloc(tri_count * sizeof(Triangle));
    bvh.orig_indices = (int *)malloc(tri_count * sizeof(int));
    if (!bvh.tris || !bvh.orig_indices) {
        ar_bvh_free(&bvh);
        return bvh;
    }
    memcpy(bvh.tris, tris, tri_count * sizeof(Triangle));
    for (size_t i = 0; i < tri_count; i++) {
        bvh.orig_indices[i] = (int)i;
    }
    bvh.tri_count = tri_count;
    bvh.root = ar_bvh__build_node(&bvh, 0, (int)tri_count);
    if (bvh.root < 0) {
        ar_bvh_free(&bvh);
    }
    return bvh;
}

static inline int ar_bvh__moller_trumbore(const Triangle *tri, const Ray *ray,
                                          float t_min, float t_max,
                                          float *out_t, float *out_u, float *out_v)
{
    Vec3 e1 = ar_vec3_sub(tri->v1, tri->v0);
    Vec3 e2 = ar_vec3_sub(tri->v2, tri->v0);
    Vec3 pvec = ar_vec3_cross(ray->dir, e2);
    float det = ar_vec3_dot(e1, pvec);
    if (fabsf(det) < 1e-12f) return 0;
    float inv_det = 1.0f / det;

    Vec3 tvec = ar_vec3_sub(ray->origin, tri->v0);
    float u = ar_vec3_dot(tvec, pvec) * inv_det;
    if (u < 0.0f || u > 1.0f) return 0;

    Vec3 qvec = ar_vec3_cross(tvec, e1);
    float v = ar_vec3_dot(ray->dir, qvec) * inv_det;
    if (v < 0.0f || u + v > 1.0f) return 0;

    float t = ar_vec3_dot(e2, qvec) * inv_det;
    if (t <= t_min || t >= t_max) return 0;

    *out_t = t;
    *out_u = u;
    *out_v = v;
    return 1;
}

static inline int ar_bvh_intersect(const ArBVH *bvh, Ray ray, float t_min, float t_max,
                                   ArHit *hit)
{
    if (!bvh || !hit || bvh->root < 0 || t_min > t_max) return 0;

    float root_tmin, root_tmax;
    if (!ar_aabb_intersect_slab(ar_bvh__node_bounds(&bvh->nodes[bvh->root]), ray,
                                t_min, t_max, &root_tmin, &root_tmax)) {
        return 0;
    }

    int stack[AR_BVH_STACK_SIZE];
    int sp = 0;
    stack[sp++] = bvh->root;

    int found = 0;
    float best_t = t_max;
    ArHit best;
    memset(&best, 0, sizeof(best));

    while (sp > 0) {
        int ni = stack[--sp];
        const ArBVHNode *node = &bvh->nodes[ni];

        float ntmin, ntmax;
        if (!ar_aabb_intersect_slab(ar_bvh__node_bounds(node), ray,
                                    t_min, best_t, &ntmin, &ntmax)) {
            continue;
        }

        if (node->count > 0) {
            int first = node->first;
            int last = first + node->count;
            for (int i = first; i < last; i++) {
                float ht, hu, hv;
                if (!ar_bvh__moller_trumbore(&bvh->tris[i], &ray, t_min, best_t,
                                             &ht, &hu, &hv)) {
                    continue;
                }
                best_t = ht;
                const Triangle *tr = &bvh->tris[i];
                float w = 1.0f - hu - hv;
                Vec3 n = ar_vec3_add(
                    ar_vec3_add(ar_vec3_scale(tr->n0, w), ar_vec3_scale(tr->n1, hu)),
                    ar_vec3_scale(tr->n2, hv));
                float nlen = ar_vec3_length(n);
                if (nlen < 1e-12f) {
                    Vec3 e1 = ar_vec3_sub(tr->v1, tr->v0);
                    Vec3 e2 = ar_vec3_sub(tr->v2, tr->v0);
                    n = ar_vec3_normalize(ar_vec3_cross(e1, e2));
                } else {
                    n = ar_vec3_scale(n, 1.0f / nlen);
                }

                best.t = ht;
                best.u = hu;
                best.v = hv;
                best.normal = n;
                best.uv = ar_vec2_make(tr->uv0.x * w + tr->uv1.x * hu + tr->uv2.x * hv,
                                       tr->uv0.y * w + tr->uv1.y * hu + tr->uv2.y * hv);
                best.tri_idx = bvh->orig_indices[i];
                best.mat_id = tr->mat_id;
                found = 1;
            }
        } else {
            int c0 = node->left;
            int c1 = node->right;
            if (c0 < 0 || c1 < 0) continue;

            float t0min = 0.0f, t0max = 0.0f;
            float t1min = 0.0f, t1max = 0.0f;
            int h0 = ar_aabb_intersect_slab(ar_bvh__node_bounds(&bvh->nodes[c0]), ray,
                                            t_min, best_t, &t0min, &t0max);
            int h1 = ar_aabb_intersect_slab(ar_bvh__node_bounds(&bvh->nodes[c1]), ray,
                                            t_min, best_t, &t1min, &t1max);

            if (h0 && h1) {
                if (sp + 2 <= AR_BVH_STACK_SIZE) {
                    if (t0min < t1min) {
                        stack[sp++] = c1;
                        stack[sp++] = c0;
                    } else {
                        stack[sp++] = c0;
                        stack[sp++] = c1;
                    }
                }
            } else if (h0) {
                if (sp < AR_BVH_STACK_SIZE) stack[sp++] = c0;
            } else if (h1) {
                if (sp < AR_BVH_STACK_SIZE) stack[sp++] = c1;
            }
        }
    }

    if (found) *hit = best;
    return found;
}

static inline int ar_bvh_occluded_range(const ArBVH *bvh, Ray ray,
                                        float t_min, float t_max)
{
    if (!bvh || bvh->root < 0 || t_min > t_max) return 0;

    float root_tmin, root_tmax;
    if (!ar_aabb_intersect_slab(ar_bvh__node_bounds(&bvh->nodes[bvh->root]), ray,
                                t_min, t_max, &root_tmin, &root_tmax)) {
        return 0;
    }

    int stack[AR_BVH_STACK_SIZE];
    int sp = 0;
    stack[sp++] = bvh->root;

    while (sp > 0) {
        int ni = stack[--sp];
        const ArBVHNode *node = &bvh->nodes[ni];

        float ntmin, ntmax;
        if (!ar_aabb_intersect_slab(ar_bvh__node_bounds(node), ray,
                                    t_min, t_max, &ntmin, &ntmax)) {
            continue;
        }

        if (node->count > 0) {
            int first = node->first;
            int last = first + node->count;
            for (int i = first; i < last; i++) {
                float ht, hu, hv;
                if (ar_bvh__moller_trumbore(&bvh->tris[i], &ray, t_min, t_max,
                                            &ht, &hu, &hv)) {
                    return 1;
                }
            }
        } else {
            if (node->left >= 0 && sp < AR_BVH_STACK_SIZE) stack[sp++] = node->left;
            if (node->right >= 0 && sp < AR_BVH_STACK_SIZE) stack[sp++] = node->right;
        }
    }
    return 0;
}

static inline int ar_bvh_occluded(const ArBVH *bvh, Ray ray, float t_max)
{
    return ar_bvh_occluded_range(bvh, ray, 1e-5f, t_max);
}

#endif /* ANIMERATTLE_AR_BVH_H */
