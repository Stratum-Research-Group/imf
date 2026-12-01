#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

// Barycentric softmax-gated linear combination across E experts per token
__global__ void k(const float* __restrict__ expert_outs, const float* __restrict__ router_logits,
                  float* __restrict__ out, int T, int E, int D) {
    int t = blockIdx.x;
    if (t >= T) return;
    extern __shared__ float sh[];
    if (threadIdx.x == 0) {
        float mx = -INFINITY;
        for (int e = 0; e < E; e++) mx = fmaxf(mx, router_logits[(size_t)t * E + e]);
        float s = 0.0f;
        for (int e = 0; e < E; e++) {
            float w = expf(router_logits[(size_t)t * E + e] - mx);
            sh[e] = w;
            s += w;
        }
        for (int e = 0; e < E; e++) sh[e] /= fmaxf(s, 1e-12f);
    }
    __syncthreads();
    for (int d = threadIdx.x; d < D; d += blockDim.x) {
        float acc = 0.0f;
        for (int e = 0; e < E; e++) {
            acc += sh[e] * expert_outs[((size_t)t * E + e) * D + d];
        }
        out[(size_t)t * D + d] = acc;
    }
}
extern "C" int launch_dense_mope(const float* expert_outs, const float* router_logits, float* out, int T, int E, int D) {
    if (!expert_outs || !router_logits || !out || T <= 0 || E <= 0 || E > 256 || D <= 0) return -1;
    k<<<T, 128, E * sizeof(float)>>>(expert_outs, router_logits, out, T, E, D);
    return (int)cudaGetLastError();
}
