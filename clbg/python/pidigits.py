#!/usr/bin/env python3
"""Python reference for clbg/pidigits.shiki.

Gibbons' unbounded spigot algorithm (Mobius linear fractional transformation)
on Python's built-in arbitrary-precision int.
"""

from __future__ import annotations

import time


def bigint_div(a: int, b: int) -> int:
    """Integer division truncating toward zero, like Shiki's BigInt.div.

    Python's // floors; the two differ once in this algorithm (-8 / 15 at
    k = 2), so the truncating form is used to stay faithful.
    """
    if (a < 0) != (b < 0):
        return -(-a // b)
    return a // b


def pidigits(limit: int) -> str:
    q = 1
    r = 0
    t = 1
    k = 1
    n = 3
    l = 3

    digits = []
    while len(digits) < limit:
        lhs = q * 4 + r - t
        nt = n * t
        if lhs < nt:
            digits.append(str(n))
            nr = (r - nt) * 10
            num = (q * 3 + r) * 10
            next_n = bigint_div(num, t) - 10 * n
            q = q * 10
            r = nr
            n = next_n
        else:
            nr = (q + q + r) * l
            nn = bigint_div(q * (7 * k) + 2 + r * l, t * l)
            q = q * k
            t = t * l
            l += 2
            k += 1
            n = nn
            r = nr
    return "".join(digits)


def main() -> None:
    n = 10000

    # Self-test first 30 digits of pi
    sample = pidigits(30)
    if sample != "314159265358979323846264338327":
        raise AssertionError("pidigits(30) self-test")

    start = time.perf_counter_ns()
    out = pidigits(n)
    elapsed = (time.perf_counter_ns() - start) / 1.0e9

    tail_start = len(out) - 20 if len(out) > 20 else 0
    print("pidigits(" + str(n) + "): first10=" + out[0:min(10, len(out))]
          + " ... last20=" + out[tail_start:len(out)])
    print("elapsed: " + f"{elapsed:.4f}" + " s")


if __name__ == "__main__":
    main()
