// benchmarks/forensic_cuda_kernels_bench.cu
// Forensic Hardware Benchmark for Headline csrc/*.cu Blackwell SM 12.0 Kernels
// Measures pure GPU kernel execution (cudaEventElapsedTime), host wall latency (incl. launch),
// throughput (GFLOPS / TFLOPS / GB/s), and numerical accuracy vs FP64/FP32/cuBLAS references.

#include <cuda_runtime.h>
#include <cuda_fp16.h>
#include <cublas_v2.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
#include <time.h>

#include <algorithm>
#include <vector>

// Include the 7 headline CUDA kernels directly (undef colliding macro names between headers)
#include "../csrc/fused_blackwell_plq_gemm.cu"
#undef WARP_SIZE
#undef CHUNK_K
#undef E8_DIM

#include "../csrc/fused_blackwell_fp4_plq.cu"
#undef WARP_SIZE

#include "../csrc/fused_blackwell_leech_mope.cu"
#undef LEECH_DIM
#undef NUM_EXPERTS
#undef WARP_SIZE

#include "../csrc/fused_geodesic_flow.cu"
#undef DIM

#include "../csrc/fused_blackwell_transpose_plq.cu"
#undef WARP_SIZE

#include "../csrc/dma_nvme_direct_p2p.cu"
#undef WARP_SIZE
#undef BLOCK_THREADS
#undef LEECH_DIM
#undef E8_DIM

#include "../csrc/fused_blackwell_lie_rolling_kv.cu"

#define CUDA_CHK(call) do { \
    cudaError_t _e = (call); \
    if (_e != cudaSuccess) { \
        fprintf(stderr, "CUDA error %s:%d: %s\n", __FILE__, __LINE__, cudaGetErrorString(_e)); \
        exit(2); \
    } \
} while (0)

#define CUBLAS_CHK(call) do { \
    cublasStatus_t _s = (call); \
    if (_s != CUBLAS_STATUS_SUCCESS) { \
        fprintf(stderr, "cuBLAS error %s:%d: %d\n", __FILE__, __LINE__, (int)_s); \
        exit(2); \
    } \
} while (0)

static inline double now_sec() {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
}

struct KernelStats {
    double gpu_mean_us, gpu_std_us, gpu_min_us;
    double host_mean_us, host_std_us;
};

static void calc_stats(const std::vector<double>& gpu_us, const std::vector<double>& host_us, KernelStats& out) {
    auto stats1 = [](const std::vector<double>& v, double& mean, double& sd, double& mn) {
        double s = 0.0;
        mn = v[0];
        for (double x : v) { s += x; if (x < mn) mn = x; }
        mean = s / v.size();
        double sq = 0.0;
        for (double x : v) sq += (x - mean) * (x - mean);
        sd = (v.size() > 1) ? sqrt(sq / (v.size() - 1)) : 0.0;
    };
    stats1(gpu_us, out.gpu_mean_us, out.gpu_std_us, out.gpu_min_us);
    double dummy = 0.0;
    stats1(host_us, out.host_mean_us, out.host_std_us, dummy);
}

// 8x8 matrix determinant in FP64 via partial pivoting
static double det8x8(const double A_in[8][8]) {
    double A[8][8];
    memcpy(A, A_in, sizeof(A));
    double det = 1.0;
    for (int col = 0; col < 8; ++col) {
        int piv = col;
        for (int r = col + 1; r < 8; ++r) {
            if (fabs(A[r][col]) > fabs(A[piv][col])) piv = r;
        }
        if (piv != col) {
            for (int c = 0; c < 8; ++c) std::swap(A[col][c], A[piv][c]);
            det = -det;
        }
        if (fabs(A[col][col]) < 1e-18) return 0.0;
        det *= A[col][col];
        for (int r = col + 1; r < 8; ++r) {
            double f = A[r][col] / A[col][col];
            for (int c = col; c < 8; ++c) A[r][c] -= f * A[col][c];
        }
    }
    return det;
}

static void make_skew_8x8(double Omega[8][8], double target_fro_norm, uint32_t seed) {
    memset(Omega, 0, 64 * sizeof(double));
    double sq = 0.0;
    for (int i = 0; i < 8; ++i) {
        for (int j = i + 1; j < 8; ++j) {
            seed = seed * 1664525u + 1013904223u;
            double v = ((double)(seed & 0xFFFF) / 32768.0) - 1.0;
            Omega[i][j] = v;
            Omega[j][i] = -v;
            sq += 2.0 * v * v;
        }
    }
    double scale = target_fro_norm / sqrt(sq);
    for (int i = 0; i < 8; ++i)
        for (int j = 0; j < 8; ++j)
            Omega[i][j] *= scale;
}

