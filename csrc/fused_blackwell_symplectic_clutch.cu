/*
 * csrc/fused_blackwell_symplectic_clutch.cu
 * =========================================
 * Warp-shuffle Blackwell SM 12.0 CUDA kernel for the Pade-(2,2) symplectic
 * Cayley clutch step: out = z + 2 * (A z + A^2 z + A^3 z) for D <= 32.
 * Each 32-thread warp processes one state vector row entirely in registers
 * using `__shfl_sync` without shared-memory bank conflicts or cuSOLVER calls.
 */

#include <cuda_runtime.h>
#include <cuda_bf16.h>
#include <stdint.h>

extern "C" __global__ void fused_blackwell_symplectic_clutch_f32(
    const float* __restrict__ z_in,   // [N, D]
    const float* __restrict__ a_mat,  // [D, D] row-major A = 0.5 * dt * Omega
    float* __restrict__ z_out,        // [N, D]
    int N,
    int D
) {
    int row = blockIdx.x * blockDim.y + threadIdx.y;
    int lane = threadIdx.x;  // 0..31
    if (row >= N) return;

    float z_val = (lane < D) ? z_in[row * D + lane] : 0.0f;

    float az = 0.0f;
    for (int k = 0; k < D; ++k) {
        float zk = __shfl_sync(0xffffffff, z_val, k);
        float a_lk = (lane < D) ? a_mat[lane * D + k] : 0.0f;
        az += a_lk * zk;
    }

    float a2z = 0.0f;
    for (int k = 0; k < D; ++k) {
        float azk = __shfl_sync(0xffffffff, az, k);
        float a_lk = (lane < D) ? a_mat[lane * D + k] : 0.0f;
        a2z += a_lk * azk;
    }

    float a3z = 0.0f;
    for (int k = 0; k < D; ++k) {
        float a2zk = __shfl_sync(0xffffffff, a2z, k);
        float a_lk = (lane < D) ? a_mat[lane * D + k] : 0.0f;
        a3z += a_lk * a2zk;
    }

    if (lane < D) {
        z_out[row * D + lane] = z_val + 2.0f * (az + a2z + a3z);
    }
}

extern "C" void launch_fused_symplectic_clutch_f32(
    const float* z_in,
    const float* a_mat,
    float* z_out,
    int N,
    int D,
    cudaStream_t stream
) {
    if (D > 32 || N <= 0) return;
    dim3 block(32, 4);
    dim3 grid((N + 3) / 4);
    fused_blackwell_symplectic_clutch_f32<<<grid, block, 0, stream>>>(z_in, a_mat, z_out, N, D);
}

extern "C" __global__ void fused_blackwell_symplectic_clutch_bf16(
    const __nv_bfloat16* __restrict__ z_in,   // [N, D]
    const __nv_bfloat16* __restrict__ a_mat,  // [D, D]
    __nv_bfloat16* __restrict__ z_out,        // [N, D]
    int N,
    int D
) {
    int row = blockIdx.x * blockDim.y + threadIdx.y;
    int lane = threadIdx.x;
    if (row >= N) return;

    float z_val = (lane < D) ? __bfloat162float(z_in[row * D + lane]) : 0.0f;

    float az = 0.0f;
    for (int k = 0; k < D; ++k) {
        float zk = __shfl_sync(0xffffffff, z_val, k);
        float a_lk = (lane < D) ? __bfloat162float(a_mat[lane * D + k]) : 0.0f;
        az += a_lk * zk;
    }

    float a2z = 0.0f;
    for (int k = 0; k < D; ++k) {
        float azk = __shfl_sync(0xffffffff, az, k);
        float a_lk = (lane < D) ? __bfloat162float(a_mat[lane * D + k]) : 0.0f;
        a2z += a_lk * azk;
    }

    float a3z = 0.0f;
    for (int k = 0; k < D; ++k) {
        float a2zk = __shfl_sync(0xffffffff, a2z, k);
        float a_lk = (lane < D) ? __bfloat162float(a_mat[lane * D + k]) : 0.0f;
        a3z += a_lk * a2zk;
    }

    if (lane < D) {
        z_out[row * D + lane] = __float2bfloat16(z_val + 2.0f * (az + a2z + a3z));
    }
}

extern "C" void launch_fused_symplectic_clutch_bf16(
    const void* z_in,
    const void* a_mat,
    void* z_out,
    int N,
    int D,
    cudaStream_t stream
) {
    if (D > 32 || N <= 0) return;
    dim3 block(32, 4);
    dim3 grid((N + 3) / 4);
    fused_blackwell_symplectic_clutch_bf16<<<grid, block, 0, stream>>>(
        reinterpret_cast<const __nv_bfloat16*>(z_in),
        reinterpret_cast<const __nv_bfloat16*>(a_mat),
        reinterpret_cast<__nv_bfloat16*>(z_out),
        N, D
    );
}
