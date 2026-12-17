#!/usr/bin/env python3
"""SciMark 2.0 in Python: the Python reference for scimark/scimark.shiki.

  1. FFT (Radix-2 Cooley-Tukey complex FFT + inverse FFT)
  2. SOR (2D Jacobi Successive Over-Relaxation)
  3. Monte Carlo integration (Pi estimation)
  4. Sparse matrix-vector multiply (Compressed Row Storage)
  5. Dense LU factorization with partial pivoting

Every kernel, problem size, data generator (LCG and seed), timed region and
adaptive-cycle rule mirrors the Shiki program. Standard library only (plain
lists of floats); runs on CPython 3.9+ and PyPy 3.9.
"""

from __future__ import annotations

import math
import sys
import time
from decimal import Decimal

PI = 3.14159265358979323846
LCG_A = 1103515245
LCG_C = 12345
LCG_M = 2147483647


class BenchError(Exception):
    """A failed verification (the Shiki program returns Err from main)."""


def f64_to_string(x):
    """Shiki F64.to_string(): shortest round-trip digits, no exponent."""
    if not math.isfinite(x):
        return repr(x)
    return format(Decimal(repr(x)).normalize(), "f")


class Rng:
    __slots__ = ("state",)

    def __init__(self, state):
        self.state = state


def rng_new(seed):
    return Rng(seed & LCG_M)


def rng_next_f64(r):
    state = (r.state * LCG_A + LCG_C) & LCG_M
    return float(state) / float(LCG_M), Rng(state)


def rng_vec(n, r):
    v = [0.0] * n
    for i in range(n):
        x, r = rng_next_f64(r)
        v[i] = x
    return v, r


def rng_mat(m, n, r):
    mat = []
    for _ in range(m):
        row, r = rng_vec(n, r)
        mat.append(row)
    return mat, r


# ---------------------------------------------------------------------------
# 1. FFT (Cooley-Tukey Radix-2, interleaved [re0, im0, re1, im1, ...])
# ---------------------------------------------------------------------------


def int_log2(n):
    k = 1
    log = 0
    while k < n:
        k *= 2
        log += 1
    return log


def fft_bitreverse(n, data):
    j = 0
    for i in range(n - 1):
        ii = i << 1
        jj = j << 1
        k = n >> 1
        if i < j:
            tr = data[ii]
            ti = data[ii + 1]
            data[ii] = data[jj]
            data[ii + 1] = data[jj + 1]
            data[jj] = tr
            data[jj + 1] = ti
        while k <= j:
            j -= k
            k = k >> 1
        j += k
    return data


def fft_transform_internal(n, data, direction):
    if n <= 1:
        return data
    logn = int_log2(n)
    data = fft_bitreverse(n, data)

    dual = 1
    for _ in range(logn):
        w_real = 1.0
        w_imag = 0.0
        theta = 2.0 * direction * PI / (2.0 * float(dual))
        s = math.sin(theta)
        t = math.sin(theta / 2.0)
        s2 = 2.0 * t * t

        # a = 0
        for b in range(0, n, 2 * dual):
            i = 2 * b
            j = 2 * (b + dual)
            wd_real = data[j]
            wd_imag = data[j + 1]
            data[j] = data[i] - wd_real
            data[j + 1] = data[i + 1] - wd_imag
            data[i] = data[i] + wd_real
            data[i + 1] = data[i + 1] + wd_imag

        # a = 1 ..< dual
        for a in range(1, dual):
            tmp_real = w_real - s * w_imag - s2 * w_real
            tmp_imag = w_imag + s * w_real - s2 * w_imag
            w_real = tmp_real
            w_imag = tmp_imag

            for b2 in range(0, n, 2 * dual):
                i = 2 * (b2 + a)
                j = 2 * (b2 + a + dual)
                z1_real = data[j]
                z1_imag = data[j + 1]
                wd_real = w_real * z1_real - w_imag * z1_imag
                wd_imag = w_real * z1_imag + w_imag * z1_real
                data[j] = data[i] - wd_real
                data[j + 1] = data[i + 1] - wd_imag
                data[i] = data[i] + wd_real
                data[i + 1] = data[i + 1] + wd_imag
        dual *= 2
    return data


def fft_forward(n, data):
    return fft_transform_internal(n, data, -1.0)


