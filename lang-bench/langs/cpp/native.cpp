#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <vector>

static inline uint32_t rotl32(uint32_t x, uint32_t r) {
    return (x << r) | (x >> (32u - r));
}

// 1. Sieve of Eratosthenes
static uint64_t bench_sieve(int32_t n, std::vector<uint8_t>& buf) {
    size_t sz = static_cast<size_t>(n) + 1;
    if (buf.size() < sz) buf.resize(sz);
    uint8_t* is_comp = buf.data();
    std::memset(is_comp, 0, sz);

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

// 2. Dense f64 Matrix Multiply (i-k-j)
static uint64_t bench_matmul(int32_t n, std::vector<double>& buf) {
    size_t nn = static_cast<size_t>(n) * static_cast<size_t>(n);
    if (buf.size() < nn * 3) buf.resize(nn * 3);
    double* a = buf.data();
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

// 3. Median-of-3 Hoare Quicksort on u32 array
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

static uint64_t bench_quicksort(int32_t n, std::vector<uint32_t>& buf) {
    size_t sz = static_cast<size_t>(n);
    if (buf.size() < sz) buf.resize(sz);
    uint32_t* arr = buf.data();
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

// 4. Bitmask Backtracking N-Queens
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

static uint64_t bench_nqueens(int32_t n) {
    uint32_t all_mask = (1u << static_cast<uint32_t>(n)) - 1u;
    return solve_nqueens(all_mask, 0u, 0u, 0u);
}

// 5. ChaCha20 20-round block stream mixing
#define QR(a, b, c, d) do { \
    a += b; d ^= a; d = rotl32(d, 16); \
    c += d; b ^= c; b = rotl32(b, 12); \
    a += b; d ^= a; d = rotl32(d, 8);  \
    c += d; b ^= c; b = rotl32(b, 7);  \
} while (0)

static uint64_t bench_chacha20(int32_t n_blocks) {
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

static inline uint64_t now_ns() {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return static_cast<uint64_t>(ts.tv_sec) * 1000000000ULL + static_cast<uint64_t>(ts.tv_nsec);
}

int main(int argc, char** argv) {
    if (argc < 5) {
        std::fprintf(stderr, "usage: %s <bench> <n> <warmup> <runs>\n", argv[0]);
        return 1;
    }
    const char* bench = argv[1];
    int32_t n = std::atoi(argv[2]);
    int32_t warmup = std::atoi(argv[3]);
    int32_t runs = std::atoi(argv[4]);

    std::vector<uint8_t> u8buf;
    std::vector<double> f64buf;
    std::vector<uint32_t> u32buf;

    auto run_one = [&]() -> uint64_t {
        if (std::strcmp(bench, "sieve") == 0) return bench_sieve(n, u8buf);
        if (std::strcmp(bench, "matmul") == 0) return bench_matmul(n, f64buf);
        if (std::strcmp(bench, "quicksort") == 0) return bench_quicksort(n, u32buf);
        if (std::strcmp(bench, "nqueens") == 0) return bench_nqueens(n);
        if (std::strcmp(bench, "chacha20") == 0) return bench_chacha20(n);
        std::fprintf(stderr, "unknown bench: %s\n", bench);
        std::exit(2);
    };

    volatile uint64_t sink = 0;
    for (int32_t w = 0; w < warmup; ++w) sink = run_one();

    std::vector<uint64_t> times(static_cast<size_t>(runs));
    uint64_t checksum = 0;
    for (int32_t r = 0; r < runs; ++r) {
        uint64_t t0 = now_ns();
        checksum = run_one();
        uint64_t t1 = now_ns();
        sink = checksum;
        times[static_cast<size_t>(r)] = t1 - t0;
    }
    (void)sink;

    std::printf("%llu", static_cast<unsigned long long>(checksum));
    for (int32_t r = 0; r < runs; ++r) {
        std::printf(" %llu", static_cast<unsigned long long>(times[static_cast<size_t>(r)]));
    }
    std::printf("\n");
    return 0;
}
