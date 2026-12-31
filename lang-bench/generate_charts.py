#!/usr/bin/env python3
"""
Generate publication-quality Matplotlib charts from out/results.json,
matching the style of benchmarks-shiki reports (log-log scaling, empirical
complexity alpha heatmap, native vs WASM speed bars, binary & WASM sizes).
"""
import json
import math
import os
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "out" / "results.json").read_text())
FIG_DIR = ROOT / "reports" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 150,
    "font.size": 9.5,
    "axes.titlesize": 11,
    "axes.labelsize": 9.5,
    "legend.fontsize": 8,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

LANG_META = {
    "asm":        ("Asm (x86-64/WAT)", "#1f2937"),
    "cpp":        ("C++ (Clang 18)",   "#2563eb"),
    "rust":       ("Rust (1.100)",     "#ea580c"),
    "blood":      ("Blood (0.0.24)",   "#dc2626"),
    "shiki":      ("Shiki (0.14.2)",   "#4f46e5"),
    "shiki-gc":   ("Shiki (WasmGC)",   "#818cf8"),
    "zig":        ("Zig (0.17.1)",     "#f59e0b"),
    "odin":       ("Odin (2026-12)",   "#0284c7"),
    "v":          ("V (0.5.3)",        "#0891b2"),
    "go":         ("Go (1.24.3)",      "#06b6d4"),
    "moonbit":    ("MoonBit",          "#9333ea"),
    "moonbit-gc": ("MoonBit (GC)",     "#c026d3"),
    "ocaml":      ("OCaml (5.4.0)",    "#d97706"),
    "oxcaml":     ("OxCaml (5.4+ox)",  "#16a34a"),
    "nodejs":     ("Node.js (V8 22)",  "#65a30d"),
}

NATIVE_ORDER = ["asm", "cpp", "rust", "blood", "shiki", "zig", "odin", "v", "go", "moonbit", "ocaml", "oxcaml", "nodejs"]
WASM_ORDER   = ["asm", "cpp", "rust", "blood", "shiki", "shiki-gc", "zig", "odin", "v", "go", "moonbit", "moonbit-gc", "ocaml"]

BENCH_TITLES = {
    "sieve":     "Sieve of Eratosthenes\nO(N log log N)",
    "matmul":    "Dense f64 MatMul (i-k-j)\nO(N^3)",
    "quicksort": "Median-of-3 Quicksort\nO(N log N)",
    "nqueens":   "Bitmask N-Queens\nExponential",
    "chacha20":  "ChaCha20 Stream\nO(N)",
}

def fit_power_law(xs, ys):
    """Log-log OLS regression: log(T) = a + alpha * log(N). Returns (alpha, r2)."""
    lx = np.log(np.array(xs, dtype=float))
    ly = np.log(np.array(ys, dtype=float))
    if len(lx) < 2 or np.any(np.isnan(ly)) or np.any(np.isinf(ly)):
        return (float("nan"), float("nan"))
    slope, intercept = np.polyfit(lx, ly, 1)
    pred = slope * lx + intercept
    ss_res = np.sum((ly - pred) ** 2)
    ss_tot = np.sum((ly - np.mean(ly)) ** 2)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 1.0
    return (float(slope), float(r2))

def geo_mean(vals):
    vals = [v for v in vals if v is not None and v > 0]
    if not vals:
        return None
    return math.exp(sum(math.log(v) for v in vals) / len(vals))

