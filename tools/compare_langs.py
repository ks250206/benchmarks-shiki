#!/usr/bin/env python3
"""Run each benchmark in Shiki and in the Go / Python reference implementations,
check that every implementation prints the same results, and print a timing table.

    python3 tools/compare_langs.py                         # every implementation found
    python3 tools/compare_langs.py --impl go,python --check # CI: outputs only, exit 1 on mismatch
    python3 tools/compare_langs.py --filter clbg --repeat 3 # best of 3 runs
    SHIKI=/path/to/shiki python3 tools/compare_langs.py --impl shiki-native,go,pypy

Implementations: shiki-interp (`shiki run`), shiki-native (`shiki build --target native`),
go (`go build`), python (CPython, `$PYTHON` or python3), pypy (`$PYPY` or pypy3).

Output check: stdout is normalised (timings, the `max_fd_err` of ADBench and the
implementation name in headers are masked) and compared with
`tools/expected/<benchmark>.txt`, which was produced by Shiki. `--update-expected`
rewrites those files from the first implementation given with `--impl`. Where no
expected file applies (e.g. 1BRC with `--onebrc-rows` other than 100000), every
implementation is compared with the first one instead.

Times are wall-clock seconds of the whole process (start-up included); SciMark
reports its composite MFLOPS instead (higher is better).
"""

from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_DIR = ROOT / "tools" / "expected"
OUT_DIR = ROOT / "target" / "compare"
ONEBRC_ROWS = 100_000  # tools/expected/1brc_onebrc.txt was produced with this many rows


def onebrc_data(rows: int) -> str:
    """Data file relative to 1brc/ (inside the file root of 1brc/policy.json)."""
    return f"target/measurements-{rows}.txt"


@dataclass
class Bench:
    name: str  # also the expected-output file stem, with "/" -> "_"
    suite: str  # directory, used as the working directory
    shiki: str  # Shiki entry file in the suite directory
    go: str  # Go package path relative to the repo root
    python: str  # Python script relative to the repo root
    node: str  # Node.js ESM script relative to the repo root
    moonbit: str  # MoonBit package path relative to the repo root
    metric: str = "time"  # "time" or "scimark_mflops"
    args: list[str] = field(default_factory=list)
    policy: str | None = None

    @property
    def slug(self) -> str:
        return self.name.replace("/", "_")


BENCHMARKS = [
    Bench("wasm/wasm_micro", "wasm", "wasm_micro.shiki", "./wasm/go/wasm_micro",
          "wasm/python/wasm_micro.py", "wasm/node/wasm_micro.mjs", "wasm/moonbit/wasm_micro"),
    Bench("scimark/scimark", "scimark", "scimark.shiki", "./scimark/go/scimark",
          "scimark/python/scimark.py", "scimark/node/scimark.mjs", "scimark/moonbit/scimark",
          metric="scimark_mflops"),
    Bench("scimark/julia_micro", "scimark", "julia_micro.shiki", "./scimark/go/julia_micro",
          "scimark/python/julia_micro.py", "scimark/node/julia_micro.mjs", "scimark/moonbit/julia_micro"),
    Bench("adbench/adbench", "adbench", "adbench.shiki", "./adbench/go/adbench",
          "adbench/python/adbench.py", "adbench/node/adbench.mjs", "adbench/moonbit/adbench"),
    Bench("clbg/pidigits", "clbg", "pidigits.shiki", "./clbg/go/pidigits",
          "clbg/python/pidigits.py", "clbg/node/pidigits.mjs", "clbg/moonbit/pidigits"),
    Bench("clbg/fasta", "clbg", "fasta.shiki", "./clbg/go/fasta",
          "clbg/python/fasta.py", "clbg/node/fasta.mjs", "clbg/moonbit/fasta"),
    Bench("clbg/reverse_complement", "clbg", "reverse_complement.shiki", "./clbg/go/reverse_complement",
          "clbg/python/reverse_complement.py", "clbg/node/reverse_complement.mjs",
          "clbg/moonbit/reverse_complement"),
    Bench("clbg/k_nucleotide", "clbg", "k_nucleotide.shiki", "./clbg/go/k_nucleotide",
          "clbg/python/k_nucleotide.py", "clbg/node/k_nucleotide.mjs", "clbg/moonbit/k_nucleotide"),
    Bench("clbg/regex_redux", "clbg", "regex_redux.shiki", "./clbg/go/regex_redux",
          "clbg/python/regex_redux.py", "clbg/node/regex_redux.mjs", "clbg/moonbit/regex_redux"),
    Bench("db-benchmark/db_benchmark", "db-benchmark", "db_benchmark.shiki", "./db-benchmark/go/db_benchmark",
          "db-benchmark/python/db_benchmark.py", "db-benchmark/node/db_benchmark.mjs",
          "db-benchmark/moonbit/db_benchmark"),
    Bench("1brc/onebrc", "1brc", "onebrc.shiki", "./1brc/go/onebrc",
          "1brc/python/onebrc.py", "1brc/node/onebrc.mjs", "1brc/moonbit/onebrc",
          args=[onebrc_data(ONEBRC_ROWS), "--full"], policy="policy.json"),
]

