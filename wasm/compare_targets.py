#!/usr/bin/env python3
"""Compare Shiki benchmark execution across Interpreter, Native AOT, and Wasm (WASI)."""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHIKI = os.environ.get("SHIKI", "shiki")
WASMTIME = shutil.which("wasmtime")
OUT_DIR = Path(__file__).resolve().parent / "target"

BENCHMARKS = [
    ("wasm/wasm_micro", ROOT / "wasm" / "wasm_micro.shiki"),
    ("scimark/scimark", ROOT / "scimark" / "scimark.shiki"),
    ("scimark/julia_micro", ROOT / "scimark" / "julia_micro.shiki"),
    ("adbench/adbench", ROOT / "adbench" / "adbench.shiki"),
    ("clbg/pidigits", ROOT / "clbg" / "pidigits.shiki"),
    ("clbg/fasta", ROOT / "clbg" / "fasta.shiki"),
    ("clbg/reverse_complement", ROOT / "clbg" / "reverse_complement.shiki"),
    ("clbg/k_nucleotide", ROOT / "clbg" / "k_nucleotide.shiki"),
    ("clbg/regex_redux", ROOT / "clbg" / "regex_redux.shiki"),
    ("db-benchmark", ROOT / "db-benchmark" / "db_benchmark.shiki"),
]


def timed(cmd: list[str], cwd: Path) -> tuple[float, int]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    dt = time.perf_counter() - t0
    if proc.returncode != 0:
        sys.stderr.write(f"FAILED ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr}\n")
    return dt, proc.returncode


def fmt_time(dt: float | None) -> str:
    return f"{dt:.3f}s" if dt is not None else "ERR"


def main() -> None:
    filt = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    for name, src in BENCHMARKS:
        if filt and filt not in name.lower():
            continue
        slug = name.replace("/", "_")
        native_bin = OUT_DIR / f"{slug}_native"
        wasm_bin = OUT_DIR / f"{slug}.wasm"

        # 1. Interpreter
        interp_t, rc = timed([SHIKI, "run", str(src)], src.parent)
        interp_val = interp_t if rc == 0 else None

        # 2. Native AOT (build, then measure execution)
        _, b_rc = timed([SHIKI, "build", str(src), "--target", "native", "-o", str(native_bin)], src.parent)
        native_val = None
        if b_rc == 0:
            nt, n_rc = timed([str(native_bin)], src.parent)
            if n_rc == 0:
                native_val = nt

        # 3. Wasm (build .wasm, then run with wasmtime if available, else `shiki run --target wasm`)
        _, w_brc = timed([SHIKI, "build", str(src), "--target", "wasm", "-o", str(wasm_bin)], src.parent)
        wasm_val = None
        wasm_kb = "-"
        if w_brc == 0 and wasm_bin.exists():
            wasm_kb = f"{wasm_bin.stat().st_size / 1024:.0f} KiB"
            if WASMTIME:
                wt, w_rc = timed([WASMTIME, str(wasm_bin)], src.parent)
            else:
                wt, w_rc = timed([SHIKI, "run", str(src), "--target", "wasm"], src.parent)
            if w_rc == 0:
                wasm_val = wt

        rows.append((name, interp_val, native_val, wasm_val, wasm_kb))

    runner = "Wasm (wasmtime)" if WASMTIME else "Wasm (shiki run)"
    print(f"| Benchmark | Interpreter | Native AOT | {runner} | Wasm Size |")
    print("| :--- | ---: | ---: | ---: | ---: |")
    for name, it, nt, wt, sz in rows:
        print(f"| {name} | {fmt_time(it)} | {fmt_time(nt)} | {fmt_time(wt)} | {sz} |")


if __name__ == "__main__":
    main()
