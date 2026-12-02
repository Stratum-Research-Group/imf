#include <cuda_runtime.h>
#include <math.h>
#include <stdint.h>

__global__ void quantum_superposition_kernel(
    const float* __restrict__ a,
    const float* __restrict__ b,
    const float* __restrict__ theta,
    float* __restrict__ out,
    size_t n) {
    size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    if (i < n) {
        float t = theta[i];
        float s, c;
        sincosf(t, &s, &c);
        out[i] = a[i] * c + b[i] * s;
    }
}

extern "C" int launch_quantum_superposition(
    const float* a,
    const float* b,
    const float* theta,
    float* out,
    size_t n) {
    if (!a || !b || !theta || !out || n == 0) return -1;
    unsigned int grid = (unsigned int)((n + 255) / 256);
    quantum_superposition_kernel<<<grid, 256>>>(a, b, theta, out, n);
    return (int)cudaGetLastError();
}
