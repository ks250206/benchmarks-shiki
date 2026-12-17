#!/usr/bin/env python3
"""Julia Microbenchmarks in Python: the Python reference for scimark/julia_micro.shiki.

(https://github.com/JuliaLang/Microbenchmarks)
  - recursion_fibonacci: fib(20) == 6765
  - parse_integers: hex format + parse round-trip
  - userfunc_mandelbrot: Mandelbrot escape sum == 14791
  - recursion_quicksort: 5000 float elements
  - iteration_pi_sum: 500 x 10000 Basel series
  - matrix_statistics: 5x5 random matrix norm statistics
  - matrix_multiply: dense matrix multiplication

Every kernel, problem size, data generator (LCG and seed) and the
warmup + best-of-N timing mirrors the Shiki program. Standard library only;
runs on CPython 3.9+ and PyPy 3.9.
"""

from __future__ import annotations

import math
import time

MASK31 = 2147483647


def lcg_next(state):
    return ((state * 1103515245) + 12345) & MASK31


# 1. Recursive Fibonacci
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


# 2. Integer Parsing (base-16 round-trip)
def parse_hex(s):
    acc = 0
    for c in s:
        code = ord(c)
        if code >= 48 and code <= 57:
            digit = code - 48
        elif code >= 97 and code <= 102:
            digit = code - 87
        else:
            digit = code - 55
        acc = acc * 16 + digit
    return acc


def parse_integers(trials):
    state = 42
    ok = 0
    for _ in range(trials):
        state = lcg_next(state)
        hex_str = format(state, "x")  # Shiki to_string_radix(16): lowercase
        back = parse_hex(hex_str)
        if back == state:
            ok += 1
    return ok


# 3. Mandelbrot (matches Julia Microbenchmarks grid: -2.0..0.5 step 0.1, -1.0..1.0 step 0.1)
def mandel_point(cr, ci):
    zr = cr
    zi = ci
    for n in range(80):
        if zr * zr + zi * zi > 4.0:
            return n
        nr = zr * zr - zi * zi + cr
        ni = 2.0 * zr * zi + ci
        zr = nr
        zi = ni
    return 80


def mandel_perf():
    total = 0
    for r in range(26):
        cr = -2.0 + float(r) * 0.1
        for i in range(21):
            ci = -1.0 + float(i) * 0.1
            total += mandel_point(cr, ci)
    return total


