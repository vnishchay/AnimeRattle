// AnimeRattle OpenCL 3.0 GPU Path-Tracer Kernel
// Runs on Intel Arc / Arrow Lake-P (128 CUs), NVIDIA, and AMD GPUs.
// Full visual parity with studio_engine.rt:
//   - 6 analytic primitives (ellipsoid, box, cylinder, capsule, cone, round_box) in TLAS BVH
//   - Instanced & direct Triangle Meshes in BLAS BVH
//   - GGX PBR + toon_flat 2-tone cel + ink_outline + live_face (eyes, brows, blink, grin/shock/grief)
//   - Bilinear Texture2D + bump mapping + volumetric glow + glass Fresnel + shadows + AO + DoF + sky + fog + ACES bloom

typedef struct __attribute__((aligned(16))) {
    float4 v0; // albedo.rgb, roughness
    float4 v1; // emissive.rgb, emissive_strength
    float4 v2; // metalness, transmission, ior, opacity
    float4 v3; // vol_falloff, bump_strength, uv_scale, ink_outline
    float4 v4; // face_eye_col.rgb, face_glow_eyes
    float4 v5; // face_viseme, face_blink, water_wave, pad
    int4   i6; // tex_id, face_mood, pattern, flags (blend_mode | tex_map<<4 | toon_flat<<8)
} GpuMat;

typedef struct __attribute__((aligned(16))) {
    float4 center_kind; // xyz, as_float(kind)
    float4 rot_ex_bev;  // xyz, bevel
    float4 rot_ey;      // xyz, 0
    float4 rot_ez;      // xyz, 0
    float4 ext;         // xyz, 0
    GpuMat mat;
} GpuMesh;

typedef struct __attribute__((aligned(16))) {
    float4 v0_u0;
    float4 v1_v0;
    float4 v2_u1;
    float4 n0_v1;
    float4 n1_u2;
    float4 n2_v2;
    GpuMat mat;
} GpuTri;

typedef struct __attribute__((aligned(16))) {
    float4 mn_left;    // xyz, as_float(left)
    float4 mx_right;   // xyz, as_float(right)
    uint4  leaf_info;  // start, count, 0, 0
} GpuBvhNode;

typedef struct __attribute__((aligned(16))) {
    float4 pos_proto;    // xyz, as_float(proto_id)
    float4 rot_ex_ovr;   // xyz, as_float(has_override)
    float4 rot_ey;
    float4 rot_ez;
    float4 scale;
    float4 inv_scale;
    float4 aabb_mn;
    float4 aabb_mx;
} GpuInstance;

typedef struct __attribute__((aligned(16))) {
    float4 pos_int; // xyz, intensity
    float4 col_pad; // rgb, 0
} GpuPointLight;

typedef struct __attribute__((aligned(16))) {
    float4 pos_rx;    // xyz, rx
    float4 rz_str;    // rz, strength, 0, 0
} GpuAO;

typedef struct __attribute__((aligned(16))) {
    uint4 info; // byte_offset, width, height, 0
} GpuTexMeta;

typedef struct __attribute__((aligned(16))) {
    int4 info; // tri_offset, node_offset, root, 0
} GpuProtoMeta;

typedef struct __attribute__((aligned(16))) {
    float4 cam_pos;
    float4 cam_fwd;
    float4 cam_rgt;
    float4 cam_up;
    float4 cam_params;   // half_w, half_h, aperture, focus_dist
    float4 sun_dir_int;  // xyz, intensity
    float4 sun_col_soft; // rgb, softness
    float4 rim_dir_int;  // xyz, intensity
    float4 rim_col_exp;  // rgb, sky_tex_exposure
    float4 amb_sky;      // rgb, sky_preset (as_float)
    float4 amb_gnd;      // rgb, sky_tex (as_float)
    float4 sky_hor;      // rgb, fog_use_custom (as_float)
    float4 sky_zen;      // rgb, time
    float4 fog_params;   // density, height_falloff, base_height, aerial_perspective
    float4 fog_col_blm;  // rgb, bloom_strength
    float4 post_params;  // bloom_threshold, vignette, pad, pad
    int4   counts0;      // width, height, spp, n_meshes
    int4   counts1;      // mesh_bvh_root, n_instances, direct_bvh_root, n_point_lights
    int4   counts2;      // n_ao_blobs, n_textures, 0, 0
} FrameUniforms;

inline float clamp01(float x) { return clamp(x, 0.0f, 1.0f); }

inline uint wang_hash(uint s) {
    s = (s ^ 61u) ^ (s >> 16);
    s *= 9u;
    s = s ^ (s >> 4);
    s *= 0x27d4eb2du;
    s = s ^ (s >> 15);
    return s;
}

inline float rand01(uint* state) {
    *state = wang_hash(*state);
    return (float)(*state & 0x00FFFFFFu) * (1.0f / 16777216.0f);
}

inline float3 rot_mul(float3 ex, float3 ey, float3 ez, float3 v) {
    return ex * v.x + ey * v.y + ez * v.z;
}

inline float3 rot_tmul(float3 ex, float3 ey, float3 ez, float3 v) {
    return (float3)(dot(v, ex), dot(v, ey), dot(v, ez));
}

inline bool hit_aabb(float3 mn, float3 mx, float3 ro, float3 inv_rd, float t_max) {
    float3 t0 = (mn - ro) * inv_rd;
    float3 t1 = (mx - ro) * inv_rd;
    float3 tmin = fmin(t0, t1);
    float3 tmax = fmax(t0, t1);
    float tn = fmax(fmax(tmin.x, tmin.y), fmax(tmin.z, 0.0002f));
    float tf = fmin(fmin(tmax.x, tmax.y), fmin(tmax.z, t_max));
    return tf >= tn;
}

// Hash & 2D value noise for procedural sky clouds & subtle bump
inline float hash21(float2 p) {
    float h = dot(p, (float2)(127.1f, 311.7f));
    float s = sin(h) * 43758.5453f;
    return s - floor(s);
}

