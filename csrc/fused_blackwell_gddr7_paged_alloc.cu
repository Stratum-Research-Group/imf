#include <cuda_runtime.h>
#include <stdint.h>

__global__ void gddr7_paged_alloc_kernel(
    const float* __restrict__ src,
    const int32_t* __restrict__ page_table,
    float* __restrict__ dst,
    int num_pages,
    int page_elems) {
    size_t i = blockIdx.x * (size_t)blockDim.x + threadIdx.x;
    size_t total = (size_t)num_pages * (size_t)page_elems;
    if (i < total) {
        int logical_page = (int)(i / (size_t)page_elems);
        int offset = (int)(i % (size_t)page_elems);
        int phys_page = page_table[logical_page];
        if (phys_page >= 0 && phys_page < num_pages) {
            dst[i] = src[(size_t)phys_page * (size_t)page_elems + (size_t)offset];
        } else {
            dst[i] = 0.0f;
        }
    }
}

extern "C" int launch_gddr7_paged_alloc(
    const float* src,
    const int32_t* page_table,
    float* dst,
    int num_pages,
    int page_elems) {
    if (!src || !page_table || !dst || num_pages <= 0 || page_elems <= 0) return -1;
    size_t total = (size_t)num_pages * (size_t)page_elems;
    unsigned int grid = (unsigned int)((total + 255) / 256);
    gddr7_paged_alloc_kernel<<<grid, 256>>>(src, page_table, dst, num_pages, page_elems);
    return (int)cudaGetLastError();
}
