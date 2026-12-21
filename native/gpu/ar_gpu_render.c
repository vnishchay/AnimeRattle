// AnimeRattle OpenCL 3.0 GPU Host Renderer (ar_gpu_render.c)
// Reads ARGP v1 binary scene frames from stdin, builds fast TLAS BVH,
// executes pathtracer.cl on hardware GPU (Intel Arc / NVIDIA / AMD),
// and streams raw RGB24 frames to stdout.
//
// Compile: gcc -O3 -Wall -o native/gpu/ar_gpu_render native/gpu/ar_gpu_render.c -lOpenCL -lm

#define CL_TARGET_OPENCL_VERSION 300
#include "ar_cl_minimal.h"
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef struct { float x, y, z, w; } f4;
typedef struct { int32_t x, y, z, w; } i4;
typedef struct { uint32_t x, y, z, w; } u4;

typedef struct {
    f4 v0, v1, v2, v3, v4, v5;
    i4 i6;
} GpuMat; // 112 bytes

typedef struct {
    f4 center_kind;
    f4 rot_ex_bev;
    f4 rot_ey;
    f4 rot_ez;
    f4 ext;
    GpuMat mat;
} GpuMesh; // 192 bytes

typedef struct {
    f4 v0_u0, v1_v0, v2_u1, n0_v1, n1_u2, n2_v2;
    GpuMat mat;
} GpuTri; // 208 bytes

typedef struct {
    f4 mn_left;
    f4 mx_right;
    u4 leaf_info;
} GpuBvhNode; // 48 bytes

typedef struct {
    f4 pos_proto;
    f4 rot_ex_ovr;
    f4 rot_ey;
    f4 rot_ez;
    f4 scale;
    f4 inv_scale;
    f4 aabb_mn;
    f4 aabb_mx;
} GpuInstance; // 128 bytes

typedef struct { f4 pos_int, col_pad; } GpuPointLight; // 32 bytes
typedef struct { f4 pos_rx, rz_str; } GpuAO;           // 32 bytes
typedef struct { u4 info; } GpuTexMeta;                // 16 bytes
typedef struct { i4 info; } GpuProtoMeta;              // 16 bytes

typedef struct {
    f4 cam_pos, cam_fwd, cam_rgt, cam_up, cam_params;
    f4 sun_dir_int, sun_col_soft, rim_dir_int, rim_col_exp;
    f4 amb_sky, amb_gnd, sky_hor, sky_zen;
    f4 fog_params, fog_col_blm, post_params;
    i4 counts0, counts1, counts2;
} FrameUniforms;

static float bits_to_f32(uint32_t u) { float f; memcpy(&f, &u, 4); return f; }
static float i32_to_f32bits(int32_t i) { float f; memcpy(&f, &i, 4); return f; }

static int read_exact(void* dst, size_t n) {
    uint8_t* p = (uint8_t*)dst;
    size_t got = 0;
    while (got < n) {
        size_t r = fread(p + got, 1, n - got, stdin);
        if (r == 0) return (got == 0) ? 0 : -1;
        got += r;
    }
    return 1;
}

// ============================================================================
// Fast Flat TLAS BVH Builder for Analytic Meshes & Dynamic Triangles
// ============================================================================
typedef struct {
    float mn[3], mx[3], cen[3];
    uint32_t idx;
} BvhItem;

static int g_sort_axis = 0;
static int cmp_item(const void* a, const void* b) {
    const BvhItem* ia = (const BvhItem*)a;
    const BvhItem* ib = (const BvhItem*)b;
    float ca = ia->cen[g_sort_axis];
    float cb = ib->cen[g_sort_axis];
    return (ca < cb) ? -1 : (ca > cb ? 1 : 0);
}

