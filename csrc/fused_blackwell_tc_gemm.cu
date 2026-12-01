#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <mma.h>
#include <math.h>
#include <stdint.h>

using namespace nvcuda;
__global__ void k(const half* A, const half* B, float* C, int M, int N, int K) {
    int tm = blockIdx.y * 16, tn = blockIdx.x * 16;
    if (tm >= M || tn >= N) return;
    wmma::fragment<wmma::accumulator, 16, 16, 16, float> c;
    wmma::fill_fragment(c, 0.f);
    for (int kk = 0; kk < K; kk += 16) {
        wmma::fragment<wmma::matrix_a, 16, 16, 16, half, wmma::row_major> a;
        wmma::fragment<wmma::matrix_b, 16, 16, 16, half, wmma::row_major> b;
        wmma::load_matrix_sync(a, A + (size_t)tm * K + kk, K);
        wmma::load_matrix_sync(b, B + (size_t)kk * N + tn, N);
        wmma::mma_sync(c, a, b, c);
    }
    wmma::store_matrix_sync(C + (size_t)tm * N + tn, c, N, wmma::mem_row_major);
}
extern "C" int launch_tc_gemm(const half* A, const half* B, float* C, int M, int N, int K) {
    if (!A || !B || !C || M <= 0 || N <= 0 || K <= 0 || (M % 16) || (N % 16) || (K % 16)) return -1;
    dim3 g(N / 16, M / 16);
    k<<<g, 32>>>(A, B, C, M, N, K);
    return (int)cudaGetLastError();
}
