#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

__device__ float d8(const float* x, float* r) {
    float s = 0.0f;
    for (int i = 0; i < 8; i++) { r[i] = rintf(x[i]); s += r[i]; }
    if (((int)fabsf(s)) % 2 != 0) {
        int j = 0;
        float w = -1.0f;
        for (int i = 0; i < 8; i++) {
            float e = fabsf(x[i] - r[i]);
            if (e > w) { w = e; j = i; }
        }
        r[j] += (x[j] > r[j]) ? 1.f : -1.f;
    }
    float d = 0.0f;
    for (int i = 0; i < 8; i++) { float e = x[i] - r[i]; d += e * e; }
    return d;
}
__global__ void k(const float* x, float* o, int nb) {
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= nb) return;
    float v[8], y[8], ra[8], rb[8];
    for (int i = 0; i < 8; i++) v[i] = x[(size_t)b * 8 + i];
    float da = d8(v, ra);
    for (int i = 0; i < 8; i++) y[i] = v[i] - 0.5f;
    d8(y, rb);
    float db = 0.0f;
    for (int i = 0; i < 8; i++) {
        rb[i] += 0.5f;
        float e = v[i] - rb[i];
        db += e * e;
    }
    for (int i = 0; i < 8; i++) o[(size_t)b * 8 + i] = (da <= db) ? ra[i] : rb[i];
}
extern "C" int launch_e8_lattice_quant(const float* x, float* o, int nblocks) {
    if (!x || !o || nblocks <= 0) return -1;
    k<<<(nblocks + 127) / 128, 128>>>(x, o, nblocks);
    return (int)cudaGetLastError();
}
