#include "data.h"

#include <snrt.h>

// Kernel provided via external definition
extern "C" void conv_2d_nchw_fchw_d1_s1_3x3(double *x, double *y, double *z);

static double results[TEST_COUNT] __attribute__((section(".results")));

int main() {
    // Allocate shared local memory
    // By avoiding allocators and bumping by a known offset a base pointer
    // (snrt_l1_next()) that is the same for all the cores in the cluster, we are
    // essentially providing the same memory regions to all the cores in this cluster.
    double *local_x = (double *)snrt_l1_next();
    double *local_y = local_x + N * C * H * W;
    double *local_z = local_y + F * C * 3 * 3;

    // Copy data in shared local memory
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d(local_x, (volatile void *)X, N * C * H * W * sizeof(double));
        snrt_dma_start_1d(local_y, (volatile void *)Y, F * C * 3 * 3 * sizeof(double));
        snrt_dma_start_1d(local_z, (volatile void *)Z_IN,
                          N * F * NEW_H * NEW_W * sizeof(double));
        snrt_dma_wait_all();
    }

    snrt_cluster_hw_barrier();

    // Other cores wait to export the result after core 0 finishes.
    if (snrt_cluster_core_idx() == 0) {
        snrt_fpu_fence();
        (void)snrt_mcycle();
        conv_2d_nchw_fchw_d1_s1_3x3(local_x, local_y, local_z);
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
