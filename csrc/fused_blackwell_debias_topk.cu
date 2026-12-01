#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

__global__ void k(const float* s, const float* bias, int* oi, float* ov, int R, int V, int K) {
    int r = blockIdx.x * blockDim.x + threadIdx.x;
    if (r >= R) return;
    float v[8];
    int id[8];
    for (int i = 0; i < K; i++) { v[i] = -INFINITY; id[i] = -1; }
    for (int j = 0; j < V; j++) {
        float x = s[(size_t)r * V + j] - bias[j];
        if (x > v[K - 1]) {
            int p = K - 1;
            while (p > 0 && v[p - 1] < x) { v[p] = v[p - 1]; id[p] = id[p - 1]; p--; }
            v[p] = x;
            id[p] = j;
        }
    }
    for (int i = 0; i < K; i++) { oi[(size_t)r * K + i] = id[i]; ov[(size_t)r * K + i] = v[i]; }
}
extern "C" int launch_debias_topk(const float* s, const float* bias, int* oi, float* ov, int R, int V, int K) {
    if (!s || !bias || !oi || !ov || K < 1 || K > 8 || R <= 0 || V < K) return -1;
    k<<<(R + 127) / 128, 128>>>(s, bias, oi, ov, R, V, K);
    return (int)cudaGetLastError();
}
