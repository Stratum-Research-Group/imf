#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

__global__ void k(const float* x, float* o, int rows, int S, int D) {
    int r = blockIdx.x;
    if (r >= rows) return;
    int half_d = D / 2;
    float pos = (float)(r % S);
    for (int i = threadIdx.x; i < half_d; i += blockDim.x) {
        float f = powf(10000.f, -2.f * i / (float)D);
        float a = pos * f;
        float c = cosf(a), s = sinf(a);
        float x1 = x[(size_t)r * D + i];
        float x2 = x[(size_t)r * D + i + half_d];
        o[(size_t)r * D + i] = x1 * c - x2 * s;
        o[(size_t)r * D + i + half_d] = x2 * c + x1 * s;
    }
}
extern "C" int launch_rotary_embedding(const float* x, float* o, int rows, int S, int D) {
    if (!x || !o || D <= 0 || (D % 2) != 0 || rows <= 0 || S <= 0) return -1;
    k<<<rows, 128>>>(x, o, rows, S, D);
    return (int)cudaGetLastError();
}
