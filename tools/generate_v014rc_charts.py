#!/usr/bin/env python3
"""Generate publication-quality charts for the 2026-12-28 Shiki v0.14.0-rc benchmark report."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = ROOT / "reports" / "figures" / "2026-12-28"
FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
    "figure.facecolor": "white",
    "axes.facecolor": "#fafafa",
})

COLORS = {
    "shiki-v010": "#93c5fd",       # light blue (v0.10.0)
    "shiki-v013": "#60a5fa",       # medium blue (v0.13.0)
    "shiki-native": "#1d4ed8",     # vivid royal blue (v0.14.0-rc)
    "shiki-interp": "#6366f1",     # indigo
    "shiki-wasi": "#f59e0b",       # amber
    "shiki-wasmgc": "#db2777",     # vivid pink
    "shiki-wasmgc-v13": "#f9a8d4", # light pink
    "techempower": "#059669",      # emerald
    "go": "#00add8",               # go cyan
    "moonbit-native": "#9333ea",   # purple
    "moonbit-wasm-gc": "#c026d3",  # fuchsia
    "moonbit-wasm": "#f43f5e",     # rose
    "node": "#65a30d",             # lime green
    "python": "#64748b",           # slate
    "pypy": "#10b981",             # emerald
}


def chart_01_v013_vs_v014rc_speedup() -> None:
    """Direct v0.13.0 -> v0.14.0-rc speedup across Native, Interpreter, WasmGC, WASI, TechEmpower."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.8, 6.2), gridspec_kw={"width_ratios": [1.1, 1.05]})

    # Left: Native AOT & Interpreter speedups (v0.14-rc vs v0.13.0)
    rows_nat = [
        ("wasm_micro", 0.308 / 0.177, 2.726 / 1.912),
        ("1brc (1M)", 2.022 / 1.424, 1.896 / 2.055),
        ("1brc (100k)", 0.207 / 0.147, 0.239 / 0.265),
        ("julia_micro", 0.466 / 0.434, 3.518 / 3.061),
        ("pidigits (10k)", 4.110 / 4.040, 5.284 / 5.098),
        ("scimark (MFLOPS)", 269.40 / 266.52, 35.36 / 26.45),
        ("regex_redux", 0.089 / 0.090, 0.153 / 0.165),
        ("k_nucleotide", 0.772 / 0.781, 2.039 / 2.154),
        ("db-bench (1M)", 2.861 / 3.036, 9.055 / 9.122),
        ("fasta", 0.127 / 0.138, 0.260 / 0.302),
        ("reverse_comp", 0.189 / 0.208, 0.323 / 0.454),
        ("adbench", 0.049 / 0.061, 0.238 / 0.188),
    ]
    names = [r[0] for r in rows_nat]
    y = np.arange(len(names))
    h = 0.36
    nat_sp = [r[1] for r in rows_nat]
    int_sp = [r[2] for r in rows_nat]

    b1 = ax1.barh(y - h / 2, nat_sp, height=h, color=COLORS["shiki-native"], label="Native AOT (v0.14-rc / v0.13)")
    b2 = ax1.barh(y + h / 2, int_sp, height=h, color=COLORS["shiki-interp"], label="Interpreter (v0.14-rc / v0.13)")
    ax1.axvline(1.0, color="#334155", linestyle="--", linewidth=1.2)
    for bar in b1:
        w = bar.get_width()
        ax1.text(w + 0.03, bar.get_y() + bar.get_height() / 2, f"{w:.2f}x", va="center", ha="left",
                 fontsize=7.8, fontweight="bold", color="#1e3a8a")
    for bar in b2:
        w = bar.get_width()
        ax1.text(w + 0.03, bar.get_y() + bar.get_height() / 2, f"{w:.2f}x", va="center", ha="left",
                 fontsize=7.4, color="#4338ca")

    ax1.set_xlim(0.55, 2.25)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names)
    ax1.invert_yaxis()
    ax1.set_xlabel("Speedup Factor vs v0.13.0 (>1.0x = faster)")
    ax1.set_title("Native AOT & Interpreter (v0.13 -> v0.14-rc)")
    ax1.legend(loc="lower right", fontsize=8.5, frameon=True, facecolor="white")

    # Right: WasmGC (steady), WASI p1 & TechEmpower highlights
    rows_w = [
        ("db-bench 1M (WasmGC steady)", 8.269 / 3.248, COLORS["shiki-wasmgc"], "2.55x (8.27s -> 3.25s)"),
        ("julia_micro (WasmGC steady)", 0.901 / 0.588, COLORS["shiki-wasmgc"], "1.53x (0.90s -> 0.59s)"),
        ("julia_micro (WASI p1)", 0.955 / 0.685, COLORS["shiki-wasi"], "1.39x (0.96s -> 0.69s)"),
        ("adbench (WasmGC steady)", 0.040 / 0.030, COLORS["shiki-wasmgc"], "1.33x (0.040s -> 0.030s)"),
        ("reverse_comp (WasmGC steady)", 0.145 / 0.125, COLORS["shiki-wasmgc"], "1.16x"),
        ("wasm_micro (WasmGC steady)", 0.212 / 0.199, COLORS["shiki-wasmgc"], "1.07x (0.199s)"),
        ("TechEmpower /plaintext (Nat)", 52376 / 49802, COLORS["techempower"], "1.05x (52.4k req/s)"),
        ("fasta (WasmGC steady)", 0.085 / 0.081, COLORS["shiki-wasmgc"], "1.05x"),
        ("db-bench 1M (WASI p1)", 12.055 / 11.593, COLORS["shiki-wasi"], "1.04x"),
        ("scimark (WasmGC MFLOPS)", 293.49 / 284.59, COLORS["shiki-wasmgc"], "1.03x (293.5 MFLOPS)"),
        ("TechEmpower /db (Native)", 8521 / 8356, COLORS["techempower"], "1.02x (8,521 req/s)"),
        ("regex_redux (WasmGC steady)", 0.310 / 0.307, COLORS["shiki-wasmgc"], "1.01x"),
    ]
    w_names = [r[0] for r in rows_w]
    w_vals = [r[1] for r in rows_w]
    w_cols = [r[2] for r in rows_w]
    w_lbls = [r[3] for r in rows_w]
    y2 = np.arange(len(w_names))

    ax2.barh(y2, w_vals, height=0.62, color=w_cols, edgecolor="white")
    ax2.axvline(1.0, color="#334155", linestyle="--", linewidth=1.2)
    for i, (val, lbl) in enumerate(zip(w_vals, w_lbls)):
        ax2.text(val + 0.04, i, lbl, va="center", ha="left", fontsize=7.9, fontweight="bold", color="#0f172a")

    ax2.set_xlim(0.75, 3.65)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(w_names, fontsize=8.8)
    ax2.invert_yaxis()
    ax2.set_xlabel("Speedup Factor vs v0.13.0 (>1.0x = faster)")
    ax2.set_title("WasmGC / WASI & TechEmpower (v0.13 -> v0.14-rc)")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "01_v013_vs_v014rc_speedup.png", dpi=160)
    plt.close(fig)


