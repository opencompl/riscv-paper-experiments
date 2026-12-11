#include "data.h"

#include <snrt.h>

// Kernel provided via external definition
extern "C" void ddot(double *x, double *y, double *g);

static double results[1] __attribute__((section(".results")));

int main() {
    // Allocate shared local memory
    // By avoiding allocators and bumping by a known offset a base pointer
    // (snrt_l1_next()) that is the same for all the cores in the cluster, we are
    // essentially providing the same memory regions to all the cores in this cluster.
    double *local_x = (double *)snrt_l1_next();
    double *local_y = local_x + N;
    double *local_z = local_y + N;

    // Copy data in shared local memory
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d((uint64_t)local_x, (uint64_t)X, N * sizeof(double));
        snrt_dma_start_1d((uint64_t)local_y, (uint64_t)Y, N * sizeof(double));
        snrt_dma_start_1d((uint64_t)local_z, (uint64_t)G_IN, sizeof(double));
        snrt_dma_wait_all();
    }

    snrt_cluster_hw_barrier();

    // Other cores wait to export the result after core 0 finishes.
    if (snrt_cluster_core_idx() == 0) {
        snrt_fpu_fence();
        (void)snrt_mcycle();
        ddot(local_x, local_y, local_z);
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
