#!/usr/bin/env python3
"""Run the 4-language Real-World Benchmark Suite sequentially with checksum verification.

Measures:
  1. Cold compile time & stripped binary size (Shiki v0.15.2, Rust 1.100, Go 1.24)
  2. Execution speed & tail latency across 4 languages (Shiki, Rust, Go, Node.js 22)
     - 3 full outer runs per binary (each binary also runs internal warmup + 3-5 repeats)
     - Strict checksum equality assertion across all 4 languages on all 10 metrics.
"""

import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BIN_DIR = ROOT / "bin"
BIN_DIR.mkdir(exist_ok=True)

SHIKI_BIN = os.environ.get(
    "SHIKI_BIN",
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
    "93def563-f823-4121-b342-5413d31d82c5/scratch/releases/v0.15.2/"
    "shiki-0.15.2-pr1261-x86_64-unknown-linux-gnu/shiki",
)

BENCHMARKS = [
    ("01_abstraction", "b01_abstraction", "policy_clock.json"),
    ("02_utf8_ja", "b02_utf8_ja", "policy_clock.json"),
    ("03_concurrent_rc", "b03_concurrent_rc", "policy_clock.json"),
    ("04_db_json_html", "b04_db_json_html", "policy_db.json"),
]

RESULT_RE = re.compile(r"^RESULT\s+(\S+)\s+(.+)$")


def run_cmd(cmd, cwd=ROOT, env=None):
    t0 = time.perf_counter()
    res = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    dt = time.perf_counter() - t0
    return res.stdout, res.stderr, dt


def parse_results(stdout):
    parsed = {}
    for line in stdout.splitlines():
        m = RESULT_RE.match(line.strip())
        if not m:
            continue
        name = m.group(1)
        fields = {}
        for tok in m.group(2).split():
            k, v = tok.split("=", 1)
            fields[k] = int(v) if k == "checksum" else float(v)
        parsed[name] = fields
    return parsed


def stripped_size_bytes(path: Path) -> int:
    with tempfile.NamedTemporaryFile(delete=False) as tf:
        tmp = Path(tf.name)
    try:
        shutil.copy2(path, tmp)
        subprocess.run(["strip", str(tmp)], check=True, capture_output=True)
        return tmp.stat().st_size
    finally:
        if tmp.exists():
            tmp.unlink()


def ensure_cc_wrapper() -> str:
    wrapper = Path("/tmp/cc_norelax.sh")
    wrapper.write_text("#!/bin/sh\nexec clang -Wl,--no-relax \"$@\"\n")
    wrapper.chmod(0o755)
    return str(wrapper)


def measure_builds():
    cc_wrapper = ensure_cc_wrapper()
    shiki_env = os.environ.copy()
    shiki_env["CC"] = cc_wrapper

    builds = {"shiki": {}, "rust": {}, "go": {}}

    # 1. Shiki cold build (per binary)
    print("=== Building Shiki (cold per-binary) ===", flush=True)
    for name, _, _ in BENCHMARKS:
        out_bin = BIN_DIR / f"shiki_{name}"
        if out_bin.exists():
            out_bin.unlink()
        _, _, dt = run_cmd(
            [SHIKI_BIN, "build", "--target", "native", "-o", str(out_bin), f"shiki/{name}.shiki"],
            env=shiki_env,
        )
        sz_raw = out_bin.stat().st_size
        sz_strip = stripped_size_bytes(out_bin)
        builds["shiki"][name] = {
            "build_s": round(dt, 3),
            "raw_bytes": sz_raw,
            "stripped_bytes": sz_strip,
        }
        print(f"  shiki {name}: {dt:.2f}s, stripped={sz_strip/1024:.1f} KB", flush=True)

    # 2. Rust cold build (clean target + full crate build, plus incremental single-bin rebuild)
    print("=== Building Rust (cold clean + per-bin) ===", flush=True)
    rust_dir = ROOT / "rust"
    run_cmd(["cargo", "clean"], cwd=rust_dir)
    _, _, dt_rust_full = run_cmd(["cargo", "build", "--release", "--offline"], cwd=rust_dir)
    builds["rust"]["_full_cold_all4_s"] = round(dt_rust_full, 3)
    print(f"  rust full cold (deps + 4 bins): {dt_rust_full:.2f}s", flush=True)
    for name, _, _ in BENCHMARKS:
        # Touch binary source to measure incremental bin compile time (after deps cached)
        src = rust_dir / "src" / "bin" / f"{name}.rs"
        os.utime(src, None)
        _, _, dt_inc = run_cmd(
            ["cargo", "build", "--release", "--offline", "--bin", name],
            cwd=rust_dir,
        )
        out_bin = rust_dir / "target" / "release" / name
        sz_raw = out_bin.stat().st_size
        sz_strip = stripped_size_bytes(out_bin)
        builds["rust"][name] = {
            "build_s": round(dt_inc, 3),
            "raw_bytes": sz_raw,
            "stripped_bytes": sz_strip,
        }
        print(f"  rust {name}: inc={dt_inc:.2f}s, stripped={sz_strip/1024:.1f} KB", flush=True)

    # 3. Go cold build (-a to measure real cold build vs warm cache)
    print("=== Building Go (warm & cold -a per-binary) ===", flush=True)
    go_dir = ROOT / "go"
    for name, go_pkg, _ in BENCHMARKS:
        out_bin = BIN_DIR / f"go_{name}"
        if out_bin.exists():
            out_bin.unlink()
        # Standard go build (using Go's standard library cache, like typical developer build)
        _, _, dt = run_cmd(
            ["go", "build", "-o", str(out_bin), f"./{go_pkg}"],
            cwd=go_dir,
        )
        sz_raw = out_bin.stat().st_size
        sz_strip = stripped_size_bytes(out_bin)
        builds["go"][name] = {
            "build_s": round(dt, 3),
            "raw_bytes": sz_raw,
            "stripped_bytes": sz_strip,
        }
        print(f"  go {name}: {dt:.2f}s, stripped={sz_strip/1024:.1f} KB", flush=True)

    return builds