def chart_02_version_progression() -> None:
    """Cumulative Shiki Native AOT progression from v0.10.0 -> v0.13.0 -> v0.14.0-rc (v0.10 = 1.0x)."""
    # (name, v010, v013, v014, higher_is_better)
    rows = [
        ("pidigits (10k)", 15.253, 4.110, 4.040, False),
        ("k_nucleotide", 1.956, 0.772, 0.781, False),
        ("wasm_micro", 0.430, 0.308, 0.177, False),
        ("1brc (1M)", 3.171, 2.022, 1.424, False),
        ("1brc (100k)", 0.315, 0.207, 0.147, False),
        ("julia_micro", 0.798, 0.466, 0.434, False),
        ("scimark (MFLOPS)", 148.26, 266.52, 269.40, True),
        ("adbench", 0.091, 0.049, 0.061, False),
        ("db-bench (1M)", 3.677, 2.861, 3.036, False),
        ("TechEmpower /db", 4501.0, 8356.0, 8521.0, True),
        ("TechEmpower /plain", 42610.0, 49802.0, 52376.0, True),
    ]
    names = [r[0] for r in rows]
    v10 = [1.0 for _ in rows]
    v13 = [(r[2] / r[1]) if r[4] else (r[1] / r[2]) for r in rows]
    v14 = [(r[3] / r[1]) if r[4] else (r[1] / r[3]) for r in rows]

    fig, ax = plt.subplots(figsize=(14.5, 5.8))
    x = np.arange(len(names))
    w = 0.25

    ax.bar(x - w, v10, width=w, color=COLORS["shiki-v010"], edgecolor="white", label="v0.10.0 (1.0x baseline)")
    ax.bar(x, v13, width=w, color=COLORS["shiki-v013"], edgecolor="white", label="v0.13.0 (Native AOT)")
    b14 = ax.bar(x + w, v14, width=w, color=COLORS["shiki-native"], edgecolor="white", label="v0.14.0-rc (Native AOT)")

    for bar in b14:
        h = bar.get_height()
        ax.annotate(f"{h:.2f}x", (bar.get_x() + bar.get_width() / 2, h),
                    xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                    fontsize=8.0, fontweight="bold", color="#1e3a8a")

    ax.axhline(1.0, color="#334155", linestyle="--", linewidth=1.0)
    ax.set_ylim(0, 4.35)
    ax.set_ylabel("Cumulative Speedup vs Shiki v0.10.0 (higher is faster)")
    ax.set_title("Shiki Native AOT Cumulative Progression: v0.10.0 -> v0.13.0 -> v0.14.0-rc")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=22, ha="right")
    ax.legend(loc="upper right", fontsize=9.2, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "02_version_progression.png", dpi=160)
    plt.close(fig)


