#include "data.h"

#include <snrt.h>

// Kernel provided via external definition
extern "C" void ssum(float *x, float *y, float *z);

static float results[M * N] __attribute__((section(".results")));

int main() {
    // Allocate shared local memory
    // By avoiding allocators and bumping by a known offset a base pointer
    // (snrt_l1_next()) that is the same for all the cores in the cluster, we are
    // essentially providing the same memory regions to all the cores in this cluster.
    float *local_x = (float *)snrt_l1_next();
    float *local_y = local_x + M * N;
    float *local_z = local_y + M * N;

    // Copy data in shared local memory
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d(local_x, (volatile void *)X, M * N * sizeof(float));
        snrt_dma_start_1d(local_y, (volatile void *)Y, M * N * sizeof(float));
        snrt_dma_wait_all();
    }

    snrt_cluster_hw_barrier();

    // Other cores wait to export the result after core 0 finishes.
    if (snrt_cluster_core_idx() == 0) {
        snrt_fpu_fence();
        (void)snrt_mcycle();
        ssum(local_x, local_y, local_z);
        snrt_fpu_fence();
        (void)snrt_mcycle();
    }

    snrt_cluster_hw_barrier();
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d((uint64_t)results, (uint64_t)local_z, sizeof(results));
        snrt_dma_wait_all();
    }
    snrt_cluster_hw_barrier();
    return 0;
}
