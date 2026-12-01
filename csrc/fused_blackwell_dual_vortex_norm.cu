#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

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
