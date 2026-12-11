#include "data.h"

#include <snrt.h>

#include <math.h>

#include <stddef.h>

extern "C" {
    void *_sbrk(ptrdiff_t incr) { (void)incr; return (void *)-1; }
    int _read(int fd, void *buf, size_t count) { (void)fd; (void)buf; (void)count; return -1; }
    int _write(int fd, const void *buf, size_t count) { (void)fd; (void)buf; (void)count; return -1; }
    int _lseek(int fd, long offset, int whence) { (void)fd; (void)offset; (void)whence; return -1; }
    int _close(int fd) { (void)fd; return -1; }
}

// Kernel provided via external definition
extern "C" void exp_kernel(double *x, double *z);
// This kernel already DMA-copies its output to external memory.
double Z[N] __attribute__((section(".results")));

int main() {
    
    snrt_cluster_hw_barrier();

    // Launch kernel: we need DMA core to participate so i moved the core!=0 check to later
    snrt_fpu_fence();
    (void)snrt_mcycle();
    exp_kernel(X, Z);
    snrt_fpu_fence();
    (void)snrt_mcycle();

    // The host compares the dumped output after the simulation exits.
    return 0;
}
