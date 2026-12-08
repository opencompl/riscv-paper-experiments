#include "data.h"

#include <snrt.h>

// Kernel provided via external definition
extern "C" void dense(double *x, double *w, double *b, double *y);

static double results[M * N] __attribute__((section(".results")));

int main() {
    // Allocate shared local memory
    // By avoiding allocators and bumping by a known offset a base pointer
    // (snrt_l1_next()) that is the same for all the cores in the cluster, we are
    // essentially providing the same memory regions to all the cores in this cluster.
    double *local_x = (double *)snrt_l1_next();
    double *local_w = local_x + M * K;
    double *local_b = local_w + K * N;
    double *local_y = local_b + M * N;

    // Copy data in shared local memory
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d((uint64_t)local_x, (uint64_t)X, M * K * sizeof(double));
        snrt_dma_start_1d((uint64_t)local_w, (uint64_t)W, K * N * sizeof(double));
        snrt_dma_start_1d((uint64_t)local_b, (uint64_t)B, M * N * sizeof(double));
        snrt_dma_start_1d((uint64_t)local_y, (uint64_t)Y_IN, M * N * sizeof(double));
        snrt_dma_wait_all();
    }

    snrt_cluster_hw_barrier();

    // Other cores wait to export the result after core 0 finishes.
    if (snrt_cluster_core_idx() == 0) {
        snrt_fpu_fence();
        (void)snrt_mcycle();
        dense(local_x, local_w, local_b, local_y);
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