def fft_inverse(n, data):
    data = fft_transform_internal(n, data, 1.0)
    norm = 1.0 / float(n)
    for i in range(2 * n):
        data[i] = data[i] * norm
    return data


def bench_fft(n, min_seconds):
    x_init, _ = rng_vec(2 * n, rng_new(101010))
    # Shiki arrays are values: x starts as an independent copy of x_init.
    x = x_init[:]
    cycles = 1
    elapsed = 0.0
    while True:
        t0 = time.perf_counter_ns()
        for _ in range(cycles):
            x = fft_forward(n, x)
            x = fft_inverse(n, x)
        elapsed = float(time.perf_counter_ns() - t0) / 1.0e9
        if elapsed >= min_seconds:
            break
        cycles *= 2
    # Verify round-trip accuracy against initial vector
    diff = 0.0
    for i in range(2 * n):
        d = x[i] - x_init[i]
        diff += d * d
    rms = math.sqrt(diff / float(2 * n))
    if rms > 1.0e-10:
        raise BenchError("FFT verification failed: rms=" + f64_to_string(rms))
    nf = float(n)
    flops = (5.0 * nf - 2.0) * float(int_log2(n)) + 2.0 * (nf + 1.0)
    return flops * float(cycles) / elapsed * 1.0e-6


# ---------------------------------------------------------------------------
# 2. SOR (Jacobi Successive Over-Relaxation)
# ---------------------------------------------------------------------------


def sor_execute(omega, g, num_iterations):
    m = len(g)
    n = len(g[0])
    omega_over_four = omega * 0.25
    one_minus_omega = 1.0 - omega
    mm1 = m - 1
    nm1 = n - 1
    for _ in range(num_iterations):
        for i in range(1, mm1):
            gi = g[i]
            gim1 = g[i - 1]
            gip1 = g[i + 1]
            for j in range(1, nm1):
                gi[j] = (
                    omega_over_four * (gim1[j] + gip1[j] + gi[j - 1] + gi[j + 1])
                    + one_minus_omega * gi[j]
                )
            g[i] = gi
    return g


def bench_sor(n, min_seconds):
    g, _ = rng_mat(n, n, rng_new(101010))
    cycles = 1
    elapsed = 0.0
    while True:
        t0 = time.perf_counter_ns()
        g = sor_execute(1.25, g, cycles)
        elapsed = float(time.perf_counter_ns() - t0) / 1.0e9
        if elapsed >= min_seconds:
            break
        cycles *= 2
    nf = float(n - 1)
    flops = nf * nf * float(cycles) * 6.0
    return flops / elapsed * 1.0e-6


# ---------------------------------------------------------------------------
# 3. Monte Carlo Integration
# ---------------------------------------------------------------------------


def montecarlo_integrate(num_samples):
    state = 113
    under_curve = 0
    for _ in range(num_samples):
        state = (state * LCG_A + LCG_C) & LCG_M
        x = float(state) / float(LCG_M)
        state = (state * LCG_A + LCG_C) & LCG_M
        y = float(state) / float(LCG_M)
        if x * x + y * y <= 1.0:
            under_curve += 1
    return float(under_curve) / float(num_samples) * 4.0


def bench_montecarlo(min_seconds):
    cycles = 1024
    elapsed = 0.0
    pi_est = 0.0
    while True:
        t0 = time.perf_counter_ns()
        pi_est = montecarlo_integrate(cycles)
        elapsed = float(time.perf_counter_ns() - t0) / 1.0e9
        if elapsed >= min_seconds:
            break
        cycles *= 2
    if abs(pi_est - PI) > 0.1:
        raise BenchError("MonteCarlo verification failed: pi=" + f64_to_string(pi_est))
    flops = float(cycles) * 4.0
    return flops / elapsed * 1.0e-6


# ---------------------------------------------------------------------------
# 4. Sparse Matrix-Vector Multiply (Compressed Row Storage)
# ---------------------------------------------------------------------------


def sparse_matmul(y, val, row, col, x, num_iterations):
    m = len(row) - 1
    for _ in range(num_iterations):
        for r in range(m):
            total = 0.0
            row_r = row[r]
            row_rp1 = row[r + 1]
            for i in range(row_r, row_rp1):
                total += x[col[i]] * val[i]
            y[r] = total
    return y