# ------------------------------------------------------------------
# Figure 1: Overall Relative Performance (Native vs WASM, Max Scale)
# ------------------------------------------------------------------
def make_fig1_overview():
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.8))
    benches = DATA["benchmarks"]

    # Panel A: Geometric mean slowdown vs C++ Native
    ax = axes[0]
    langs = [l for l in ["asm", "cpp", "rust", "blood", "shiki", "shiki-gc", "zig", "odin", "v", "go", "moonbit", "moonbit-gc", "ocaml", "oxcaml", "nodejs"]
             if l in DATA["native"] or l in DATA["wasm"]]
    nat_vals, wasm_vals = [], []
    for l in langs:
        nr, wr = [], []
        for b in benches:
            max_n = str(b["scales"][-1]["n"])
            base = DATA["native"]["cpp"][b["name"]][max_n]["median_ns"]
            nv = DATA["native"].get(l, {}).get(b["name"], {}).get(max_n, {}).get("median_ns")
            wv = DATA["wasm"].get(l, {}).get(b["name"], {}).get(max_n, {}).get("median_ns")
            if nv: nr.append(nv / base)
            if wv: wr.append(wv / base)
        nat_vals.append(geo_mean(nr))
        wasm_vals.append(geo_mean(wr))

    y = np.arange(len(langs))
    h = 0.38
    for i, l in enumerate(langs):
        if nat_vals[i] is not None:
            bar = ax.barh(y[i] - h/2, nat_vals[i], height=h, color="#2563eb", alpha=0.9, label="Native" if i == 0 else "")
            ax.text(nat_vals[i] * 1.05, y[i] - h/2, f"{nat_vals[i]:.2f}x", va="center", fontsize=7.5, color="#1e3a8a")
        if wasm_vals[i] is not None:
            bar = ax.barh(y[i] + h/2, wasm_vals[i], height=h, color="#ea580c", alpha=0.85, label="WASM" if i == 0 else "")
            ax.text(wasm_vals[i] * 1.05, y[i] + h/2, f"{wasm_vals[i]:.2f}x", va="center", fontsize=7.5, color="#9a3412")

    ax.set_xscale("log")
    ax.set_yticks(y)
    ax.set_yticklabels([LANG_META[l][0] for l in langs])
    ax.invert_yaxis()
    ax.axvline(1.0, color="#64748b", linestyle="--", linewidth=1)
    ax.set_xlabel("Geometric Mean Execution Time vs C++ Native (lower = faster, log scale)")
    ax.set_title("A. Overall Score (5-Benchmark GeoMean at Max Scale)")
    ax.legend(loc="lower right")
    ax.set_xlim(0.5, max([v for v in nat_vals + wasm_vals if v] or [10]) * 2.5)

    # Panel B: Per-benchmark heatmap of Native slowdown vs C++ Native
    ax2 = axes[1]
    nat_langs = [l for l in NATIVE_ORDER if l in DATA["native"]]
    bnames = [b["name"] for b in benches]
    mat = np.zeros((len(nat_langs), len(bnames)))
    for i, l in enumerate(nat_langs):
        for j, b in enumerate(benches):
            max_n = str(b["scales"][-1]["n"])
            base = DATA["native"]["cpp"][b["name"]][max_n]["median_ns"]
            val = DATA["native"][l][b["name"]][max_n]["median_ns"]
            mat[i, j] = val / base

    im = ax2.imshow(np.log2(np.clip(mat, 0.5, 32.0)), cmap="RdYlGn_r", aspect="auto", vmin=-0.5, vmax=4.5)
    ax2.set_xticks(range(len(bnames)))
    ax2.set_xticklabels(bnames, rotation=20, ha="right")
    ax2.set_yticks(range(len(nat_langs)))
    ax2.set_yticklabels([LANG_META[l][0] for l in nat_langs])
    ax2.set_title("B. Native Speed Ratio by Workload (vs C++ Native = 1.00x)")
    for i in range(len(nat_langs)):
        for j in range(len(bnames)):
            v = mat[i, j]
            txt_color = "white" if v > 8.0 else "#111827"
            ax2.text(j, i, f"{v:.2f}x", ha="center", va="center", fontsize=8, fontweight="bold" if v <= 1.15 else "normal", color=txt_color)

    fig.suptitle("13-Language Native & WebAssembly Performance Overview", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(FIG_DIR / "01_overview_speed.png")
    plt.close(fig)

# ------------------------------------------------------------------
# Figure 2: Per-Workload Native vs WASM Comparison (5 subplots)
# ------------------------------------------------------------------
def make_fig2_per_workload():
    benches = DATA["benchmarks"]
    fig, axes = plt.subplots(2, 3, figsize=(15, 9.6))
    axes_flat = axes.flatten()

    for idx, b in enumerate(benches):
        ax = axes_flat[idx]
        max_n = str(b["scales"][-1]["n"])
        langs = [l for l in ["asm", "cpp", "rust", "blood", "shiki", "shiki-gc", "zig", "odin", "v", "go", "moonbit", "moonbit-gc", "ocaml", "oxcaml", "nodejs"]
                 if (l in DATA["native"] and max_n in DATA["native"][l].get(b["name"], {})) or
                    (l in DATA["wasm"] and max_n in DATA["wasm"][l].get(b["name"], {}))]
        y = np.arange(len(langs))
        h = 0.38
        max_ms = 0
        for i, l in enumerate(langs):
            nv = DATA["native"].get(l, {}).get(b["name"], {}).get(max_n, {}).get("median_ns")
            wv = DATA["wasm"].get(l, {}).get(b["name"], {}).get(max_n, {}).get("median_ns")
            if nv:
                ms = nv / 1e6
                max_ms = max(max_ms, ms)
                ax.barh(y[i] - h/2, ms, height=h, color="#2563eb", alpha=0.9, label="Native" if (idx == 0 and i == 0) else "")
            if wv:
                ms = wv / 1e6
                max_ms = max(max_ms, ms)
                ax.barh(y[i] + h/2, ms, height=h, color="#ea580c", alpha=0.85, label="WASM" if (idx == 0 and i == 0) else "")
        ax.set_xscale("log")
        ax.set_yticks(y)
        ax.set_yticklabels([LANG_META[l][0] for l in langs], fontsize=7.8)
        ax.invert_yaxis()
        ax.set_xlabel("Median Time (ms, log scale)")
        ax.set_title(f"{b['label']} (n={b['scales'][-1]['n']:,})")

    # 6th panel: WASM / Native overhead ratio heatmap
    ax6 = axes_flat[5]
    common = [l for l in WASM_ORDER if l in DATA["wasm"]]
    bnames = [b["name"] for b in benches]
    omat = np.zeros((len(common), len(bnames)))
    for i, l in enumerate(common):
        nat_id = "moonbit" if l == "moonbit-gc" else ("shiki" if l == "shiki-gc" else l)
        for j, b in enumerate(benches):
            max_n = str(b["scales"][-1]["n"])
            nv = DATA["native"].get(nat_id, {}).get(b["name"], {}).get(max_n, {}).get("median_ns")
            wv = DATA["wasm"].get(l, {}).get(b["name"], {}).get(max_n, {}).get("median_ns")
            omat[i, j] = (wv / nv) if (nv and wv) else float("nan")
    ax6.imshow(np.log2(np.clip(np.nan_to_num(omat, nan=1.0), 0.5, 32.0)), cmap="YlOrRd", aspect="auto", vmin=0, vmax=4.5)
    ax6.set_xticks(range(len(bnames)))
    ax6.set_xticklabels(bnames, rotation=20, ha="right", fontsize=8)
    ax6.set_yticks(range(len(common)))
    ax6.set_yticklabels([LANG_META[l][0] for l in common], fontsize=7.8)
    ax6.set_title("WASM / Native Ratio (1.0x = equal)")
    for i in range(len(common)):
        for j in range(len(bnames)):
            v = omat[i, j]
            if not math.isnan(v):
                ax6.text(j, i, f"{v:.1f}x", ha="center", va="center", fontsize=7.5, color="white" if v > 8 else "#111827")

    handles, labels = axes_flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(0.98, 0.98), ncol=2)
    fig.suptitle("Per-Workload Execution Time: Native vs WebAssembly (Max Scale)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(FIG_DIR / "02_per_workload_native_vs_wasm.png")
    plt.close(fig)

# ------------------------------------------------------------------
# Figure 3: Binary & WASM Size Comparison
# ------------------------------------------------------------------
def make_fig3_sizes():
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

    # Native sizes (raw vs stripped)
    ax = axes[0]
    nat_langs = [l for l in NATIVE_ORDER if l in DATA["sizes"]["native"] and l != "nodejs"]
    nat_langs.sort(key=lambda l: DATA["sizes"]["native"][l]["stripped_bytes"])
    y = np.arange(len(nat_langs))
    h = 0.38
    raw_kb = [DATA["sizes"]["native"][l]["raw_bytes"] / 1024 for l in nat_langs]
    stp_kb = [DATA["sizes"]["native"][l]["stripped_bytes"] / 1024 for l in nat_langs]
    ax.barh(y - h/2, raw_kb, height=h, color="#94a3b8", label="Unstripped")
    ax.barh(y + h/2, stp_kb, height=h, color="#2563eb", label="Stripped")
    for i in range(len(nat_langs)):
        ax.text(stp_kb[i] * 1.08, y[i] + h/2, f"{stp_kb[i]:.1f} KiB", va="center", fontsize=8, fontweight="bold", color="#1e3a8a")
    ax.set_xscale("log")
    ax.set_yticks(y)
    ax.set_yticklabels([LANG_META[l][0] for l in nat_langs])
    ax.invert_yaxis()
    ax.set_xlabel("Native ELF Binary Size (KiB, log scale)")
    ax.set_title("A. Native Executable Size (Unstripped vs Stripped)")
    ax.legend(loc="upper right")
    ax.set_xlim(5, max(raw_kb) * 3.5)

    # WASM sizes (raw vs gzip -9)
    ax2 = axes[1]
    wasm_langs = [l for l in WASM_ORDER if l in DATA["sizes"]["wasm"]]
    wasm_langs.sort(key=lambda l: DATA["sizes"]["wasm"][l]["raw_bytes"])
    y2 = np.arange(len(wasm_langs))
    w_raw = [DATA["sizes"]["wasm"][l]["raw_bytes"] / 1024 for l in wasm_langs]
    w_gz  = [DATA["sizes"]["wasm"][l]["gzip_bytes"] / 1024 for l in wasm_langs]
    ax2.barh(y2 - h/2, w_raw, height=h, color="#fb923c", label="Raw .wasm")
    ax2.barh(y2 + h/2, w_gz,  height=h, color="#dc2626", label="gzip -9")
    for i in range(len(wasm_langs)):
        ax2.text(w_raw[i] * 1.08, y2[i] - h/2, f"{w_raw[i]:.1f} KiB ({w_gz[i]:.1f} gz)", va="center", fontsize=8, color="#7c2d12")
    ax2.set_xscale("log")
    ax2.set_yticks(y2)
    ax2.set_yticklabels([LANG_META[l][0] for l in wasm_langs])
    ax2.invert_yaxis()
    ax2.set_xlabel("WebAssembly Module Size (KiB, log scale)")
    ax2.set_title("B. WebAssembly Size (Raw .wasm vs gzip -9)")
    ax2.legend(loc="upper right")
    ax2.set_xlim(0.5, max(w_raw) * 9.0)

    fig.suptitle("Binary & WebAssembly Footprint Comparison (All 5 Kernels Included)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(FIG_DIR / "03_binary_and_wasm_sizes.png")
    plt.close(fig)

# ------------------------------------------------------------------
# Figure 4: Multi-Scale Log-Log Scaling Curves (Native + WASM)
# ------------------------------------------------------------------
def make_fig4_scaling_loglog():
    benches = DATA["benchmarks"]
    fig, axes = plt.subplots(2, 5, figsize=(18, 7.8))

    for j, b in enumerate(benches):
        ns = [s["n"] for s in b["scales"]]
        # Row 0: Native
        ax = axes[0, j]
        for l in NATIVE_ORDER:
            if l not in DATA["native"]: continue
            ys = [DATA["native"][l][b["name"]][str(n)]["median_ns"] / 1e6 for n in ns]
            lw = 2.4 if l in ("blood", "cpp", "rust", "asm") else 1.4
            ls = "-" if l in ("asm", "cpp", "rust", "blood", "zig", "odin") else "--"
            ax.plot(ns, ys, marker="o", markersize=3.5, linewidth=lw, linestyle=ls,
                    color=LANG_META[l][1], label=LANG_META[l][0])
        if b["name"] != "nqueens":
            ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_title(f"Native: {b['name']}", fontsize=10, fontweight="bold")
        if j == 0:
            ax.set_ylabel("Median Time (ms)")

        # Row 1: WASM
        axw = axes[1, j]
        for l in WASM_ORDER:
            if l not in DATA["wasm"]: continue
            ys = [DATA["wasm"][l][b["name"]][str(n)]["median_ns"] / 1e6 for n in ns]
            lw = 2.4 if l in ("blood", "cpp", "rust", "asm", "moonbit-gc") else 1.4
            ls = "-" if l in ("asm", "cpp", "rust", "blood", "zig", "odin") else "--"
            axw.plot(ns, ys, marker="s", markersize=3.5, linewidth=lw, linestyle=ls,
                     color=LANG_META[l][1], label=LANG_META[l][0])
        if b["name"] != "nqueens":
            axw.set_xscale("log")
        axw.set_yscale("log")
        axw.set_title(f"WASM (V8): {b['name']}", fontsize=10, fontweight="bold")
        axw.set_xlabel(f"Scale ({b['unit']})")
        if j == 0:
            axw.set_ylabel("Median Time (ms)")

    handles, labels = axes[0, 0].get_legend_handles_labels()
    # Add moonbit-gc to legend
    h2, l2 = axes[1, 0].get_legend_handles_labels()
    seen = set(labels)
    for hh, ll in zip(h2, l2):
        if ll not in seen:
            handles.append(hh); labels.append(ll); seen.add(ll)
    fig.legend(handles, labels, loc="lower center", ncol=7, bbox_to_anchor=(0.5, 0.01), fontsize=8.5)
    fig.suptitle("Empirical Scaling Curves T(N) vs N (Top: Native, Bottom: WASM on V8)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0.08, 1, 0.95])
    fig.savefig(FIG_DIR / "04_scaling_loglog.png")
    plt.close(fig)

# ------------------------------------------------------------------
# Figure 5: Per-Element Cost & Empirical Exponent Alpha Heatmap
# ------------------------------------------------------------------
def make_fig5_alpha_and_pareto():
    benches = [b for b in DATA["benchmarks"] if b["name"] != "nqueens"]
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.8))

    # Panel A: Empirical scaling exponent alpha (Native)
    ax = axes[0]
    nat_langs = [l for l in NATIVE_ORDER if l in DATA["native"]]
    bnames = [b["name"] for b in benches]
    amat = np.zeros((len(nat_langs), len(bnames)))
    for i, l in enumerate(nat_langs):
        for j, b in enumerate(benches):
            ns = [s["n"] for s in b["scales"]]
            ys = [DATA["native"][l][b["name"]][str(n)]["median_ns"] for n in ns]
            alpha, _ = fit_power_law(ns, ys)
            amat[i, j] = alpha

    ax.imshow(amat, cmap="coolwarm", aspect="auto", vmin=0.7, vmax=3.3)
    ax.set_xticks(range(len(bnames)))
    ax.set_xticklabels([f"{b['name']}\n(exp: {'1.0' if b['name']=='chacha20' else '3.0' if b['name']=='matmul' else '~1.1'})" for b in benches])
    ax.set_yticks(range(len(nat_langs)))
    ax.set_yticklabels([LANG_META[l][0] for l in nat_langs])
    ax.set_title("A. Native Empirical Scaling Exponent alpha (T(N) ~ N^alpha)")
    for i in range(len(nat_langs)):
        for j in range(len(bnames)):
            ax.text(j, i, f"{amat[i, j]:.2f}", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#111827")

    # Panel B: WASM Pareto Frontier (WASM Size vs WASM GeoMean Slowdown)
    ax2 = axes[1]
    SHORT = {
        "asm": "Asm (WAT)", "cpp": "C++", "rust": "Rust", "blood": "Blood",
        "shiki": "Shiki WASI", "shiki-gc": "Shiki GC",
        "zig": "Zig", "odin": "Odin", "v": "V", "go": "Go",
        "moonbit": "MoonBit", "moonbit-gc": "MoonBit GC", "ocaml": "OCaml",
    }
    LABEL_OFFSETS = {
        "asm":        (-12, -26),
        "moonbit-gc": (-36, 26),
        "cpp":        (-8, -44),
        "odin":       (12, 34),
        "rust":       (6, -34),
        "blood":      (16, 18),
        "zig":        (18, -12),
        "moonbit":    (8, 14),
        "shiki":      (12, -14),
        "shiki-gc":   (14, 2),
        "v":          (10, -4),
        "ocaml":      (10, 12),
        "go":         (-86, 14),
    }
    for l in WASM_ORDER:
        if l not in DATA["wasm"] or l not in DATA["sizes"]["wasm"]: continue
        sz_kb = DATA["sizes"]["wasm"][l]["raw_bytes"] / 1024
        ratios = []
        for b in DATA["benchmarks"]:
            max_n = str(b["scales"][-1]["n"])
            base = DATA["native"]["cpp"][b["name"]][max_n]["median_ns"]
            wv = DATA["wasm"][l][b["name"]][max_n]["median_ns"]
            ratios.append(wv / base)
        gm = geo_mean(ratios)
        ax2.scatter(sz_kb, gm, s=110, color=LANG_META[l][1], edgecolors="#111827", linewidths=0.8, zorder=4)
        dx, dy = LABEL_OFFSETS.get(l, (8, 4))
        ax2.annotate(
            f"{SHORT[l]} ({sz_kb:.1f}K, {gm:.2f}x)",
            (sz_kb, gm),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8.0,
            fontweight="bold" if l in ("blood", "cpp", "rust", "asm", "moonbit-gc", "zig") else "normal",
            arrowprops=dict(arrowstyle="-", color="#94a3b8", lw=0.8),
        )
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlim(1.3, 3500)
    ax2.set_ylim(0.62, 13.5)
    ax2.set_xlabel("WASM Module Size (KiB, raw, log scale) — smaller is better")
    ax2.set_ylabel("WASM GeoMean Time vs C++ Native (log scale) — lower is better")
    ax2.set_title("B. WebAssembly Pareto Frontier: Size vs Speed (Bottom-Left = Best)")
    ax2.axhline(1.0, color="#64748b", linestyle=":", linewidth=1)

    fig.suptitle("Scaling Complexity Verification & WebAssembly Size-Speed Pareto Frontier", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(FIG_DIR / "05_alpha_and_wasm_pareto.png")
    plt.close(fig)

if __name__ == "__main__":
    make_fig1_overview()
    make_fig2_per_workload()
    make_fig3_sizes()
    make_fig4_scaling_loglog()
    make_fig5_alpha_and_pareto()
    print("Generated 5 figures in", FIG_DIR)
