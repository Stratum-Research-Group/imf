#pragma once
/**
 * csrc/fused_blackwell_transpose_plq.cu
 * Blackwell SM 12.0 Shared-Memory Bank-Conflict-Free Sub-Bit Matrix Transpose Kernel.
 * Fixes warp-shuffle lane aliasing (F-01) using padded 16x17 shared-memory tiles.
 */

#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <stdint.h>

#define WARP_SIZE 32
#define TRANSPOSE_TILE_DIM 16

extern "C" __global__ void fused_blackwell_transpose_plq_kernel(
    const uint8_t* __restrict__ in_packed,  // [rows_bytes, cols] Input row-major matrix
    uint8_t* __restrict__ out_transposed,  // [cols, rows_bytes] Output transposed matrix
    int rows_bytes, // K / 2
    int cols        // N
) {
    __shared__ uint8_t tile[TRANSPOSE_TILE_DIM][TRANSPOSE_TILE_DIM + 1];

    int r = blockIdx.y * TRANSPOSE_TILE_DIM + threadIdx.y;
    int c = blockIdx.x * TRANSPOSE_TILE_DIM + threadIdx.x;

    if (r < rows_bytes && c < cols) {
        tile[threadIdx.y][threadIdx.x] = in_packed[(size_t)r * cols + c];
    }
    __syncthreads();

    int r_out = blockIdx.x * TRANSPOSE_TILE_DIM + threadIdx.y;
    int c_out = blockIdx.y * TRANSPOSE_TILE_DIM + threadIdx.x;

    if (r_out < cols && c_out < rows_bytes) {
        out_transposed[(size_t)r_out * rows_bytes + c_out] = tile[threadIdx.x][threadIdx.y];
    }
}

extern "C" int launch_fused_blackwell_transpose_plq(
    const uint8_t* in_packed,
    uint8_t* out_transposed,
    int rows_bytes,
    int cols,
    cudaStream_t stream
) {
    if (!in_packed || !out_transposed || rows_bytes <= 0 || cols <= 0) {
        return -1;
    }
    dim3 block(TRANSPOSE_TILE_DIM, TRANSPOSE_TILE_DIM);
    dim3 grid((cols + TRANSPOSE_TILE_DIM - 1) / TRANSPOSE_TILE_DIM,
              (rows_bytes + TRANSPOSE_TILE_DIM - 1) / TRANSPOSE_TILE_DIM);
    fused_blackwell_transpose_plq_kernel<<<grid, block, 0, stream>>>(
        in_packed, out_transposed, rows_bytes, cols
    );
    cudaError_t err = cudaGetLastError();
    return (err == cudaSuccess) ? 0 : (int)err;
}
