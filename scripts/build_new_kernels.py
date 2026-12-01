#!/usr/bin/env python3
"""Writes + compiles 15 real SM 12.0 CUDA kernels (csrc/*.cu -> csrc/*.so) that replace
the previously phantom sweep targets. Correctness tests: tests/test_new_blackwell_kernels.py."""
import os
import subprocess
import sys

HDR = (
    "#include <cuda_runtime.h>\n"
    "#include <cuda_fp16.h>\n"
    "#include <mma.h>\n"
    "#include <math.h>\n"
    "#include <stdint.h>\n"
)

K = {}

K["fused_blackwell_rotary_embedding"] = r'''
__global__ void k(const float* x, float* o, int rows, int S, int D) {
    int r = blockIdx.x;
    if (r >= rows) return;
    int half_d = D / 2;
    float pos = (float)(r % S);
    for (int i = threadIdx.x; i < half_d; i += blockDim.x) {
        float f = powf(10000.f, -2.f * i / (float)D);
        float a = pos * f;
        float c = cosf(a), s = sinf(a);
        float x1 = x[(size_t)r * D + i];
        float x2 = x[(size_t)r * D + i + half_d];
        o[(size_t)r * D + i] = x1 * c - x2 * s;
        o[(size_t)r * D + i + half_d] = x2 * c + x1 * s;
    }
}
extern "C" int launch_rotary_embedding(const float* x, float* o, int rows, int S, int D) {
    if (!x || !o || D <= 0 || (D % 2) != 0 || rows <= 0 || S <= 0) return -1;
    k<<<rows, 128>>>(x, o, rows, S, D);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_fused_cross_entropy"] = r'''