def chart_03_lang_comparison_v014rc() -> None:
    """Cross-language comparison vs CPython 3.12 = 1.0x baseline."""
    # (label, shiki_interp, shiki_native, go, mbt_native, node, cpython, pypy, higher_is_better)
    rows = [
        ("wasm_micro", 1.912, 0.177, 0.084, 0.095, 0.325, 3.819, 0.426, False),
        ("scimark (MFLOPS)", 35.36, 269.40, 1019.26, 865.66, 591.36, 19.35, 422.70, True),
        ("julia_micro", 3.061, 0.434, 0.166, 0.059, 0.381, 9.017, 0.500, False),
        ("adbench", 0.188, 0.061, 0.022, 0.015, 0.168, 0.313, 0.445, False),
        ("pidigits (10k)", 5.098, 4.040, 4.975, 5.570, 16.772, 9.327, 8.390, False),
        ("fasta", 0.302, 0.138, 0.014, 0.016, 0.120, 0.233, 0.141, False),
        ("reverse_comp", 0.454, 0.208, 0.018, 0.023, 0.155, 0.235, 0.164, False),
        ("k_nucleotide", 2.154, 0.781, 0.088, 0.130, 0.259, 0.525, 0.313, False),
        ("regex_redux", 0.165, 0.090, 0.294, 1.541, 0.124, 0.225, 0.232, False),
        ("db-bench (1M)", 9.122, 3.036, 0.947, 1.521, 1.612, 6.734, 2.604, False),
        ("1brc (100k)", 0.265, 0.147, 0.011, 0.017, 0.117, 0.146, 0.103, False),
        ("1brc (1M)", 2.055, 1.424, 0.068, 0.139, 0.442, 1.186, 0.376, False),
    ]

    names = [r[0] for r in rows]
    impl_keys = ["shiki-interp", "shiki-native", "go", "moonbit-native", "node", "pypy"]
    labels = {
        "shiki-interp": "Shiki 0.14-rc Interp",
        "shiki-native": "Shiki 0.14-rc Native",
        "go": "Go 1.24",
        "moonbit-native": "MoonBit Native",
        "node": "Node.js 24",
        "pypy": "PyPy 7.3",
    }
    speedups = {k: [] for k in impl_keys}
    for _, si, sn, go, mbt, nd, py, pp, hib in rows:
        vals = {"shiki-interp": si, "shiki-native": sn, "go": go, "moonbit-native": mbt, "node": nd, "pypy": pp}
        for k in impl_keys:
            speedups[k].append((vals[k] / py) if hib else (py / vals[k]))

    fig, ax = plt.subplots(figsize=(15.0, 6.4))
    x = np.arange(len(names))
    w = 0.135
    for idx, k in enumerate(impl_keys):
        offset = (idx - 2.5) * w
        bars = ax.bar(x + offset, speedups[k], width=w, label=labels[k], color=COLORS[k], edgecolor="white", linewidth=0.4)
        if k == "shiki-native":
            for b in bars:
                h = b.get_height()
                ax.annotate(f"{h:.1f}x", (b.get_x() + b.get_width() / 2, h),
                            xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                            fontsize=7.3, fontweight="bold", color="#1e3a8a")

    ax.axhline(1.0, color="#334155", linestyle="-", linewidth=1.3, label="CPython 3.12 baseline (1.0x)")
    ax.set_yscale("log")
    ax.set_ylim(0.08, 340)
    ax.set_ylabel("Speedup vs CPython 3.12 (log scale, higher is faster)")
    ax.set_title("Shiki v0.14.0-rc vs Go / MoonBit Native / Node.js 24 / CPython / PyPy (Best of 3 Runs)")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=25, ha="right")
    ax.legend(loc="upper right", ncol=4, fontsize=8.8, frameon=True, facecolor="white")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "03_lang_comparison_v014rc.png", dpi=160)
    plt.close(fig)


