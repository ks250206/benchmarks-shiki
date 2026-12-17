#!/usr/bin/env python3
"""Python reference for clbg/fasta_lib.shiki.

Shared CLBG FASTA generator (exact CLBG LCG parameters and tables), imported
by fasta.py, reverse_complement.py, k_nucleotide.py and regex_redux.py.
"""

from __future__ import annotations

from typing import List, Tuple

IM = 139968
IA = 3877
IC = 29573
LINE_LEN = 60

ALU = "GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGGGAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGAGACCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAAAATACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCAGCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCGGGAGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA"

Table = List[Tuple[str, float]]


def make_cumulative(probs: Table) -> Table:
    cp = 0.0
    out = []
    for ch, p in probs:
        cp += p
        out.append((ch, cp))
    return out


def repeat_fasta(header: str, seq: str, n: int) -> str:
    """Header plus n characters of seq repeated cyclically, LINE_LEN per line."""
    seq_len = len(seq)
    # Long enough that ext[pos:pos + take] never runs off the end for
    # pos < seq_len and take <= LINE_LEN.
    ext = seq * (LINE_LEN // seq_len + 2)
    lines = [header]
    remaining = n
    pos = 0
    while remaining > 0:
        take = remaining if remaining < LINE_LEN else LINE_LEN
        lines.append(ext[pos:pos + take])
        pos = (pos + take) % seq_len
        remaining -= take
    return "\n".join(lines) + "\n"


def random_fasta(header: str, table: Table, n: int, seed: int) -> Tuple[str, int]:
    """Header plus n characters drawn from the cumulative table with the CLBG LCG."""
    lines = [header]
    remaining = n
    last = table[-1][0]
    im_f = float(IM)
    while remaining > 0:
        take = remaining if remaining < LINE_LEN else LINE_LEN
        line = []
        for _ in range(take):
            seed = (seed * IA + IC) % IM
            r = float(seed) / im_f
            chosen = last
            for ch, p in table:
                if r < p:
                    chosen = ch
                    break
            line.append(chosen)
        lines.append("".join(line))
        remaining -= take
    return "\n".join(lines) + "\n", seed


def generate_fasta(n: int) -> str:
    iub = make_cumulative([
        ("a", 0.27), ("c", 0.12), ("g", 0.12), ("t", 0.27),
        ("B", 0.02), ("D", 0.02), ("H", 0.02), ("K", 0.02),
        ("M", 0.02), ("N", 0.02), ("R", 0.02), ("S", 0.02),
        ("V", 0.02), ("W", 0.02), ("Y", 0.02),
    ])
    homosapiens = make_cumulative([
        ("a", 0.3029549426680),
        ("c", 0.1979883004921),
        ("g", 0.1975473066391),
        ("t", 0.3015094502008),
    ])
    s1 = repeat_fasta(">ONE Homo sapiens alu", ALU, n * 2)
    s2, seed1 = random_fasta(">TWO IUB ambiguity codes", iub, n * 3, 42)
    s3, _ = random_fasta(">THREE Homo sapiens frequency", homosapiens, n * 5, seed1)
    return s1 + s2 + s3
