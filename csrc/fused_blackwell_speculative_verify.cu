#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

__global__ void k(const float* lg, const int* dr, int* acc, int B, int G, int V) {
    int b = blockIdx.x * blockDim.x + threadIdx.x;
    if (b >= B) return;
    int n = 0;
    for (int g = 0; g < G; g++) {
        const float* p = lg + ((size_t)b * G + g) * V;
        int am = 0;
        float bv = p[0];
        for (int j = 1; j < V; j++) {
            if (p[j] > bv) { bv = p[j]; am = j; }
        }
        if (am == dr[b * G + g]) n++;
        else break;
    }
    acc[b] = n;
}
extern "C" int launch_speculative_verify(const float* lg, const int* dr, int* acc, int B, int G, int V) {
    if (!lg || !dr || !acc || B <= 0 || G <= 0 || V <= 0) return -1;
    k<<<(B + 127) / 128, 128>>>(lg, dr, acc, B, G, V);
    return (int)cudaGetLastError();
}