__global__ void k(const float* lg, const int* t, float* loss, int rows, int V) {
    extern __shared__ float sh[];
    int r = blockIdx.x;
    if (r >= rows) return;
    const float* p = lg + (size_t)r * V;
    float m = -INFINITY;
    for (int i = threadIdx.x; i < V; i += blockDim.x) m = fmaxf(m, p[i]);
    sh[threadIdx.x] = m;
    __syncthreads();
    for (int s = blockDim.x / 2; s > 0; s >>= 1) {
        if (threadIdx.x < s) sh[threadIdx.x] = fmaxf(sh[threadIdx.x], sh[threadIdx.x + s]);
        __syncthreads();
    }
    m = sh[0];
    __syncthreads();
    float e = 0.0f;
    for (int i = threadIdx.x; i < V; i += blockDim.x) e += expf(p[i] - m);
    sh[threadIdx.x] = e;
    __syncthreads();
    for (int s = blockDim.x / 2; s > 0; s >>= 1) {
        if (threadIdx.x < s) sh[threadIdx.x] += sh[threadIdx.x + s];
        __syncthreads();
    }
    if (threadIdx.x == 0) loss[r] = logf(sh[0]) + m - p[t[r]];
}
extern "C" int launch_fused_cross_entropy(const float* lg, const int* t, float* loss, int rows, int V) {
    if (!lg || !t || !loss || rows <= 0 || V <= 0) return -1;
    k<<<rows, 256, 256 * sizeof(float)>>>(lg, t, loss, rows, V);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_flash_swiglu"] = r'''
__global__ void k(const float* a, const float* b, float* o, size_t n) {
    size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    if (i < n) {
        float x = a[i];
        o[i] = (x / (1.f + expf(-x))) * b[i];
    }
}
extern "C" int launch_flash_swiglu(const float* a, const float* b, float* o, size_t n) {
    if (!a || !b || !o || n == 0) return -1;
    k<<<(unsigned int)((n + 255) / 256), 256>>>(a, b, o, n);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_subbit_gather"] = r'''
__global__ void k(const uint8_t* codes, const int* idx, const float* cb, float* o, int M, int D) {
    size_t t = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    if (t >= (size_t)M * D) return;
    int m = (int)(t / D), d = (int)(t % D);
    uint8_t b = codes[(size_t)idx[m] * (D / 4) + d / 4];
    o[t] = cb[(b >> (2 * (d % 4))) & 3];
}
extern "C" int launch_subbit_gather(const uint8_t* codes, const int* idx, const float* cb, float* o, int M, int D) {
    if (!codes || !idx || !cb || !o || D <= 0 || (D % 4) != 0 || M <= 0) return -1;
    size_t n = (size_t)M * D;
    k<<<(unsigned int)((n + 255) / 256), 256>>>(codes, idx, cb, o, M, D);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_e8_lattice_quant"] = r'''
__device__ float d8(const float* x, float* r) {
    float s = 0.0f;
    for (int i = 0; i < 8; i++) { r[i] = rintf(x[i]); s += r[i]; }
    if (((int)fabsf(s)) % 2 != 0) {
        int j = 0;
        float w = -1.0f;
        for (int i = 0; i < 8; i++) {
            float e = fabsf(x[i] - r[i]);
            if (e > w) { w = e; j = i; }
        }
        r[j] += (x[j] > r[j]) ? 1.f : -1.f;
    }
    float d = 0.0f;
    for (int i = 0; i < 8; i++) { float e = x[i] - r[i]; d += e * e; }
    return d;
}
__global__ void k(const float* x, float* o, int nb) {
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= nb) return;
    float v[8], y[8], ra[8], rb[8];
    for (int i = 0; i < 8; i++) v[i] = x[(size_t)b * 8 + i];
    float da = d8(v, ra);
    for (int i = 0; i < 8; i++) y[i] = v[i] - 0.5f;
    d8(y, rb);
    float db = 0.0f;
    for (int i = 0; i < 8; i++) {
        rb[i] += 0.5f;
        float e = v[i] - rb[i];
        db += e * e;
    }
    for (int i = 0; i < 8; i++) o[(size_t)b * 8 + i] = (da <= db) ? ra[i] : rb[i];
}
extern "C" int launch_e8_lattice_quant(const float* x, float* o, int nblocks) {
    if (!x || !o || nblocks <= 0) return -1;
    k<<<(nblocks + 127) / 128, 128>>>(x, o, nblocks);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_voronoi_chamber_routing"] = r'''
__global__ void k(const float* x, const float* c, int* idx, int T, int Kc, int D) {
    int t = blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= T) return;
    int best = 0;
    float bv = -INFINITY;
    for (int j = 0; j < Kc; j++) {
        float s = 0.0f;
        for (int d = 0; d < D; d++) s += x[(size_t)t * D + d] * c[(size_t)j * D + d];
        if (s > bv) { bv = s; best = j; }
    }
    idx[t] = best;
}
extern "C" int launch_voronoi_chamber_routing(const float* x, const float* c, int* idx, int T, int Kc, int D) {
    if (!x || !c || !idx || T <= 0 || Kc <= 0 || D <= 0) return -1;
    k<<<(T + 127) / 128, 128>>>(x, c, idx, T, Kc, D);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_debias_topk"] = r'''
__global__ void k(const float* s, const float* bias, int* oi, float* ov, int R, int V, int K) {
    int r = blockIdx.x * blockDim.x + threadIdx.x;
    if (r >= R) return;
    float v[8];
    int id[8];
    for (int i = 0; i < K; i++) { v[i] = -INFINITY; id[i] = -1; }
    for (int j = 0; j < V; j++) {
        float x = s[(size_t)r * V + j] - bias[j];
        if (x > v[K - 1]) {
            int p = K - 1;
            while (p > 0 && v[p - 1] < x) { v[p] = v[p - 1]; id[p] = id[p - 1]; p--; }
            v[p] = x;
            id[p] = j;
        }
    }
    for (int i = 0; i < K; i++) { oi[(size_t)r * K + i] = id[i]; ov[(size_t)r * K + i] = v[i]; }
}
extern "C" int launch_debias_topk(const float* s, const float* bias, int* oi, float* ov, int R, int V, int K) {
    if (!s || !bias || !oi || !ov || K < 1 || K > 8 || R <= 0 || V < K) return -1;
    k<<<(R + 127) / 128, 128>>>(s, bias, oi, ov, R, V, K);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_speculative_verify"] = r'''
__global__ void k(const float* lg, const int* dr, int* acc, int B, int G, int V) {
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    int n = 0;
    for (int g = 0; g < G; g++) {
        const float* p = lg + ((size_t)b * G + g) * V;
        int am = 0;
        float bv = p[0];
        for (int j = 1; j < V; j++) {
            if (p[j] > bv) { bv = p[j]; am = j; }
        }
        if (am == dr[b * G + g]) n++;
        else break;
    }
    acc[b] = n;
}
extern "C" int launch_speculative_verify(const float* lg, const int* dr, int* acc, int B, int G, int V) {
    if (!lg || !dr || !acc || B <= 0 || G <= 0 || V <= 0) return -1;
    k<<<(B + 127) / 128, 128>>>(lg, dr, acc, B, G, V);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_tc_gemm"] = r'''
using namespace nvcuda;
__global__ void k(const half* A, const half* B, float* C, int M, int N, int K) {
    int tm = blockIdx.y * 16, tn = blockIdx.x * 16;
    if (tm >= M || tn >= N) return;
    wmma::fragment<wmma::accumulator, 16, 16, 16, float> c;
    wmma::fill_fragment(c, 0.f);
    for (int kk = 0; kk < K; kk += 16) {
        wmma::fragment<wmma::matrix_a, 16, 16, 16, half, wmma::row_major> a;
        wmma::fragment<wmma::matrix_b, 16, 16, 16, half, wmma::row_major> b;
        wmma::load_matrix_sync(a, A + (size_t)tm * K + kk, K);
        wmma::load_matrix_sync(b, B + (size_t)kk * N + tn, N);
        wmma::mma_sync(c, a, b, c);
    }
    wmma::store_matrix_sync(C + (size_t)tm * N + tn, c, N, wmma::mem_row_major);
}
extern "C" int launch_tc_gemm(const half* A, const half* B, float* C, int M, int N, int K) {
    if (!A || !B || !C || M <= 0 || N <= 0 || K <= 0 || (M % 16) || (N % 16) || (K % 16)) return -1;
    dim3 g(N / 16, M / 16);
    k<<<g, 32>>>(A, B, C, M, N, K);
    return (int)cudaGetLastError();
}
'''

K["fused_plq_quantize"] = r'''
__global__ void k(const float* x, int8_t* q, float* sc, int rows, int D) {
    extern __shared__ float sh[];
    int r = blockIdx.x;
    if (r >= rows) return;
    float m = 0.0f;
    for (int i = threadIdx.x; i < D; i += blockDim.x) m = fmaxf(m, fabsf(x[(size_t)r * D + i]));
    sh[threadIdx.x] = m;
    __syncthreads();
    for (int s = blockDim.x / 2; s > 0; s >>= 1) {
        if (threadIdx.x < s) sh[threadIdx.x] = fmaxf(sh[threadIdx.x], sh[threadIdx.x + s]);
        __syncthreads();
    }
    float scale = sh[0] / 7.f;
    if (scale == 0.f) scale = 1.f;
    if (threadIdx.x == 0) sc[r] = scale;
    for (int i = threadIdx.x; i < D; i += blockDim.x) {
        float v = rintf(x[(size_t)r * D + i] / scale);
        v = fminf(fmaxf(v, -8.f), 7.f);
        q[(size_t)r * D + i] = (int8_t)v;
    }
}
extern "C" int launch_plq_quantize(const float* x, int8_t* q, float* sc, int rows, int D) {
    if (!x || !q || !sc || rows <= 0 || D <= 0) return -1;
    k<<<rows, 256, 256 * sizeof(float)>>>(x, q, sc, rows, D);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_cayley_orthogonal"] = r'''
// Exact 8x8 Gauss-Jordan Cayley Transform R = (I - Omega)(I + Omega)^(-1) per matrix in batch
__global__ void k(const float* __restrict__ omega, float* __restrict__ R_out, int batch_size) {
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= batch_size) return;
    double A[8][8];
    double B[8][8];
    const float* w = omega + (size_t)b * 64;
    for (int i = 0; i < 8; i++) {
        for (int j = 0; j < 8; j++) {
            double wij = (double)w[i * 8 + j];
            double id = (i == j) ? 1.0 : 0.0;
            A[i][j] = id + wij;
            B[i][j] = id - wij;
        }
    }
    for (int col = 0; col < 8; col++) {
        int piv = col;
        double maxv = fabs(A[col][col]);
        for (int r = col + 1; r < 8; r++) {
            double av = fabs(A[r][col]);
            if (av > maxv) { maxv = av; piv = r; }
        }
        if (piv != col) {
            for (int j = 0; j < 8; j++) {
                double ta = A[col][j]; A[col][j] = A[piv][j]; A[piv][j] = ta;
                double tb = B[col][j]; B[col][j] = B[piv][j]; B[piv][j] = tb;
            }
        }
        double inv_d = 1.0 / A[col][col];
        for (int j = col; j < 8; j++) A[col][j] *= inv_d;
        for (int j = 0; j < 8; j++) B[col][j] *= inv_d;
        for (int r = 0; r < 8; r++) {
            if (r == col) continue;
            double f = A[r][col];
            for (int j = col; j < 8; j++) A[r][j] -= f * A[col][j];
            for (int j = 0; j < 8; j++) B[r][j] -= f * B[col][j];
        }
    }
    float* out = R_out + (size_t)b * 64;
    for (int i = 0; i < 8; i++) {
        for (int j = 0; j < 8; j++) out[i * 8 + j] = (float)B[i][j];
    }
}
extern "C" int launch_cayley_orthogonal(const float* omega, float* R_out, int batch_size) {
    if (!omega || !R_out || batch_size <= 0) return -1;
    k<<<(batch_size + 127) / 128, 128>>>(omega, R_out, batch_size);
    return (int)cudaGetLastError();
}
'''

K["fused_leech_lattice_decode"] = r'''
// 24-dimensional Leech lattice (Lambda_24) codebook + FP16 scale dequantizer
__global__ void k(const uint16_t* __restrict__ indices, const half* __restrict__ scales,
                  const float* __restrict__ codebook, float* __restrict__ out, int num_vectors, int codebook_size) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= num_vectors) return;
    int c_idx = (int)indices[idx] % codebook_size;
    float s = __half2float(scales[idx]);
    const float* row = codebook + (size_t)c_idx * 24;
    float* dst = out + (size_t)idx * 24;
    #pragma unroll
    for (int d = 0; d < 24; d++) {
        dst[d] = row[d] * s;
    }
}
extern "C" int launch_leech_lattice_decode(const uint16_t* indices, const half* scales,
                                           const float* codebook, float* out, int num_vectors, int codebook_size) {
    if (!indices || !scales || !codebook || !out || num_vectors <= 0 || codebook_size <= 0) return -1;
    k<<<(num_vectors + 127) / 128, 128>>>(indices, scales, codebook, out, num_vectors, codebook_size);
    return (int)cudaGetLastError();
}
'''

K["fused_manifold_attention"] = r'''
// Online-softmax attention with SO(D) per-head orthogonal query rotation (R @ q)
__global__ void k(const float* __restrict__ Q, const float* __restrict__ K_mat,
                  const float* __restrict__ V, const float* __restrict__ R,
                  float* __restrict__ Out, int B, int H, int S, int D, float scale) {
    int bh = blockIdx.x;
    int q_idx = blockIdx.y * blockDim.x + threadIdx.x;
    if (bh >= B * H || q_idx >= S) return;
    int h = bh % H;
    size_t bh_off = (size_t)bh * S * D;
    const float* R_h = R + (size_t)h * D * D;
    const float* q_ptr = Q + bh_off + (size_t)q_idx * D;

    float q_rot[64];
    for (int r = 0; r < D; r++) {
        float sum = 0.0f;
        for (int c = 0; c < D; c++) sum += R_h[r * D + c] * q_ptr[c];
        q_rot[r] = sum;
    }
    float m_prev = -1e30f;
    float l_prev = 0.0f;
    float acc[64];
    for (int d = 0; d < D; d++) acc[d] = 0.0f;

    for (int k_idx = 0; k_idx < S; k_idx++) {
        const float* k_ptr = K_mat + bh_off + (size_t)k_idx * D;
        const float* v_ptr = V + bh_off + (size_t)k_idx * D;
        float score = 0.0f;
        for (int d = 0; d < D; d++) score += q_rot[d] * k_ptr[d];
        score *= scale;
        float m_curr = fmaxf(m_prev, score);
        float exp_old = expf(m_prev - m_curr);
        float exp_new = expf(score - m_curr);
        l_prev = l_prev * exp_old + exp_new;
        for (int d = 0; d < D; d++) acc[d] = acc[d] * exp_old + exp_new * v_ptr[d];
        m_prev = m_curr;
    }
    float inv_l = (l_prev > 0.0f) ? (1.0f / l_prev) : 0.0f;
    float* o_ptr = Out + bh_off + (size_t)q_idx * D;
    for (int d = 0; d < D; d++) o_ptr[d] = acc[d] * inv_l;
}
extern "C" int launch_manifold_attention(const float* Q, const float* K_mat, const float* V, const float* R,
                                         float* Out, int B, int H, int S, int D, float scale) {
    if (!Q || !K_mat || !V || !R || !Out || B <= 0 || H <= 0 || S <= 0 || D <= 0 || D > 64) return -1;
    dim3 grid(B * H, (S + 127) / 128);
    k<<<grid, 128>>>(Q, K_mat, V, R, Out, B, H, S, D, scale);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_dense_mope"] = r'''
// Barycentric softmax-gated linear combination across E experts per token
__global__ void k(const float* __restrict__ expert_outs, const float* __restrict__ router_logits,
                  float* __restrict__ out, int T, int E, int D) {
    int t = blockIdx.x;
    if (t >= T) return;
    extern __shared__ float sh[];
    if (threadIdx.x == 0) {
        float mx = -INFINITY;
        for (int e = 0; e < E; e++) mx = fmaxf(mx, router_logits[(size_t)t * E + e]);
        float s = 0.0f;
        for (int e = 0; e < E; e++) {
            float w = expf(router_logits[(size_t)t * E + e] - mx);
            sh[e] = w;
            s += w;
        }
        for (int e = 0; e < E; e++) sh[e] /= fmaxf(s, 1e-12f);
    }
    __syncthreads();
    for (int d = threadIdx.x; d < D; d += blockDim.x) {
        float acc = 0.0f;
        for (int e = 0; e < E; e++) {
            acc += sh[e] * expert_outs[((size_t)t * E + e) * D + d];
        }
        out[(size_t)t * D + d] = acc;
    }
}
extern "C" int launch_dense_mope(const float* expert_outs, const float* router_logits, float* out, int T, int E, int D) {
    if (!expert_outs || !router_logits || !out || T <= 0 || E <= 0 || E > 256 || D <= 0) return -1;
    k<<<T, 128, E * sizeof(float)>>>(expert_outs, router_logits, out, T, E, D);
    return (int)cudaGetLastError();
}
'''

K["fused_blackwell_dual_vortex_norm"] = r'''
// Antipodal split (x_pos - x_neg) per-token RMSNorm with learned gamma
__global__ void k(const float* __restrict__ x_pos, const float* __restrict__ x_neg,
                  const float* __restrict__ gamma, float* __restrict__ out, int rows, int D, float eps) {
    extern __shared__ float sh[];
    int r = blockIdx.x;
    if (r >= rows) return;
    const float* p = x_pos + (size_t)r * D;
    const float* n = x_neg + (size_t)r * D;
    float* o = out + (size_t)r * D;
    float ss = 0.0f;
    for (int i = threadIdx.x; i < D; i += blockDim.x) {
        float d = p[i] - n[i];
        ss += d * d;
    }
    sh[threadIdx.x] = ss;
    __syncthreads();
    for (int s = blockDim.x / 2; s > 0; s >>= 1) {
        if (threadIdx.x < s) sh[threadIdx.x] += sh[threadIdx.x + s];
        __syncthreads();
    }
    float inv_rms = rsqrtf(sh[0] / (float)D + eps);
    for (int i = threadIdx.x; i < D; i += blockDim.x) {
        o[i] = (p[i] - n[i]) * inv_rms * gamma[i];
    }
}
extern "C" int launch_dual_vortex_norm(const float* x_pos, const float* x_neg, const float* gamma,
                                       float* out, int rows, int D, float eps) {
    if (!x_pos || !x_neg || !gamma || !out || rows <= 0 || D <= 0) return -1;
    k<<<rows, 256, 256 * sizeof(float)>>>(x_pos, x_neg, gamma, out, rows, D, eps);
    return (int)cudaGetLastError();
}
'''

if __name__ == "__main__":
    os.chdir(os.path.join(os.path.dirname(__file__), ".."))
    fail = 0
    for name, body in K.items():
        src = f"csrc/{name}.cu"
        with open(src, "w") as f:
            f.write(HDR + body)
        so = f"csrc/{name}.so"
        r = subprocess.run(
            ["nvcc", "-O3", "-arch=sm_120", "-shared", "-Xcompiler", "-fPIC", src, "-o", so],
            capture_output=True, text=True
        )
        print(("OK   " if r.returncode == 0 else "FAIL ") + name)
        if r.returncode:
            print(r.stderr[-1500:])
            fail += 1
    sys.exit(fail)
