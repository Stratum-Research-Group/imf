#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

// Online-softmax attention with SO(D) per-head orthogonal query rotation (R @ q)
__global__ void k(const float* __restrict__ Q, const float* __restrict__ K_mat,
                  const float* __restrict__ V, const float* __restrict__ R,
                  float* __restrict__ Out, int B, int H, int S, int D, float scale) {
    int bh = blockIdx.x;
    int q_idx = blockIdx.y * blockDim.x + threadIdx.x;
    if (bh >= B * H || q_idx >= S) return;
    int h = bh % H;
    size_t bh_off = (size_t)bh * S * D;
    const float* R_h = R + (size_t)h * D * D;
    const float* q_ptr = Q + bh_off + (size_t)q_idx * D;

    float q_rot[64];
    for (int r = 0; r < D; r++) {
        float sum = 0.0f;
        for (int c = 0; c < D; c++) sum += R_h[r * D + c] * q_ptr[c];
        q_rot[r] = sum;
    }
    float m_prev = -1e30f;
    float l_prev = 0.0f;
    float acc[64];
    for (int d = 0; d < D; d++) acc[d] = 0.0f;

    for (int k_idx = 0; k_idx < S; k_idx++) {
        const float* k_ptr = K_mat + bh_off + (size_t)k_idx * D;
        const float* v_ptr = V + bh_off + (size_t)k_idx * D;
        float score = 0.0f;
        for (int d = 0; d < D; d++) score += q_rot[d] * k_ptr[d];
        score *= scale;
        float m_curr = fmaxf(m_prev, score);
        float exp_old = expf(m_prev - m_curr);
        float exp_new = expf(score - m_curr);
        l_prev = l_prev * exp_old + exp_new;
        for (int d = 0; d < D; d++) acc[d] = acc[d] * exp_old + exp_new * v_ptr[d];
        m_prev = m_curr;
    }
    float inv_l = (l_prev > 0.0f) ? (1.0f / l_prev) : 0.0f;
    float* o_ptr = Out + bh_off + (size_t)q_idx * D;
    for (int d = 0; d < D; d++) o_ptr[d] = acc[d] * inv_l;
}
extern "C" int launch_manifold_attention(const float* Q, const float* K_mat, const float* V, const float* R,
                                         float* Out, int B, int H, int S, int D, float scale) {
    if (!Q || !K_mat || !V || !R || !Out || B <= 0 || H <= 0 || S <= 0 || D <= 0 || D > 64) return -1;
    dim3 grid(B * H, (S + 127) / 128);
    k<<<grid, 128>>>(Q, K_mat, V, R, Out, B, H, S, D, scale);
    return (int)cudaGetLastError();
}