static int build_bvh_rec(BvhItem* items, int start, int count, GpuBvhNode* nodes, int* n_nodes) {
    int id = (*n_nodes)++;
    float mn[3] = { 1e30f,  1e30f,  1e30f};
    float mx[3] = {-1e30f, -1e30f, -1e30f};
    float cmn[3] = { 1e30f,  1e30f,  1e30f};
    float cmx[3] = {-1e30f, -1e30f, -1e30f};
    for (int i = 0; i < count; i++) {
        for (int a = 0; a < 3; a++) {
            if (items[start + i].mn[a] < mn[a]) mn[a] = items[start + i].mn[a];
            if (items[start + i].mx[a] > mx[a]) mx[a] = items[start + i].mx[a];
            if (items[start + i].cen[a] < cmn[a]) cmn[a] = items[start + i].cen[a];
            if (items[start + i].cen[a] > cmx[a]) cmx[a] = items[start + i].cen[a];
        }
    }
    nodes[id].mn_left = (f4){mn[0], mn[1], mn[2], i32_to_f32bits(-1)};
    nodes[id].mx_right = (f4){mx[0], mx[1], mx[2], i32_to_f32bits(-1)};
    if (count <= 4) {
        nodes[id].leaf_info = (u4){(uint32_t)start, (uint32_t)count, 0, 0};
        return id;
    }
    float ext[3] = {cmx[0] - cmn[0], cmx[1] - cmn[1], cmx[2] - cmn[2]};
    int axis = (ext[1] > ext[0]) ? 1 : 0;
    if (ext[2] > ext[axis]) axis = 2;
    if (ext[axis] < 1e-6f) {
        nodes[id].leaf_info = (u4){(uint32_t)start, (uint32_t)count, 0, 0};
        return id;
    }
    g_sort_axis = axis;
    qsort(items + start, (size_t)count, sizeof(BvhItem), cmp_item);
    int mid = count / 2;
    int left = build_bvh_rec(items, start, mid, nodes, n_nodes);
    int right = build_bvh_rec(items, start + mid, count - mid, nodes, n_nodes);
    nodes[id].mn_left.w = i32_to_f32bits(left);
    nodes[id].mx_right.w = i32_to_f32bits(right);
    nodes[id].leaf_info = (u4){0, 0, 0, 0};
    return id;
}

static void mesh_world_aabb(const GpuMesh* m, float mn[3], float mx[3]) {
    float hx = fabsf(m->ext.x), hy = fabsf(m->ext.y), hz = fabsf(m->ext.z);
    float rx = fabsf(m->rot_ex_bev.x) * hx + fabsf(m->rot_ey.x) * hy + fabsf(m->rot_ez.x) * hz + 1e-3f;
    float ry = fabsf(m->rot_ex_bev.y) * hx + fabsf(m->rot_ey.y) * hy + fabsf(m->rot_ez.y) * hz + 1e-3f;
    float rz = fabsf(m->rot_ex_bev.z) * hx + fabsf(m->rot_ey.z) * hy + fabsf(m->rot_ez.z) * hz + 1e-3f;
    mn[0] = m->center_kind.x - rx; mx[0] = m->center_kind.x + rx;
    mn[1] = m->center_kind.y - ry; mx[1] = m->center_kind.y + ry;
    mn[2] = m->center_kind.z - rz; mx[2] = m->center_kind.z + rz;
}

static void v3_norm(float v[3]) {
    float l = sqrtf(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]);
    if (l > 1e-9f) { v[0]/=l; v[1]/=l; v[2]/=l; }
}
static void v3_cross(const float a[3], const float b[3], float o[3]) {
    o[0] = a[1]*b[2] - a[2]*b[1];
    o[1] = a[2]*b[0] - a[0]*b[2];
    o[2] = a[0]*b[1] - a[1]*b[0];
}

static char* load_file_str(const char* path, size_t* out_len) {
    FILE* f = fopen(path, "rb");
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    char* s = (char*)malloc((size_t)sz + 1);
    if (!s) { fclose(f); return NULL; }
    size_t r = fread(s, 1, (size_t)sz, f);
    s[r] = '\0';
    fclose(f);
    if (out_len) *out_len = r;
    return s;
}

