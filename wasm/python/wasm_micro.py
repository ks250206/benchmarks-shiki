#!/usr/bin/env python3
"""Pure compute microbenchmarks in Python: the Python reference for wasm/wasm_micro.shiki.

The same four fixed-work kernels as the Shiki program (Collatz length sum,
Takeuchi recursion, 1D heat diffusion stencil, Sieve of Eratosthenes), with
the same sizes and output. Standard library only; runs on CPython 3.9+ and
PyPy 3.9.
"""

from __future__ import annotations


# 1. Tight scalar integer loop (Collatz length sum up to 200,000)
def collatz_sum(limit):
    total = 0
    for start in range(1, limit + 1):
        n = start
        steps = 0
        while n > 1:
            if (n & 1) == 0:
                n = n >> 1
            else:
                n = 3 * n + 1
            steps += 1
        total += steps
    return total


# 2. Recursive call-speed kernel (Takeuchi function tak(24, 16, 8))
def tak(x, y, z):
    if y < x:
        return tak(tak(x - 1, y, z), tak(y - 1, z, x), tak(z - 1, x, y))
    return z


# 3. Dense float 1D heat diffusion stencil (in-place array updates)
def heat_1d(n, steps):
    a = [0.0] * n
    b = [0.0] * n
    a[n // 2] = 1000.0  # n is non-negative: same as Shiki's truncating `/`
    for _ in range(steps):
        for i in range(1, n - 1):
            b[i] = 0.25 * a[i - 1] + 0.5 * a[i] + 0.25 * a[i + 1]
        for i in range(1, n - 1):
            a[i] = 0.25 * b[i - 1] + 0.5 * b[i] + 0.25 * b[i + 1]
    return a[n // 2]


# 4. Sieve of Eratosthenes up to 2,000,000
def sieve_count(limit):
    is_prime = [True] * (limit + 1)
    is_prime[0] = False
    is_prime[1] = False
    p = 2
    while p * p <= limit:
        if is_prime[p]:
            m = p * p
            while m <= limit:
                is_prime[m] = False
                m += p
        p += 1
    count = 0
    for i in range(2, limit + 1):
        if is_prime[i]:
            count += 1
    return count


def main():
    c = collatz_sum(200000)
    t = tak(24, 16, 8)
    h = heat_1d(1000, 1000)
    s = sieve_count(2000000)

    if t != 9:
        raise AssertionError("t == 9")
    if s != 148933:
        raise AssertionError("s == 148933")
    print("collatz_sum(200k)=" + str(c))
    print("tak(24,16,8)=" + str(t))
    print(f"heat_1d(1000,1000)={h:.6f}")
    print("sieve_count(2M)=" + str(s))


if __name__ == "__main__":
    main()
