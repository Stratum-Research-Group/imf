#pragma once
/**
 * csrc/fused_blackwell_fp4_plq.cu
 * Blackwell SM 12.0 Hybrid FP4 E2M1 / PLQ Tensor Core GEMM & SIMT Kernel.
 * Fixes F-04 stack-resident fp4_table spills using shared/constant LUTs and adds
 * nvcuda::wmma 16x16x16 Tensor Core execution (HMMA SASS).
 */

#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <stdint.h>

#define WARP_SIZE 32

__device__ __constant__ float c_fp4_e2m1_lut[16] = {
    0.0f, 0.5f, 1.0f, 1.5f, 2.0f, 3.0f, 4.0f, 6.0f,
    -0.0f, -0.5f, -1.0f, -1.5f, -2.0f, -3.0f, -4.0f, -6.0f
};

__device__ __forceinline__ float decode_fp4_e2m1(uint8_t nibble) {
    return c_fp4_e2m1_lut[nibble & 0x0F];
}

extern "C" __global__ void fused_blackwell_fp4_plq_kernel(
    const uint8_t* __restrict__ act_fp4,    // [M, K / 2] FP4 packed activations
    const uint8_t* __restrict__ weight_plq, // [K / 2, N] 4-bit PLQ quantized weights
    const half* __restrict__ codebook,      // [16] E8 centroids
    half* __restrict__ out,                 // [M, N] Output activations
    int M, int N, int K
) {
    __shared__ half s_cb[16];
    int ltid = threadIdx.y * blockDim.x + threadIdx.x;
    if (ltid < 16) s_cb[ltid] = codebook[ltid];
    __syncthreads();

    int row = blockIdx.y * blockDim.y + threadIdx.y;
    int col = blockIdx.x * blockDim.x + threadIdx.x;

    if (row < M && col < N) {
        float accum = 0.0f;

        #pragma unroll 4
        for (int k_byte = 0; k_byte < K / 2; k_byte++) {
            uint8_t a_byte = act_fp4[(size_t)row * (K / 2) + k_byte];
            uint8_t w_byte = weight_plq[(size_t)k_byte * N + col];

            float a0 = decode_fp4_e2m1(a_byte & 0x0F);
            float a1 = decode_fp4_e2m1((a_byte >> 4) & 0x0F);

            float w0 = __half2float(s_cb[w_byte & 0x0F]);
            float w1 = __half2float(s_cb[(w_byte >> 4) & 0x0F]);

            accum += a0 * w0 + a1 * w1;
        }

        out[(size_t)row * N + col] = __float2half(accum);
    }
}

extern "C" __global__ void fused_blackwell_fp4_plq_wmma_tc_kernel(
    const uint8_t* __restrict__ act_fp4,    // [M, K / 2]
    const uint8_t* __restrict__ weight_plq, // [K / 2, N]
    const half* __restrict__ codebook,      // [16]
    half* __restrict__ out,                 // [M, N]
    int M, int N, int K
) {
    using namespace nvcuda;
    __shared__ half sA[32][24];
    __shared__ half sB[16][40];
    __shared__ half s_fp4[16];
    __shared__ half s_cb[16];
    __shared__ float sC[32][36];

    const int tid = threadIdx.x;
    const int warp_id = tid >> 5;
    const int warp_m = (warp_id >> 1) * 16;
    const int warp_n = (warp_id & 1) * 16;

    const int block_m = blockIdx.y * 32;
    const int block_n = blockIdx.x * 32;

    if (tid < 16) {
        s_fp4[tid] = __float2half(c_fp4_e2m1_lut[tid]);
        s_cb[tid] = codebook[tid];
    }
    __syncthreads();

    wmma::fragment<wmma::matrix_a, 16, 16, 16, half, wmma::row_major> a_frag;
    wmma::fragment<wmma::matrix_b, 16, 16, 16, half, wmma::row_major> b_frag;
    wmma::fragment<wmma::accumulator, 16, 16, 16, float> c_frag;
    wmma::fill_fragment(c_frag, 0.0f);

    const int k_half_bytes = K >> 1;
    for (int k0 = 0; k0 < K; k0 += 16) {
        #pragma unroll
        for (int idx = tid; idx < 512; idx += 128) {
            int rm = idx >> 4;
            int rk = idx & 15;
            int gm = block_m + rm;
            int gk = k0 + rk;
            if (gm < M && gk < K) {
                uint8_t ab = act_fp4[(size_t)gm * k_half_bytes + (gk >> 1)];
                uint8_t nib = (gk & 1) ? ((ab >> 4) & 0x0F) : (ab & 0x0F);
                sA[rm][rk] = s_fp4[nib];
            } else {
                sA[rm][rk] = __float2half(0.0f);
            }
        }
        #pragma unroll
        for (int idx = tid; idx < 512; idx += 128) {
            int rk = idx >> 5;
            int rn = idx & 31;
            int gk = k0 + rk;
            int gn = block_n + rn;
            if (gk < K && gn < N) {
                uint8_t wb = weight_plq[(size_t)(gk >> 1) * N + gn];
                uint8_t nib = (gk & 1) ? ((wb >> 4) & 0x0F) : (wb & 0x0F);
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
            out[(size_t)gm * N + gn] = __float2half(sC[rm][rn]);
        }
    }
}

extern "C" int launch_fused_blackwell_fp4_plq(
    const uint8_t* act_fp4,
    const uint8_t* weight_plq,
    const half* codebook,
    half* out,
    int M, int N, int K,
    cudaStream_t stream
) {
    if (!act_fp4 || !weight_plq || !codebook || !out || M <= 0 || N <= 0 || K <= 0 || (K & 1) != 0) {
        return -1;
    }
    dim3 block(128);
    dim3 grid((N + 31) / 32, (M + 31) / 32);
    fused_blackwell_fp4_plq_wmma_tc_kernel<<<grid, block, 0, stream>>>(
        act_fp4, weight_plq, codebook, out, M, N, K
    );
    cudaError_t err = cudaGetLastError();
    return (err == cudaSuccess) ? 0 : (int)err;
}
