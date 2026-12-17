#!/usr/bin/env python3
"""Python reference for clbg/fasta.shiki.

Times generating the CLBG FASTA text in memory with the shared fasta_lib
generator.
"""

from __future__ import annotations

import time

import fasta_lib


def main() -> None:
    n = 50000

    check = fasta_lib.generate_fasta(10)
    if not check.startswith(">ONE Homo sapiens alu\nGGCCGGGCGCGGTGGCTCAC"):
        raise AssertionError("generate_fasta(10) prefix")

    start = time.perf_counter_ns()
    text = fasta_lib.generate_fasta(n)
    elapsed = (time.perf_counter_ns() - start) / 1.0e9

    # The generated text is pure ASCII, so len() equals the UTF-8 byte length.
    print("fasta(N=" + str(n) + "): bytes=" + str(len(text)) + ", elapsed=" + f"{elapsed:.4f}" + " s")


if __name__ == "__main__":
    main()