int main() {
    const char* out_json = "benchmark_results/forensic_cuda_kernels.json";
    cudaDeviceProp prop{};
    CUDA_CHK(cudaGetDeviceProperties(&prop, 0));
    size_t free_b = 0, total_b = 0;
    CUDA_CHK(cudaMemGetInfo(&free_b, &total_b));

    cublasHandle_t cublas{};
    CUBLAS_CHK(cublasCreate(&cublas));
    CUBLAS_CHK(cublasSetMathMode(cublas, CUBLAS_TENSOR_OP_MATH));

    cudaEvent_t ev0, ev1;
    CUDA_CHK(cudaEventCreate(&ev0));
    CUDA_CHK(cudaEventCreate(&ev1));

    FILE* jf = fopen(out_json, "w");
    if (!jf) { perror("fopen json"); return 1; }
    fprintf(jf, "{\n");
    fprintf(jf, "  \"device\": \"%s\",\n", prop.name);
    fprintf(jf, "  \"compute_capability\": \"%d.%d\",\n", prop.major, prop.minor);
    fprintf(jf, "  \"vram_free_at_start_mib\": %.2f,\n", free_b / (1024.0 * 1024.0));

    // =========================================================================
    // 1. fused_blackwell_plq_gemm vs cublasHgemm
    // =========================================================================
    printf("[1/7] Benchmarking fused_blackwell_plq_gemm_kernel vs cublasHgemm...\n");
    fprintf(jf, "  \"plq_gemm_vs_cublas_fp16\": [\n");
    struct GemmShape { int M, N, K; } gshapes[] = {
        {512, 512, 512},
        {1024, 1024, 1024},
        {2048, 4096, 2048}
    };
    for (int si = 0; si < 3; ++si) {
        int M = gshapes[si].M, N = gshapes[si].N, K = gshapes[si].K;
        std::vector<half> h_A(M * K), h_Bdense(K * N), h_codebook(16);
        std::vector<uint8_t> h_Bquant((K / 2) * N);
        for (int i = 0; i < 16; ++i) h_codebook[i] = __float2half(((float)i - 7.5f) * 0.05f);
        for (size_t i = 0; i < h_A.size(); ++i) h_A[i] = __float2half((((int)(i % 13)) - 6) * 0.05f);
        for (int k = 0; k < K / 2; ++k) {
            for (int n = 0; n < N; ++n) {
                uint8_t lo = (uint8_t)((k * 7 + n * 3) & 0x0F);
                uint8_t hi = (uint8_t)((k * 11 + n * 5) & 0x0F);
                h_Bquant[(size_t)k * N + n] = (uint8_t)((hi << 4) | lo);
                h_Bdense[(size_t)(2 * k) * N + n] = h_codebook[lo];
                h_Bdense[(size_t)(2 * k + 1) * N + n] = h_codebook[hi];
            }
        }

        half *d_A = nullptr, *d_B = nullptr, *d_C_plq = nullptr, *d_C_ref = nullptr, *d_cb = nullptr;
        uint8_t* d_Bq = nullptr;
        CUDA_CHK(cudaMalloc(&d_A, (size_t)M * K * sizeof(half)));
        CUDA_CHK(cudaMalloc(&d_B, (size_t)K * N * sizeof(half)));
        CUDA_CHK(cudaMalloc(&d_C_plq, (size_t)M * N * sizeof(half)));
        CUDA_CHK(cudaMalloc(&d_C_ref, (size_t)M * N * sizeof(half)));
        CUDA_CHK(cudaMalloc(&d_cb, 16 * sizeof(half)));
        CUDA_CHK(cudaMalloc(&d_Bq, (size_t)(K / 2) * N));

        CUDA_CHK(cudaMemcpy(d_A, h_A.data(), (size_t)M * K * sizeof(half), cudaMemcpyHostToDevice));
        CUDA_CHK(cudaMemcpy(d_B, h_Bdense.data(), (size_t)K * N * sizeof(half), cudaMemcpyHostToDevice));
        CUDA_CHK(cudaMemcpy(d_cb, h_codebook.data(), 16 * sizeof(half), cudaMemcpyHostToDevice));
        CUDA_CHK(cudaMemcpy(d_Bq, h_Bquant.data(), (size_t)(K / 2) * N, cudaMemcpyHostToDevice));

        dim3 block(16, 16);
        dim3 grid((N + 15) / 16, (M + 15) / 16);

        // Warmup + measure PLQ (5 repeats x 20 iters to keep 2048x4096 crisp)
        int iters = (M >= 2048) ? 20 : 100;
        for (int w = 0; w < 20; ++w)
            fused_blackwell_plq_gemm_kernel<<<grid, block>>>(d_A, d_Bq, d_cb, d_C_plq, M, N, K);
        CUDA_CHK(cudaDeviceSynchronize());

        std::vector<double> plq_gpu, plq_host;
        for (int r = 0; r < 5; ++r) {
            double h0 = now_sec();
            CUDA_CHK(cudaEventRecord(ev0));
            for (int it = 0; it < iters; ++it)
                fused_blackwell_plq_gemm_kernel<<<grid, block>>>(d_A, d_Bq, d_cb, d_C_plq, M, N, K);
            CUDA_CHK(cudaEventRecord(ev1));
            CUDA_CHK(cudaEventSynchronize(ev1));
            double h1 = now_sec();
            float ms = 0.0f; CUDA_CHK(cudaEventElapsedTime(&ms, ev0, ev1));
            plq_gpu.push_back((ms * 1000.0) / iters);
            plq_host.push_back(((h1 - h0) * 1e6) / iters);
        }

        // Benchmark cuBLAS FP16 GEMM reference (row-major C = A*B -> col-major C^T = B^T * A^T)
        half alpha = __float2half(1.0f), beta = __float2half(0.0f);
        for (int w = 0; w < 20; ++w)
            CUBLAS_CHK(cublasHgemm(cublas, CUBLAS_OP_N, CUBLAS_OP_N, N, M, K, &alpha, d_B, N, d_A, K, &beta, d_C_ref, N));
        CUDA_CHK(cudaDeviceSynchronize());

        std::vector<double> cub_gpu, cub_host;
        for (int r = 0; r < 5; ++r) {
            double h0 = now_sec();
            CUDA_CHK(cudaEventRecord(ev0));
            for (int it = 0; it < 100; ++it)
                CUBLAS_CHK(cublasHgemm(cublas, CUBLAS_OP_N, CUBLAS_OP_N, N, M, K, &alpha, d_B, N, d_A, K, &beta, d_C_ref, N));
            CUDA_CHK(cudaEventRecord(ev1));
            CUDA_CHK(cudaEventSynchronize(ev1));
            double h1 = now_sec();
            float ms = 0.0f; CUDA_CHK(cudaEventElapsedTime(&ms, ev0, ev1));
            cub_gpu.push_back((ms * 1000.0) / 100.0);
            cub_host.push_back(((h1 - h0) * 1e6) / 100.0);
        }

        // Check accuracy
        std::vector<half> h_plq(M * N), h_ref(M * N);
        CUDA_CHK(cudaMemcpy(h_plq.data(), d_C_plq, (size_t)M * N * sizeof(half), cudaMemcpyDeviceToHost));
        CUDA_CHK(cudaMemcpy(h_ref.data(), d_C_ref, (size_t)M * N * sizeof(half), cudaMemcpyDeviceToHost));
        double max_diff = 0.0;
        for (size_t i = 0; i < h_plq.size(); ++i) {
            double d = fabs((double)__half2float(h_plq[i]) - (double)__half2float(h_ref[i]));
            if (d > max_diff) max_diff = d;
        }

        KernelStats ks_plq, ks_cub;
        calc_stats(plq_gpu, plq_host, ks_plq);
        calc_stats(cub_gpu, cub_host, ks_cub);
        double ops = 2.0 * M * N * K;
        double plq_gflops = ops / (ks_plq.gpu_mean_us * 1e3);
        double cub_tflops = ops / (ks_cub.gpu_mean_us * 1e6);

        fprintf(jf, "    {\"M\": %d, \"N\": %d, \"K\": %d, \"plq_gpu_us\": %.2f, \"plq_gpu_std_us\": %.2f, \"plq_gflops\": %.2f, \"cublas_fp16_gpu_us\": %.2f, \"cublas_fp16_tflops\": %.2f, \"slowdown_vs_cublas\": %.2f, \"max_abs_diff\": %.4e}%s\n",
                M, N, K, ks_plq.gpu_mean_us, ks_plq.gpu_std_us, plq_gflops, ks_cub.gpu_mean_us, cub_tflops,
                ks_plq.gpu_mean_us / ks_cub.gpu_mean_us, max_diff, (si < 2 ? "," : ""));
        printf("  %dx%dx%d: PLQ=%.1f us (%.1f GFLOPS) | cuBLAS FP16=%.1f us (%.2f TFLOPS) | ratio=%.1fx slower | max_diff=%.3e\n",
               M, N, K, ks_plq.gpu_mean_us, plq_gflops, ks_cub.gpu_mean_us, cub_tflops, ks_plq.gpu_mean_us / ks_cub.gpu_mean_us, max_diff);

        CUDA_CHK(cudaFree(d_A)); CUDA_CHK(cudaFree(d_B)); CUDA_CHK(cudaFree(d_C_plq));
        CUDA_CHK(cudaFree(d_C_ref)); CUDA_CHK(cudaFree(d_cb)); CUDA_CHK(cudaFree(d_Bq));
    }
    fprintf(jf, "  ],\n");

    // =========================================================================
    // 2. fused_blackwell_fp4_plq
    // =========================================================================
    printf("[2/7] Benchmarking fused_blackwell_fp4_plq_kernel...\n");
    fprintf(jf, "  \"fp4_plq_kernel\": [\n");
    const float fp4_lut[16] = {0.0f,0.5f,1.0f,1.5f,2.0f,3.0f,4.0f,6.0f,-0.0f,-0.5f,-1.0f,-1.5f,-2.0f,-3.0f,-4.0f,-6.0f};
    for (int si = 0; si < 3; ++si) {
        int M = gshapes[si].M, N = gshapes[si].N, K = gshapes[si].K;
        std::vector<half> h_cb(16);
        for (int i = 0; i < 16; ++i) h_cb[i] = __float2half(((float)i - 7.5f) * 0.05f);
        std::vector<uint8_t> h_act((size_t)M * (K / 2)), h_w((size_t)(K / 2) * N);
        for (size_t i = 0; i < h_act.size(); ++i) h_act[i] = (uint8_t)(((i * 3 + 1) % 8) | (((i * 5 + 2) % 8) << 4));
        for (size_t i = 0; i < h_w.size(); ++i) h_w[i] = (uint8_t)(((i * 7 + 3) & 0x0F) | (((i * 11 + 5) & 0x0F) << 4));

        uint8_t *d_act = nullptr, *d_w = nullptr;
        half *d_cb = nullptr, *d_out = nullptr;
        CUDA_CHK(cudaMalloc(&d_act, h_act.size()));
        CUDA_CHK(cudaMalloc(&d_w, h_w.size()));
        CUDA_CHK(cudaMalloc(&d_cb, 16 * sizeof(half)));
        CUDA_CHK(cudaMalloc(&d_out, (size_t)M * N * sizeof(half)));
        CUDA_CHK(cudaMemcpy(d_act, h_act.data(), h_act.size(), cudaMemcpyHostToDevice));
        CUDA_CHK(cudaMemcpy(d_w, h_w.data(), h_w.size(), cudaMemcpyHostToDevice));
        CUDA_CHK(cudaMemcpy(d_cb, h_cb.data(), 16 * sizeof(half), cudaMemcpyHostToDevice));

        dim3 block(16, 16), grid((N + 15) / 16, (M + 15) / 16);
        int iters = (M >= 2048) ? 20 : 100;
        for (int w = 0; w < 20; ++w)
            fused_blackwell_fp4_plq_kernel<<<grid, block>>>(d_act, d_w, d_cb, d_out, M, N, K);
        CUDA_CHK(cudaDeviceSynchronize());

        std::vector<double> g_us, h_us;
        for (int r = 0; r < 5; ++r) {
            double h0 = now_sec();
            CUDA_CHK(cudaEventRecord(ev0));
            for (int it = 0; it < iters; ++it)
                fused_blackwell_fp4_plq_kernel<<<grid, block>>>(d_act, d_w, d_cb, d_out, M, N, K);
            CUDA_CHK(cudaEventRecord(ev1));
            CUDA_CHK(cudaEventSynchronize(ev1));
            double h1 = now_sec();
            float ms = 0.0f; CUDA_CHK(cudaEventElapsedTime(&ms, ev0, ev1));
            g_us.push_back((ms * 1000.0) / iters);
            h_us.push_back(((h1 - h0) * 1e6) / iters);
        }

        // Spot-check numerical accuracy on 64 outputs vs CPU
        std::vector<half> h_out((size_t)M * N);
        CUDA_CHK(cudaMemcpy(h_out.data(), d_out, (size_t)M * N * sizeof(half), cudaMemcpyDeviceToHost));
        double max_diff = 0.0;
        for (int r = 0; r < 8; ++r) {
            for (int c = 0; c < 8; ++c) {
                double ref = 0.0;
                for (int kb = 0; kb < K / 2; ++kb) {
                    uint8_t ab = h_act[(size_t)r * (K / 2) + kb];
                    uint8_t wb = h_w[(size_t)kb * N + c];
                    ref += fp4_lut[ab & 0x0F] * __half2float(h_cb[wb & 0x0F]);
                    ref += fp4_lut[(ab >> 4) & 0x0F] * __half2float(h_cb[(wb >> 4) & 0x0F]);
                }
                double diff = fabs((double)__half2float(h_out[(size_t)r * N + c]) - ref);
                if (diff > max_diff) max_diff = diff;
            }
        }
        KernelStats ks; calc_stats(g_us, h_us, ks);
        double ops = 2.0 * M * N * K;
        double gflops = ops / (ks.gpu_mean_us * 1e3);
        fprintf(jf, "    {\"M\": %d, \"N\": %d, \"K\": %d, \"gpu_us\": %.2f, \"gpu_std_us\": %.2f, \"gflops\": %.2f, \"spot_max_abs_diff\": %.4e}%s\n",
                M, N, K, ks.gpu_mean_us, ks.gpu_std_us, gflops, max_diff, (si < 2 ? "," : ""));
        printf("  %dx%dx%d: FP4-PLQ=%.1f us (%.1f GFLOPS), spot_diff=%.3e\n", M, N, K, ks.gpu_mean_us, gflops, max_diff);

        CUDA_CHK(cudaFree(d_act)); CUDA_CHK(cudaFree(d_w)); CUDA_CHK(cudaFree(d_cb)); CUDA_CHK(cudaFree(d_out));
    }
    fprintf(jf, "  ],\n");

    // =========================================================================
    // 3. fused_blackwell_leech_mope_kernel (64 experts x 24D)
    // =========================================================================
    printf("[3/7] Benchmarking fused_blackwell_leech_mope_kernel...\n");
    fprintf(jf, "  \"leech_mope_64x24_kernel\": [\n");
    int mope_batches[] = {1, 32, 256, 1024, 4096, 16384};
    std::vector<half> h_roots(64 * 24);
    for (int i = 0; i < 64 * 24; ++i) h_roots[i] = __float2half(sinf((float)i * 0.37f));
    half* d_roots = nullptr; CUDA_CHK(cudaMalloc(&d_roots, 64 * 24 * sizeof(half)));
    CUDA_CHK(cudaMemcpy(d_roots, h_roots.data(), 64 * 24 * sizeof(half), cudaMemcpyHostToDevice));

    for (int bi = 0; bi < 6; ++bi) {
        int B = mope_batches[bi];
        std::vector<half> h_toks(B * 24);
        for (int i = 0; i < B * 24; ++i) h_toks[i] = __float2half(cosf((float)i * 0.19f));
        half* d_toks = nullptr; int* d_sel = nullptr;
        CUDA_CHK(cudaMalloc(&d_toks, (size_t)B * 24 * sizeof(half)));
        CUDA_CHK(cudaMalloc(&d_sel, (size_t)B * sizeof(int)));
        CUDA_CHK(cudaMemcpy(d_toks, h_toks.data(), (size_t)B * 24 * sizeof(half), cudaMemcpyHostToDevice));

        int blk = 256, grd = (B + blk - 1) / blk;
        for (int w = 0; w < 20; ++w)
            fused_blackwell_leech_mope_kernel<<<grd, blk>>>(d_toks, d_roots, d_sel, B);
        CUDA_CHK(cudaDeviceSynchronize());

        std::vector<double> g_us, h_us;
        for (int r = 0; r < 5; ++r) {
            double h0 = now_sec();
            CUDA_CHK(cudaEventRecord(ev0));
            for (int it = 0; it < 100; ++it)
                fused_blackwell_leech_mope_kernel<<<grd, blk>>>(d_toks, d_roots, d_sel, B);
            CUDA_CHK(cudaEventRecord(ev1));
            CUDA_CHK(cudaEventSynchronize(ev1));
            double h1 = now_sec();
            float ms = 0.0f; CUDA_CHK(cudaEventElapsedTime(&ms, ev0, ev1));
            g_us.push_back((ms * 1000.0) / 100.0);
            h_us.push_back(((h1 - h0) * 1e6) / 100.0);
        }

        // Verify CPU argmin
        std::vector<int> h_sel(B);
        CUDA_CHK(cudaMemcpy(h_sel.data(), d_sel, (size_t)B * sizeof(int), cudaMemcpyDeviceToHost));
        int mismatches = 0;
        for (int b = 0; b < std::min(B, 256); ++b) {
            float best_d = 1e30f; int best_e = 0;
            for (int e = 0; e < 64; ++e) {
                float d = 0.0f;
                for (int k = 0; k < 24; ++k) {
                    float diff = __half2float(h_toks[b * 24 + k]) - __half2float(h_roots[e * 24 + k]);
                    d += diff * diff;
                }
                if (d < best_d) { best_d = d; best_e = e; }
            }
            if (best_e != h_sel[b]) mismatches++;
        }

        KernelStats ks; calc_stats(g_us, h_us, ks);
        double ns_per_tok = (ks.gpu_mean_us * 1000.0) / B;
        fprintf(jf, "    {\"batch\": %d, \"gpu_us\": %.2f, \"host_us\": %.2f, \"ns_per_token\": %.2f, \"argmin_mismatches_in_256\": %d}%s\n",
                B, ks.gpu_mean_us, ks.host_mean_us, ns_per_tok, mismatches, (bi < 5 ? "," : ""));
        printf("  B=%-5d: gpu=%.2f us, host=%.2f us, %.1f ns/tok, mismatches=%d\n",
               B, ks.gpu_mean_us, ks.host_mean_us, ns_per_tok, mismatches);
        CUDA_CHK(cudaFree(d_toks)); CUDA_CHK(cudaFree(d_sel));
    }
    CUDA_CHK(cudaFree(d_roots));
    fprintf(jf, "  ],\n");

    // =========================================================================
    // 4. fused_so8_geodesic_flow_kernel (throughput + |det(R)-1| audit)
    // =========================================================================
    printf("[4/7] Benchmarking fused_so8_geodesic_flow_kernel & orthogonality/det drift...\n");
    fprintf(jf, "  \"geodesic_flow_so8\": {\n    \"performance\": [\n");
    int geo_batches[] = {256, 4096, 65536};
    for (int gi = 0; gi < 3; ++gi) {
        int B = geo_batches[gi];
        std::vector<float> h_om(B * 64, 0.01f);
        float *d_om = nullptr, *d_R = nullptr;
        CUDA_CHK(cudaMalloc(&d_om, (size_t)B * 64 * sizeof(float)));
        CUDA_CHK(cudaMalloc(&d_R, (size_t)B * 64 * sizeof(float)));
        CUDA_CHK(cudaMemcpy(d_om, h_om.data(), (size_t)B * 64 * sizeof(float), cudaMemcpyHostToDevice));
        int blk = 256, grd = (B + blk - 1) / blk;
        for (int w = 0; w < 20; ++w) fused_so8_geodesic_flow_kernel<<<grd, blk>>>(d_om, d_R, B);
        CUDA_CHK(cudaDeviceSynchronize());
        std::vector<double> g_us, h_us;
        for (int r = 0; r < 5; ++r) {
            double h0 = now_sec(); CUDA_CHK(cudaEventRecord(ev0));
            for (int it = 0; it < 100; ++it) fused_so8_geodesic_flow_kernel<<<grd, blk>>>(d_om, d_R, B);
            CUDA_CHK(cudaEventRecord(ev1)); CUDA_CHK(cudaEventSynchronize(ev1)); double h1 = now_sec();
            float ms = 0.0f; CUDA_CHK(cudaEventElapsedTime(&ms, ev0, ev1));
            g_us.push_back((ms * 1000.0) / 100.0); h_us.push_back(((h1 - h0) * 1e6) / 100.0);
        }
        KernelStats ks; calc_stats(g_us, h_us, ks);
        double bytes_rw = (double)B * 64 * 4 * 2;
        double gbps = bytes_rw / (ks.gpu_mean_us * 1e3);
        fprintf(jf, "      {\"batch\": %d, \"gpu_us\": %.2f, \"host_us\": %.2f, \"gbps\": %.2f}%s\n",
                B, ks.gpu_mean_us, ks.host_mean_us, gbps, (gi < 2 ? "," : ""));
        printf("  B=%-5d: gpu=%.2f us, host=%.2f us, %.2f GB/s\n", B, ks.gpu_mean_us, ks.host_mean_us, gbps);
        CUDA_CHK(cudaFree(d_om)); CUDA_CHK(cudaFree(d_R));
    }
    fprintf(jf, "    ],\n    \"determinant_and_orthogonality_error\": [\n");
    double norms[] = {1e-3, 1e-2, 0.1, 0.5};
    for (int ni = 0; ni < 4; ++ni) {
        double Om[8][8]; make_skew_8x8(Om, norms[ni], 123u + ni);
        float h_om[64], h_R[64];
        for (int i = 0; i < 64; ++i) h_om[i] = (float)Om[i / 8][i % 8];
        float *d_om = nullptr, *d_R = nullptr;
        CUDA_CHK(cudaMalloc(&d_om, 64 * sizeof(float)));
        CUDA_CHK(cudaMalloc(&d_R, 64 * sizeof(float)));
        CUDA_CHK(cudaMemcpy(d_om, h_om, 64 * sizeof(float), cudaMemcpyHostToDevice));
        fused_so8_geodesic_flow_kernel<<<1, 32>>>(d_om, d_R, 1);
        CUDA_CHK(cudaDeviceSynchronize());
        CUDA_CHK(cudaMemcpy(h_R, d_R, 64 * sizeof(float), cudaMemcpyDeviceToHost));
        double Rd[8][8], rtr_err = 0.0;
        for (int i = 0; i < 8; ++i) for (int j = 0; j < 8; ++j) Rd[i][j] = h_R[i * 8 + j];
        double det = det8x8(Rd);
        for (int i = 0; i < 8; ++i) {
            for (int j = 0; j < 8; ++j) {
                double s = 0.0;
                for (int k = 0; k < 8; ++k) s += Rd[k][i] * Rd[k][j];
                double d = s - ((i == j) ? 1.0 : 0.0);
                rtr_err += d * d;
            }
        }
        rtr_err = sqrt(rtr_err);
        fprintf(jf, "      {\"omega_fro_norm\": %.4g, \"det_R\": %.8f, \"abs_det_minus_1\": %.4e, \"fro_RTR_minus_I\": %.4e}%s\n",
                norms[ni], det, fabs(det - 1.0), rtr_err, (ni < 3 ? "," : ""));
        printf("  ||Omega||=%.4g -> det(R)=%.8f (|det-1|=%.3e), ||R^T R - I||_F=%.3e\n",
               norms[ni], det, fabs(det - 1.0), rtr_err);
        CUDA_CHK(cudaFree(d_om)); CUDA_CHK(cudaFree(d_R));
    }
    fprintf(jf, "    ]\n  },\n");

    // =========================================================================
    // 5. fused_blackwell_transpose_plq_kernel (GB/s + transpose correctness)
    // =========================================================================
    printf("[5/7] Benchmarking fused_blackwell_transpose_plq_kernel & correctness...\n");
    fprintf(jf, "  \"transpose_plq_kernel\": [\n");
    int tshapes[] = {1024, 4096};
    for (int ti = 0; ti < 2; ++ti) {
        int R = tshapes[ti], C = tshapes[ti];
        size_t sz = (size_t)R * C;
        std::vector<uint8_t> h_in(sz), h_out(sz);
        for (size_t i = 0; i < sz; ++i) h_in[i] = (uint8_t)((i * 131 + i / C * 17) & 0xFF);
        uint8_t *d_in = nullptr, *d_out = nullptr;
        CUDA_CHK(cudaMalloc(&d_in, sz)); CUDA_CHK(cudaMalloc(&d_out, sz));
        CUDA_CHK(cudaMemcpy(d_in, h_in.data(), sz, cudaMemcpyHostToDevice));
        dim3 block(16, 16), grid((C + 15) / 16, (R + 15) / 16);
        for (int w = 0; w < 20; ++w) fused_blackwell_transpose_plq_kernel<<<grid, block>>>(d_in, d_out, R, C);
        CUDA_CHK(cudaDeviceSynchronize());
        std::vector<double> g_us, h_us;
        for (int r = 0; r < 5; ++r) {
            double h0 = now_sec(); CUDA_CHK(cudaEventRecord(ev0));
            for (int it = 0; it < 100; ++it) fused_blackwell_transpose_plq_kernel<<<grid, block>>>(d_in, d_out, R, C);
            CUDA_CHK(cudaEventRecord(ev1)); CUDA_CHK(cudaEventSynchronize(ev1)); double h1 = now_sec();
            float ms = 0.0f; CUDA_CHK(cudaEventElapsedTime(&ms, ev0, ev1));
            g_us.push_back((ms * 1000.0) / 100.0); h_us.push_back(((h1 - h0) * 1e6) / 100.0);
        }
        CUDA_CHK(cudaMemcpy(h_out.data(), d_out, sz, cudaMemcpyDeviceToHost));
        size_t mismatches = 0;
        for (int r = 0; r < R; ++r)
            for (int c = 0; c < C; ++c)
                if (h_out[(size_t)c * R + r] != h_in[(size_t)r * C + c]) mismatches++;
        KernelStats ks; calc_stats(g_us, h_us, ks);
        double gbps = ((double)sz * 2.0) / (ks.gpu_mean_us * 1e3);
        fprintf(jf, "    {\"rows\": %d, \"cols\": %d, \"gpu_us\": %.2f, \"gbps_2x\": %.2f, \"exact_transpose_mismatch_pct\": %.2f}%s\n",
                R, C, ks.gpu_mean_us, gbps, (100.0 * mismatches) / sz, (ti == 0 ? "," : ""));
        printf("  %dx%d bytes: gpu=%.2f us (%.2f GB/s), exact_transpose_mismatch=%.2f%%\n",
               R, C, ks.gpu_mean_us, gbps, (100.0 * mismatches) / sz);
        CUDA_CHK(cudaFree(d_in)); CUDA_CHK(cudaFree(d_out));
    }
    fprintf(jf, "  ],\n");

    // =========================================================================
    // 6. direct_dma_leech_stream_kernel (fixed csrc/dma_nvme_direct_p2p.cu)
    // =========================================================================
    printf("[6/7] Benchmarking fixed direct_dma_leech_stream_kernel...\n");
    fprintf(jf, "  \"direct_dma_leech_stream_kernel\": [\n");
    int nvecs[] = {65536, 1048576};
    for (int di = 0; di < 2; ++di) {
        int nv = nvecs[di];
        size_t sz = (size_t)nv * 8 * sizeof(float);
        float *d_in = nullptr, *d_out = nullptr;
        CUDA_CHK(cudaMalloc(&d_in, sz)); CUDA_CHK(cudaMalloc(&d_out, sz));
        std::vector<float> h_in(nv * 8);
        for (size_t i = 0; i < h_in.size(); ++i) h_in[i] = (float)(i & 1023) * 0.125f;
        CUDA_CHK(cudaMemcpy(d_in, h_in.data(), sz, cudaMemcpyHostToDevice));
        for (int w = 0; w < 20; ++w) launch_direct_dma_leech_stream(d_in, d_out, nv, 0);
        CUDA_CHK(cudaDeviceSynchronize());
        std::vector<double> g_us, h_us;
        for (int r = 0; r < 5; ++r) {
            double h0 = now_sec(); CUDA_CHK(cudaEventRecord(ev0));
            for (int it = 0; it < 100; ++it) launch_direct_dma_leech_stream(d_in, d_out, nv, 0);
            CUDA_CHK(cudaEventRecord(ev1)); CUDA_CHK(cudaEventSynchronize(ev1)); double h1 = now_sec();
            float ms = 0.0f; CUDA_CHK(cudaEventElapsedTime(&ms, ev0, ev1));
            g_us.push_back((ms * 1000.0) / 100.0); h_us.push_back(((h1 - h0) * 1e6) / 100.0);
        }
        KernelStats ks; calc_stats(g_us, h_us, ks);
        double gbps = ((double)sz * 2.0) / (ks.gpu_mean_us * 1e3);
        fprintf(jf, "    {\"n_vectors\": %d, \"bytes\": %zu, \"gpu_us\": %.2f, \"gbps_2x\": %.2f}%s\n",
                nv, sz, ks.gpu_mean_us, gbps, (di == 0 ? "," : ""));
        printf("  n_vec=%d (%.1f MiB): gpu=%.2f us (%.2f GB/s)\n", nv, sz / (1024.0 * 1024.0), ks.gpu_mean_us, gbps);
        CUDA_CHK(cudaFree(d_in)); CUDA_CHK(cudaFree(d_out));
    }
    fprintf(jf, "  ],\n");

    // =========================================================================
    // 7. fused_blackwell_lie_rolling_kv (single-step, chunked L=64, SO(4)^8, drift, bug check)
    // =========================================================================
    printf("[7/7] Benchmarking fused_blackwell_lie_rolling_kv variants...\n");
    fprintf(jf, "  \"lie_rolling_kv\": [\n");
    int lbatches[] = {1, 8, 32};
    const int H = 32, D = 32, CHUNK = 64;
    // Orthogonal U = I (for exact baseline comparison) + small antisymmetric perturbation expm / identity
    std::vector<float> h_U(H * D * D, 0.0f), h_Ub(H * 8 * 16, 0.0f);
    for (int h = 0; h < H; ++h) {
        // Simple 2x2 Givens rotation inside U_h so U_h is strictly orthogonal!
        for (int i = 0; i < D; ++i) h_U[(h * D + i) * D + i] = 1.0f;
        float th = 0.05f * (h + 1);
        h_U[(h * D + 0) * D + 0] = cosf(th); h_U[(h * D + 0) * D + 1] = -sinf(th);
        h_U[(h * D + 1) * D + 0] = sinf(th); h_U[(h * D + 1) * D + 1] = cosf(th);
        for (int b = 0; b < 8; ++b) {
            for (int r = 0; r < 4; ++r) h_Ub[(h * 8 + b) * 16 + r * 4 + r] = 1.0f;
            h_Ub[(h * 8 + b) * 16 + 0] = cosf(th); h_Ub[(h * 8 + b) * 16 + 1] = -sinf(th);
            h_Ub[(h * 8 + b) * 16 + 4] = sinf(th); h_Ub[(h * 8 + b) * 16 + 5] = cosf(th);
        }
    }
    float *d_U = nullptr, *d_Ub = nullptr;
    CUDA_CHK(cudaMalloc(&d_U, h_U.size() * sizeof(float)));
    CUDA_CHK(cudaMalloc(&d_Ub, h_Ub.size() * sizeof(float)));
    CUDA_CHK(cudaMemcpy(d_U, h_U.data(), h_U.size() * sizeof(float), cudaMemcpyHostToDevice));
    CUDA_CHK(cudaMemcpy(d_Ub, h_Ub.data(), h_Ub.size() * sizeof(float), cudaMemcpyHostToDevice));

    for (int li = 0; li < 3; ++li) {
        int B = lbatches[li];
        size_t vec_cnt = (size_t)B * H * D;
        size_t mat_cnt = (size_t)B * H * D * D;
        std::vector<float> h_q(vec_cnt * CHUNK), h_k(vec_cnt * CHUNK), h_v(vec_cnt * CHUNK), h_M0(mat_cnt);
        for (size_t i = 0; i < h_q.size(); ++i) {
            h_q[i] = 0.01f * sinf((float)i * 0.13f);
            h_k[i] = 0.01f * cosf((float)i * 0.17f);
            h_v[i] = 0.01f * sinf((float)i * 0.23f);
        }
        for (size_t i = 0; i < mat_cnt; ++i) h_M0[i] = (((i % 33) == 0) ? 1.0f : 0.0f) * 0.5f;

        float *d_q = nullptr, *d_k = nullptr, *d_v = nullptr, *d_M = nullptr, *d_y = nullptr, *d_yc = nullptr;
        CUDA_CHK(cudaMalloc(&d_q, vec_cnt * CHUNK * sizeof(float)));
        CUDA_CHK(cudaMalloc(&d_k, vec_cnt * CHUNK * sizeof(float)));
        CUDA_CHK(cudaMalloc(&d_v, vec_cnt * CHUNK * sizeof(float)));
        CUDA_CHK(cudaMalloc(&d_M, mat_cnt * sizeof(float)));
        CUDA_CHK(cudaMalloc(&d_y, vec_cnt * sizeof(float)));
        CUDA_CHK(cudaMalloc(&d_yc, vec_cnt * CHUNK * sizeof(float)));
        CUDA_CHK(cudaMemcpy(d_q, h_q.data(), vec_cnt * CHUNK * sizeof(float), cudaMemcpyHostToDevice));
        CUDA_CHK(cudaMemcpy(d_k, h_k.data(), vec_cnt * CHUNK * sizeof(float), cudaMemcpyHostToDevice));
        CUDA_CHK(cudaMemcpy(d_v, h_v.data(), vec_cnt * CHUNK * sizeof(float), cudaMemcpyHostToDevice));
        CUDA_CHK(cudaMemcpy(d_M, h_M0.data(), mat_cnt * sizeof(float), cudaMemcpyHostToDevice));

        auto bench_variant = [&](int kind, KernelStats& ks) {
            for (int w = 0; w < 20; ++w) {
                if (kind == 0) launch_fused_blackwell_lie_rolling_kv(d_q, d_k, d_v, d_U, d_M, d_y, B, H, D, 1.0f, 0);
                else if (kind == 1) launch_fused_blackwell_block_diagonal_so4(d_q, d_k, d_v, d_Ub, d_M, d_y, B, H, 1.0f, 0);
                else launch_fused_blackwell_chunked_lie_rolling_kv(d_q, d_k, d_v, d_U, d_M, d_yc, B, H, D, CHUNK, 1.0f, 0);
            }
            CUDA_CHK(cudaDeviceSynchronize());
            std::vector<double> g_us, h_us;
            int its = (kind == 2) ? 20 : 100;
            for (int r = 0; r < 5; ++r) {
                double h0 = now_sec(); CUDA_CHK(cudaEventRecord(ev0));
                for (int it = 0; it < its; ++it) {
                    if (kind == 0) launch_fused_blackwell_lie_rolling_kv(d_q, d_k, d_v, d_U, d_M, d_y, B, H, D, 1.0f, 0);
                    else if (kind == 1) launch_fused_blackwell_block_diagonal_so4(d_q, d_k, d_v, d_Ub, d_M, d_y, B, H, 1.0f, 0);
                    else launch_fused_blackwell_chunked_lie_rolling_kv(d_q, d_k, d_v, d_U, d_M, d_yc, B, H, D, CHUNK, 1.0f, 0);
                }
                CUDA_CHK(cudaEventRecord(ev1)); CUDA_CHK(cudaEventSynchronize(ev1)); double h1 = now_sec();
                float ms = 0.0f; CUDA_CHK(cudaEventElapsedTime(&ms, ev0, ev1));
                g_us.push_back((ms * 1000.0) / its); h_us.push_back(((h1 - h0) * 1e6) / its);
            }
            calc_stats(g_us, h_us, ks);
        };

        KernelStats ks_full, ks_so4, ks_chunk;
        bench_variant(0, ks_full);
        bench_variant(1, ks_so4);
        bench_variant(2, ks_chunk);

        // If B==1, also check 1000-step norm preservation with W=0 (q=k=v=0) and compare single-step vs chunked step-1 parity
        double drift_pct = 0.0, chunk_bug_diff = 0.0;
        if (B == 1) {
            CUDA_CHK(cudaMemcpy(d_M, h_M0.data(), mat_cnt * sizeof(float), cudaMemcpyHostToDevice));
            std::vector<float> h_zeros(vec_cnt, 0.0f), h_M1(mat_cnt), h_Mc(mat_cnt);
            CUDA_CHK(cudaMemset(d_k, 0, vec_cnt * sizeof(float)));
            CUDA_CHK(cudaMemset(d_v, 0, vec_cnt * sizeof(float)));
            double norm0 = 0.0; for (float x : h_M0) norm0 += (double)x * x; norm0 = sqrt(norm0);
            for (int s = 0; s < 1000; ++s) launch_fused_blackwell_lie_rolling_kv(d_q, d_k, d_v, d_U, d_M, d_y, 1, H, D, 1.0f, 0);
            CUDA_CHK(cudaDeviceSynchronize());
            CUDA_CHK(cudaMemcpy(h_M1.data(), d_M, mat_cnt * sizeof(float), cudaMemcpyDeviceToHost));
            double norm1 = 0.0; for (float x : h_M1) norm1 += (double)x * x; norm1 = sqrt(norm1);
            drift_pct = fabs(norm1 - norm0) / norm0 * 100.0;

            // Compare 1 step of single-step vs chunk_len=1 of chunked (with non-zero off-diagonal U)
            CUDA_CHK(cudaMemcpy(d_M, h_M0.data(), mat_cnt * sizeof(float), cudaMemcpyHostToDevice));
            launch_fused_blackwell_lie_rolling_kv(d_q, d_k, d_v, d_U, d_M, d_y, 1, H, D, 1.0f, 0);
            CUDA_CHK(cudaMemcpy(h_M1.data(), d_M, mat_cnt * sizeof(float), cudaMemcpyDeviceToHost));
            CUDA_CHK(cudaMemcpy(d_M, h_M0.data(), mat_cnt * sizeof(float), cudaMemcpyHostToDevice));
            launch_fused_blackwell_chunked_lie_rolling_kv(d_q, d_k, d_v, d_U, d_M, d_yc, 1, H, D, 1, 1.0f, 0);
            CUDA_CHK(cudaMemcpy(h_Mc.data(), d_M, mat_cnt * sizeof(float), cudaMemcpyDeviceToHost));
            for (size_t i = 0; i < mat_cnt; ++i) {
                double d = fabs(h_M1[i] - h_Mc[i]);
                if (d > chunk_bug_diff) chunk_bug_diff = d;
            }
        }

        fprintf(jf, "    {\"B\": %d, \"H\": %d, \"D\": %d, \"full_gpu_us\": %.2f, \"full_host_us\": %.2f, \"so4_gpu_us\": %.2f, \"chunk64_gpu_us\": %.2f, \"chunk64_us_per_tok\": %.3f, \"drift_1000steps_pct\": %.6f, \"chunk_vs_full_1step_max_diff\": %.4e}%s\n",
                B, H, D, ks_full.gpu_mean_us, ks_full.host_mean_us, ks_so4.gpu_mean_us,
                ks_chunk.gpu_mean_us, ks_chunk.gpu_mean_us / CHUNK, drift_pct, chunk_bug_diff, (li < 2 ? "," : ""));
        printf("  B=%-2d H=32 D=32: full=%.2f us (host %.2f) | SO4=%.2f us | chunk64=%.2f us (%.2f us/tok)",
               B, ks_full.gpu_mean_us, ks_full.host_mean_us, ks_so4.gpu_mean_us, ks_chunk.gpu_mean_us, ks_chunk.gpu_mean_us / CHUNK);
        if (B == 1) printf(" | drift1k=%.5f%% | chunk_bug_diff=%.3e", drift_pct, chunk_bug_diff);
        printf("\n");

        CUDA_CHK(cudaFree(d_q)); CUDA_CHK(cudaFree(d_k)); CUDA_CHK(cudaFree(d_v));
        CUDA_CHK(cudaFree(d_M)); CUDA_CHK(cudaFree(d_y)); CUDA_CHK(cudaFree(d_yc));
    }
    CUDA_CHK(cudaFree(d_U)); CUDA_CHK(cudaFree(d_Ub));
    fprintf(jf, "  ]\n}\n");
    fclose(jf);

    CUDA_CHK(cudaEventDestroy(ev0));
    CUDA_CHK(cudaEventDestroy(ev1));
    CUBLAS_CHK(cublasDestroy(cublas));
    printf("[+] Forensic CUDA kernel report written to %s\n", out_json);
    return 0;
}
