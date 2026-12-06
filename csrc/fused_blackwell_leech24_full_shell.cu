#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <math.h>
#include <stdint.h>

/*
 * Exact Full-Kissing-Shell (196,560-Vector) Leech Lattice Lambda_24 Decoder
 * =========================================================================
 * Target: NVIDIA Blackwell SM 12.0 (RTX 5060 Ti)
 *
 * Evaluates max_{v in Shell_1(Lambda_24)} <z, v / sqrt(32)> across ALL 196,560
 * minimal vectors in integer-scaled Lambda_24 (||v||^2 = 32, Theorem 19 & Theorem 22)
 * WITHOUT materializing a 196,560 x 24 matrix (only 4,096 uint32 Golay codewords
 * = 16 KiB + 759 uint32 octad masks = 3 KiB, fitting entirely inside shared/L1!):
 *
 *   1. Shape 1 ((+-2^8, 0^16) on 759 octads, even # of minus signs = 97,152 vectors):
 *      For each octad O (|O| = 8), choose signs s_i = sign(z_i) on i in O; if the
 *      count of negative signs is odd, flip the coordinate i* in O with smallest |z_i|.
 *      Cost: 759 bit-scans per 24D vector (instead of 97,152 dot products!).
 *
 *   2. Shape 2 ((-+3, +-1^23) across 4,096 extended binary Golay [24,12,8] codewords x 24 = 98,304 vectors):
 *      For codeword mask `cw` (bit i = c_i in {0,1}), let b_i = (-1)^{c_i} in {+1, -1}.
 *      Base dot: S(cw) = sum_{i=0}^{23} b_i z_i.
 *      Replacing coordinate m with -3 b_m changes the dot product by -4 b_m z_m, so:
 *        max_{m in 0..23} <z, v(cw, m)> = S(cw) + 4 * max_{m in 0..23} (-b_m z_m).
 *      Cost: 4,096 bit-parallel scans per 24D vector (instead of 98,304 dot products!).
 *
 *   3. Shape 3 ((+-4, +-4, 0^22) across C(24,2) x 4 = 1,104 vectors):
 *      Exact closed-form top-2 magnitudes |z_{i1}| >= |z_{i2}| with independent signs!
 *      Cost: O(24) single register scan (instead of 1,104 dot products!).
 *
 * Each CUDA thread block (128 threads) decodes ONE 24D input vector cooperatively
 * in ~38 loop iterations per thread and reduces the exact argmax in shared memory.
 */

