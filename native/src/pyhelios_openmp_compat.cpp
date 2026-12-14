// Compiled into libhelios on macOS builds that take their OpenMP runtime from the process (PYHELIOS_SHARE_OPENMP_RUNTIME in
// pyhelios_build/CMakeLists.txt), which may be an older libomp than the compiler expects.

// Emitted at the end of dynamically scheduled loops by LLVM 19 and later, and missing from older runtimes such as the one
// scikit-learn bundles. It does nothing in the runtimes that have it.
extern "C" __attribute__((visibility("hidden"))) void __kmpc_dispatch_deinit(void *, int) {
}
