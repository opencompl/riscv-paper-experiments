#include "data.h"

#include <snrt.h>

#include <stddef.h>

extern "C" {
    void *_sbrk(ptrdiff_t incr) { (void)incr; return (void *)-1; }
    int _read(int fd, void *buf, size_t count) { (void)fd; (void)buf; (void)count; return -1; }
    int _write(int fd, const void *buf, size_t count) { (void)fd; (void)buf; (void)count; return -1; }
    int _lseek(int fd, long offset, int whence) { (void)fd; (void)offset; (void)whence; return -1; }
    int _close(int fd) { (void)fd; return -1; }
}

// Kernel provided via external definition
extern "C" void exp_kernel(const DTYPE *x, DTYPE *z);

static DTYPE results[N] __attribute__((section(".results")));

int main() {
    // Allocate shared local memory
    // By avoiding allocators and bumping by a known offset a base pointer
    // (snrt_l1_next()) that is the same for all the cores in the cluster, we are
    // essentially providing the same memory regions to all the cores in this cluster.
    DTYPE *local_x = (DTYPE *)snrt_l1_next();
    DTYPE *local_z = local_x + N;

    // Copy data in shared local memory
    if (snrt_is_dm_core()) {
        snrt_dma_start_1d((uint64_t)local_x, (uint64_t)X, N * sizeof(DTYPE));
        snrt_dma_wait_all();
    }

    snrt_cluster_hw_barrier();

    // Other cores wait to export the result after core 0 finishes.
    if (snrt_cluster_core_idx() == 0) {
        snrt_fpu_fence();
        (void)snrt_mcycle();
        exp_kernel(local_x, local_z);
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