def bench_sparse(n, nz, min_seconds):
    r = rng_new(101010)
    x, r1 = rng_vec(n, r)
    r = r1
    y = [0.0] * n

    nr = nz // n  # operands are non-negative: same as Shiki's truncating `/`
    anz = nr * n
    val, _ = rng_vec(anz, r)
    col = [0] * anz
    row = [0] * (n + 1)

    for i in range(n):
        rowr = row[i]
        row[i + 1] = rowr + nr
        step = i // nr if nr > 0 and i // nr >= 1 else 1
        for j in range(nr):
            col[rowr + j] = (j * step) % n

    cycles = 1
    elapsed = 0.0
    while True:
        t0 = time.perf_counter_ns()
        y = sparse_matmul(y, val, row, col, x, cycles)
        elapsed = float(time.perf_counter_ns() - t0) / 1.0e9
        if elapsed >= min_seconds:
            break
        cycles *= 2
    flops = float(anz) * 2.0 * float(cycles)
    return flops / elapsed * 1.0e-6


# ---------------------------------------------------------------------------
# 5. Dense LU Factorization with Partial Pivoting
# ---------------------------------------------------------------------------


def lu_factor(a):
    m = len(a)
    n = len(a[0])
    min_mn = min(m, n)
    pivot = [0] * min_mn

    for j in range(min_mn):
        jp = j
        t = abs(a[j][j])
        for i in range(j + 1, m):
            ab = abs(a[i][j])
            if ab > t:
                jp = i
                t = ab
        pivot[j] = jp

        if a[jp][j] == 0.0:
            return a, pivot

        if jp != j:
            tmp = a[j]
            a[j] = a[jp]
            a[jp] = tmp

        if j < m - 1:
            recp = 1.0 / a[j][j]
            for k in range(j + 1, m):
                row_k = a[k]
                row_k[j] = row_k[j] * recp
                a[k] = row_k

        if j < min_mn - 1:
            aj = a[j]
            for ii in range(j + 1, m):
                aii = a[ii]
                aii_j = aii[j]
                for jj in range(j + 1, n):
                    aii[jj] = aii[jj] - aii_j * aj[jj]
                a[ii] = aii
    return a, pivot


def copy_mat(a):
    # Shiki arrays are values, so factorizing the copy must leave `a` untouched.
    out = []
    for row in a:
        out.append(row[:])
    return out


def bench_lu(n, min_seconds):
    a, _ = rng_mat(n, n, rng_new(101010))
    cycles = 1
    elapsed = 0.0
    last_lu = a
    while True:
        t0 = time.perf_counter_ns()
        for _ in range(cycles):
            factored, _ = lu_factor(copy_mat(a))
            last_lu = factored
        elapsed = float(time.perf_counter_ns() - t0) / 1.0e9
        if elapsed >= min_seconds:
            break
        cycles *= 2
    if not math.isfinite(last_lu[0][0]):
        raise BenchError("LU verification failed: non-finite pivot")
    nf = float(n)
    flops = (2.0 / 3.0) * nf * nf * nf * float(cycles)
    return flops / elapsed * 1.0e-6


def main():
    min_seconds = 1.0

    fft_mflops = bench_fft(1024, min_seconds)
    sor_mflops = bench_sor(100, min_seconds)
    mc_mflops = bench_montecarlo(min_seconds)
    sparse_mflops = bench_sparse(1000, 5000, min_seconds)
    lu_mflops = bench_lu(100, min_seconds)
    composite = (fft_mflops + sor_mflops + mc_mflops + sparse_mflops + lu_mflops) / 5.0

    print("SciMark 2.0 (Python)")
    print(f"Composite Score:       {composite:.2f} MFLOPS")
    print(f"FFT (1024):            {fft_mflops:.2f} MFLOPS")
    print(f"SOR (100x100):         {sor_mflops:.2f} MFLOPS")
    print(f"MonteCarlo:            {mc_mflops:.2f} MFLOPS")
    print(f"Sparse matmult (1000): {sparse_mflops:.2f} MFLOPS")
    print(f"LU (100x100):          {lu_mflops:.2f} MFLOPS")


if __name__ == "__main__":
    try:
        main()
    except BenchError as e:
        print(e, file=sys.stderr)
        sys.exit(1)