ALL_IMPLS = [
    "shiki-interp",
    "shiki-native",
    "go",
    "moonbit-native",
    "moonbit-wasm-gc",
    "moonbit-wasm",
    "node",
    "python",
    "pypy",
]
IMPL_LABEL = {
    "shiki-interp": "Shiki interp",
    "shiki-native": "Shiki native",
    "go": "Go",
    "moonbit-native": "MoonBit native",
    "moonbit-wasm-gc": "MoonBit wasm-gc",
    "moonbit-wasm": "MoonBit wasm",
    "node": "Node.js",
    "python": "CPython",
    "pypy": "PyPy",
}

# Normalisation: mask everything that legitimately differs between runs or implementations.
TIME_RE = re.compile(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?(?=\s?(?:ms|s|MFLOPS|rows/s)\b)")
RATIO_RE = re.compile(r"\(\d+(?:\.\d+)?x\)")
FD_ERR_RE = re.compile(r"max_fd_err=[^,\s]+")
IMPL_RE = re.compile(r"\((?:Shiki|Go|Python|Node\.js|MoonBit)\b[^,)]*")
SCIMARK_RE = re.compile(r"Composite Score:\s+([0-9.]+)\s+MFLOPS")


def normalise(text: str) -> str:
    out = []
    for line in text.splitlines():
        line = TIME_RE.sub("#", line)
        line = RATIO_RE.sub("(#x)", line)
        line = FD_ERR_RE.sub("max_fd_err=#", line)
        line = IMPL_RE.sub("(IMPL", line)
        out.append(line.rstrip())
    return "\n".join(out).rstrip("\n") + "\n"


@dataclass
class Result:
    seconds: float | None = None
    metric: str = "ERR"
    output_ok: bool | None = None  # None = no expected file
    diff: str = ""


def run(cmd: list[str], cwd: Path, timeout: float) -> tuple[float, int, str, str]:
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        return timeout, -1, "", f"timed out after {timeout:.0f} s"
    return time.perf_counter() - t0, proc.returncode, proc.stdout, proc.stderr


def available_impls(env: dict[str, str]) -> list[str]:
    found = []
    if shutil.which(env["SHIKI"]):
        found += ["shiki-interp", "shiki-native"]
    if shutil.which("go"):
        found.append("go")
    if shutil.which(env["MOON"]):
        found.append("moonbit-native")
        if shutil.which(env["MOONRUN"]):
            found += ["moonbit-wasm-gc", "moonbit-wasm"]
    if shutil.which(env["NODE"]):
        found.append("node")
    if shutil.which(env["PYTHON"]):
        found.append("python")
    if shutil.which(env["PYPY"]):
        found.append("pypy")
    return found


_MOON_BUILT_TARGETS: set[str] = set()


def _ensure_moon_target(target: str, env: dict[str, str]) -> str:
    if target in _MOON_BUILT_TARGETS:
        return ""
    _, rc, _, err = run([env["MOON"], "build", "--target", target, "--release"], ROOT, 1800)
    if rc != 0:
        return err
    _MOON_BUILT_TARGETS.add(target)
    return ""


def build(impl: str, b: Bench, env: dict[str, str]) -> tuple[list[str] | None, str]:
    """Return (command to run, error message)."""
    suite_dir = ROOT / b.suite
    if impl == "shiki-interp":
        cmd = [env["SHIKI"], "run", b.shiki]
        if b.policy:
            cmd += ["--policy", b.policy]
        if b.args:
            cmd += ["--"] + b.args
        return cmd, ""
    if impl == "shiki-native":
        out = OUT_DIR / f"{b.slug}_shiki"
        _, rc, _, err = run([env["SHIKI"], "build", b.shiki, "--target", "native", "-o", str(out)], suite_dir, 1800)
        if rc != 0:
            return None, err
        cmd = [str(out)]
        if b.policy:
            cmd += ["--policy", b.policy, "--"] + b.args
        elif b.args:
            cmd += b.args
        return cmd, ""
    if impl == "go":
        out = OUT_DIR / f"{b.slug}_go"
        _, rc, _, err = run(["go", "build", "-o", str(out), b.go], ROOT, 1800)
        if rc != 0:
            return None, err
        return [str(out)] + b.args, ""
    if impl == "moonbit-native":
        err = _ensure_moon_target("native", env)
        if err:
            return None, err
        stem = Path(b.moonbit).name
        out = ROOT / "_build" / "native" / "release" / "build" / b.moonbit / f"{stem}.exe"
        return [str(out)] + b.args, ""
    if impl in ("moonbit-wasm-gc", "moonbit-wasm"):
        target = "wasm-gc" if impl == "moonbit-wasm-gc" else "wasm"
        err = _ensure_moon_target(target, env)
        if err:
            return None, err
        stem = Path(b.moonbit).name
        out = ROOT / "_build" / target / "release" / "build" / b.moonbit / f"{stem}.wasm"
        return [env["MOONRUN"], str(out)] + b.args, ""
    if impl == "node":
        return [env["NODE"], str(ROOT / b.node)] + b.args, ""
    if impl == "python":
        return [env["PYTHON"], str(ROOT / b.python)] + b.args, ""
    if impl == "pypy":
        return [env["PYPY"], str(ROOT / b.python)] + b.args, ""
    raise ValueError(impl)


def ensure_onebrc_data(env: dict[str, str], rows: int) -> None:
    data = ROOT / "1brc" / onebrc_data(rows)
    if data.exists():
        return
    data.parent.mkdir(parents=True, exist_ok=True)
    print(f"generating {data.relative_to(ROOT)} ({rows} rows)", file=sys.stderr)
    subprocess.run([env["PYTHON"], "generate.py", str(rows), str(data)], cwd=ROOT / "1brc", check=True,
                   stdout=subprocess.DEVNULL)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--impl", help="comma-separated: " + ",".join(ALL_IMPLS) + " (default: all found)")
    ap.add_argument("--filter", default="", help="only benchmarks whose name contains this")
    ap.add_argument("--repeat", type=int, default=1, help="runs per implementation; the best is reported")
    ap.add_argument("--timeout", type=float, default=900, help="seconds per run (default 900)")
    ap.add_argument("--check", action="store_true", help="exit 1 if any output differs from tools/expected")
    ap.add_argument("--update-expected", action="store_true",
                    help="write tools/expected/*.txt from the first implementation")
    ap.add_argument("--onebrc-rows", type=int, default=ONEBRC_ROWS,
                    help=f"1BRC input size (default {ONEBRC_ROWS}; other sizes are checked across implementations)")
    args = ap.parse_args()

    env = {
        "SHIKI": os.environ.get("SHIKI", "shiki"),
        "NODE": os.environ.get("NODE", "node"),
        "MOON": os.environ.get("MOON", "moon"),
        "MOONRUN": os.environ.get("MOONRUN", "moonrun"),
        "PYTHON": os.environ.get("PYTHON", "python3"),
        "PYPY": os.environ.get("PYPY", "pypy3"),
    }
    if args.impl:
        impls = [i.strip() for i in args.impl.split(",") if i.strip()]
        unknown = [i for i in impls if i not in ALL_IMPLS]
        if unknown:
            ap.error(f"unknown implementation(s): {', '.join(unknown)}")
    else:
        impls = available_impls(env)
        if not impls:
            ap.error("no implementation found (set SHIKI, install go / python3 / pypy3)")

    benches = [b for b in BENCHMARKS if args.filter.lower() in b.name.lower()]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if any(b.suite == "1brc" for b in benches):
        if args.onebrc_rows != ONEBRC_ROWS and args.update_expected:
            ap.error("--update-expected needs the default --onebrc-rows")
        for b in benches:
            if b.suite == "1brc":
                b.args = [onebrc_data(args.onebrc_rows), "--full"]
        ensure_onebrc_data(env, args.onebrc_rows)

    table: dict[str, dict[str, Result]] = {}
    failures = 0
    for b in benches:
        table[b.name] = {}
        expected_path = EXPECTED_DIR / f"{b.slug}.txt"
        use_expected = not (b.suite == "1brc" and args.onebrc_rows != ONEBRC_ROWS)
        first_output: str | None = None  # reference when no expected file applies
        for idx, impl in enumerate(impls):
            res = Result()
            table[b.name][impl] = res
            print(f"[{b.name}] {impl} ...", file=sys.stderr, flush=True)
            cmd, err = build(impl, b, env)
            if cmd is None:
                res.diff = f"build failed:\n{err}"
                failures += 1
                continue
            best = None
            stdout = ""
            for _ in range(max(1, args.repeat)):
                dt, rc, out, err = run(cmd, ROOT / b.suite, args.timeout)
                if rc != 0:
                    res.diff = f"exit {rc}:\n{err}"
                    best = None
                    break
                stdout = out
                if b.metric == "scimark_mflops":
                    m = SCIMARK_RE.search(out)
                    score = float(m.group(1)) if m else None
                    if score is not None and (best is None or score > best):
                        best = score
                elif best is None or dt < best:
                    best = dt
            if best is None:
                failures += 1
                continue
            res.seconds = best
            res.metric = f"{best:.2f} MFLOPS" if b.metric == "scimark_mflops" else f"{best:.3f}s"

            got = normalise(stdout)
            if args.update_expected and idx == 0:
                EXPECTED_DIR.mkdir(parents=True, exist_ok=True)
                expected_path.write_text(got)
            if use_expected and expected_path.exists():
                want, want_name = expected_path.read_text(), f"expected/{expected_path.name}"
            elif first_output is not None:
                want, want_name = first_output, f"{impls[0]} output"
            else:
                want = None
                first_output = got
                res.output_ok = True  # this implementation is the reference for the others
            if want is not None:
                res.output_ok = got == want
                if not res.output_ok:
                    failures += 1
                    res.diff = "".join(difflib.unified_diff(
                        want.splitlines(True), got.splitlines(True), want_name, f"{impl} output"))

    header = "| Benchmark | " + " | ".join(IMPL_LABEL[i] for i in impls) + " |"
    print(header)
    print("| :--- |" + " ---: |" * len(impls))
    for name, row in table.items():
        cells = []
        for impl in impls:
            r = row[impl]
            mark = {True: "", False: " ✗", None: " ?"}[r.output_ok]
            cells.append(r.metric + mark)
        print(f"| {name} | " + " | ".join(cells) + " |")
    print()
    print("Times are whole-process wall clock (lower is better); SciMark is composite MFLOPS (higher is better).")
    print("✗ = output differs from tools/expected (or from the first implementation); "
          "? = nothing to compare with; ERR = failed (details below).")

    problems = [(n, i, r) for n, row in table.items() for i, r in row.items() if r.diff]
    for name, impl, r in problems:
        print(f"\n--- {name} [{impl}] ---\n{r.diff}", file=sys.stderr)
    if args.check and failures:
        print(f"\n{failures} problem(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
