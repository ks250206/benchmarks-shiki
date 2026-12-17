#!/usr/bin/env python3
"""One Billion Row Challenge (1BRC): the Python reference for 1brc/onebrc.shiki.

  - Streams the file line by line through a 1 MiB read buffer.
  - Parses temperatures directly into integer tenths (e.g. "-12.3" -> -123).
  - Aggregates min / mean / max per station in a dict, then prints the
    stations in byte order (Shiki's Map is ordered by key).

Usage: onebrc.py [path] [--full]   (path defaults to measurements.txt)
Standard library only; runs on CPython 3.9+ and PyPy 3.9.
"""

from __future__ import annotations

import math
import sys
import time


def format_tenths(tenths: int) -> str:
    sign = "-" if tenths < 0 else ""
    abs_v = -tenths if tenths < 0 else tenths
    return sign + str(abs_v // 10) + "." + str(abs_v % 10)


def round_half_away(x: float) -> float:
    """Shiki's F64.round: halves round away from zero (unlike built-in round)."""
    r = math.floor(abs(x))
    if abs(x) - r >= 0.5:
        r += 1
    return math.copysign(r, x)


def format_mean(total: int, count: int) -> str:
    mean_tenths = round_half_away(float(total) / float(count)) / 10.0
    return f"{mean_tenths:.1f}"


def aggregate(path: str) -> tuple:
    """Fold every "station;temperature" line into {station bytes: [min, max, sum, count]}."""
    stats = {}
    rows = 0
    with open(path, "rb", buffering=1 << 20) as f:
        for line in f:
            name, _, temp = line.rpartition(b";")
            if not name:
                continue
            # Tenths: drop the decimal point; int() ignores the trailing "\n" / "\r\n".
            t = int(temp.replace(b".", b""))
            st = stats.get(name)
            if st is None:
                stats[name] = [t, t, t, 1]
            else:
                if t < st[0]:
                    st[0] = t
                if t > st[1]:
                    st[1] = t
                st[2] += t
                st[3] += 1
            rows += 1
    return stats, rows


def main() -> None:
    args = sys.argv[1:]
    path = args[0] if args else "measurements.txt"
    print_all = len(args) > 1 and args[1] == "--full"

    start = time.perf_counter_ns()
    stats, rows = aggregate(path)
    elapsed = (time.perf_counter_ns() - start) / 1.0e9

    parts = []
    for name in sorted(stats):
        mn, mx, total, count = stats[name]
        parts.append(
            name.decode("utf-8") + "=" + format_tenths(mn) + "/" + format_mean(total, count) + "/" + format_tenths(mx)
        )

    if print_all:
        print("{" + ", ".join(parts) + "}")
    else:
        print("{" + ", ".join(parts[:5]) + ", ...} (" + str(len(parts)) + " stations)")
    rate = rows / elapsed if elapsed > 0.0 else 0.0
    print(f"1BRC: {rows} rows in {elapsed:.3f} s ({rate:.0f} rows/s)")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        print(e, file=sys.stderr)
        sys.exit(1)