__global__ void leech24_full_shell_snap_kernel(
    const float* __restrict__ z_in,          // [N, 24]
    const uint32_t* __restrict__ golay_cws,  // [4096] 24-bit masks
    const uint32_t* __restrict__ octads,     // [759] 24-bit weight-8 masks
    float* __restrict__ q_out,               // [N, 24] unit-norm nearest minimal vector v / sqrt(32)
    int N
) {
    __shared__ float s_z[24];
    __shared__ float s_best_dot[128];
    __shared__ int s_best_kind[128];   // 1 = octad, 2 = odd-coset, 3 = bihalf
    __shared__ int s_best_idx[128];    // octad idx [0..758] or golay idx [0..4095] or packed (i1<<8 | i2)
    __shared__ int s_best_aux[128];    // 8-bit sign mask for octad, or m in [0..23] for odd-coset

    int row = blockIdx.x;
    if (row >= N) return;
    int tid = threadIdx.x;

    if (tid < 24) {
        s_z[tid] = z_in[(size_t)row * 24 + tid];
    }
    __syncthreads();

    float z[24];
    #pragma unroll
    for (int d = 0; d < 24; ++d) {
        z[d] = s_z[d];
    }

    float best_dot = -1e30f;
    int best_kind = 3;
    int best_idx = 0;
    int best_aux = 0;

    // 1. Thread 0 evaluates exact Shape 3: (+-4, +-4, 0^22) -> 4 * (|z_i1| + |z_i2|)
    if (tid == 0) {
        int i1 = 0, i2 = 1;
        if (fabsf(z[1]) > fabsf(z[0])) { i1 = 1; i2 = 0; }
        for (int d = 2; d < 24; ++d) {
            float a = fabsf(z[d]);
            if (a > fabsf(z[i1])) {
                i2 = i1;
                i1 = d;
            } else if (a > fabsf(z[i2])) {
                i2 = d;
            }
        }
        best_dot = 4.0f * (fabsf(z[i1]) + fabsf(z[i2]));
        best_kind = 3;
        best_idx = (i1 << 8) | i2;
        best_aux = ((z[i1] < 0.0f) ? 1 : 0) | ((z[i2] < 0.0f) ? 2 : 0);
    }

    // 2. Cooperative Shape 1: 759 octads x 128 even-minus sign patterns = 97,152 vectors
    for (int o_idx = tid; o_idx < 759; o_idx += 128) {
        uint32_t mask = octads[o_idx];
        float sum_abs = 0.0f;
        float min_abs = 1e30f;
        int min_slot = 0;
        int neg_mask = 0;
        int neg_cnt = 0;
        int slot = 0;

        uint32_t tmp = mask;
        while (tmp != 0u) {
            int bit = __ffs(tmp) - 1;
            tmp &= (tmp - 1u);
            float val = z[bit];
            float aval = fabsf(val);
            sum_abs += aval;
            if (val < 0.0f) {
                neg_mask |= (1 << slot);
                neg_cnt++;
            }
            if (aval < min_abs) {
                min_abs = aval;
                min_slot = slot;
            }
            slot++;
        }
        if ((neg_cnt & 1) != 0) {
            sum_abs -= 2.0f * min_abs;
            neg_mask ^= (1 << min_slot);
        }
        float cand_dot = 2.0f * sum_abs;
        if (cand_dot > best_dot) {
            best_dot = cand_dot;
            best_kind = 1;
            best_idx = o_idx;
            best_aux = neg_mask;
        }
    }

    // 3. Cooperative Shape 2: 4,096 Golay codewords x 24 positions = 98,304 vectors
    for (int g_idx = tid; g_idx < 4096; g_idx += 128) {
        uint32_t cw = golay_cws[g_idx];
        float base_dot = 0.0f;
        float max_gain = -1e30f;
        int best_m = 0;
        #pragma unroll
        for (int d = 0; d < 24; ++d) {
            float b = ((cw >> d) & 1u) ? -1.0f : 1.0f;
            float bz = b * z[d];
            base_dot += bz;
            float neg_bz = -bz;
            if (neg_bz > max_gain) {
                max_gain = neg_bz;
                best_m = d;
            }
        }
        float cand_dot = base_dot + 4.0f * max_gain;
        if (cand_dot > best_dot) {
            best_dot = cand_dot;
            best_kind = 2;
            best_idx = g_idx;
            best_aux = best_m;
        }
    }

    s_best_dot[tid] = best_dot;
    s_best_kind[tid] = best_kind;
    s_best_idx[tid] = best_idx;
    s_best_aux[tid] = best_aux;
    __syncthreads();

    // Parallel tree reduction over 128 threads
    for (int stride = 64; stride > 0; stride >>= 1) {
        if (tid < stride) {
            if (s_best_dot[tid + stride] > s_best_dot[tid]) {
                s_best_dot[tid] = s_best_dot[tid + stride];
                s_best_kind[tid] = s_best_kind[tid + stride];
                s_best_idx[tid] = s_best_idx[tid + stride];
                s_best_aux[tid] = s_best_aux[tid + stride];
            }
        }
        __syncthreads();
    }

    // Reconstruct winning unit-norm minimal Leech vector v / sqrt(32)
    if (tid == 0) {
        const float inv_sqrt32 = 0.17677669529663689f; // 1.0 / sqrt(32.0)
        float out_v[24];
        #pragma unroll
        for (int d = 0; d < 24; ++d) out_v[d] = 0.0f;

        int win_kind = s_best_kind[0];
        int win_idx = s_best_idx[0];
        int win_aux = s_best_aux[0];

        if (win_kind == 1) {
            uint32_t mask = octads[win_idx];
            int slot = 0;
            while (mask != 0u) {
                int bit = __ffs(mask) - 1;
                mask &= (mask - 1u);
                float sgn = ((win_aux >> slot) & 1) ? -2.0f : 2.0f;
                out_v[bit] = sgn * inv_sqrt32;
                slot++;
            }
        } else if (win_kind == 2) {
            uint32_t cw = golay_cws[win_idx];
            #pragma unroll
            for (int d = 0; d < 24; ++d) {
                float b = ((cw >> d) & 1u) ? -1.0f : 1.0f;
                out_v[d] = ((d == win_aux) ? (-3.0f * b) : b) * inv_sqrt32;
            }
        } else {
            int i1 = (win_idx >> 8) & 0xff;
            int i2 = win_idx & 0xff;
            out_v[i1] = ((win_aux & 1) ? -4.0f : 4.0f) * inv_sqrt32;
            out_v[i2] = ((win_aux & 2) ? -4.0f : 4.0f) * inv_sqrt32;
        }

        float* dst = q_out + (size_t)row * 24;
        #pragma unroll
        for (int d = 0; d < 24; ++d) {
            dst[d] = out_v[d];
        }
    }
}

