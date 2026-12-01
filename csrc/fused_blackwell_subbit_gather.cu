#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

__global__ void k(const uint8_t* codes, const int* idx, const float* cb, float* o, int M, int D) {
    size_t t = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    if (t >= (size_t)M * D) return;
    int m = (int)(t / D), d = (int)(t % D);
    uint8_t b = codes[(size_t)idx[m] * (D / 4) + d / 4];
    o[t] = cb[(b >> (2 * (d % 4))) & 3];
}
extern "C" int launch_subbit_gather(const uint8_t* codes, const int* idx, const float* cb, float* o, int M, int D) {
    if (!codes || !idx || !cb || !o || D <= 0 || (D % 4) != 0 || M <= 0) return -1;
    size_t n = (size_t)M * D;
    k<<<(unsigned int)((n + 255) / 256), 256>>>(codes, idx, cb, o, M, D);
    return (int)cudaGetLastError();
}
