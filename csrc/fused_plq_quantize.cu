#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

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