extern "C" int launch_leech24_full_shell_snap(
    const float* z_in,
    const uint32_t* golay_cws,
    const uint32_t* octads,
    float* q_out,
    int N
) {
    if (!z_in || !golay_cws || !octads || !q_out || N <= 0) return -1;
    leech24_full_shell_snap_kernel<<<N, 128>>>(z_in, golay_cws, octads, q_out, N);
    return (int)cudaGetLastError();
}

/*
 * Indexed Full-Shell Snap Kernel:
 * Returns BOTH unit-norm nearest vector `q_out [N, 24]` AND exact canonical row index
 * `idx_out [N]` in `0 .. 196559` matching `imf/leech_roots.py::leech_minimal_vectors_int()`!
 *   - Shape 1 (`0 .. 97151`): `o_idx * 128 + (neg_mask >> 1)`
 *   - Shape 2 (`97152 .. 195455`): `97152 + best_m * 4096 + g_idx`
 *   - Shape 3 (`195456 .. 196559`): `195456 + pair_rank(lo, hi) * 4 + sign_rank`
 */
__global__ void leech24_full_shell_snap_indexed_kernel(
    const float* __restrict__ z_in,
    const uint32_t* __restrict__ golay_cws,
    const uint32_t* __restrict__ octads,
    float* __restrict__ q_out,
    int32_t* __restrict__ idx_out,
    int N
) {
    __shared__ float s_z[24];
    __shared__ float s_best_dot[128];
    __shared__ int s_best_kind[128];
    __shared__ int s_best_idx[128];
    __shared__ int s_best_aux[128];

    int row = blockIdx.x;
    if (row >= N) return;
    int tid = threadIdx.x;

    if (tid < 24) s_z[tid] = z_in[(size_t)row * 24 + tid];
    __syncthreads();

    float z[24];
    #pragma unroll
    for (int d = 0; d < 24; ++d) z[d] = s_z[d];

    float best_dot = -1e30f;
    int best_kind = 3;
    int best_idx = 0;
    int best_aux = 0;

    if (tid == 0) {
        int i1 = 0, i2 = 1;
        if (fabsf(z[1]) > fabsf(z[0])) { i1 = 1; i2 = 0; }
        for (int d = 2; d < 24; ++d) {
            float a = fabsf(z[d]);
            if (a > fabsf(z[i1])) { i2 = i1; i1 = d; }
            else if (a > fabsf(z[i2])) { i2 = d; }
        }
        best_dot = 4.0f * (fabsf(z[i1]) + fabsf(z[i2]));
        best_kind = 3;
        best_idx = (i1 << 8) | i2;
        best_aux = ((z[i1] < 0.0f) ? 1 : 0) | ((z[i2] < 0.0f) ? 2 : 0);
    }

    for (int o_idx = tid; o_idx < 759; o_idx += 128) {
        uint32_t mask = octads[o_idx];
        float sum_abs = 0.0f;
        float min_abs = 1e30f;
        int min_slot = 0;
        int neg_mask = 0;
        int neg_cnt = 0;
        int slot = 0;
        uint32_t tmp = mask;
        while (tmp != 0u) {
            int bit = __ffs(tmp) - 1;
            tmp &= (tmp - 1u);
            float val = z[bit];
            float aval = fabsf(val);
            sum_abs += aval;
            if (val < 0.0f) { neg_mask |= (1 << slot); neg_cnt++; }
            if (aval < min_abs) { min_abs = aval; min_slot = slot; }
            slot++;
        }
        if ((neg_cnt & 1) != 0) {
            sum_abs -= 2.0f * min_abs;
            neg_mask ^= (1 << min_slot);
        }
        float cand_dot = 2.0f * sum_abs;
        if (cand_dot > best_dot) {
            best_dot = cand_dot;
            best_kind = 1;
            best_idx = o_idx;
            best_aux = neg_mask;
        }
    }

    for (int g_idx = tid; g_idx < 4096; g_idx += 128) {
        uint32_t cw = golay_cws[g_idx];
        float base_dot = 0.0f;
        float max_gain = -1e30f;
        int best_m = 0;
        #pragma unroll
        for (int d = 0; d < 24; ++d) {
            float b = ((cw >> d) & 1u) ? -1.0f : 1.0f;
            float bz = b * z[d];
            base_dot += bz;
            float neg_bz = -bz;
            if (neg_bz > max_gain) { max_gain = neg_bz; best_m = d; }
        }
        float cand_dot = base_dot + 4.0f * max_gain;
        if (cand_dot > best_dot) {
            best_dot = cand_dot;
            best_kind = 2;
            best_idx = g_idx;
            best_aux = best_m;
        }
    }

    s_best_dot[tid] = best_dot;
    s_best_kind[tid] = best_kind;
    s_best_idx[tid] = best_idx;
    s_best_aux[tid] = best_aux;
    __syncthreads();

    for (int stride = 64; stride > 0; stride >>= 1) {
        if (tid < stride && s_best_dot[tid + stride] > s_best_dot[tid]) {
            s_best_dot[tid] = s_best_dot[tid + stride];
            s_best_kind[tid] = s_best_kind[tid + stride];
            s_best_idx[tid] = s_best_idx[tid + stride];
            s_best_aux[tid] = s_best_aux[tid + stride];
        }
        __syncthreads();
    }

    if (tid == 0) {
        const float inv_sqrt32 = 0.17677669529663689f;
        float out_v[24];
        #pragma unroll
        for (int d = 0; d < 24; ++d) out_v[d] = 0.0f;

        int win_kind = s_best_kind[0];
        int win_idx = s_best_idx[0];
        int win_aux = s_best_aux[0];
        int32_t canon_idx = 0;

        if (win_kind == 1) {
            uint32_t mask = octads[win_idx];
            int slot = 0;
            while (mask != 0u) {
                int bit = __ffs(mask) - 1;
                mask &= (mask - 1u);
                out_v[bit] = (((win_aux >> slot) & 1) ? -2.0f : 2.0f) * inv_sqrt32;
                slot++;
            }
            canon_idx = win_idx * 128 + ((win_aux >> 1) & 127);
        } else if (win_kind == 2) {
            uint32_t cw = golay_cws[win_idx];
            #pragma unroll
            for (int d = 0; d < 24; ++d) {
                float b = ((cw >> d) & 1u) ? -1.0f : 1.0f;
                out_v[d] = ((d == win_aux) ? (-3.0f * b) : b) * inv_sqrt32;
            }
            canon_idx = 97152 + win_aux * 4096 + win_idx;
        } else {
            int i1 = (win_idx >> 8) & 0xff;
            int i2 = win_idx & 0xff;
            int neg1 = (win_aux & 1) ? 1 : 0;
            int neg2 = (win_aux & 2) ? 1 : 0;
            out_v[i1] = (neg1 ? -4.0f : 4.0f) * inv_sqrt32;
            out_v[i2] = (neg2 ? -4.0f : 4.0f) * inv_sqrt32;
            int lo = i1, hi = i2, neg_lo = neg1, neg_hi = neg2;
            if (lo > hi) {
                lo = i2; hi = i1; neg_lo = neg2; neg_hi = neg1;
            }
            int pair_rank = lo * 23 - ((lo * (lo - 1)) >> 1) + (hi - lo - 1);
            int sign_rank = (neg_lo << 1) | neg_hi;
            canon_idx = 195456 + pair_rank * 4 + sign_rank;
        }

        float* dst = q_out + (size_t)row * 24;
        #pragma unroll
        for (int d = 0; d < 24; ++d) dst[d] = out_v[d];
        idx_out[row] = canon_idx;
    }
}

