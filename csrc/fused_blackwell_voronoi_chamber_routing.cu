#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

__global__ void k(const float* x, const float* c, int* idx, int T, int Kc, int D) {
    int t = blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= T) return;
    int best = 0;
    float bv = -INFINITY;
    for (int j = 0; j < Kc; j++) {
        float s = 0.0f;
        for (int d = 0; d < D; d++) s += x[(size_t)t * D + d] * c[(size_t)j * D + d];
        if (s > bv) { bv = s; best = j; }
    }
    idx[t] = best;
}
extern "C" int launch_voronoi_chamber_routing(const float* x, const float* c, int* idx, int T, int Kc, int D) {
    if (!x || !c || !idx || T <= 0 || Kc <= 0 || D <= 0) return -1;
    k<<<(T + 127) / 128, 128>>>(x, c, idx, T, Kc, D);
    return (int)cudaGetLastError();
}
