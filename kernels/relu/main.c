#include "data.h"

#include <snrt.h>

// Kernel provided via external definition
extern "C" void relu(DTYPE *x, DTYPE *y);

static DTYPE results[TEST_COUNT] __attribute__((section(".results")));

int main() {
    // Allocate shared local memory
    // By avoiding allocators and bumping by a known offset a base pointer
    // (snrt_l1_next()) that is the same for all the cores in the cluster, we are
    // essentially providing the same memory regions to all the cores in this cluster.
    DTYPE *local_x = (DTYPE *)snrt_l1_next();
    DTYPE *local_y = local_x + M * N;

    // Copy data in shared local memory
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d(local_x, (volatile void *)X, M * N * sizeof(DTYPE));
        snrt_dma_wait_all();
    }

    snrt_cluster_hw_barrier();

    // Other cores wait to export the result after core 0 finishes.
    if (snrt_cluster_core_idx() == 0) {
        snrt_fpu_fence();
        (void)snrt_mcycle();
        relu(local_x, local_y);
        snrt_fpu_fence();
        (void)snrt_mcycle();
    }

    snrt_cluster_hw_barrier();
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d((uint64_t)results, (uint64_t)local_y, sizeof(results));
        snrt_dma_wait_all();
    }
    snrt_cluster_hw_barrier();
    return 0;
}