/*
 * Fused Warp-Parallel 64-Bit (`2.67 bpw`) Two-Shell Leech24 Linear Kernel:
 * Computes `Y[M, Out] = X[M, K_pad] @ W_dequant^T` directly from `packed_u64 [Out, K_blocks]`
 * (`K_blocks = K_pad / 24`, certified by Theorem 26) + L2-resident `roots_i8 [196560, 24]` (`4.50 MiB`)!
 * Each warp (`32` lanes) computes ONE `out_row` across up to `M_TILE = 8` token rows simultaneously
 * in registers without ever writing uncompressed FP16/FP32 weights to global VRAM!
 */
__global__ void leech24_u64_warp_linear_kernel(
    const float* __restrict__ x_in,         // [M, K_pad]
    const uint64_t* __restrict__ packed_w,  // [Out, K_blocks]
    const int8_t* __restrict__ roots_i8,    // [196560, 24]
    float* __restrict__ y_out,              // [M, Out]
    int M,
    int Out,
    int K_blocks
) {
    int warp_global = (blockIdx.x * blockDim.x + threadIdx.x) >> 5;
    int lane = threadIdx.x & 31;
    int m_base = blockIdx.y * 8;
    if (warp_global >= Out || m_base >= M) return;

    int m_cnt = M - m_base;
    if (m_cnt > 8) m_cnt = 8;

    float acc[8] = {0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f};
    const float inv_sqrt32 = 0.17677669529663689f;
    const uint64_t* w_row = packed_w + (size_t)warp_global * K_blocks;
    int K_pad = K_blocks * 24;

    for (int b = lane; b < K_blocks; b += 32) {
        uint64_t pk = w_row[b];
        uint32_t idx1 = (uint32_t)(pk & 0x3FFFFull);
        uint32_t idx2 = (uint32_t)((pk >> 18) & 0x3FFFFull);
        uint16_t sc16 = (uint16_t)((pk >> 36) & 0xFFFFull);
        uint32_t rat12 = (uint32_t)((pk >> 52) & 0xFFFull);

        float a1 = __half2float(__ushort_as_half(sc16)) * inv_sqrt32;
        float a2 = a1 * ((float)rat12 * (1.0f / 4095.0f));

        const int8_t* r1 = roots_i8 + (size_t)idx1 * 24;
        const int8_t* r2 = roots_i8 + (size_t)idx2 * 24;

        float w_loc[24];
        #pragma unroll
        for (int d = 0; d < 24; ++d) {
            w_loc[d] = a1 * (float)r1[d] + a2 * (float)r2[d];
        }

        int col0 = b * 24;
        for (int mi = 0; mi < m_cnt; ++mi) {
            const float* x_ptr = x_in + (size_t)(m_base + mi) * K_pad + col0;
            float dot = 0.0f;
            #pragma unroll
            for (int d = 0; d < 24; ++d) {
                dot += x_ptr[d] * w_loc[d];
            }
            acc[mi] += dot;
        }
    }

    #pragma unroll
    for (int offset = 16; offset > 0; offset >>= 1) {
        #pragma unroll
        for (int mi = 0; mi < 8; ++mi) {
            acc[mi] += __shfl_down_sync(0xffffffffu, acc[mi], offset);
        }
    }

    if (lane == 0) {
        for (int mi = 0; mi < m_cnt; ++mi) {
            y_out[(size_t)(m_base + mi) * Out + warp_global] = acc[mi];
        }
    }
}

extern "C" int launch_leech24_full_shell_snap_indexed(
    const float* z_in,
    const uint32_t* golay_cws,
    const uint32_t* octads,
    float* q_out,
    int32_t* idx_out,
    int N
) {
    if (!z_in || !golay_cws || !octads || !q_out || !idx_out || N <= 0) return -1;
    leech24_full_shell_snap_indexed_kernel<<<N, 128>>>(z_in, golay_cws, octads, q_out, idx_out, N);
    return (int)cudaGetLastError();
}

extern "C" int launch_leech24_u64_linear(
    const float* x_in,
    const uint64_t* packed_w,
    const int8_t* roots_i8,
    float* y_out,
    int M,
    int Out,
    int K_blocks
) {
    if (!x_in || !packed_w || !roots_i8 || !y_out || M <= 0 || Out <= 0 || K_blocks <= 0) return -1;
    // 4 warps per block (128 threads) -> 4 Out rows per blockIdx.x, 8 M rows per blockIdx.y
    dim3 grid((Out + 3) / 4, (M + 7) / 8);
    leech24_u64_warp_linear_kernel<<<grid, 128>>>(x_in, packed_w, roots_i8, y_out, M, Out, K_blocks);
    return (int)cudaGetLastError();
}
