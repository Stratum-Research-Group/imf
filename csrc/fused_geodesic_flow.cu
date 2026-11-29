#pragma once
/**
 * csrc/fused_geodesic_flow.cu
 * Continuous Lie-Algebraic so(8) Geodesic Flow Integrator.
 * Computes exact Cayley transformations R = (I + Omega)^-1 (I - Omega) for skew-symmetric
 * generator matrices Omega in so(8) via pivoted 8x8 Gauss-Jordan elimination (F-05 fix).
 */

#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <math.h>

#define DIM 8

extern "C" __global__ void fused_so8_geodesic_flow_kernel(
    const float* __restrict__ omega, // [B, 8, 8] Skew-symmetric generator matrices
    float* __restrict__ R,           // [B, 8, 8] Orthogonal rotation matrices in SO(8)
    int batch_size
) {
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= batch_size) return;

    const float* in_omega = &omega[(size_t)b * DIM * DIM];
    float* out_R = &R[(size_t)b * DIM * DIM];

    double A[DIM][DIM];
    double B[DIM][DIM];

    #pragma unroll
    for (int i = 0; i < DIM; ++i) {
        #pragma unroll
        for (int j = 0; j < DIM; ++j) {
            double om = (double)in_omega[i * DIM + j];
            double eye = (i == j) ? 1.0 : 0.0;
            A[i][j] = eye + om;
            B[i][j] = eye - om;
        }
    }

    // Solve (I + Omega) R = (I - Omega) via in-register Gauss-Jordan elimination with partial pivoting
    for (int col = 0; col < DIM; ++col) {
        int piv = col;
        double max_abs = fabs(A[col][col]);
        for (int r = col + 1; r < DIM; ++r) {
            double v = fabs(A[r][col]);
            if (v > max_abs) {
                max_abs = v;
                piv = r;
            }
        }
        if (piv != col) {
            #pragma unroll
            for (int c = 0; c < DIM; ++c) {
                double ta = A[col][c]; A[col][c] = A[piv][c]; A[piv][c] = ta;
                double tb = B[col][c]; B[col][c] = B[piv][c]; B[piv][c] = tb;
            }
        }

        double inv_diag = (max_abs > 1e-12) ? (1.0 / A[col][col]) : 1.0;
        #pragma unroll
        for (int c = 0; c < DIM; ++c) {
            A[col][c] *= inv_diag;
            B[col][c] *= inv_diag;
        }

        for (int r = 0; r < DIM; ++r) {
            if (r == col) continue;
            double factor = A[r][col];
            if (factor != 0.0) {
                #pragma unroll
                for (int c = 0; c < DIM; ++c) {
                    A[r][c] -= factor * A[col][c];
                    B[r][c] -= factor * B[col][c];
                }
            }
        }
    }

    #pragma unroll
    for (int i = 0; i < DIM; ++i) {
        #pragma unroll
        for (int j = 0; j < DIM; ++j) {
            out_R[i * DIM + j] = (float)B[i][j];
        }
    }
}

extern "C" int launch_fused_so8_geodesic_flow(
    const float* omega,
    float* R,
    int batch_size,
    cudaStream_t stream
) {
    if (!omega || !R || batch_size <= 0) {
        return -1;
    }
    int block = 256;
    int grid = (batch_size + block - 1) / block;
    fused_so8_geodesic_flow_kernel<<<grid, block, 0, stream>>>(omega, R, batch_size);
    cudaError_t err = cudaGetLastError();
    return (err == cudaSuccess) ? 0 : (int)err;
}
