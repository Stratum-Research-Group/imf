// csrc/dma_nvme_direct_p2p.cu
// CUDA kernel for staging E8/Leech lattice vectors through SM 12.0 shared memory
// and warp shuffle registers. Note: operates on GPU device pointers (the caller must
// populate nvme_buffer_ptr via cudaMemcpyAsync or cuFile/pinned DMA).

#include <cuda_runtime.h>
#include <stdint.h>

#define WARP_SIZE 32
#define BLOCK_THREADS 256
#define LEECH_DIM 24
#define E8_DIM 8

extern "C" __global__ void direct_dma_leech_stream_kernel(
    const float* __restrict__ nvme_buffer_ptr,
    float* __restrict__ sm_shared_output,
    int n_vectors
) {
    int tid = blockIdx.x * blockDim.x + threadIdx.x;
    int local_idx = threadIdx.x;
    int lane_id = threadIdx.x & (WARP_SIZE - 1);

    __shared__ float s_lattice_cache[BLOCK_THREADS][E8_DIM];

    if (tid < n_vectors && local_idx < BLOCK_THREADS) {
        #pragma unroll
        for (int d = 0; d < E8_DIM; d++) {
            s_lattice_cache[local_idx][d] = nvme_buffer_ptr[(size_t)tid * E8_DIM + d];
        }
    } else if (local_idx < BLOCK_THREADS) {
        #pragma unroll
        for (int d = 0; d < E8_DIM; d++) {
            s_lattice_cache[local_idx][d] = 0.0f;
        }
    }
    __syncthreads();

    // Unconditional full-warp shuffle across all 8 coordinates so inactive lanes never diverge
    #pragma unroll
    for (int d = 0; d < E8_DIM; d++) {
        float val = (local_idx < BLOCK_THREADS) ? s_lattice_cache[local_idx][d] : 0.0f;
        float shuffled = __shfl_sync(0xFFFFFFFFu, val, (lane_id + 1) & (WARP_SIZE - 1));
        if (tid < n_vectors) {
            sm_shared_output[(size_t)tid * E8_DIM + d] = (d == (lane_id % E8_DIM)) ? shuffled : val;
        }
    }
}

extern "C" int launch_direct_dma_leech_stream(
    const float* nvme_buffer_ptr,
    float* sm_shared_output,
    int n_vectors,
    cudaStream_t stream
) {
    if (!nvme_buffer_ptr || !sm_shared_output || n_vectors <= 0) return -1;
    int blocks = (n_vectors + BLOCK_THREADS - 1) / BLOCK_THREADS;
    direct_dma_leech_stream_kernel<<<blocks, BLOCK_THREADS, 0, stream>>>(
        nvme_buffer_ptr, sm_shared_output, n_vectors
    );
    cudaError_t err = cudaGetLastError();
    return (err == cudaSuccess) ? 0 : (int)err;
}