inline float noise2d(float2 p) {
    float2 i = floor(p);
    float2 f = p - i;
    float2 u = f * f * (3.0f - 2.0f * f);
    float a = hash21(i);
    float b = hash21(i + (float2)(1.0f, 0.0f));
    float c = hash21(i + (float2)(0.0f, 1.0f));
    float d = hash21(i + (float2)(1.0f, 1.0f));
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

inline float fbm2d(float2 p) {
    float v = 0.0f, a = 0.5f;
    for (int i = 0; i < 4; i++) {
        v += a * noise2d(p);
        p = p * 2.03f + (float2)(17.3f, 9.1f);
        a *= 0.5f;
    }
    return v;
}

// Sample Texture2D RGBA8 with bilinear wrap
inline float4 sample_tex(
    int tex_id, float u, float v,
    __global const GpuTexMeta* tex_meta,
    __global const uchar* tex_data,
    int n_textures
) {
    if (tex_id < 0 || tex_id >= n_textures) return (float4)(1.0f, 1.0f, 1.0f, 1.0f);
    uint4 info = tex_meta[tex_id].info;
    int w = (int)info.y;
    int h = (int)info.z;
    if (w <= 0 || h <= 0) return (float4)(1.0f, 1.0f, 1.0f, 1.0f);
    uint base = info.x;
    float fu = u - floor(u);
    float fv = v - floor(v);
    float px = fu * (float)w - 0.5f;
    float py = fv * (float)h - 0.5f;
    int x0 = ((int)floor(px) % w + w) % w;
    int y0 = ((int)floor(py) % h + h) % h;
    int x1 = (x0 + 1) % w;
    int y1 = (y0 + 1) % h;
    float tx = px - floor(px);
    float ty = py - floor(py);
    uint o00 = base + (uint)((y0 * w + x0) * 4);
    uint o10 = base + (uint)((y0 * w + x1) * 4);
    uint o01 = base + (uint)((y1 * w + x0) * 4);
    uint o11 = base + (uint)((y1 * w + x1) * 4);
    const float inv255 = 1.0f / 255.0f;
    float4 c00 = (float4)(tex_data[o00], tex_data[o00+1], tex_data[o00+2], tex_data[o00+3]) * inv255;
    float4 c10 = (float4)(tex_data[o10], tex_data[o10+1], tex_data[o10+2], tex_data[o10+3]) * inv255;
    float4 c01 = (float4)(tex_data[o01], tex_data[o01+1], tex_data[o01+2], tex_data[o01+3]) * inv255;
    float4 c11 = (float4)(tex_data[o11], tex_data[o11+1], tex_data[o11+2], tex_data[o11+3]) * inv255;
    // sRGB -> linear on RGB
    c00.xyz = c00.xyz * c00.xyz;
    c10.xyz = c10.xyz * c10.xyz;
    c01.xyz = c01.xyz * c01.xyz;
    c11.xyz = c11.xyz * c11.xyz;
    return mix(mix(c00, c10, tx), mix(c01, c11, tx), ty);
}

// ============================================================================
// Analytic Primitive Intersectors (Exact match with studio_engine.rt kinds 0..5)
// ============================================================================
inline float hit_mesh_prim(
    const GpuMesh m, float3 ro_w, float3 rd_w, float t_max,
    float3* out_n, float3* out_lp, float2* out_uv
) {
    uint kind = as_uint(m.center_kind.w);
    float3 c = m.center_kind.xyz;
    float3 ex = m.rot_ex_bev.xyz;
    float3 ey = m.rot_ey.xyz;
    float3 ez = m.rot_ez.xyz;
    float3 ext = m.ext.xyz;
    float bev = m.rot_ex_bev.w;

    float3 d0 = ro_w - c;
    float3 ro = rot_tmul(ex, ey, ez, d0);
    float3 rd = rot_tmul(ex, ey, ez, rd_w);

    float t = -1.0f;
    float3 ln = (float3)(0.0f, 1.0f, 0.0f);

    if (kind == 0u) {
        // Ellipsoid
        float3 inv_e = 1.0f / fmax(ext, (float3)(1e-4f));
        float3 qo = ro * inv_e;
        float3 qd = rd * inv_e;
        float a = dot(qd, qd);
        float b = dot(qo, qd);
        float cc = dot(qo, qo) - 1.0f;
        float disc = b * b - a * cc;
        if (disc >= 0.0f) {
            float sd = sqrt(disc);
            float t0 = (-b - sd) / a;
            float t1 = (-b + sd) / a;
            t = (t0 > 0.0003f) ? t0 : ((t1 > 0.0003f) ? t1 : -1.0f);
            if (t > 0.0f && t < t_max) {
                float3 lp = ro + rd * t;
                ln = normalize(lp * inv_e * inv_e);
            }
        }
    } else if (kind == 1u || kind == 5u) {
        // Box & RoundBox (fast exact box intersection with smooth beveled edge normal for kind==5)
        float3 inv_d = (float3)(
            fabs(rd.x) > 1e-8f ? 1.0f / rd.x : 1e8f,
            fabs(rd.y) > 1e-8f ? 1.0f / rd.y : 1e8f,
            fabs(rd.z) > 1e-8f ? 1.0f / rd.z : 1e8f
        );
        float3 t0 = (-ext - ro) * inv_d;
        float3 t1 = (ext - ro) * inv_d;
        float3 tmin = fmin(t0, t1);
        float3 tmax = fmax(t0, t1);
        float tn = fmax(fmax(tmin.x, tmin.y), tmin.z);
        float tf = fmin(fmin(tmax.x, tmax.y), tmax.z);
        if (tf >= fmax(tn, 0.0003f)) {
            t = (tn > 0.0003f) ? tn : tf;
            if (t < t_max) {
                float3 lp = ro + rd * t;
                if (kind == 5u && bev > 1e-4f) {
                    float3 inner = fmax(ext - (float3)(bev), (float3)(1e-4f));
                    float3 q = fabs(lp) - inner;
                    float3 g = fmax(q, (float3)(0.0f));
                    if (dot(g, g) > 1e-8f) {
                        ln = normalize(copysign(g, lp));
                    } else {
                        float3 r = fabs(lp) / fmax(ext, (float3)(1e-4f));
                        if (r.x >= r.y && r.x >= r.z) ln = (float3)(lp.x > 0.0f ? 1.0f : -1.0f, 0.0f, 0.0f);
                        else if (r.y >= r.z) ln = (float3)(0.0f, lp.y > 0.0f ? 1.0f : -1.0f, 0.0f);
                        else ln = (float3)(0.0f, 0.0f, lp.z > 0.0f ? 1.0f : -1.0f);
                    }
                } else {
                    float3 r = fabs(lp) / fmax(ext, (float3)(1e-4f));
                    if (r.x >= r.y && r.x >= r.z) ln = (float3)(lp.x > 0.0f ? 1.0f : -1.0f, 0.0f, 0.0f);
                    else if (r.y >= r.z) ln = (float3)(0.0f, lp.y > 0.0f ? 1.0f : -1.0f, 0.0f);
                    else ln = (float3)(0.0f, 0.0f, lp.z > 0.0f ? 1.0f : -1.0f);
                }
            }
        }
    } else if (kind == 2u) {
        // Cylinder along local Y: radius = ext.x, half_h = ext.y
        float r = ext.x, hh = ext.y;
        float best = t_max;
        float a = rd.x * rd.x + rd.z * rd.z;
        if (a > 1e-9f) {
            float b = ro.x * rd.x + ro.z * rd.z;
            float cc = ro.x * ro.x + ro.z * ro.z - r * r;
            float disc = b * b - a * cc;
            if (disc >= 0.0f) {
                float sd = sqrt(disc);
                float ts0 = (-b - sd) / a;
                float ts1 = (-b + sd) / a;
                float ts = (ts0 > 0.0003f) ? ts0 : ts1;
                if (ts > 0.0003f && ts < best) {
                    float y = ro.y + rd.y * ts;
                    if (fabs(y) <= hh) {
                        best = ts;
                        float3 lp = ro + rd * ts;
                        ln = normalize((float3)(lp.x, 0.0f, lp.z));
                    }
                }
            }
        }
        if (fabs(rd.y) > 1e-8f) {
            for (int cap = -1; cap <= 1; cap += 2) {
                float tc = ((float)cap * hh - ro.y) / rd.y;
                if (tc > 0.0003f && tc < best) {
                    float x = ro.x + rd.x * tc;
                    float z = ro.z + rd.z * tc;
                    if (x * x + z * z <= r * r) {
                        best = tc;
                        ln = (float3)(0.0f, (float)cap, 0.0f);
                    }
                }
            }
        }
        if (best < t_max) t = best;
    } else if (kind == 3u) {
        // Capsule along local Y: radius = ext.x, half_seg = bev
        float r = ext.x, hs = bev;
        float best = t_max;
        // Cylinder barrel
        float a = rd.x * rd.x + rd.z * rd.z;
        if (a > 1e-9f && hs > 0.0f) {
            float b = ro.x * rd.x + ro.z * rd.z;
            float cc = ro.x * ro.x + ro.z * ro.z - r * r;
            float disc = b * b - a * cc;
            if (disc >= 0.0f) {
                float sd = sqrt(disc);
                float ts = (-b - sd) / a;
                if (ts <= 0.0003f) ts = (-b + sd) / a;
                if (ts > 0.0003f && ts < best) {
                    float y = ro.y + rd.y * ts;
                    if (fabs(y) <= hs) {
                        best = ts;
                        float3 lp = ro + rd * ts;
                        ln = normalize((float3)(lp.x, 0.0f, lp.z));
                    }
                }
            }
        }
        // End-cap spheres
        for (int sgn = -1; sgn <= 1; sgn += 2) {
            float3 sc = (float3)(0.0f, (float)sgn * hs, 0.0f);
            float3 oc = ro - sc;
            float qa = dot(rd, rd);
            float qb = dot(oc, rd);
            float qc = dot(oc, oc) - r * r;
            float disc = qb * qb - qa * qc;
            if (disc >= 0.0f) {
                float sd = sqrt(disc);
                float ts = (-qb - sd) / qa;
                if (ts <= 0.0003f) ts = (-qb + sd) / qa;
                if (ts > 0.0003f && ts < best) {
                    best = ts;
                    ln = normalize((ro + rd * ts) - sc);
                }
            }
        }
        if (best < t_max) t = best;
    } else if (kind == 4u) {
        // Cone: base at y = -hh with radius r, apex at y = +hh
        float r = ext.x, hh = ext.y;
        float best = t_max;
        float k = r / (2.0f * hh);
        float k2 = k * k;
        float oy = ro.y - hh;
        float a = rd.x * rd.x + rd.z * rd.z - k2 * rd.y * rd.y;
        float b = ro.x * rd.x + ro.z * rd.z - k2 * oy * rd.y;
        float cc = ro.x * ro.x + ro.z * ro.z - k2 * oy * oy;
        float disc = b * b - a * cc;
        if (disc >= 0.0f && fabs(a) > 1e-9f) {
            float sd = sqrt(disc);
            float ts0 = (-b - sd) / a;
            float ts1 = (-b + sd) / a;
            for (int k_i = 0; k_i < 2; k_i++) {
                float ts = (k_i == 0) ? ts0 : ts1;
                if (ts > 0.0003f && ts < best) {
                    float y = ro.y + rd.y * ts;
                    if (y >= -hh && y <= hh) {
                        best = ts;
                        float3 lp = ro + rd * ts;
                        float rr = sqrt(lp.x * lp.x + lp.z * lp.z) + 1e-6f;
                        ln = normalize((float3)(lp.x / rr, k, lp.z / rr));
                    }
                }
            }
        }
        if (fabs(rd.y) > 1e-8f) {
            float tc = (-hh - ro.y) / rd.y;
            if (tc > 0.0003f && tc < best) {
                float x = ro.x + rd.x * tc;
                float z = ro.z + rd.z * tc;
                if (x * x + z * z <= r * r) {
                    best = tc;
                    ln = (float3)(0.0f, -1.0f, 0.0f);
                }
            }
        }
        if (best < t_max) t = best;
    }

    if (t > 0.0003f && t < t_max) {
        float3 lp = ro + rd * t;
        *out_lp = lp;
        *out_n = normalize(rot_mul(ex, ey, ez, ln));
        // Box/planar UV matching studio_engine.rt
        float3 an = fabs(ln);
        float2 uv;
        if (an.y >= an.x && an.y >= an.z) uv = (float2)(lp.x, lp.z) * 0.16f;
        else if (an.x >= an.z) uv = (float2)(lp.z, lp.y) * 0.16f;
        else uv = (float2)(lp.x, lp.y) * 0.16f;
        *out_uv = uv;
        return t;
    }
    return -1.0f;
}

// ============================================================================
// Triangle & BVH Intersectors
// ============================================================================
inline float hit_tri(const GpuTri tr, float3 ro, float3 rd, float t_max, float3* out_n, float2* out_uv) {
    float3 v0 = tr.v0_u0.xyz;
    float3 v1 = tr.v1_v0.xyz;
    float3 v2 = tr.v2_u1.xyz;
    float3 e1 = v1 - v0;
    float3 e2 = v2 - v0;
    float3 pvec = cross(rd, e2);
    float det = dot(e1, pvec);
    if (fabs(det) < 1e-9f) return -1.0f;
    float inv_det = 1.0f / det;
    float3 tvec = ro - v0;
    float u = dot(tvec, pvec) * inv_det;
    if (u < -1e-6f || u > 1.0f + 1e-6f) return -1.0f;
    float3 qvec = cross(tvec, e1);
    float v = dot(rd, qvec) * inv_det;
    if (v < -1e-6f || u + v > 1.0f + 1e-6f) return -1.0f;
    float t = dot(e2, qvec) * inv_det;
    if (t <= 0.0003f || t >= t_max) return -1.0f;
    float w = 1.0f - u - v;
    float3 n = normalize(tr.n0_v1.xyz * w + tr.n1_u2.xyz * u + tr.n2_v2.xyz * v);
    if (dot(n, rd) > 0.0f) n = -n;
    *out_n = n;
    *out_uv = (float2)(
        tr.v0_u0.w * w + tr.v2_u1.w * u + tr.n1_u2.w * v,
        tr.v1_v0.w * w + tr.n0_v1.w * u + tr.n2_v2.w * v
    );
    return t;
}

typedef struct {
    float  t;
    float3 n;
    float3 lp;
    float2 uv;
    GpuMat mat;
    int    hit;
} HitRec;

inline void trace_tri_bvh(
    __global const GpuTri* tris,
    __global const GpuBvhNode* nodes,
    int tri_off, int node_off, int root,
    float3 ro, float3 rd, float3 inv_rd,
    HitRec* rec, bool any_hit
) {
    if (root < 0) return;
    int stack[48];
    int sp = 0;
    stack[sp++] = root;
    while (sp > 0) {
        int ni = stack[--sp];
        GpuBvhNode nd = nodes[node_off + ni];
        if (!hit_aabb(nd.mn_left.xyz, nd.mx_right.xyz, ro, inv_rd, rec->t)) continue;
        int left = as_int(nd.mn_left.w);
        int right = as_int(nd.mx_right.w);
        if (nd.leaf_info.y > 0u) {
            uint st = nd.leaf_info.x;
            uint cnt = nd.leaf_info.y;
            for (uint i = 0u; i < cnt; i++) {
                GpuTri tr = tris[tri_off + (int)(st + i)];
                float3 tn; float2 tuv;
                float th = hit_tri(tr, ro, rd, rec->t, &tn, &tuv);
                if (th > 0.0f) {
                    rec->t = th;
                    rec->n = tn;
                    rec->lp = ro + rd * th;
                    rec->uv = tuv;
                    rec->mat = tr.mat;
                    rec->hit = 1;
                    if (any_hit) return;
                }
            }
        } else {
            if (right >= 0 && sp < 48) stack[sp++] = right;
            if (left >= 0 && sp < 48) stack[sp++] = left;
        }
    }
}

inline void trace_scene(
    float3 ro, float3 rd, float t_max, bool any_hit,
    const FrameUniforms U,
    __global const GpuMesh* meshes,
    __global const GpuBvhNode* mesh_nodes,
    __global const GpuInstance* instances,
    __global const GpuProtoMeta* proto_meta,
    __global const GpuTri* proto_tris,
    __global const GpuBvhNode* proto_nodes,
    __global const GpuTri* direct_tris,
    __global const GpuBvhNode* direct_nodes,
    HitRec* rec
) {
    rec->t = t_max;
    rec->hit = 0;
    float3 inv_rd = (float3)(
        fabs(rd.x) > 1e-8f ? 1.0f / rd.x : 1e8f,
        fabs(rd.y) > 1e-8f ? 1.0f / rd.y : 1e8f,
        fabs(rd.z) > 1e-8f ? 1.0f / rd.z : 1e8f
    );

    // 1. Analytic Primitives TLAS BVH
    int mroot = U.counts1.x;
    if (mroot >= 0) {
        int stack[48];
        int sp = 0;
        stack[sp++] = mroot;
        while (sp > 0) {
            int ni = stack[--sp];
            GpuBvhNode nd = mesh_nodes[ni];
            if (!hit_aabb(nd.mn_left.xyz, nd.mx_right.xyz, ro, inv_rd, rec->t)) continue;
            int left = as_int(nd.mn_left.w);
            int right = as_int(nd.mx_right.w);
            if (nd.leaf_info.y > 0u) {
                uint st = nd.leaf_info.x;
                uint cnt = nd.leaf_info.y;
                for (uint i = 0u; i < cnt; i++) {
                    GpuMesh m = meshes[st + i];
                    // Skip volumetric/emissive-only meshes during shadow rays
                    if (any_hit && ((m.mat.i6.w & 0xF) != 0)) continue;
                    float3 mn, mlp; float2 muv;
                    float th = hit_mesh_prim(m, ro, rd, rec->t, &mn, &mlp, &muv);
                    if (th > 0.0f) {
                        rec->t = th;
                        rec->n = mn;
                        rec->lp = mlp;
                        rec->uv = muv;
                        rec->mat = m.mat;
                        rec->hit = 1;
                        if (any_hit) return;
                    }
                }
            } else {
                if (right >= 0 && sp < 48) stack[sp++] = right;
                if (left >= 0 && sp < 48) stack[sp++] = left;
            }
        }
    }

    // 2. Instanced .OBJ/.MTL Proto Meshes
    int n_inst = U.counts1.y;
    for (int ii = 0; ii < n_inst; ii++) {
        GpuInstance inst = instances[ii];
        if (!hit_aabb(inst.aabb_mn.xyz, inst.aabb_mx.xyz, ro, inv_rd, rec->t)) continue;
        int pid = (int)as_uint(inst.pos_proto.w);
        int4 pm = proto_meta[pid].info;
        float3 d0 = ro - inst.pos_proto.xyz;
        float3 lro = rot_tmul(inst.rot_ex_ovr.xyz, inst.rot_ey.xyz, inst.rot_ez.xyz, d0) * inst.inv_scale.xyz;
        float3 lrd = rot_tmul(inst.rot_ex_ovr.xyz, inst.rot_ey.xyz, inst.rot_ez.xyz, rd) * inst.inv_scale.xyz;
        float3 linv = (float3)(
            fabs(lrd.x) > 1e-8f ? 1.0f / lrd.x : 1e8f,
            fabs(lrd.y) > 1e-8f ? 1.0f / lrd.y : 1e8f,
            fabs(lrd.z) > 1e-8f ? 1.0f / lrd.z : 1e8f
        );
        HitRec irec;
        irec.t = rec->t;
        irec.hit = 0;
        trace_tri_bvh(proto_tris, proto_nodes, pm.x, pm.y, pm.z, lro, lrd, linv, &irec, any_hit);
        if (irec.hit && irec.t < rec->t) {
            rec->t = irec.t;
            rec->n = normalize(rot_mul(inst.rot_ex_ovr.xyz, inst.rot_ey.xyz, inst.rot_ez.xyz, irec.n * inst.inv_scale.xyz));
            if (dot(rec->n, rd) > 0.0f) rec->n = -rec->n;
            rec->lp = irec.lp;
            rec->uv = irec.uv;
            rec->mat = irec.mat;
            rec->hit = 1;
            if (any_hit) return;
        }
    }

    // 3. Direct Dynamic TriMeshes (if any)
    int droot = U.counts1.z;
    if (droot >= 0) {
        trace_tri_bvh(direct_tris, direct_nodes, 0, 0, droot, ro, rd, inv_rd, rec, any_hit);
    }
}

// ============================================================================
// Live 3D-Projected Cartoon Face Evaluator (Exact match with studio_engine.rt!)
// ============================================================================
inline float3 eval_live_face(float3 base_col, float3 lp, GpuMat m, float3* out_emissive) {
    int mood = m.i6.y;
    if (mood == 0 || lp.z <= 0.0f) return base_col;
    float rlen = length(lp) + 1e-6f;
    float fx = lp.x / rlen;
    float fy = lp.y / rlen;
    float3 col = base_col;
    float3 ink = (float3)(0.02f, 0.02f, 0.03f);
    float3 eye_c = m.v4.xyz;
    float glow = m.v4.w;
    float blink = m.v5.y;
    float viseme = m.v5.x;

    // 1. Eyes
    float ex_l = fx + 0.19f;
    float ex_r = fx - 0.19f;
    float ey = fy - 0.06f;

    if (mood == 5) {
        // RICKS_MOOD_GRIN: signature @ricksclips3000 squinting ^ ^ eyes + bold brows + big white toothy grin!
        float dl = fabs(ey - (0.045f - ex_l * ex_l * 3.8f));
        float dr = fabs(ey - (0.045f - ex_r * ex_r * 3.8f));
        if ((fabs(ex_l) < 0.11f && dl < 0.024f) || (fabs(ex_r) < 0.11f && dr < 0.024f)) {
            return ink;
        }
        // Bold happy eyebrows
        float by_l = fy - 0.20f;
        if ((fabs(ex_l) < 0.13f && fabs(by_l) < 0.026f) || (fabs(ex_r) < 0.13f && fabs(by_l) < 0.026f)) {
            return ink;
        }
        // Big D-shaped white toothy grin
        float my = fy + 0.14f;
        if (fabs(fx) < 0.24f && my < 0.045f && my > -0.145f + fx * fx * 2.2f) {
            // Black mouth outline
            float top_d = fabs(my - 0.045f);
            float bot_d = fabs(my - (-0.145f + fx * fx * 2.2f));
            if (top_d < 0.022f || bot_d < 0.024f || fabs(fx) > 0.215f) return ink;
            // Crisp white teeth with horizontal & vertical tooth grid lines
            if (fabs(my + 0.025f) < 0.011f || fabs(fx) < 0.009f || fabs(fabs(fx) - 0.10f) < 0.009f) return ink;
            return (float3)(0.99f, 0.99f, 1.0f);
        }
        return col;
    }

    // Standard expressive eyes (white sclera + dark iris/pupil)
    float eye_ry = mix(0.095f, 0.016f, blink);
    float d2_l = (ex_l * ex_l) / (0.088f * 0.088f) + (ey * ey) / (eye_ry * eye_ry);
    float d2_r = (ex_r * ex_r) / (0.088f * 0.088f) + (ey * ey) / (eye_ry * eye_ry);
    if (d2_l < 1.0f || d2_r < 1.0f) {
        if (blink > 0.7f) return ink;
        float d2 = fmin(d2_l, d2_r);
        if (d2 > 0.72f) return ink;
        float px = (d2_l < d2_r) ? ex_l : ex_r;
        float pd2 = px * px + ey * ey;
        if (pd2 < 0.038f * 0.038f) {
            if (glow > 0.1f) *out_emissive += eye_c * glow;
            return eye_c;
        }
        return (float3)(0.98f, 0.98f, 1.0f);
    }

    // Expressive eyebrows based on mood (1=TENSE, 2=GRIEF, 3=SMILE, 4=SHOCK)
    float slope = (mood == 1) ? -0.35f : ((mood == 2 || mood == 4) ? 0.32f : ((mood == 3) ? 0.08f : 0.0f));
    float brow_y_l = fy - (0.20f + slope * ex_l);
    float brow_y_r = fy - (0.20f - slope * ex_r);
    if ((fabs(ex_l) < 0.12f && fabs(brow_y_l) < 0.025f) || (fabs(ex_r) < 0.12f && fabs(brow_y_r) < 0.025f)) {
        return ink;
    }

    // Mouth (shock O-mouth, serene smile, grief frown, tense line, or talking viseme)
    float my = fy + 0.18f;
    if (mood == 4) {
        // Shocked open mouth
        float md2 = (fx * fx) / (0.11f * 0.11f) + (my * my) / (0.095f * 0.095f);
        if (md2 < 1.0f) return (md2 > 0.65f) ? ink : (float3)(0.18f, 0.05f, 0.06f);
    } else if (mood == 3) {
        // Serene knowing half-smile curve!
        float curve = -0.02f + fx * fx * 1.9f;
        if (fabs(fx) < 0.17f && fabs(my - curve) < 0.023f) return ink;
    } else if (mood == 2) {
        // Grief frown
        float curve = -0.04f - fx * fx * 1.4f;
        if (fabs(fx) < 0.15f && fabs(my - curve) < 0.024f) return ink;
    } else if (viseme > 0.1f) {
        float mh = 0.025f + viseme * 0.06f;
        if (fabs(fx) < 0.14f && fabs(my) < mh) return ink;
    } else {
        // Determined / tense mouth
        if (fabs(fx) < 0.13f && fabs(my) < 0.022f) return ink;
    }
    return col;
}

// ============================================================================
// Sky & Atmospheric Fog (Exact match with SKY_ALPINE_NOON & SKY_SUNSET)
// ============================================================================
inline float3 eval_sky(
    float3 rd, const FrameUniforms U,
    __global const GpuTexMeta* tex_meta,
    __global const uchar* tex_data
) {
    int sky_tex = as_int(U.amb_gnd.w);
    if (sky_tex >= 0 && sky_tex < U.counts2.y) {
        float u = atan2(rd.x, rd.z) * (1.0f / (2.0f * 3.14159265f)) + 0.5f;
        float v = acos(clamp(rd.y, -1.0f, 1.0f)) * (1.0f / 3.14159265f);
        return sample_tex(sky_tex, u, v, tex_meta, tex_data, U.counts2.y).xyz * U.rim_col_exp.w;
    }
    uint preset = as_uint(U.amb_sky.w);
    float y = clamp01(rd.y);
    float3 hor = (preset == 1u) ? (float3)(0.54f, 0.74f, 0.96f) : ((preset == 2u) ? (float3)(0.04f, 0.08f, 0.16f) : U.sky_hor.xyz);
    float3 zen = (preset == 1u) ? (float3)(0.09f, 0.32f, 0.78f) : ((preset == 2u) ? (float3)(0.01f, 0.02f, 0.06f) : U.sky_zen.xyz);
    float3 sky = mix(hor, zen, pow(y, 0.55f));

    // Soft domain-warped cumulus clouds above horizon
    if (rd.y > 0.02f) {
        float2 uv = rd.xz / (rd.y + 0.18f) * 1.15f + (float2)(U.sky_zen.w * 0.015f, 0.0f);
        float w = fbm2d(uv * 0.7f);
        float c = fbm2d(uv + (float2)(w * 0.8f, -w * 0.6f));
        float cloud = smoothstep(0.46f, 0.76f, c) * smoothstep(0.02f, 0.22f, rd.y);
        sky = mix(sky, (float3)(0.96f, 0.97f, 1.0f), cloud * 0.68f);
    }

    // Crisp sun disc & warm Mie halo
    float sdot = max(dot(rd, U.sun_dir_int.xyz), 0.0f);
    sky += U.sun_col_soft.xyz * (pow(sdot, 16.0f) * 0.22f + pow(sdot, 512.0f) * 2.5f);
    return sky;
}

inline float3 apply_fog(float3 col, float dist, float hit_y, float3 rd, const FrameUniforms U,
                        __global const GpuTexMeta* tex_meta, __global const uchar* tex_data) {
    float dens = U.fog_params.x;
    if (dens <= 1e-6f) return col;
    // Start fog past 7.5m so foreground/midground heroes & props stay crisp and rich!
    float eff_d = max(dist - 7.5f, 0.0f);
    if (eff_d <= 0.0f) return col;
    float hfall = U.fog_params.y;
    float hbase = U.fog_params.z;
    float hfactor = exp(-max(hit_y - hbase, 0.0f) * hfall);
    float f = 1.0f - exp(-eff_d * dens * hfactor);
    f = clamp01(f);
    int use_custom = as_int(U.sky_hor.w);
    float3 fcol = (use_custom != 0) ? U.fog_col_blm.xyz : eval_sky(rd, U, tex_meta, tex_data);
    return mix(col, fcol, f * clamp01(0.40f + U.fog_params.w));
}

// ============================================================================
// Main GPU Path-Tracing Kernel (1 thread per pixel, spp samples per pixel)
// ============================================================================
__kernel void render_pathtrace(
    const FrameUniforms U,
    __global const GpuMesh* meshes,
    __global const GpuBvhNode* mesh_nodes,
    __global const GpuInstance* instances,
    __global const GpuProtoMeta* proto_meta,
    __global const GpuTri* proto_tris,
    __global const GpuBvhNode* proto_nodes,
    __global const GpuTri* direct_tris,
    __global const GpuBvhNode* direct_nodes,
    __global const GpuPointLight* plights,
    __global const GpuAO* ao_blobs,
    __global const GpuTexMeta* tex_meta,
    __global const uchar* tex_data,
    __global float4* hdr_out
) {
    int px = get_global_id(0);
    int py = get_global_id(1);
    int W = U.counts0.x;
    int H = U.counts0.y;
    if (px >= W || py >= H) return;

    int spp = max(U.counts0.z, 1);
    uint rng = wang_hash((uint)(py * W + px) * 1973u + (uint)(U.sky_zen.w * 997.0f) * 9277u + 26699u);

    float3 accum = (float3)(0.0f);
    float3 sun_dir = U.sun_dir_int.xyz;
    float3 sun_col = U.sun_col_soft.xyz * U.sun_dir_int.w;
    float3 rim_dir = U.rim_dir_int.xyz;
    float3 rim_col = U.rim_col_exp.xyz * U.rim_dir_int.w;

    for (int s = 0; s < spp; s++) {
        float jx = (spp > 1) ? rand01(&rng) : 0.5f;
        float jy = (spp > 1) ? rand01(&rng) : 0.5f;
        float u = (((float)px + jx) / (float)W) * 2.0f - 1.0f;
        float v = 1.0f - (((float)py + jy) / (float)H) * 2.0f;

        float3 rd = normalize(U.cam_fwd.xyz + U.cam_rgt.xyz * (u * U.cam_params.x) + U.cam_up.xyz * (v * U.cam_params.y));
        float3 ro = U.cam_pos.xyz;

        // Shallow Depth of Field
        float ap = U.cam_params.z;
        if (ap > 1e-5f) {
            float3 fp = ro + rd * U.cam_params.w;
            float r1 = sqrt(rand01(&rng)) * ap;
            float a1 = rand01(&rng) * 6.2831853f;
            ro = ro + U.cam_rgt.xyz * (cos(a1) * r1) + U.cam_up.xyz * (sin(a1) * r1);
            rd = normalize(fp - ro);
        }

        float3 throughput = (float3)(1.0f);
        float3 radiance = (float3)(0.0f);
        int refl_bounces = 0;

        for (int step = 0; step < 8; step++) {
            HitRec rec;
            trace_scene(ro, rd, 400.0f, false, U, meshes, mesh_nodes, instances, proto_meta,
                        proto_tris, proto_nodes, direct_tris, direct_nodes, &rec);

            if (!rec.hit) {
                radiance += throughput * eval_sky(rd, U, tex_meta, tex_data);
                break;
            }

            float3 hit_p = ro + rd * rec.t;
            float3 n = rec.n;
            bool front_face = dot(n, rd) <= 0.0f;
            if (!front_face) n = -n;
            float3 vdir = -rd;
            GpuMat m = rec.mat;
            int flags = m.i6.w;
            int blend_mode = flags & 0xF;
            bool toon_flat = ((flags >> 8) & 1) != 0;

            // Albedo + Texture2D + Live Face
            float3 albedo = m.v0.xyz;
            int tex_id = m.i6.x;
            if (tex_id >= 0 && tex_id < U.counts2.y) {
                float uvs = m.v3.z;
                float4 tc = sample_tex(tex_id, rec.uv.x * uvs, rec.uv.y * uvs, tex_meta, tex_data, U.counts2.y);
                albedo *= tc.xyz;
                float bump = m.v3.y;
                if (bump > 0.01f) {
                    float eps = 0.004f;
                    float h0 = dot(tc.xyz, (float3)(0.3f, 0.59f, 0.11f));
                    float hx = dot(sample_tex(tex_id, (rec.uv.x + eps) * uvs, rec.uv.y * uvs, tex_meta, tex_data, U.counts2.y).xyz, (float3)(0.3f, 0.59f, 0.11f));
                    float hy = dot(sample_tex(tex_id, rec.uv.x * uvs, (rec.uv.y + eps) * uvs, tex_meta, tex_data, U.counts2.y).xyz, (float3)(0.3f, 0.59f, 0.11f));
                    float3 upv = (fabs(n.y) < 0.95f) ? (float3)(0.0f, 1.0f, 0.0f) : (float3)(1.0f, 0.0f, 0.0f);
                    float3 tang = normalize(cross(upv, n));
                    float3 bitg = cross(n, tang);
                    n = normalize(n + (tang * (h0 - hx) + bitg * (h0 - hy)) * (bump * 3.5f));
                }
            }

            float3 emissive = m.v1.xyz * m.v1.w;
            if (m.i6.y != 0) {
                albedo = eval_live_face(albedo, rec.lp, m, &emissive);
            }

            // Volumetric dust / smoke puff (soft translucent pass-through, front-face only!)
            if (blend_mode != 0) {
                if (front_face) {
                    float ndv_v = clamp01(dot(n, vdir));
                    float a = clamp01(m.v2.w * 0.55f * pow(ndv_v, m.v3.x + 0.6f));
                    float3 vcol = albedo * (0.45f + 0.55f * max(dot(n, sun_dir), 0.0f)) + emissive;
                    radiance += throughput * vcol * a;
                    throughput *= (1.0f - a);
                }
                ro = hit_p + rd * 0.015f;
                if (max(throughput.x, max(throughput.y, throughput.z)) < 0.02f) break;
                continue;
            }

            // Contact AO blobs
            float ao = 1.0f;
            int n_ao = U.counts2.x;
            for (int ai = 0; ai < n_ao; ai++) {
                GpuAO ab = ao_blobs[ai];
                float dy = fabs(hit_p.y - ab.pos_rx.y);
                if (dy < 0.35f) {
                    float dx = (hit_p.x - ab.pos_rx.x) / fmax(ab.pos_rx.w, 0.05f);
                    float dz = (hit_p.z - ab.pos_rx.z) / fmax(ab.rz_str.x, 0.05f);
                    float d2 = dx * dx + dz * dz;
                    if (d2 < 1.8f) {
                        ao *= (1.0f - ab.rz_str.y * exp(-d2 * 1.9f) * (1.0f - dy / 0.35f));
                    }
                }
            }

            // Sun shadow ray
            float shadow = 1.0f;
            float ndl = dot(n, sun_dir);
            if (ndl > 0.0f && !toon_flat) {
                HitRec srec;
                trace_scene(hit_p + n * 0.008f, sun_dir, 140.0f, true, U, meshes, mesh_nodes, instances,
                            proto_meta, proto_tris, proto_nodes, direct_tris, direct_nodes, &srec);
                if (srec.hit) shadow = 0.0f;
            }

            float3 shaded = (float3)(0.0f);
            float ndv = clamp01(dot(n, vdir));

            if (toon_flat) {
                // Crisp @ricksclips3000 2-tone cel shading + bold ink silhouette!
                float cel = (ndl > 0.12f) ? 1.0f : 0.76f;
                shaded = albedo * cel * (0.85f + 0.15f * ao) + emissive;
                float ink_w = m.v3.w;
                if (ink_w > 0.01f && ndv < ink_w * 0.72f) {
                    shaded = (float3)(0.02f, 0.02f, 0.03f);
                }
            } else {
                // GGX Metallic-Roughness PBR
                float rough = clamp(m.v0.w, 0.04f, 1.0f);
                float metal = clamp01(m.v2.x);
                float3 f0 = mix((float3)(0.04f), albedo, metal);
                float3 diff_c = albedo * (1.0f - metal);

                // Hemisphere ambient fill
                float hemi = n.y * 0.5f + 0.5f;
                float3 amb = mix(U.amb_gnd.xyz, U.amb_sky.xyz, hemi) * ao;
                shaded += diff_c * amb * 0.42f;

                // Key Sun Light
                if (ndl > 0.0f && shadow > 0.0f) {
                    float3 h = normalize(sun_dir + vdir);
                    float ndh = max(dot(n, h), 0.0f);
                    float a2 = rough * rough;
                    float a4 = a2 * a2;
                    float denom = ndh * ndh * (a4 - 1.0f) + 1.0f;
                    float D = a4 / (3.14159265f * denom * denom + 1e-6f);
                    float3 F = f0 + ((float3)(1.0f) - f0) * pow(1.0f - max(dot(h, vdir), 0.0f), 5.0f);
                    float3 spec = (D * F) * 0.25f;
                    shaded += (diff_c * (1.0f / 3.14159265f) + spec) * sun_col * ndl * shadow;
                }

                // Opposing Golden Rim Light
                float ndr = max(dot(n, rim_dir), 0.0f);
                if (ndr > 0.0f) {
                    float rim_f = pow(1.0f - ndv, 2.5f);
                    shaded += (diff_c * 0.18f + f0 * rim_f * 0.9f) * rim_col * ndr * 0.38f;
                }

                // Point Lights (muzzle flashes, tracers, energy shield, shockwave)
                int n_pl = U.counts1.w;
                for (int li = 0; li < n_pl; li++) {
                    GpuPointLight pl = plights[li];
                    float3 lv = pl.pos_int.xyz - hit_p;
                    float d2 = dot(lv, lv) + 0.08f;
                    float inv_d = rsqrt(d2);
                    float3 ld = lv * inv_d;
                    float npl = max(dot(n, ld), 0.0f);
                    if (npl > 0.0f) {
                        shaded += diff_c * pl.col_pad.xyz * (pl.pos_int.w * npl / d2) * 0.45f;
                    }
                }

                // Ink outline on non-toon materials if requested
                float ink_w = m.v3.w;
                if (ink_w > 0.01f && ndv < ink_w * 0.65f) {
                    shaded = (float3)(0.02f, 0.02f, 0.03f);
                }

                shaded += emissive;
            }

            // Atmospheric perspective fog
            shaded = apply_fog(shaded, rec.t, hit_p.y, rd, U, tex_meta, tex_data);

            // Specular/Glass reflection bounce for glossy cars & windows!
            float rough = m.v0.w;
            float trans = m.v2.y;
            if (refl_bounces < 1 && !toon_flat && (trans > 0.1f || rough < 0.28f)) {
                refl_bounces++;
                float fres = 0.05f + 0.95f * pow(1.0f - ndv, 4.0f);
                float refl_w = clamp01(fres * (1.0f - rough * 2.5f) + m.v2.x * 0.45f);
                radiance += throughput * shaded * (1.0f - refl_w * 0.65f);
                throughput *= refl_w * 0.65f;
                ro = hit_p + n * 0.01f;
                rd = normalize(rd - 2.0f * dot(rd, n) * n);
                continue;
            }

            radiance += throughput * shaded;
            break;
        }

        accum += radiance;
    }

    hdr_out[py * W + px] = (float4)(accum / (float)spp, 1.0f);
}

// ============================================================================
// GPU Post-Processing Kernel: Emissive Bloom + Vignette + ACES Filmic + sRGB
// ============================================================================
__kernel void postprocess_tonemap(
    int W, int H,
    float bloom_strength, float bloom_threshold, float vignette,
    __global const float4* hdr_in,
    __global uchar* rgb_out
) {
    int px = get_global_id(0);
    int py = get_global_id(1);
    if (px >= W || py >= H) return;

    float3 c = hdr_in[py * W + px].xyz;

    // Fast 5x5 strided emissive bloom halo
    if (bloom_strength > 0.001f) {
        float3 bsum = (float3)(0.0f);
        float wsum = 0.0f;
        int stride = max(W / 180, 2);
        for (int dy = -2; dy <= 2; dy++) {
            int sy = clamp(py + dy * stride, 0, H - 1);
            for (int dx = -2; dx <= 2; dx++) {
                int sx = clamp(px + dx * stride, 0, W - 1);
                float3 sc = hdr_in[sy * W + sx].xyz;
                float lum = dot(sc, (float3)(0.2126f, 0.7152f, 0.0722f));
                float excess = max(lum - bloom_threshold, 0.0f) / (lum + 1e-4f);
                float w = exp(-0.35f * (float)(dx * dx + dy * dy));
                bsum += sc * excess * w;
                wsum += w;
            }
        }
        c += (bsum / wsum) * bloom_strength;
    }

    // Subtle cinematic vignette
    if (vignette > 0.001f) {
        float vx = ((float)px / (float)W - 0.5f) * 2.0f;
        float vy = ((float)py / (float)H - 0.5f) * 2.0f;
        float v2 = vx * vx + vy * vy;
        c *= clamp01(1.0f - vignette * 0.28f * v2);
    }

    // ACES Filmic Tone Mapping
    c = fmax(c, (float3)(0.0f));
    float3 num = c * (2.51f * c + 0.03f);
    float3 den = c * (2.43f * c + 0.59f) + 0.14f;
    c = clamp(num / den, 0.0f, 1.0f);

    // Linear -> sRGB gamma
    c = pow(c, (float3)(1.0f / 2.2f));

    // Cinema Color Grade: crisp S-curve contrast + rich 1.24x vibrance (zero washed-out haze!)
    c = clamp((c - 0.5f) * 1.12f + 0.495f, 0.0f, 1.0f);
    float luma = dot(c, (float3)(0.2126f, 0.7152f, 0.0722f));
    c = clamp(mix((float3)(luma), c, 1.24f), 0.0f, 1.0f);

    int idx = (py * W + px) * 3;
    rgb_out[idx + 0] = (uchar)clamp(c.x * 255.0f + 0.5f, 0.0f, 255.0f);
    rgb_out[idx + 1] = (uchar)clamp(c.y * 255.0f + 0.5f, 0.0f, 255.0f);
    rgb_out[idx + 2] = (uchar)clamp(c.z * 255.0f + 0.5f, 0.0f, 255.0f);
}
