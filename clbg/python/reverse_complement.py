#!/usr/bin/env python3
"""Python reference for clbg/reverse_complement.shiki.

Reverse-complements every record of the in-memory CLBG FASTA text, 60 bases
per output line.
"""

from __future__ import annotations

import time

import fasta_lib

# A/a->T, T/t->A, U/u->A, C/c->G, G/g->C, M/m->K, K/k->M, R/r->Y,
# Y/y->R, W/w->W, S/s->S, V/v->B, B/b->V, H/h->D, D/d->H, N/n->N;
# every other character maps to itself.
COMPLEMENT = str.maketrans(
    "ATUCGMKRYWSVBHDNatucgmkrywsvbhdn",
    "TAAGCKMYRWSBVDHNTAAGCKMYRWSBVDHN",
)


def reverse_complement_seq(raw: str) -> str:
    """Complement raw in reverse order, split into 60-character lines joined by "\\n"."""
    rc = raw[::-1].translate(COMPLEMENT)
    return "\n".join([rc[i:i + 60] for i in range(0, len(rc), 60)])


def reverse_complement(fasta_text: str) -> str:
    out = []
    cur_header = ""
    seq_parts = []

    for line in fasta_text.split("\n"):
        if line.startswith(">"):
            if cur_header:
                out.append(cur_header)
                out.append(reverse_complement_seq("".join(seq_parts)))
                seq_parts = []
            cur_header = line
        elif line:
            seq_parts.append(line)
    if cur_header:
        out.append(cur_header)
        out.append(reverse_complement_seq("".join(seq_parts)))
    return "\n".join(out) + "\n"


def main() -> None:
    n = 50000

    sample = reverse_complement(">TEST\nACGTacgt\n")
    if sample != ">TEST\nACGTACGT\n":
        raise AssertionError("reverse_complement self-test")

    input_text = fasta_lib.generate_fasta(n)
    start = time.perf_counter_ns()
    output = reverse_complement(input_text)
    elapsed = (time.perf_counter_ns() - start) / 1.0e9

    # The output is pure ASCII, so len() equals the UTF-8 byte length.
    print("reverse-complement(N=" + str(n) + "): bytes=" + str(len(output)) + ", elapsed=" + f"{elapsed:.4f}" + " s")


if __name__ == "__main__":
    main()
