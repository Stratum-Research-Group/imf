#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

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
