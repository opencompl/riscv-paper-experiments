#include "data.h"

#include <snrt.h>

// Kernel provided via external definition
extern "C" void sum(DTYPE *x, DTYPE *y, DTYPE *z);

static DTYPE actual[TEST_COUNT] __attribute__((section(".results")));

int main() {
    // Allocate shared local memory
    // By avoiding allocators and bumping by a known offset a base pointer
    // (snrt_l1_next()) that is the same for all the cores in the cluster, we are
    // essentially providing the same memory regions to all the cores in this cluster.
    DTYPE *local_x = (DTYPE *)snrt_l1_next();
    DTYPE *local_y = local_x + M * N;
    DTYPE *local_z = local_y + M * N;

    // Copy data in shared local memory
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d((uint64_t)local_x, (uint64_t)X, M * N * sizeof(DTYPE));
        snrt_dma_start_1d((uint64_t)local_y, (uint64_t)Y, M * N * sizeof(DTYPE));
        snrt_dma_wait_all();
    }

    snrt_cluster_hw_barrier();

    // Other cores wait to export the result after core 0 finishes.
    int thiscore = snrt_cluster_core_idx();
    if (thiscore != 0) goto export_result;

    snrt_fpu_fence();
    (void)snrt_mcycle();
    sum(local_x, local_y, local_z);
    snrt_fpu_fence();
    (void)snrt_mcycle();

export_result:
    snrt_cluster_hw_barrier();
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d((uint64_t)actual, (uint64_t)local_z, sizeof(actual));
        snrt_dma_wait_all();
    }
    snrt_cluster_hw_barrier();
    return 0;
}