def chart_04_wasm_v014rc_vs_moonbit() -> None:
    """Wasm runtime speed & binary size: Shiki v0.14.0-rc (WASI p1 & WasmGC) vs MoonBit."""
    # (name, shiki_p1, p1_kb, shiki_gc_steady, gc_kb, mbt_gc, mbt_gc_kb, mbt_wasm, mbt_wasm_kb, higher_is_better)
    rows = [
        ("wasm_micro", 0.333, 60.8, 0.199, 13.9, 0.189, 6.7, 0.311, 8.6, False),
        ("scimark (MFLOPS)", 148.25, 220.7, 293.49, 54.0, 713.31, 18.3, 494.21, 20.4, True),
        ("julia_micro", 0.685, 138.3, 0.588, 33.0, 0.208, 9.6, 0.534, 12.8, False),
        ("adbench", 0.080, 702.8, 0.030, 158.9, 0.072, 35.9, 0.074, 43.6, False),
        ("pidigits (10k)", None, 494.5, 16.314, 17.9, 26.077, 14.0, 14.287, 20.6, False),
        ("fasta", 0.146, 81.2, 0.081, 22.7, 0.038, 8.8, 0.042, 11.2, False),
        ("reverse_comp", 0.242, 132.1, 0.125, 38.9, 0.059, 10.6, 0.071, 14.1, False),
        ("k_nucleotide", 4.624, 156.0, 1.822, 53.1, 0.241, 15.3, 0.228, 19.7, False),
        ("regex_redux", 0.310, 1133.9, 0.307, 36.7, 0.871, 189.6, 4.470, 167.2, False),
        ("db-bench (1M)", 11.593, 520.4, 3.248, 175.1, 2.092, 28.8, 3.473, 33.2, False),
        ("1brc (1M)", 2.239, 272.1, None, None, 13.069, 25.7, 0.530, 36.5, False),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.4), gridspec_kw={"width_ratios": [1.3, 1.0]})
    names = [r[0] for r in rows]
    y = np.arange(len(names))
    h = 0.20

    p1_rel, sgc_rel, mgc_rel, mw_rel = [], [], [], []
    for _, sp1, _, sgc, _, mgc, _, mw, _, hib in rows:
        mw_rel.append(1.0)
        mgc_rel.append((mgc / mw) if hib else (mw / mgc))
        p1_rel.append(((sp1 / mw) if hib else (mw / sp1)) if sp1 is not None else 0.0)
        sgc_rel.append(((sgc / mw) if hib else (mw / sgc)) if sgc is not None else 0.0)

    ax1.barh(y - 1.5 * h, p1_rel, height=h, color=COLORS["shiki-wasi"], label="Shiki 0.14-rc WASI p1 (Wasmtime)")
    ax1.barh(y - 0.5 * h, sgc_rel, height=h, color=COLORS["shiki-wasmgc"], label="Shiki 0.14-rc WasmGC steady (Node 24)")
    ax1.barh(y + 0.5 * h, mgc_rel, height=h, color=COLORS["moonbit-wasm-gc"], label="MoonBit Wasm-GC (moonrun)")
    ax1.barh(y + 1.5 * h, mw_rel, height=h, color=COLORS["moonbit-wasm"], label="MoonBit Wasm linear (1.0x ref)")
    ax1.axvline(1.0, color="#334155", linestyle="--", linewidth=1.2)

    ax1.text(0.025, 4 - 1.5 * h, "TIMEOUT (>60s)", va="center", ha="left", fontsize=7.5, color="#b91c1c", fontweight="bold")
    ax1.text(0.025, 10 - 0.5 * h, "N/A (Fs)", va="center", ha="left", fontsize=7.5, color="#64748b")

    ax1.set_xscale("log")
    ax1.set_xlim(0.02, 28)
    ax1.set_yticks(y)
    ax1.set_yticklabels(names)
    ax1.invert_yaxis()
    ax1.set_xlabel("Relative Speed vs MoonBit Wasm linear (log scale, higher is faster)")
    ax1.set_title("Wasm Runtime Speed: Shiki v0.14-rc vs MoonBit")
    ax1.legend(loc="lower right", fontsize=8.1, frameon=True, facecolor="white")

    # Right: Binary sizes (KiB)
    p1_kb = [r[2] for r in rows]
    sgc_kb = [r[4] if r[4] is not None else 0.0 for r in rows]
    mgc_kb = [r[6] for r in rows]
    h2 = 0.26
    ax2.barh(y - h2, p1_kb, height=h2, color=COLORS["shiki-wasi"], label="Shiki 0.14-rc WASI p1")
    ax2.barh(y, sgc_kb, height=h2, color=COLORS["shiki-wasmgc"], label="Shiki 0.14-rc WasmGC")
    ax2.barh(y + h2, mgc_kb, height=h2, color=COLORS["moonbit-wasm-gc"], label="MoonBit Wasm-GC")
    for i, val in enumerate(sgc_kb):
        if val > 0:
            ax2.text(val * 1.12, i, f"{val:.1f} KiB", va="center", ha="left", fontsize=7.3, color="#9d174d", fontweight="bold")
    ax2.set_xscale("log")
    ax2.set_xlim(4, 3000)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.invert_yaxis()
    ax2.set_xlabel(".wasm Binary Size (KiB, log scale, smaller is better)")
    ax2.set_title("Wasm Binary Size: Shiki v0.14-rc vs MoonBit")
    ax2.legend(loc="lower right", fontsize=8.1, frameon=True, facecolor="white")

    fig.tight_layout()
    fig.savefig(FIG_DIR / "04_wasm_v014rc_vs_moonbit.png", dpi=160)
    plt.close(fig)


