#!/usr/bin/env python3
"""Python reference for clbg/k_nucleotide.shiki.

Extracts >THREE from the in-memory CLBG FASTA text and counts 1-mer, 2-mer and
target oligo frequencies with a hash map per k.
"""

from __future__ import annotations

import time
from collections import Counter

import fasta_lib


def extract_three(fasta_text: str) -> str:
    in_three = False
    parts = []
    for line in fasta_text.split("\n"):
        if line.startswith(">THREE"):
            in_three = True
        elif line.startswith(">"):
            in_three = False
        elif in_three and line:
            parts.append(line.upper())
    return "".join(parts)


def count_kmers(seq: str, k: int) -> Counter:
    """Count every length-k substring of seq."""
    n = len(seq)
    if n < k:
        return Counter()
    return Counter(seq[i:i + k] for i in range(n - k + 1))


def print_frequencies(seq: str, k: int) -> None:
    counts = count_kmers(seq, k)
    total = float(len(seq) - k + 1)
    pairs = sorted((-cnt, mer) for mer, cnt in counts.items())
    for neg_cnt, mer in pairs:
        pct = float(-neg_cnt) * 100.0 / total
        print(mer + " " + f"{pct:.3f}")
    print("")


def main() -> None:
    n = 25000

    input_text = fasta_lib.generate_fasta(n)
    start = time.perf_counter_ns()
    seq = extract_three(input_text)
    print_frequencies(seq, 1)
    print_frequencies(seq, 2)

    targets = ["GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT"]
    for target in targets:
        counts = count_kmers(seq, len(target))
        c = counts.get(target, 0)
        print(str(c) + "\t" + target)
    elapsed = (time.perf_counter_ns() - start) / 1.0e9
    print("k-nucleotide(N=" + str(n) + "): elapsed=" + f"{elapsed:.4f}" + " s")


if __name__ == "__main__":
    main()
