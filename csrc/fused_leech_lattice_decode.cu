#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

// 24-dimensional Leech lattice (Lambda_24) codebook + FP16 scale dequantizer
__global__ void k(const uint16_t* __restrict__ indices, const half* __restrict__ scales,
                  const float* __restrict__ codebook, float* __restrict__ out, int num_vectors, int codebook_size) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= num_vectors) return;
    int c_idx = (int)indices[idx] % codebook_size;
    float s = __half2float(scales[idx]);
    const float* row = codebook + (size_t)c_idx * 24;
    float* dst = out + (size_t)idx * 24;
    #pragma unroll
    for (int d = 0; d < 24; d++) {
        dst[d] = row[d] * s;
    }
}
extern "C" int launch_leech_lattice_decode(const uint16_t* indices, const half* scales,
                                           const float* codebook, float* out, int num_vectors, int codebook_size) {
    if (!indices || !scales || !codebook || !out || num_vectors <= 0 || codebook_size <= 0) return -1;
    k<<<(num_vectors + 127) / 128, 128>>>(indices, scales, codebook, out, num_vectors, codebook_size);
    return (int)cudaGetLastError();
}
