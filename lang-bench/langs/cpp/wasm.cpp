#include <stdint.h>
#include <stddef.h>

// Freestanding linear-memory scratch buffer (placed in BSS / linear memory, 0 bytes in .wasm file)
// Max needed: sieve(10_000_000) -> ~10 MiB; matmul(512) -> 3 * 512 * 512 * 8 = 6 MiB; quicksort(1_000_000) -> 4 MiB
alignas(16) static uint8_t scratch[12 * 1024 * 1024];

static inline uint32_t rotl32(uint32_t x, uint32_t r) {
    return (x << r) | (x >> (32u - r));
}

extern "C" uint64_t bench_sieve(int32_t n) {
    uint8_t* is_comp = scratch;
    for (int32_t i = 0; i <= n; ++i) is_comp[i] = 0;

    for (int32_t p = 2; p * p <= n; ++p) {
        if (is_comp[p] == 0) {
            for (int32_t m = p * p; m <= n; m += p) {
                is_comp[m] = 1;
            }
        }
    }
    uint64_t sum = 0;
    for (int32_t i = 2; i <= n; ++i) {
        if (is_comp[i] == 0) {
            sum += static_cast<uint64_t>(i);
        }
    }
    return sum;
}

extern "C" uint64_t bench_matmul(int32_t n) {
    size_t nn = static_cast<size_t>(n) * static_cast<size_t>(n);
    double* a = reinterpret_cast<double*>(scratch);
    double* b = a + nn;
    double* c = b + nn;

    for (int32_t i = 0; i < n; ++i) {
        size_t row = static_cast<size_t>(i) * static_cast<size_t>(n);
        for (int32_t j = 0; j < n; ++j) {
            a[row + j] = static_cast<double>((i * 131 + j * 17) & 255) * 0.00390625;
            b[row + j] = static_cast<double>((i * 19 + j * 97) & 255) * 0.00390625;
            c[row + j] = 0.0;
        }
    }
    for (int32_t i = 0; i < n; ++i) {
        size_t irow = static_cast<size_t>(i) * static_cast<size_t>(n);
        for (int32_t k = 0; k < n; ++k) {
            double aik = a[irow + k];
            size_t krow = static_cast<size_t>(k) * static_cast<size_t>(n);
            for (int32_t j = 0; j < n; ++j) {
                c[irow + j] += aik * b[krow + j];
            }
        }
    }
    double acc = 0.0;
    for (size_t idx = 0; idx < nn; ++idx) {
        acc += c[idx];
    }
    return static_cast<uint64_t>(acc * 65536.0);
}

static void qsort_u32(uint32_t* arr, int32_t lo, int32_t hi) {
    while (lo < hi) {
        int32_t mid = lo + ((hi - lo) >> 1);
        if (arr[mid] < arr[lo]) { uint32_t t = arr[lo]; arr[lo] = arr[mid]; arr[mid] = t; }
        if (arr[hi] < arr[lo])  { uint32_t t = arr[lo]; arr[lo] = arr[hi];  arr[hi] = t; }
        if (arr[hi] < arr[mid]) { uint32_t t = arr[mid]; arr[mid] = arr[hi]; arr[hi] = t; }
        uint32_t pivot = arr[mid];
        int32_t i = lo;
        int32_t j = hi;
        for (;;) {
            while (arr[i] < pivot) ++i;
            while (arr[j] > pivot) --j;
            if (i >= j) break;
            uint32_t t = arr[i]; arr[i] = arr[j]; arr[j] = t;
            ++i;
            --j;
        }
        if (j - lo < hi - j) {
            if (lo < j) qsort_u32(arr, lo, j);
            lo = j + 1;
        } else {
            if (j + 1 < hi) qsort_u32(arr, j + 1, hi);
            hi = j;
        }
    }
}

extern "C" uint64_t bench_quicksort(int32_t n) {
    uint32_t* arr = reinterpret_cast<uint32_t*>(scratch);
    uint32_t state = 0x12345678u;
    for (int32_t i = 0; i < n; ++i) {
        state ^= state << 13;
        state ^= state >> 17;
        state ^= state << 5;
        arr[i] = state;
    }
    if (n > 1) qsort_u32(arr, 0, n - 1);

    uint32_t h = 2166136261u;
    for (int32_t i = 0; i < n; ++i) {
        if (i > 0 && arr[i - 1] > arr[i]) return 0;
        h = (h ^ arr[i]) * 16777619u;
    }
    return static_cast<uint64_t>(h);
}

static uint64_t solve_nqueens(uint32_t all_mask, uint32_t cols, uint32_t d1, uint32_t d2) {
    if (cols == all_mask) return 1;
    uint64_t count = 0;
    uint32_t avail = all_mask & ~(cols | d1 | d2);
    while (avail != 0) {
        uint32_t bit = avail & (0u - avail);
        avail &= avail - 1u;
        count += solve_nqueens(all_mask, cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1);
    }
    return count;
}

extern "C" uint64_t bench_nqueens(int32_t n) {
    uint32_t all_mask = (1u << static_cast<uint32_t>(n)) - 1u;
    return solve_nqueens(all_mask, 0u, 0u, 0u);
}

#define QR(a, b, c, d) do { \
    a += b; d ^= a; d = rotl32(d, 16); \
    c += d; b ^= c; b = rotl32(b, 12); \
    a += b; d ^= a; d = rotl32(d, 8);  \
    c += d; b ^= c; b = rotl32(b, 7);  \
} while (0)

extern "C" uint64_t bench_chacha20(int32_t n_blocks) {
    const uint32_t init[16] = {
        0x61707865u, 0x3320646eu, 0x79622d32u, 0x6b206574u,
        0x03020100u, 0x07060504u, 0x0b0a0908u, 0x0f0e0d0cu,
        0x13121110u, 0x17161514u, 0x1b1a1918u, 0x1f1e1d1cu,
        0x00000000u, 0x09000000u, 0x4a000000u, 0x00000000u
    };
    uint32_t acc = 0;
    for (int32_t blk = 0; blk < n_blocks; ++blk) {
        uint32_t x0 = init[0],  x1 = init[1],  x2 = init[2],  x3 = init[3];
        uint32_t x4 = init[4],  x5 = init[5],  x6 = init[6],  x7 = init[7];
        uint32_t x8 = init[8],  x9 = init[9],  x10 = init[10], x11 = init[11];
        uint32_t x12 = static_cast<uint32_t>(blk);
        uint32_t x13 = init[13], x14 = init[14], x15 = init[15];

        for (int r = 0; r < 10; ++r) {
            QR(x0, x4, x8,  x12);
            QR(x1, x5, x9,  x13);
            QR(x2, x6, x10, x14);
            QR(x3, x7, x11, x15);
            QR(x0, x5, x10, x15);
            QR(x1, x6, x11, x12);
            QR(x2, x7, x8,  x13);
            QR(x3, x4, x9,  x14);
        }

        uint32_t out[16] = {
            x0 + init[0],  x1 + init[1],  x2 + init[2],  x3 + init[3],
            x4 + init[4],  x5 + init[5],  x6 + init[6],  x7 + init[7],
            x8 + init[8],  x9 + init[9],  x10 + init[10], x11 + init[11],
            x12 + static_cast<uint32_t>(blk), x13 + init[13], x14 + init[14], x15 + init[15]
        };
        for (int i = 0; i < 16; ++i) {
            acc = (rotl32(acc, 5) ^ out[i]) + 0x9e3779b9u;
        }
    }
    return static_cast<uint64_t>(acc);
}