# 4. Quicksort (5000 float values)
def qsort_rec(a, lo, hi):
    i = lo
    j = hi
    pivot = a[(lo + hi) // 2]  # operands are non-negative: same as Shiki's `/`
    while i <= j:
        while a[i] < pivot:
            i += 1
        while a[j] > pivot:
            j -= 1
        if i <= j:
            tmp = a[i]
            a[i] = a[j]
            a[j] = tmp
            i += 1
            j -= 1
    if lo < j:
        a = qsort_rec(a, lo, j)
    if i < hi:
        a = qsort_rec(a, i, hi)
    return a


def quicksort_perf(n):
    state = 12345
    arr = [0.0] * n
    for i in range(n):
        state = lcg_next(state)
        arr[i] = float(state) / float(MASK31)
    arr = qsort_rec(arr, 0, n - 1)
    for i in range(1, n):
        if arr[i - 1] > arr[i]:
            return False
    return True


# 5. Pi Sum
def pi_sum():
    total = 0.0
    for _ in range(500):
        total = 0.0
        for k in range(1, 10001):
            kf = float(k)
            total += 1.0 / (kf * kf)
    return total


# 6. Random Matrix Statistics (5x5 Gram trace statistics over t trials)
def mat_mul_small(a, b, rows, inner, cols):
    out = [0.0] * (rows * cols)
    for i in range(rows):
        for j in range(cols):
            s = 0.0
            for k in range(inner):
                s += a[i * inner + k] * b[k * cols + j]
            out[i * cols + j] = s
    return out


def rand_mat_stat(t):
    n = 5
    state = 98765
    v = [0.0] * t
    w = [0.0] * t
    for i in range(t):
        # Generate 5x20 matrix P (4 blocks of 5x5)
        p = [0.0] * (n * 4 * n)
        for k in range(n * 4 * n):
            state = lcg_next(state)
            p[k] = float(state) / float(MASK31) - 0.5
        # P * P_t is 5x5 -> trace((P * P_t)^4)
        pt = [0.0] * (4 * n * n)
        for r in range(n):
            for c in range(4 * n):
                pt[c * n + r] = p[r * (4 * n) + c]
        m1 = mat_mul_small(p, pt, n, 4 * n, n)
        m2 = mat_mul_small(m1, m1, n, n, n)
        m4 = mat_mul_small(m2, m2, n, n, n)
        tr = 0.0
        for d in range(n):
            tr += m4[d * n + d]
        v[i] = tr
        w[i] = tr * 0.5
    mean_v = 0.0
    mean_w = 0.0
    for i in range(t):
        mean_v += v[i]
        mean_w += w[i]
    mean_v = mean_v / float(t)
    mean_w = mean_w / float(t)
    var_v = 0.0
    var_w = 0.0
    for i in range(t):
        dv = v[i] - mean_v
        dw = w[i] - mean_w
        var_v += dv * dv
        var_w += dw * dw
    return (
        math.sqrt(var_v / float(t - 1)) / mean_v,
        math.sqrt(var_w / float(t - 1)) / mean_w,
    )


# 7. Dense Matrix Multiply (n x n)
def rand_mat_mul(n):
    state = 54321
    a = []
    b = []
    for _ in range(n):
        ra = [0.0] * n
        rb = [0.0] * n
        for j in range(n):
            state = lcg_next(state)
            ra[j] = float(state) / float(MASK31)
            state = lcg_next(state)
            rb[j] = float(state) / float(MASK31)
        a.append(ra)
        b.append(rb)
    # Transpose b for cache-friendly inner loop
    bt = []
    for j in range(n):
        col = [0.0] * n
        for i in range(n):
            col[i] = b[i][j]
        bt.append(col)
    acc = 0.0
    for i in range(n):
        ai = a[i]
        for j in range(n):
            btj = bt[j]
            s = 0.0
            for k in range(n):
                s += ai[k] * btj[k]
            if i == j:
                acc += s
    return acc


def bench_ms(name, runs, work):
    # Warmup
    work()
    best_ns = 9223372036854775807
    for _ in range(runs):
        t0 = time.perf_counter_ns()
        work()
        dt = time.perf_counter_ns() - t0
        if dt < best_ns:
            best_ns = dt
    ms = float(best_ns) / 1.0e6
    print(f"{name}: {ms:.3f} ms", flush=True)


def check(cond, what):
    # Shiki `assert`; not a Python `assert` so that `python -O` cannot strip it.
    if not cond:
        raise AssertionError(what)


def main():
    check(fib(20) == 6765, "fib(20) == 6765")
    check(parse_integers(1000) == 1000, "parse_integers(1000) == 1000")
    check(mandel_perf() == 14791, "mandel_perf() == 14791")
    check(quicksort_perf(5000), "quicksort_perf(5000)")
    check(abs(pi_sum() - 1.6448340718480652) < 1.0e-12, "(pi_sum() - 1.6448340718480652).abs() < 1.0e-12")

    print("Julia Microbenchmarks (Python, best of 5 runs)", flush=True)
    bench_ms("recursion_fibonacci (fib 20)", 5, lambda: fib(20))
    bench_ms("parse_integers (1000 hex)", 5, lambda: parse_integers(1000))
    bench_ms("userfunc_mandelbrot", 5, lambda: mandel_perf())
    bench_ms("recursion_quicksort (5000)", 5, lambda: quicksort_perf(5000))
    bench_ms("iteration_pi_sum", 5, lambda: pi_sum())
    bench_ms("matrix_statistics (t=1000)", 5, lambda: rand_mat_stat(1000))
    bench_ms("matrix_multiply (200x200)", 3, lambda: rand_mat_mul(200))


if __name__ == "__main__":
    main()