def chart_05_techempower_v014rc() -> None:
    """TechEmpower Web Benchmark progression (v0.10 -> v0.13 -> v0.14-rc) vs Go / Node.js / PyPy / CPython."""
    endpoints = ["/plaintext", "/json", "/db", "/fortunes"]
    data = {
        "Shiki 0.10 Native": [42610, 35841, 4501, 2235],
        "Shiki 0.13 Native": [49802, 48380, 8356, 4163],
        "Shiki 0.14-rc Native": [52376, 46724, 8521, 3921],
        "Shiki 0.14-rc Interp": [16378, 21549, 5871, 3619],
        "Go 1.24": [59558, 58903, 23023, 10450],
        "Node.js 24": [16223, 15651, 8506, 5802],
        "PyPy 7.3": [8139, 9730, 6354, 2064],
        "CPython 3.12": [4687, 4052, 2113, 666],
    }
    cols = {
        "Shiki 0.10 Native": COLORS["shiki-v010"],
        "Shiki 0.13 Native": COLORS["shiki-v013"],
        "Shiki 0.14-rc Native": COLORS["shiki-native"],
        "Shiki 0.14-rc Interp": COLORS["shiki-interp"],
        "Go 1.24": COLORS["go"],
        "Node.js 24": COLORS["node"],
        "PyPy 7.3": COLORS["pypy"],
        "CPython 3.12": COLORS["python"],
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.4), gridspec_kw={"width_ratios": [1.0, 1.0]})

    for ax, idxs, title in [
        (ax1, [0, 1], "HTTP Throughput (/plaintext & /json)"),
        (ax2, [2, 3], "SQLite + Template Throughput (/db & /fortunes)"),
    ]:
        keys = list(data.keys())
        x = np.arange(len(idxs))
        w = 0.10
        for j, k in enumerate(keys):
            vals = [data[k][i] for i in idxs]
            offset = (j - (len(keys) - 1) / 2) * w
            bars = ax.bar(x + offset, vals, width=w, color=cols[k], label=k, edgecolor="white", linewidth=0.4)
            if k == "Shiki 0.14-rc Native":
                for b in bars:
                    h = b.get_height()
                    ax.annotate(f"{h:,.0f}", (b.get_x() + b.get_width() / 2, h),
                                xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                                fontsize=8.0, fontweight="bold", color="#1e3a8a")
        ax.set_xticks(x)
        ax.set_xticklabels([endpoints[i] for i in idxs], fontsize=10.5, fontweight="bold")
        ax.set_ylabel("Requests / sec (wrk -t4 -c32 -d5s)")
        ax.set_title(title)
        ax.set_ylim(0, max(data["Go 1.24"][i] for i in idxs) * 1.18)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, fontsize=8.8, frameon=True, facecolor="white", bbox_to_anchor=(0.5, 0.995))
    fig.suptitle("TechEmpower Web Benchmark: Shiki v0.10 -> v0.13 -> v0.14.0-rc vs Reference Servers", y=1.04, fontsize=12.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(FIG_DIR / "05_techempower_v014rc.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    chart_01_v013_vs_v014rc_speedup()
    chart_02_version_progression()
    chart_03_lang_comparison_v014rc()
    chart_04_wasm_v014rc_vs_moonbit()
    chart_05_techempower_v014rc()
    print(f"Generated 5 charts in {FIG_DIR}")


if __name__ == "__main__":
    main()
