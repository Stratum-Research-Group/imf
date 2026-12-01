#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

__global__ void k(const float* a, const float* b, float* o, size_t n) {
    size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    if (i < n) {
        float x = a[i];
        o[i] = (x / (1.f + expf(-x))) * b[i];
    }
}
extern "C" int launch_flash_swiglu(const float* a, const float* b, float* o, size_t n) {
    if (!a || !b || !o || n == 0) return -1;
    k<<<(unsigned int)((n + 255) / 256), 256>>>(a, b, o, n);
    return (int)cudaGetLastError();
}
