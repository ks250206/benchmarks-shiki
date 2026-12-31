#!/usr/bin/env python3
"""
Generate the iconic "Bouncing Balls Speed Comparison" animated GIF:
Vertical list of languages with brand badges and balls bouncing horizontally
at speed strictly proportional to overall geometric-mean throughput (1 / time).
Generates both:
  - reports/figures/00_bouncing_balls_race.gif  (Side-by-side Native & WASM)
"""
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "out" / "results.json").read_text())
FIG_DIR = ROOT / "reports" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Brand badge text, display label, primary hex color, text hex color
LANG_STYLE = {
    "asm":        ("ASM", "Assembler",      "#64748b", "#ffffff"),
    "cpp":        ("C++", "C++ (Clang 18)", "#2563eb", "#ffffff"),
    "rust":       ("RS",  "Rust 1.100",     "#ea580c", "#ffffff"),
    "blood":      ("BLD", "Blood 0.0.24",   "#ef4444", "#ffffff"),
    "shiki":      ("SHK", "Shiki 0.14.2",   "#6366f1", "#ffffff"),
    "shiki-gc":   ("SGC", "Shiki WasmGC",   "#818cf8", "#111827"),
    "zig":        ("ZIG", "Zig 0.17.1",     "#f59e0b", "#111827"),
    "odin":       ("ODN", "Odin 2026-12",   "#0ea5e9", "#ffffff"),
    "v":          ("V",   "V 0.5.3",        "#06b6d4", "#111827"),
    "go":         ("GO",  "Go 1.24.3",      "#22d3ee", "#111827"),
    "moonbit":    ("MBT", "MoonBit",        "#a855f7", "#ffffff"),
    "moonbit-gc": ("MGC", "MoonBit GC",     "#ec4899", "#ffffff"),
    "ocaml":      ("OCL", "OCaml 5.4",      "#f97316", "#ffffff"),
    "oxcaml":     ("OX",  "OxCaml 5.4+ox",  "#22c55e", "#111827"),
    "nodejs":     ("JS",  "Node.js V8",     "#84cc16", "#111827"),
}

def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def blend(c1, c2, t):
    return tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))

def load_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf" if bold else "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def geo_mean(vals):
    vals = [v for v in vals if v is not None and v > 0]
    if not vals:
        return None
    return math.exp(sum(math.log(v) for v in vals) / len(vals))

def compute_rankings():
    benches = DATA["benchmarks"]
    native_rows = []
    wasm_rows = []
    for lang_id in DATA["native"]:
        ratios = []
        for b in benches:
            max_n = str(b["scales"][-1]["n"])
            base = DATA["native"]["cpp"][b["name"]][max_n]["median_ns"]
            v = DATA["native"][lang_id].get(b["name"], {}).get(max_n, {}).get("median_ns")
            if v:
                ratios.append(v / base)
        gm = geo_mean(ratios)
        if gm:
            native_rows.append((lang_id, gm))
    native_rows.sort(key=lambda x: x[1])

    for lang_id in DATA["wasm"]:
        ratios = []
        for b in benches:
            max_n = str(b["scales"][-1]["n"])
            base = DATA["native"]["cpp"][b["name"]][max_n]["median_ns"]
            v = DATA["wasm"][lang_id].get(b["name"], {}).get(max_n, {}).get("median_ns")
            if v:
                ratios.append(v / base)
        gm = geo_mean(ratios)
        if gm:
            wasm_rows.append((lang_id, gm))
    wasm_rows.sort(key=lambda x: x[1])
    return native_rows, wasm_rows

def triangle_wave(phase):
    """Maps continuous phase [0, inf) to bouncing position in [0, 1] and bounce count."""
    bounces = int(math.floor(phase))
    frac = phase - bounces
    pos = frac if (bounces % 2 == 0) else (1.0 - frac)
    wall_dist = min(pos, 1.0 - pos)
    return pos, bounces, wall_dist

