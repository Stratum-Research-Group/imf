#pragma once
/**
 * csrc/fused_blackwell_plq_gemm.cu
 * Blackwell SM 12.0 Optimized Fused Sub-Bit Polytope GEMM Kernel.
 * Provides both:
 *   1. fused_blackwell_plq_wmma_tc_kernel: SM 12.0 WMMA 16x16x16 Tensor Core GEMM with shared-memory
 *      on-the-fly E8 nibble dequantization and zero-padded tail support.
 *   2. fused_blackwell_plq_gemm_kernel: General SIMT kernel retained for odd K or legacy callers.
 */

#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <stdint.h>

#define WARP_SIZE 32
#define CHUNK_K 64
#define E8_DIM 8

__device__ __forceinline__ half2 dequant_e8_pair_blackwell(uint8_t packed_idx, const half* __restrict__ codebook) {
    uint32_t low_idx = packed_idx & 0x0F;
    uint32_t high_idx = (packed_idx >> 4) & 0x0F;
    return __halves2half2(codebook[low_idx], codebook[high_idx]);
}

extern "C" __global__ void fused_blackwell_plq_gemm_kernel(
    const half* __restrict__ A,          // [M, K] Activation matrix (FP16)
    const uint8_t* __restrict__ B_quant, // [K / 2, N] Sub-bit packed weight indices
    const half* __restrict__ codebook,   // [16] Discrete Gosset Voronoi centroids
    half* __restrict__ C,                // [M, N] Output matrix (FP16)
    int M, int N, int K
) {
    __shared__ half s_cb[16];
    int linear_tid = threadIdx.y * blockDim.x + threadIdx.x;
    if (linear_tid < 16) s_cb[linear_tid] = codebook[linear_tid];
    __syncthreads();

    int row = blockIdx.y * blockDim.y + threadIdx.y;
    int col = blockIdx.x * blockDim.x + threadIdx.x;

    if (row < M && col < N) {
        float accum = 0.0f;

        #pragma unroll 4
        for (int k = 0; k < K; k += 2) {
            half a0 = A[(size_t)row * K + k];
            half a1 = A[(size_t)row * K + k + 1];

            uint8_t packed_b = B_quant[(size_t)(k / 2) * N + col];
            half2 b_dequant = dequant_e8_pair_blackwell(packed_b, s_cb);

            accum += __half2float(a0) * __half2float(__low2half(b_dequant));
            accum += __half2float(a1) * __half2float(__high2half(b_dequant));
        }

        C[(size_t)row * N + col] = __float2half(accum);
    }
}

extern "C" __global__ void fused_blackwell_plq_wmma_tc_kernel(
    const half* __restrict__ A,          // [M, K] row-major FP16
    const uint8_t* __restrict__ B_quant, // [K / 2, N] nibble-packed
    const half* __restrict__ codebook,   // [16] FP16 E8 codebook
    half* __restrict__ C,                // [M, N] row-major FP16
    int M, int N, int K
) {
    using namespace nvcuda;
    // CTA = 128 threads (4 warps arranged 2x2 over a 32x32 output tile)
    __shared__ half sA[32][24];
    __shared__ half sB[16][40];
    __shared__ half s_cb[16];
    __shared__ float sC[32][36];

    const int tid = threadIdx.x;
    const int warp_id = tid >> 5;
    const int warp_m = (warp_id >> 1) * 16;
    const int warp_n = (warp_id & 1) * 16;

    const int block_m = blockIdx.y * 32;
    const int block_n = blockIdx.x * 32;

    if (tid < 16) s_cb[tid] = codebook[tid];
    __syncthreads();

    wmma::fragment<wmma::matrix_a, 16, 16, 16, half, wmma::row_major> a_frag;
    wmma::fragment<wmma::matrix_b, 16, 16, 16, half, wmma::row_major> b_frag;
    wmma::fragment<wmma::accumulator, 16, 16, 16, float> c_frag;
    wmma::fill_fragment(c_frag, 0.0f);

    for (int k0 = 0; k0 < K; k0 += 16) {
        // Load A tile [32 x 16] with 128 threads -> 4 halfs/thread
        #pragma unroll
        for (int idx = tid; idx < 512; idx += 128) {
            int rm = idx >> 4;
            int rk = idx & 15;
            int gm = block_m + rm;
            int gk = k0 + rk;
            sA[rm][rk] = (gm < M && gk < K) ? A[(size_t)gm * K + gk] : __float2half(0.0f);
        }
        // Dequant B tile [16 x 32] with 128 threads -> 4 halfs/thread (lo/hi nibbles along K)
        #pragma unroll
        for (int idx = tid; idx < 512; idx += 128) {
            int rk = idx >> 5;
            int rn = idx & 31;
            int gk = k0 + rk;
            int gn = block_n + rn;
            if (gk < K && gn < N) {
                uint8_t packed = B_quant[(size_t)(gk >> 1) * N + gn];
                uint8_t nib = (gk & 1) ? ((packed >> 4) & 0x0F) : (packed & 0x0F);
                sB[rk][rn] = s_cb[nib];
            } else {
                sB[rk][rn] = __float2half(0.0f);
            }
        }
        __syncthreads();

        wmma::load_matrix_sync(a_frag, &sA[warp_m][0], 24);
        wmma::load_matrix_sync(b_frag, &sB[0][warp_n], 40);
        wmma::mma_sync(c_frag, a_frag, b_frag, c_frag);
        __syncthreads();
    }

    wmma::store_matrix_sync(&sC[warp_m][warp_n], c_frag, 36, wmma::mem_row_major);
    __syncthreads();

    #pragma unroll
    for (int idx = tid; idx < 1024; idx += 128) {
        int rm = idx >> 5;
        int rn = idx & 31;
        int gm = block_m + rm;
        int gn = block_n + rn;
        if (gm < M && gn < N) {
            C[(size_t)gm * N + gn] = __float2half(sC[rm][rn]);
        }
    }
}

extern "C" int launch_fused_blackwell_plq_gemm(
    const half* A,
    const uint8_t* B_quant,
    const half* codebook,
    half* C,
    int M, int N, int K,
    cudaStream_t stream
) {
    if (!A || !B_quant || !codebook || !C || M <= 0 || N <= 0 || K <= 0 || (K & 1) != 0) {
        return -1;
    }
    dim3 block(128);
    dim3 grid((N + 31) / 32, (M + 31) / 32);
    fused_blackwell_plq_wmma_tc_kernel<<<grid, block, 0, stream>>>(
        A, B_quant, codebook, C, M, N, K
    );
    cudaError_t err = cudaGetLastError();
    return (err == cudaSuccess) ? 0 : (int)err;
}