static cl_mem make_buf(cl_context ctx, cl_mem_flags flags, size_t sz, const void* ptr) {
    cl_int err = 0;
    size_t actual = sz > 0 ? sz : 64;
    cl_mem m = clCreateBuffer(ctx, flags | (ptr && sz > 0 ? CL_MEM_COPY_HOST_PTR : 0), actual, (sz > 0 ? (void*)ptr : NULL), &err);
    if (err != CL_SUCCESS) {
        fprintf(stderr, "[gpu] clCreateBuffer failed (%d) size=%zu\n", err, actual);
        exit(1);
    }
    return m;
}

int main(int argc, char** argv) {
    // 1. Discover Hardware GPU (OpenCL 3.0)
    cl_uint n_plat = 0;
    clGetPlatformIDs(0, NULL, &n_plat);
    if (n_plat == 0) { fprintf(stderr, "[gpu] No OpenCL platforms found\n"); return 1; }
    cl_platform_id* plats = (cl_platform_id*)calloc(n_plat, sizeof(cl_platform_id));
    clGetPlatformIDs(n_plat, plats, NULL);

    cl_device_id dev = NULL;
    for (cl_uint p = 0; p < n_plat && !dev; p++) {
        cl_uint nd = 0;
        if (clGetDeviceIDs(plats[p], CL_DEVICE_TYPE_GPU, 1, &dev, &nd) == CL_SUCCESS && nd > 0) break;
    }
    if (!dev) {
        for (cl_uint p = 0; p < n_plat && !dev; p++) {
            cl_uint nd = 0;
            if (clGetDeviceIDs(plats[p], CL_DEVICE_TYPE_ALL, 1, &dev, &nd) == CL_SUCCESS && nd > 0) break;
        }
    }
    free(plats);
    if (!dev) { fprintf(stderr, "[gpu] No OpenCL GPU device found\n"); return 1; }

    char dev_name[256] = {0};
    cl_uint cu = 0;
    clGetDeviceInfo(dev, CL_DEVICE_NAME, sizeof(dev_name), dev_name, NULL);
    clGetDeviceInfo(dev, CL_DEVICE_MAX_COMPUTE_UNITS, sizeof(cu), &cu, NULL);
    fprintf(stderr, "[gpu] OpenCL device: %s (%u CUs)\n", dev_name, cu);

    cl_int err = 0;
    cl_context ctx = clCreateContext(NULL, 1, &dev, NULL, NULL, &err);
    cl_command_queue queue = clCreateCommandQueueWithProperties(ctx, dev, NULL, &err);

    // Locate pathtracer.cl next to binary or via AR_GPU_KERNEL
    const char* kpath = getenv("AR_GPU_KERNEL");
    char kpath_buf[1024];
    if (!kpath) {
        const char* slash = strrchr(argv[0], '/');
        if (slash) {
            size_t dlen = (size_t)(slash - argv[0]);
            snprintf(kpath_buf, sizeof(kpath_buf), "%.*s/pathtracer.cl", (int)dlen, argv[0]);
        } else {
            snprintf(kpath_buf, sizeof(kpath_buf), "native/gpu/pathtracer.cl");
        }
        kpath = kpath_buf;
    }
    size_t klen = 0;
    char* ksrc = load_file_str(kpath, &klen);
    if (!ksrc) { fprintf(stderr, "[gpu] Cannot read kernel: %s\n", kpath); return 1; }
    const char* ksrc_ptr = ksrc;
    cl_program prog = clCreateProgramWithSource(ctx, 1, &ksrc_ptr, &klen, &err);
    err = clBuildProgram(prog, 1, &dev, "-cl-fast-relaxed-math", NULL, NULL);
    if (err != CL_SUCCESS) {
        size_t log_sz = 0;
        clGetProgramBuildInfo(prog, dev, CL_PROGRAM_BUILD_LOG, 0, NULL, &log_sz);
        char* log = (char*)calloc(log_sz + 1, 1);
        clGetProgramBuildInfo(prog, dev, CL_PROGRAM_BUILD_LOG, log_sz, log, NULL);
        fprintf(stderr, "[gpu] OpenCL build failed (%d):\n%s\n", err, log);
        free(log); free(ksrc); return 1;
    }
    free(ksrc);

    cl_kernel k_trace = clCreateKernel(prog, "render_pathtrace", &err);
    cl_kernel k_post  = clCreateKernel(prog, "postprocess_tonemap", &err);

    // Persistent GPU static asset buffers (textures + proto meshes)
    cl_mem d_tex_meta = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
    cl_mem d_tex_data = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
    cl_mem d_proto_meta = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
    cl_mem d_proto_tris = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
    cl_mem d_proto_nodes = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
    cl_mem d_hdr = NULL, d_rgb = NULL;
    uint8_t* h_rgb = NULL;
    uint32_t fb_w = 0, fb_h = 0;
    uint32_t cached_ntex = 0;

    uint32_t hdr[16];
    int frame_idx = 0;
    while (1) {
        int rr = read_exact(hdr, sizeof(hdr));
        if (rr == 0) break;
        if (rr < 0 || hdr[0] != 0x50475241u || hdr[1] != 1u) {
            fprintf(stderr, "[gpu] Invalid ARGP packet header\n");
            return 1;
        }
        uint32_t W = hdr[2], H = hdr[3], spp = hdr[4], flags = hdr[5];
        uint32_t n_meshes = hdr[6], n_inst = hdr[7], n_dtris = hdr[8];
        uint32_t n_pl = hdr[9], n_ao = hdr[10], n_tex = hdr[11], n_protos = hdr[12];
        uint32_t sky_preset = hdr[13];
        int32_t sky_tex = (int32_t)hdr[14];
        uint32_t fog_custom = hdr[15];

        float cam_raw[12], env_raw[40];
        if (read_exact(cam_raw, sizeof(cam_raw)) != 1 || read_exact(env_raw, sizeof(env_raw)) != 1) return 1;

        GpuMesh* h_meshes_raw = n_meshes ? (GpuMesh*)malloc(n_meshes * sizeof(GpuMesh)) : NULL;
        if (n_meshes && read_exact(h_meshes_raw, n_meshes * sizeof(GpuMesh)) != 1) return 1;

        // Static assets (textures + proto meshes)
        if (flags & 1u) {
            cached_ntex = n_tex;
            clReleaseMemObject(d_tex_meta); clReleaseMemObject(d_tex_data);
            if (n_tex > 0) {
                GpuTexMeta* tm = (GpuTexMeta*)calloc(n_tex, sizeof(GpuTexMeta));
                size_t cap = 1024 * 1024, len = 0;
                uint8_t* tbuf = (uint8_t*)malloc(cap);
                for (uint32_t i = 0; i < n_tex; i++) {
                    uint32_t wh[2];
                    if (read_exact(wh, sizeof(wh)) != 1) return 1;
                    size_t nbytes = (size_t)wh[0] * (size_t)wh[1] * 4;
                    if (len + nbytes > cap) {
                        while (len + nbytes > cap) cap *= 2;
                        tbuf = (uint8_t*)realloc(tbuf, cap);
                    }
                    if (nbytes > 0 && read_exact(tbuf + len, nbytes) != 1) return 1;
                    tm[i].info = (u4){(uint32_t)len, wh[0], wh[1], 0};
                    len += nbytes;
                }
                d_tex_meta = make_buf(ctx, CL_MEM_READ_ONLY, n_tex * sizeof(GpuTexMeta), tm);
                d_tex_data = make_buf(ctx, CL_MEM_READ_ONLY, len, tbuf);
                free(tm); free(tbuf);
            } else {
                d_tex_meta = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
                d_tex_data = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
            }

            clReleaseMemObject(d_proto_meta); clReleaseMemObject(d_proto_tris); clReleaseMemObject(d_proto_nodes);
            if (n_protos > 0) {
                GpuProtoMeta* pm = (GpuProtoMeta*)calloc(n_protos, sizeof(GpuProtoMeta));
                size_t tcap = 4096, tlen = 0, ncap = 4096, nlen = 0;
                GpuTri* all_tris = (GpuTri*)malloc(tcap * sizeof(GpuTri));
                GpuBvhNode* all_nodes = (GpuBvhNode*)malloc(ncap * sizeof(GpuBvhNode));
                for (uint32_t p = 0; p < n_protos; p++) {
                    uint32_t ph[4];
                    if (read_exact(ph, sizeof(ph)) != 1) return 1;
                    uint32_t nt = ph[0], nn = ph[1];
                    int32_t rt = (int32_t)ph[2];
                    pm[p].info = (i4){(int32_t)tlen, (int32_t)nlen, rt, 0};
                    if (tlen + nt > tcap) { while (tlen + nt > tcap) tcap *= 2; all_tris = (GpuTri*)realloc(all_tris, tcap * sizeof(GpuTri)); }
                    if (nlen + nn > ncap) { while (nlen + nn > ncap) ncap *= 2; all_nodes = (GpuBvhNode*)realloc(all_nodes, ncap * sizeof(GpuBvhNode)); }
                    if (nt > 0 && read_exact(all_tris + tlen, nt * sizeof(GpuTri)) != 1) return 1;
                    if (nn > 0 && read_exact(all_nodes + nlen, nn * sizeof(GpuBvhNode)) != 1) return 1;
                    tlen += nt; nlen += nn;
                }
                d_proto_meta = make_buf(ctx, CL_MEM_READ_ONLY, n_protos * sizeof(GpuProtoMeta), pm);
                d_proto_tris = make_buf(ctx, CL_MEM_READ_ONLY, tlen * sizeof(GpuTri), all_tris);
                d_proto_nodes = make_buf(ctx, CL_MEM_READ_ONLY, nlen * sizeof(GpuBvhNode), all_nodes);
                free(pm); free(all_tris); free(all_nodes);
            } else {
                d_proto_meta = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
                d_proto_tris = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
                d_proto_nodes = make_buf(ctx, CL_MEM_READ_ONLY, 64, NULL);
            }
        }

        GpuInstance* h_inst = n_inst ? (GpuInstance*)malloc(n_inst * sizeof(GpuInstance)) : NULL;
        if (n_inst && read_exact(h_inst, n_inst * sizeof(GpuInstance)) != 1) return 1;

        GpuTri* h_dtris_raw = n_dtris ? (GpuTri*)malloc(n_dtris * sizeof(GpuTri)) : NULL;
        if (n_dtris && read_exact(h_dtris_raw, n_dtris * sizeof(GpuTri)) != 1) return 1;

        GpuPointLight* h_pl = n_pl ? (GpuPointLight*)malloc(n_pl * sizeof(GpuPointLight)) : NULL;
        if (n_pl && read_exact(h_pl, n_pl * sizeof(GpuPointLight)) != 1) return 1;

        GpuAO* h_ao = n_ao ? (GpuAO*)malloc(n_ao * sizeof(GpuAO)) : NULL;
        if (n_ao && read_exact(h_ao, n_ao * sizeof(GpuAO)) != 1) return 1;

        // Build TLAS BVH for analytic meshes & reorder them into leaf order
        int mesh_root = -1;
        GpuMesh* h_meshes = NULL;
        GpuBvhNode* h_mnodes = NULL;
        int n_mnodes = 0;
        if (n_meshes > 0) {
            BvhItem* items = (BvhItem*)malloc(n_meshes * sizeof(BvhItem));
            for (uint32_t i = 0; i < n_meshes; i++) {
                mesh_world_aabb(&h_meshes_raw[i], items[i].mn, items[i].mx);
                for (int a = 0; a < 3; a++) items[i].cen[a] = 0.5f * (items[i].mn[a] + items[i].mx[a]);
                items[i].idx = i;
            }
            h_mnodes = (GpuBvhNode*)malloc((2 * n_meshes + 4) * sizeof(GpuBvhNode));
            mesh_root = build_bvh_rec(items, 0, (int)n_meshes, h_mnodes, &n_mnodes);
            h_meshes = (GpuMesh*)malloc(n_meshes * sizeof(GpuMesh));
            for (uint32_t i = 0; i < n_meshes; i++) h_meshes[i] = h_meshes_raw[items[i].idx];
            free(items);
        }
        free(h_meshes_raw);

        // Build BVH for direct dynamic triangles (if any)
        int direct_root = -1;
        GpuTri* h_dtris = NULL;
        GpuBvhNode* h_dnodes = NULL;
        int n_dnodes = 0;
        if (n_dtris > 0) {
            BvhItem* items = (BvhItem*)malloc(n_dtris * sizeof(BvhItem));
            for (uint32_t i = 0; i < n_dtris; i++) {
                const GpuTri* tr = &h_dtris_raw[i];
                float v[3][3] = {
                    {tr->v0_u0.x, tr->v0_u0.y, tr->v0_u0.z},
                    {tr->v1_v0.x, tr->v1_v0.y, tr->v1_v0.z},
                    {tr->v2_u1.x, tr->v2_u1.y, tr->v2_u1.z}
                };
                for (int a = 0; a < 3; a++) {
                    items[i].mn[a] = fminf(v[0][a], fminf(v[1][a], v[2][a])) - 1e-4f;
                    items[i].mx[a] = fmaxf(v[0][a], fmaxf(v[1][a], v[2][a])) + 1e-4f;
                    items[i].cen[a] = (v[0][a] + v[1][a] + v[2][a]) * (1.0f / 3.0f);
                }
                items[i].idx = i;
            }
            h_dnodes = (GpuBvhNode*)malloc((2 * n_dtris + 4) * sizeof(GpuBvhNode));
            direct_root = build_bvh_rec(items, 0, (int)n_dtris, h_dnodes, &n_dnodes);
            h_dtris = (GpuTri*)malloc(n_dtris * sizeof(GpuTri));
            for (uint32_t i = 0; i < n_dtris; i++) h_dtris[i] = h_dtris_raw[items[i].idx];
            free(items);
        }
        free(h_dtris_raw);

        // Resize GPU framebuffer if needed
        if (W != fb_w || H != fb_h) {
            if (d_hdr) clReleaseMemObject(d_hdr);
            if (d_rgb) clReleaseMemObject(d_rgb);
            free(h_rgb);
            d_hdr = make_buf(ctx, CL_MEM_READ_WRITE, (size_t)W * H * sizeof(f4), NULL);
            d_rgb = make_buf(ctx, CL_MEM_WRITE_ONLY, (size_t)W * H * 3, NULL);
            h_rgb = (uint8_t*)malloc((size_t)W * H * 3);
            fb_w = W; fb_h = H;
        }

        // Compute Camera basis (exact match with studio_engine.rt!)
        float fwd[3] = { cam_raw[3]-cam_raw[0], cam_raw[4]-cam_raw[1], cam_raw[5]-cam_raw[2] };
        v3_norm(fwd);
        float world_up[3] = {0.0f, 1.0f, 0.0f};
        float rgt[3], up[3];
        v3_cross(fwd, world_up, rgt);
        if (rgt[0]*rgt[0] + rgt[1]*rgt[1] + rgt[2]*rgt[2] < 1e-8f) { rgt[0]=1; rgt[1]=0; rgt[2]=0; }
        else v3_norm(rgt);
        v3_cross(rgt, fwd, up);
        v3_norm(up);
        float roll = cam_raw[8];
        if (fabsf(roll) > 1e-6f) {
            float cr = cosf(roll), sr = sinf(roll);
            float r2[3], u2[3];
            for (int a=0;a<3;a++) { r2[a] = rgt[a]*cr + up[a]*sr; u2[a] = up[a]*cr - rgt[a]*sr; }
            memcpy(rgt, r2, sizeof(r2)); memcpy(up, u2, sizeof(u2));
        }
        float half_h = tanf(cam_raw[6] * 3.14159265f / 360.0f);
        float half_w = half_h * cam_raw[7];

        FrameUniforms U;
        memset(&U, 0, sizeof(U));
        U.cam_pos = (f4){cam_raw[0], cam_raw[1], cam_raw[2], 0.0f};
        U.cam_fwd = (f4){fwd[0], fwd[1], fwd[2], 0.0f};
        U.cam_rgt = (f4){rgt[0], rgt[1], rgt[2], 0.0f};
        U.cam_up  = (f4){up[0],  up[1],  up[2],  0.0f};
        U.cam_params = (f4){half_w, half_h, cam_raw[9], cam_raw[10]};
        U.sun_dir_int = (f4){env_raw[0], env_raw[1], env_raw[2], env_raw[6]};
        U.sun_col_soft = (f4){env_raw[3], env_raw[4], env_raw[5], env_raw[7]};
        U.rim_dir_int = (f4){env_raw[8], env_raw[9], env_raw[10], env_raw[14]};
        U.rim_col_exp = (f4){env_raw[11], env_raw[12], env_raw[13], env_raw[15]};
        U.amb_sky = (f4){env_raw[16], env_raw[17], env_raw[18], bits_to_f32(sky_preset)};
        U.amb_gnd = (f4){env_raw[19], env_raw[20], env_raw[21], i32_to_f32bits(sky_tex)};
        U.sky_hor = (f4){env_raw[22], env_raw[23], env_raw[24], i32_to_f32bits((int32_t)fog_custom)};
        U.sky_zen = (f4){env_raw[25], env_raw[26], env_raw[27], env_raw[38]};
        U.fog_params = (f4){env_raw[28], env_raw[29], env_raw[30], env_raw[31]};
        U.fog_col_blm = (f4){env_raw[32], env_raw[33], env_raw[34], env_raw[35]};
        U.post_params = (f4){env_raw[36], env_raw[37], 0.0f, 0.0f};
        U.counts0 = (i4){(int32_t)W, (int32_t)H, (int32_t)spp, (int32_t)n_meshes};
        U.counts1 = (i4){mesh_root, (int32_t)n_inst, direct_root, (int32_t)n_pl};
        U.counts2 = (i4){(int32_t)n_ao, (int32_t)cached_ntex, 0, 0};

        // Upload per-frame buffers
        cl_mem d_meshes = make_buf(ctx, CL_MEM_READ_ONLY, n_meshes * sizeof(GpuMesh), h_meshes);
        cl_mem d_mnodes = make_buf(ctx, CL_MEM_READ_ONLY, (size_t)n_mnodes * sizeof(GpuBvhNode), h_mnodes);
        cl_mem d_inst   = make_buf(ctx, CL_MEM_READ_ONLY, n_inst * sizeof(GpuInstance), h_inst);
        cl_mem d_dtris  = make_buf(ctx, CL_MEM_READ_ONLY, n_dtris * sizeof(GpuTri), h_dtris);
        cl_mem d_dnodes = make_buf(ctx, CL_MEM_READ_ONLY, (size_t)n_dnodes * sizeof(GpuBvhNode), h_dnodes);
        cl_mem d_pl     = make_buf(ctx, CL_MEM_READ_ONLY, n_pl * sizeof(GpuPointLight), h_pl);
        cl_mem d_ao     = make_buf(ctx, CL_MEM_READ_ONLY, n_ao * sizeof(GpuAO), h_ao);

        // Dispatch Kernel 1: Path Tracing
        clSetKernelArg(k_trace,  0, sizeof(FrameUniforms), &U);
        clSetKernelArg(k_trace,  1, sizeof(cl_mem), &d_meshes);
        clSetKernelArg(k_trace,  2, sizeof(cl_mem), &d_mnodes);
        clSetKernelArg(k_trace,  3, sizeof(cl_mem), &d_inst);
        clSetKernelArg(k_trace,  4, sizeof(cl_mem), &d_proto_meta);
        clSetKernelArg(k_trace,  5, sizeof(cl_mem), &d_proto_tris);
        clSetKernelArg(k_trace,  6, sizeof(cl_mem), &d_proto_nodes);
        clSetKernelArg(k_trace,  7, sizeof(cl_mem), &d_dtris);
        clSetKernelArg(k_trace,  8, sizeof(cl_mem), &d_dnodes);
        clSetKernelArg(k_trace,  9, sizeof(cl_mem), &d_pl);
        clSetKernelArg(k_trace, 10, sizeof(cl_mem), &d_ao);
        clSetKernelArg(k_trace, 11, sizeof(cl_mem), &d_tex_meta);
        clSetKernelArg(k_trace, 12, sizeof(cl_mem), &d_tex_data);
        clSetKernelArg(k_trace, 13, sizeof(cl_mem), &d_hdr);

        size_t gsize[2] = { ((W + 7) / 8) * 8, ((H + 7) / 8) * 8 };
        size_t lsize[2] = { 8, 8 };
        err = clEnqueueNDRangeKernel(queue, k_trace, 2, NULL, gsize, lsize, 0, NULL, NULL);
        if (err != CL_SUCCESS) { fprintf(stderr, "[gpu] k_trace enqueue failed (%d)\n", err); return 1; }

        // Dispatch Kernel 2: Bloom + Vignette + ACES + sRGB
        int wi = (int)W, hi = (int)H;
        float blm_s = U.fog_col_blm.w, blm_t = U.post_params.x, vig = U.post_params.y;
        clSetKernelArg(k_post, 0, sizeof(int), &wi);
        clSetKernelArg(k_post, 1, sizeof(int), &hi);
        clSetKernelArg(k_post, 2, sizeof(float), &blm_s);
        clSetKernelArg(k_post, 3, sizeof(float), &blm_t);
        clSetKernelArg(k_post, 4, sizeof(float), &vig);
        clSetKernelArg(k_post, 5, sizeof(cl_mem), &d_hdr);
        clSetKernelArg(k_post, 6, sizeof(cl_mem), &d_rgb);
        err = clEnqueueNDRangeKernel(queue, k_post, 2, NULL, gsize, lsize, 0, NULL, NULL);
        if (err != CL_SUCCESS) { fprintf(stderr, "[gpu] k_post enqueue failed (%d)\n", err); return 1; }

        err = clEnqueueReadBuffer(queue, d_rgb, CL_TRUE, 0, (size_t)W * H * 3, h_rgb, 0, NULL, NULL);
        if (err != CL_SUCCESS) { fprintf(stderr, "[gpu] ReadBuffer failed (%d)\n", err); return 1; }

        fwrite(h_rgb, 1, (size_t)W * H * 3, stdout);
        fflush(stdout);

        clReleaseMemObject(d_meshes); clReleaseMemObject(d_mnodes);
        clReleaseMemObject(d_inst);   clReleaseMemObject(d_dtris);
        clReleaseMemObject(d_dnodes); clReleaseMemObject(d_pl);
        clReleaseMemObject(d_ao);
        free(h_meshes); free(h_mnodes); free(h_inst);
        free(h_dtris);  free(h_dnodes); free(h_pl); free(h_ao);
        frame_idx++;
        if (frame_idx % 24 == 0) {
            fprintf(stderr, "[gpu] %d frames rendered on %s\n", frame_idx, dev_name);
        }
    }

    fprintf(stderr, "[gpu] Rendered %d frame(s) on %s\n", frame_idx, dev_name);
    if (d_hdr) clReleaseMemObject(d_hdr);
    if (d_rgb) clReleaseMemObject(d_rgb);
    free(h_rgb);
    clReleaseMemObject(d_tex_meta); clReleaseMemObject(d_tex_data);
    clReleaseMemObject(d_proto_meta); clReleaseMemObject(d_proto_tris); clReleaseMemObject(d_proto_nodes);
    clReleaseKernel(k_trace); clReleaseKernel(k_post);
    clReleaseProgram(prog); clReleaseCommandQueue(queue); clReleaseContext(ctx);
    return 0;
}
