#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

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
