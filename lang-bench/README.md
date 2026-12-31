# lang-bench — 13 言語 × Native & WebAssembly 同一ロジック比較ベンチマーク

Blood・Shiki・Assembler (x86-64 / WAT)・C++・Rust・Go・Node.js・MoonBit・Zig・Odin・V・OCaml・OxCaml の全 13 言語で **外部ライブラリ不使用・100% 同一アルゴリズム**の 5 種類のベンチマーク（各 4 スケール = 計 20 計測点）を実装し、Native / WebAssembly 実行速度・スケール特性・バイナリ／WASM サイズを比較します。

## レポート

- **[詳細ベンチマークレポート](reports/benchmark-report.md)**（バウンドボール比較 GIF・グラフ 5 枚・全 20 スケール計測表・実測べき指数 $\alpha$・サイズ一覧）
- 生データ: `out/results.json`

## 対象ベンチマーク（全言語同一アルゴリズム・64-bit チェックサム完全一致検証済み）

1. **`sieve`** — エラトステネスの篩（バイト配列、$N = 10^4 \to 10^7$）
2. **`matmul`** — 密行列積 `f64`（`i-k-j` ループ順、2進厳密値、$N = 64 \to 512$）
3. **`quicksort`** — Median-of-3 Hoare Quicksort（Xorshift32 生成 + FNV-1a ソート検証、$N = 10^3 \to 10^6$）
4. **`nqueens`** — ビットマスク・バックトラッキング N-Queens（確保ゼロ、$N = 10 \to 13$）
5. **`chacha20`** — RFC 8439 ChaCha20 20 ラウンド連続ブロック混合（32-bit ARX、確保ゼロ、$N = 1{,}024 \to 1{,}048{,}576$ ブロック）

## 再現手順

```sh
cd lang-bench
./build_all.sh                   # 全 13 言語の Native & WASM をビルド
node bench_runner.mjs --verify   # 全ターゲットのチェックサム完全一致を確認
node bench_runner.mjs            # 全スケール計測 -> out/results.json
node bench_wasmtime.mjs          # Wasmtime AOT (.cwasm) クロスチェック追記
node bench_shiki.mjs             # Shiki (Native / WasmGC / WASI p1) 計測統合
python3 generate_bouncing_gif.py # バウンドボール比較 GIF 生成 -> reports/figures/
python3 generate_charts.py       # グラフ 5 枚生成 -> reports/figures/
node generate_report.mjs         # レポート生成 -> reports/benchmark-report.md
```
