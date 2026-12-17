#!/usr/bin/env python3
"""Python reference for clbg/regex_redux.shiki.

Strips FASTA headers/newlines from the in-memory CLBG FASTA text, counts the 9
canonical DNA regex variants and applies the 5 canonical IUB substitutions,
sequentially, with the standard re module.
"""

from __future__ import annotations

import re
import time

import fasta_lib


def main() -> None:
    n = 25000

    input_text = fasta_lib.generate_fasta(n)
    start = time.perf_counter_ns()

    # The text is pure ASCII, so len() equals the UTF-8 byte length.
    initial_len = len(input_text)
    seq = re.sub(">[^\n]*\n|\n", "", input_text)
    code_len = len(seq)

    variants = [
        "agggtaaa|tttaccct",
        "[cgt]gggtaaa|tttaccc[acg]",
        "a[act]ggtaaa|tttacc[agt]t",
        "ag[act]gtaaa|tttac[agt]ct",
        "agg[act]taaa|ttta[agt]cct",
        "aggg[acg]aaa|ttt[cgt]ccct",
        "agggt[cgt]aa|tt[acg]accct",
        "agggta[cgt]a|t[acg]taccct",
        "agggtaa[cgt]|[acg]ttaccct",
    ]
    for pat in variants:
        matches = re.findall(pat, seq)
        print(pat + " " + str(len(matches)))

    # Replacement strings contain no backslashes, so re.sub uses them literally.
    subs = [
        ("tHa[Nt]", "<4>"),
        ("aND|caN|Ha[DS]|WaS", "<3>"),
        ("a[NSt]|BY", "<2>"),
        ("<[^>]*>", "|"),
        ("\\|[^|][^|]*\\|", "-"),
    ]
    transformed = seq
    for pat, repl in subs:
        transformed = re.sub(pat, repl, transformed)

    elapsed = (time.perf_counter_ns() - start) / 1.0e9
    print("")
    print(initial_len)
    print(code_len)
    print(len(transformed))
    print("regex-redux(N=" + str(n) + "): elapsed=" + f"{elapsed:.4f}" + " s")


if __name__ == "__main__":
    main()