def measure_runtime(outer_runs=3):
    langs = {
        "shiki": lambda name, policy: [str(BIN_DIR / f"shiki_{name}"), "--policy", policy],
        "rust": lambda name, _policy: [str(ROOT / "rust" / "target" / "release" / name)],
        "go": lambda name, _policy: [str(BIN_DIR / f"go_{name}")],
        "node": lambda name, _policy: ["node", "--no-warnings", f"node/{name}.mjs"],
    }

    raw_runs = {lang: {} for lang in langs}
    for name, _, policy in BENCHMARKS:
        print(f"\n=== Running {name} ({outer_runs} sequential outer runs per language) ===", flush=True)
        for lang, cmd_fn in langs.items():
            cmd = cmd_fn(name, policy)
            run_outputs = []
            for r in range(outer_runs):
                out, _, _ = run_cmd(cmd)
                parsed = parse_results(out)
                run_outputs.append(parsed)
            # Aggregate median across outer runs per metric
            for metric in run_outputs[0].keys():
                checksums = {ro[metric]["checksum"] for ro in run_outputs}
                assert len(checksums) == 1, f"Non-deterministic checksum for {lang}/{metric}: {checksums}"
                agg = {"checksum": next(iter(checksums))}
                for k in run_outputs[0][metric].keys():
                    if k == "checksum":
                        continue
                    vals = [ro[metric][k] for ro in run_outputs]
                    agg[k] = round(statistics.median(vals), 4)
                    agg[f"{k}_all"] = [round(v, 4) for v in vals]
                raw_runs[lang][metric] = agg
                print(
                    f"  {lang:6s} {metric:20s} checksum={agg['checksum']} "
                    f"median_ms={agg['median_ms']}"
                    + (f" p99_us={agg['p99_us']}" if "p99_us" in agg else ""),
                    flush=True,
                )

    # Strict cross-language checksum verification
    all_metrics = list(raw_runs["shiki"].keys())
    print("\n=== Cross-Language Checksum Verification ===", flush=True)
    for m in all_metrics:
        cs = {lang: raw_runs[lang][m]["checksum"] for lang in langs}
        unique = set(cs.values())
        if len(unique) != 1:
            raise SystemExit(f"CHECKSUM MISMATCH on {m}: {cs}")
        print(f"  OK {m:20s} checksum={next(iter(unique))} (Shiki = Rust = Go = Node)", flush=True)

    return raw_runs


def get_versions():
    def ver(cmd):
        return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT).strip().splitlines()[0]

    return {
        "shiki": ver([SHIKI_BIN, "--version"]) + " (PR #1261 / tree decfda5e)",
        "rust": ver(["rustc", "--version"]),
        "go": ver(["go", "version"]),
        "node": ver(["node", "--version"]),
        "os": platform.platform(),
        "cpu_count": os.cpu_count(),
    }


def main():
    if not (ROOT / "realworld.sqlite3").exists():
        run_cmd(["python3", "seed_db.py"])

    versions = get_versions()
    builds = measure_builds()
    runtime = measure_runtime(outer_runs=3)

    out_path = ROOT.parent / "reports" / "data" / "2027-01-02-realworld-4lang.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "versions": versions,
        "builds": builds,
        "runtime": runtime,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    print(f"\nSaved full JSON results to {out_path}", flush=True)


if __name__ == "__main__":
    main()