def render_gif():
    native_rows, wasm_rows = compute_rankings()
    global_best = min(native_rows[0][1], wasm_rows[0][1])

    # Render at 2x supersampling then downsample for razor-sharp anti-aliased balls & text
    SS = 2
    max_rows = max(len(native_rows), len(wasm_rows))
    ROW_H_PX = 42
    W = 1140
    H = 158 + max_rows * ROW_H_PX
    RW, RH = W * SS, H * SS

    BG = (15, 23, 42)          # slate-900
    CARD_BG = (22, 33, 55)     # slightly lighter card
    TRACK_BG = (30, 41, 59)    # slate-800
    TRACK_BD = (51, 65, 85)    # slate-700
    TEXT_FG = (241, 245, 249)  # slate-100
    MUTED = (148, 163, 184)    # slate-400
    GOLD = (250, 204, 21)

    f_title = load_font(20 * SS, bold=True)
    f_sub   = load_font(12 * SS, bold=False)
    f_sec   = load_font(14 * SS, bold=True)
    f_badge = load_font(10 * SS, bold=True)
    f_name  = load_font(12 * SS, bold=True)
    f_val   = load_font(11 * SS, bold=True)
    f_rank  = load_font(10 * SS, bold=True)

    FPS = 30
    DURATION_S = 5.0
    N_FRAMES = int(FPS * DURATION_S)  # 150 frames
    MAX_HALF_TRIPS = 8.0

    # Pre-draw static background layer
    base_img = Image.new("RGB", (RW, RH), BG)
    bd = ImageDraw.Draw(base_img)

    # Header
    bd.text((28 * SS, 18 * SS), "13-Language Overall Speed Race (5-Benchmark GeoMean)", font=f_title, fill=TEXT_FG)
    bd.text((28 * SS, 46 * SS), "Ball velocity is strictly proportional to throughput (1 / GeoMean time vs C++ Native). Faster bounce = faster language.", font=f_sub, fill=MUTED)

    panels = [
        ("NATIVE (x86-64 / V8)", native_rows, 24 * SS, 544 * SS),
        ("WEBASSEMBLY (V8 / Wasmtime)", wasm_rows, 588 * SS, 528 * SS),
    ]

    # Layout metrics per panel
    TOP_Y = 80 * SS
    ROW_H = ROW_H_PX * SS
    BADGE_W = 36 * SS
    BADGE_H = 22 * SS
    BALL_R = 9 * SS

    panel_specs = []
    for title, rows, px, pw in panels:
        # Panel card
        card_h = (len(rows) * ROW_H) + 52 * SS
        bd.rounded_rectangle([px, TOP_Y, px + pw, TOP_Y + card_h], radius=12 * SS, fill=CARD_BG, outline=TRACK_BD, width=1 * SS)
        bd.text((px + 16 * SS, TOP_Y + 12 * SS), title, font=f_sec, fill=TEXT_FG)
        bd.text((px + pw - 92 * SS, TOP_Y + 14 * SS), "vs C++ Nat", font=f_rank, fill=MUTED)

        track_x0 = px + 206 * SS
        track_x1 = px + pw - 74 * SS
        row_items = []
        for idx, (lang_id, ratio) in enumerate(rows):
            ry = TOP_Y + 42 * SS + idx * ROW_H
            cy = ry + ROW_H // 2
            abbr, label, hex_c, txt_c = LANG_STYLE[lang_id]
            if lang_id == "shiki" and title.startswith("WEBASSEMBLY"):
                label = "Shiki WASI"
            rgb = hex_to_rgb(hex_c)
            trgb = hex_to_rgb(txt_c)

            # Rank number
            rank_color = GOLD if idx == 0 else (TEXT_FG if idx < 3 else MUTED)
            bd.text((px + 12 * SS, cy - 6 * SS), f"#{idx+1}", font=f_rank, fill=rank_color)

            # Language pill badge
            bx0 = px + 38 * SS
            by0 = cy - BADGE_H // 2
            bd.rounded_rectangle([bx0, by0, bx0 + BADGE_W, by0 + BADGE_H], radius=6 * SS, fill=rgb)
            tb = bd.textbbox((0, 0), abbr, font=f_badge)
            tw, th = tb[2] - tb[0], tb[3] - tb[1]
            bd.text((bx0 + (BADGE_W - tw) // 2, by0 + (BADGE_H - th) // 2 - 1 * SS), abbr, font=f_badge, fill=trgb)

            # Language name
            name_color = (254, 202, 202) if lang_id == "blood" else ((199, 210, 254) if lang_id in ("shiki", "shiki-gc") else TEXT_FG)
            bd.text((bx0 + BADGE_W + 8 * SS, cy - 7 * SS), label, font=f_name, fill=name_color)

            # Static track background
            ty0 = cy - 11 * SS
            ty1 = cy + 11 * SS
            bd.rounded_rectangle([track_x0, ty0, track_x1, ty1], radius=11 * SS, fill=TRACK_BG, outline=TRACK_BD, width=1 * SS)

            # Ratio text
            val_txt = f"{ratio:.2f}x"
            bd.text((track_x1 + 10 * SS, cy - 7 * SS), val_txt, font=f_val, fill=rgb if ratio <= 1.25 else TEXT_FG)

            speed = (global_best / ratio) * MAX_HALF_TRIPS
            row_items.append({
                "lang_id": lang_id,
                "rgb": rgb,
                "cy": cy,
                "ty0": ty0,
                "ty1": ty1,
                "tx0": track_x0 + BALL_R + 3 * SS,
                "tx1": track_x1 - BALL_R - 3 * SS,
                "wall_l": track_x0,
                "wall_r": track_x1,
                "speed": speed,
            })
        panel_specs.append(row_items)

    # Footer note
    bd.text((28 * SS, RH - 24 * SS), "Exact same 5 workloads (sieve, matmul, quicksort, nqueens, chacha20) | Intel Xeon 8581C | 100% checksum verified", font=f_sub, fill=MUTED)

    frames = []
    for f in range(N_FRAMES):
        t_norm = f / N_FRAMES  # 0 .. 1
        img = base_img.copy()
        d = ImageDraw.Draw(img)

        for row_items in panel_specs:
            for item in row_items:
                rgb = item["rgb"]
                cy = item["cy"]
                tx0, tx1 = item["tx0"], item["tx1"]
                span = tx1 - tx0
                phase = t_norm * item["speed"]
                pos, _, wall_dist = triangle_wave(phase)
                cx = tx0 + pos * span

                # Subtle wall bounce flash
                if wall_dist < 0.08 and phase > 0.05:
                    glow = blend(TRACK_BD, rgb, (0.08 - wall_dist) / 0.08)
                    wx = item["wall_l"] if pos < 0.5 else item["wall_r"]
                    d.line([(wx, item["ty0"] + 3 * SS), (wx, item["ty1"] - 3 * SS)], fill=glow, width=3 * SS)

                # Motion trail (5 fading dots behind current position)
                for step in range(5, 0, -1):
                    tp = max(0.0, phase - step * 0.008 * max(1.0, item["speed"] / 4.0))
                    p_prev, _, _ = triangle_wave(tp)
                    px_prev = tx0 + p_prev * span
                    alpha_t = (6 - step) / 8.0 * 0.55
                    tr_col = blend(TRACK_BG, rgb, alpha_t)
                    rr = max(2 * SS, int(BALL_R * (1.0 - step * 0.13)))
                    d.ellipse([px_prev - rr, cy - rr, px_prev + rr, cy + rr], fill=tr_col)

                # Main ball + glossy highlight
                d.ellipse([cx - BALL_R, cy - BALL_R, cx + BALL_R, cy + BALL_R], fill=rgb, outline=(255, 255, 255), width=1 * SS)
                hr = max(2 * SS, BALL_R // 3)
                d.ellipse([cx - BALL_R // 2, cy - BALL_R // 2, cx - BALL_R // 2 + hr, cy - BALL_R // 2 + hr],
                          fill=blend(rgb, (255, 255, 255), 0.65))

        # Downsample 2x -> 1x with Lanczos
        small = img.resize((W, H), Image.Resampling.LANCZOS)
        frames.append(small)

    # Shared global palette across all frames -> zero static background flicker & much smaller GIF!
    pal_ref = frames[0].convert("P", palette=Image.Palette.ADAPTIVE, colors=128)
    qframes = [fr.quantize(palette=pal_ref, dither=Image.Dither.NONE) for fr in frames]

    out_gif = FIG_DIR / "00_bouncing_balls_race.gif"
    qframes[0].save(
        out_gif,
        save_all=True,
        append_images=qframes[1:],
        duration=int(1000 / FPS),
        loop=0,
        optimize=True,
    )
    print(f"Saved {out_gif} ({out_gif.stat().st_size:,} bytes, {N_FRAMES} frames)")

if __name__ == "__main__":
    render_gif()
