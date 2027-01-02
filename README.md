# benchmarks-shiki

[Shiki 言語](https://github.com/ks250206/shiki-lang) の性能・表現力・形式検証能力・マルチターゲット（Interpreter / Native AOT / WASI / WasmGC）を多角的に評価・記録するベンチマーク集です。

**[GitHub Pages ダッシュボードを見る](https://ks250206.github.io/benchmarks-shiki/)** · [最新 v0.15.3 (PR #1281) 総合レポート](reports/2027-01-02-v0.15.3-pr1281-benchmark.md) · [実用 4 言語ベンチ (`realworld/`)](reports/2027-01-02-realworld-4lang-benchmark.md) · [13 言語 lang-bench](lang-bench/reports/benchmark-report.md)

---

## 構成（4 つの柱）

1. **主要 8 スイート（`scimark/` 等）**: `shiki-lang` 本体の [LangArena](https://github.com/ks250206/shiki-lang/tree/main/benchmarks/langarena)（50 種）では扱わない数値計算・自動微分・形式検証・ストリーミング I/O・データフレーム・Wasm・Web サーバーを、Go / MoonBit / Node.js / Python の参照実装と出力照合付きで計測します。
2. **公式 LangArena 50 タスク比較レポート（`reports/`）**: `shiki-lang/benchmarks/langarena` 全 50 タスクのバージョン間推移（`v0.14.0`〜`v0.15.3`）と Rust / Go / Node.js / PyPy3 / CPython 横断比較を継続記録します。
3. **13 言語 × Native & WebAssembly 同一ロジック比較（[`lang-bench/`](lang-bench/)）**: 外部ライブラリ不使用・100% 同一アルゴリズム 5 種目（`sieve` / `matmul` / `quicksort` / `nqueens` / `chacha20`）で Shiki・Blood・ASM・C++・Rust・Go・Node.js・MoonBit・Zig・Odin・V・OCaml・OxCaml を比較します。
4. **実用 4 言語ベンチマーク（[`realworld/`](realworld/)）**: ゼロコスト抽象化（`iter` + `Result`/`?`・`dyn Trait`）・日本語マルチバイト UTF-8・マルチコア並列 & RC テール遅延・SQLite+HTML+JSON API パイプライン・ビルド体験の 5 軸を Shiki / Rust / Go / Node.js でチェックサム完全一致比較します。

---

## 最新ハイライト（`shiki v0.15.3` 相当 / PR `#1281`, 2027-01-02）

> 対話的なグラフ・全 50 タスクの検索/ソート・13 言語ワークロード切替は **[GitHub Pages ダッシュボード](https://ks250206.github.io/benchmarks-shiki/)** から閲覧できます。
> 計測環境: Intel Xeon 2.30 GHz（4 コア）・RAM 15 GiB・Linux x86-64・`clang 18.1.3` / `shiki-lang` PR `#1281`（Wave 4 `#1262`–`#1269`, 同一コードツリー `25b1ab1c`, CI run `53278406620`）。

### 1. 公式 LangArena 50 タスク（`v0.14.0` → `v0.15.3`）— **初の PyPy (`43.3`) 突破（Score `43.4`）・合計 `601.9s`・20/50 参照言語超え**

| 対象 | 合計時間 (`run.js`) | `test.js` 合計 / 実時間 | 幾何平均比 (`vs 0.14.0`) | 幾何平均比 (`vs Rust`) | 幾何平均比 (`vs Go`) | 幾何平均比 (`vs Node`) | LangArena Score *(Rust 基準換算)* |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Shiki v0.14.0 | 4,318.6s | 1.706s / 2.731s | 1.00× | 18.31× | 10.75× | 5.75× | 20.4 |
| Shiki v0.14.3 | 4,182.0s | 1.370s / 2.199s | 1.20× 高速 | 15.31× | 8.99× | 4.80× | 24.5 |
| Shiki v0.15.0 (PR #1236) | 2,008.4s | 0.987s / 1.631s | 1.75× 高速 | 10.44× | 6.13× | 3.28× | 29.9 |
| Shiki v0.15.1 (PR #1251) | 949.2s | 0.570s / 0.989s | 2.91× 高速 | 6.30× | 3.70× | 1.98× | 37.2 |
| Shiki v0.15.2 (PR #1261) | 669.6s | 0.358s / 0.579s | 3.96× 高速 | 4.63× | 2.72× | 1.45× | 42.8 |
| **Shiki v0.15.3 (PR #1281)** | **601.9s** | **0.333s / 0.544s** | **4.00× 高速** | **4.58×** | **2.69×** | **1.44×** | **43.4 *(PyPy 超え!)*** |
| Node.js 22 / Go 1.27 / Rust 1.100 | 400.8s / 205.5s / 131.5s | — | — | 3.19× / 1.70× / 1.00× | 1.87× / 1.00× / 0.59× | 1.00× / 0.53× / 0.31× | 51.7 / 72.5 / 90.6 |

- **`v0.15.2 → v0.15.3`**: 合計 **`669.6s → 601.9s`（-67.6s / `v0.14.0` 比 7.17×）**・`test.js` **`0.333s`（PB）**・参照言語超え **`20/50`**（Rust 1 / Go 7 / Node 17）。`Etc::NeuralNet` **2.43×**（`87.3s → 36.0s`, -51.3s）、`Compress::BWTEncode` **2.30×**（`25.9s → 11.2s`, Node 超え）、`Distance::NGram` **1.51×**、`Binarytrees::Obj` **1.51×**（`39.9s → 26.5s`）、`Etc::GameOfLife` **1.36×**、`Template::Regex` **1.35×**（Go 超え）。`realworld/2A_ja_tokenize_freq` も連続 A/B で **1.57×**（`74.2 → 47.2 ms`）。詳細は [v0.15.3 総合レポート](reports/2027-01-02-v0.15.3-pr1281-benchmark.md)。

### 2. 主要 8 スイート言語横断比較（`tools/compare_langs.py --repeat 3 --check`, 3 回の最良値）

| Benchmark | Shiki v0.15.1 Nat | **Shiki v0.15.2 Nat** | v15.1→.2 | Go 1.24 | MoonBit Nat | MoonBit GC | Node.js 24 | CPython 3.12 | PyPy 7.3 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `wasm/wasm_micro` | 0.188s | **0.137s** | **1.37×** | 0.084s | 0.095s | 0.189s | 0.325s | 3.819s | 0.426s |
| `scimark/scimark` *(MFLOPS)* | 418.10 | **493.06** | **1.18×** | 1019.26 | 865.66 | 713.31 | 591.36 | 19.35 | 422.70 |
| `scimark/julia_micro` | 0.264s | **0.239s** | **1.10×** | 0.166s | 0.059s | 0.208s | 0.381s | 9.017s | 0.500s |
| `adbench/adbench` | 0.040s | **0.039s** | **1.03×** | 0.022s | 0.015s | 0.072s | 0.168s | 0.313s | 0.445s |
| `clbg/pidigits` *(N=10,000)* | 3.664s | **3.643s** | **1.01×** | 4.975s | 5.570s | 26.077s | 16.772s | 9.327s | 8.390s |
| `clbg/fasta` | 0.049s | **0.047s** | **1.04×** | 0.014s | 0.016s | 0.038s | 0.120s | 0.233s | 0.141s |
| `clbg/reverse_complement` | 0.088s | **0.089s** | 0.99× | 0.018s | 0.023s | 0.059s | 0.155s | 0.235s | 0.164s |
| `clbg/k_nucleotide` | 0.285s | **0.300s** | 0.95× | 0.088s | 0.130s | 0.241s | 0.259s | 0.525s | 0.313s |
| `clbg/regex_redux` | 0.038s | **0.036s** | **1.06×** | 0.294s | 1.541s | 0.871s | 0.124s | 0.225s | 0.232s |
| `db-benchmark` *(100万行)* | 1.738s | **1.739s** | 1.00× | 0.947s | 1.521s | 2.092s | 1.612s | 6.734s | 2.604s |
| `1brc` *(10万行)* | 0.079s | **0.087s** | 0.91× | 0.011s | 0.017s | 1.401s | 0.117s | 0.146s | 0.103s |
| `1brc` *(100万行)* | 0.743s | **0.785s** | 0.95× | 0.068s | 0.139s | 13.069s | 0.442s | 1.186s | 0.376s |

- **TechEmpower（`wrk -t4 -c32 -d5s`）**: Native AOT **`/json` `61,933 req/s`（+6.4% PB・Go 1.24 `58,903` 突破！）**、**`/plaintext` `61,426 req/s`**（Go `59,558` 超え維持）、`/db` `10,065`、`/fortunes` `6,306`（Node 24 超え）。`shiki run` でも **`/plaintext` `19,479 req/s`（+29.8%・Node 24 超え）**。
- **WASI・WasmGC・VerifyThis**: **WASI p2 `db-benchmark (1M)` `6.90s → 5.57s`（1.24× PB）**・WASI p1 `db-benchmark` `6.99s`・WasmGC `pidigits` `7.24s`（PB）。VerifyThis 全 6 ファイル・16 関数 `verified`（`0.314〜0.701s`）、`make check` **`10.66s`**（-23.7%）。

### 3. 13 言語 `lang-bench`（同一 VM での `v0.14.2 → v0.15.2` 比較）

- **Native AOT が C++ (`-O3`) と完全同等（`1.003×`）に到達！**: `sieve` **`76.6 ms`**（1.17× PB）、`matmul` **`82.8 ms`**（1.03× PB）、`quicksort` **`192.0 ms`**（1.06× PB）、5 種幾何平均 **`v0.15.1` 比 1.049×**（`v0.14.2` 比 **1.324×**、8581C 換算 vs C++ **`1.003×`**）。stripped バイナリも **`842.6 KB`**（-2.1%）へさらに縮小。
- **WASI p1 / WasmGC**: WasmGC `1.79×`（`24.1 KB`）、WASI p1 `2.40×`（`33.6 KB` = `v0.14.2` 比 -64.4%）。詳細は [v0.15.2 (PR #1261) 総合レポート](reports/2027-01-02-v0.15.2-pr1261-benchmark.md) および [GitHub Pages (#langbench)](https://ks250206.github.io/benchmarks-shiki/#langbench)。

---

## レポート・生データ一覧

| 日付 | 対象 / バージョン | 種別 | レポート | 生データ |
| :--- | :--- | :--- | :--- | :--- |
| 2027-01-02 | **Shiki v0.15.3 (PR #1281)** | **4 スイート総合** | **[2027-01-02-v0.15.3-pr1281-benchmark.md](reports/2027-01-02-v0.15.3-pr1281-benchmark.md)** | [統合 JSON](reports/data/2027-01-02-v0.15.3-pr1281-all.json) · [LangArena JSON](reports/data/2027-01-02-v0.14.0-0.15.3-langarena.json) |
| 2027-01-02 | **Shiki v0.15.2 vs Rust / Go / Node** | **実用 4 言語ベンチ** | **[2027-01-02-realworld-4lang-benchmark.md](reports/2027-01-02-realworld-4lang-benchmark.md)** | [JSON](reports/data/2027-01-02-realworld-4lang.json) |
| 2027-01-02 | **Shiki v0.15.2 (PR #1261)** | **3 スイート総合** | **[2027-01-02-v0.15.2-pr1261-benchmark.md](reports/2027-01-02-v0.15.2-pr1261-benchmark.md)** | [統合 JSON](reports/data/2027-01-02-v0.15.2-pr1261-all.json) · [LangArena JSON](reports/data/2027-01-02-v0.14.0-0.15.2-langarena.json) |
| 2027-01-01 | Shiki v0.15.1 (PR #1251) | 3 スイート総合 | [2027-01-01-v0.15.1-pr1251-benchmark.md](reports/2027-01-01-v0.15.1-pr1251-benchmark.md) | [統合 JSON](reports/data/2027-01-01-v0.15.1-pr1251-all.json) · [LangArena JSON](reports/data/2027-01-01-v0.14.0-0.15.1-langarena.json) |
| 2027-01-01 | Shiki v0.15.0 (PR #1236) | 3 スイート総合 | [2027-01-01-v0.15.0-pr1236-benchmark.md](reports/2027-01-01-v0.15.0-pr1236-benchmark.md) | [統合 JSON](reports/data/2027-01-01-v0.15.0-pr1236-all.json) · [LangArena JSON](reports/data/2027-01-01-v0.14.0-0.15.0-langarena.json) |
| 2026-12-31 | Shiki v0.14.3 | 3 スイート総合 | [2026-12-31-v0.14.3-benchmark.md](reports/2026-12-31-v0.14.3-benchmark.md) | [統合 JSON](reports/data/2026-12-31-v0.14.3-all.json) · [LangArena JSON](reports/data/2026-12-31-v0.14.0-0.14.3-langarena.json) |
| 2026-12-31 | Shiki v0.14.0–v0.14.2 | LangArena 50 | [2026-12-31-v0.14.0-0.14.2-langarena.md](reports/2026-12-31-v0.14.0-0.14.2-langarena.md) | [JSON](reports/data/2026-12-31-v0.14.0-0.14.2-langarena.json) |
| 2026-12-31 | Shiki v0.14.2 | 主要 8 スイート | [2026-12-31-v0.14.2-benchmark.md](reports/2026-12-31-v0.14.2-benchmark.md) | — |
| 2026-12-27 | 13 言語 (Shiki v0.14.2 含む) | lang-bench | [lang-bench/reports/benchmark-report.md](lang-bench/reports/benchmark-report.md) | [JSON](lang-bench/out/results.json) |
| 2026-12-30 | Shiki v0.14.1 | 主要 8 スイート | [2026-12-30-v0.14.1-benchmark.md](reports/2026-12-30-v0.14.1-benchmark.md) | — |
| 2026-12-28 | Shiki v0.14.0 | 主要 8 スイート | [2026-12-28-v0.14.0-benchmark.md](reports/2026-12-28-v0.14.0-benchmark.md) | — |
| 2026-12-28 | Shiki v0.14.0 | 最適化戦略 | [2026-12-28-v0.14.0-speedup-strategy.md](reports/2026-12-28-v0.14.0-speedup-strategy.md) | — |
| 2026-12-28 | Shiki v0.14.0-rc | 主要 8 スイート | [2026-12-28-v0.14.0-rc-benchmark.md](reports/2026-12-28-v0.14.0-rc-benchmark.md) | — |
| 2026-12-27 | Shiki v0.13.0 | 主要 8 スイート | [2026-12-27-v0.13.0-benchmark.md](reports/2026-12-27-v0.13.0-benchmark.md) | — |
| 2026-12-25 | Shiki v0.10.0 | 主要 8 スイート | [2026-12-25-v0.10.0-benchmark.md](reports/2026-12-25-v0.10.0-benchmark.md) | — |

---

## 収録スイート一覧

| # | ディレクトリ | ベンチマーク | 主な評価対象 | Interp | Native | Wasm | 参照実装 |
| :-: | :--- | :--- | :--- | :-: | :-: | :-: | :--- |
| 1 | [`scimark/`](scimark/) | **SciMark 2.0** + **Julia Micro** | FFT・SOR・Monte Carlo・疎行列積・LU・数値カーネル | ○ | ○ | ○ | Go / MoonBit / Node.js / Python |
| 2 | [`adbench/`](adbench/) | **ADBench サブセット** (GMM / BA / LSTM) | 言語組み込み Reverse AD (`value_and_grad`)・HVP (`hvp`) | ○ | ○ | ○ | Go / MoonBit / Node.js / Python |
| 3 | [`verifythis/`](verifythis/) | **VerifyThis / DafnyBench** (6 問) | `shiki prove` (Z3) の検証時間・契約/不変条件表現力 | ○ | — | — | — |
| 4 | [`1brc/`](1brc/) | **One Billion Row Challenge (1BRC)** | `Fs.open_reader`/`Io.read` ストリーミング I/O・整数パース・`Map` 更新 | ○ | ○ | ○ (`--dir`) | Go / MoonBit / Node.js / Python |
| 5 | [`clbg/`](clbg/) | **CLBG 未収録 5 種** | `BigInt` (`std.exact`)・`std.regex`・バイト列・`Map` 頻度集計 | ○ | ○ | ○ | Go / MoonBit / Node.js / Python |
| 6 | [`db-benchmark/`](db-benchmark/) | **H2Oai db-benchmark サブセット** | `std.data` DataFrame の GroupBy・Join・Filter（100 万行） | ○ | ○ | ○ | Go / MoonBit / Node.js / Python |
| 7 | [`wasm/`](wasm/) | **Wasm Micro + 3 ターゲット比較ハーネス** | WASI p1 / WASI p2 / WasmGC 横断計測 | ○ | ○ | ○ (`p1`/`p2`/`gc`) | Go / MoonBit / Node.js / Python |
| 8 | [`techempower/`](techempower/) | **TechEmpower Web 軽量版** | `std.http`/`std.web`/`std.html` + SQLite (`/plaintext`, `/json`, `/db`, `/fortunes`) | ○ | ○ *(Linux)* | — | Go / Node.js / Python |
| 9 | [`lang-bench/`](lang-bench/) | **lang-bench（13 言語 × Native & Wasm）** | 外部ライブラリ不使用・完全同一ロジック 5 種（速度・スケーリング・サイズ） | — | ○ | ○ (`p1`/`gc`) | Blood / ASM / C++ / Rust / Go / Node.js / MoonBit / Zig / Odin / V / OCaml / OxCaml |
| 10 | [`realworld/`](realworld/) | **実用 4 言語ベンチ（5 軸）** | ゼロコスト抽象化・`dyn Trait`・日本語 UTF-8・並列 atomic RC / p99・SQLite+HTML+JSON API・ビルド体験 | — | ○ | — | Rust / Go / Node.js |

---

## クイックスタート

### 前提条件

- **必須**: `shiki` CLI（`v0.10.0` 以上、配布版または Stage 2 ビルド済み）、Python 3.9+、Go 1.22+
- **任意**: `z3`（`verifythis/`）、MoonBit（`moon`/`moonc`/`moonrun`）、Node.js 24+（Node 参照実装・WasmGC）、Wasmtime 51+（WASI p1/p2）、`wrk` または `oha`（`techempower/`）

### 基本コマンド（主要 8 スイート）

`SHIKI` 変数で `shiki` バイナリのパスを指定できます（デフォルトは `PATH` 上の `shiki`）。

```sh
make SHIKI=/path/to/shiki check          # 全 18 エントリーファイルの型チェック
make SHIKI=/path/to/shiki build          # Native AOT ビルド（対応全スイート）
make SHIKI=/path/to/shiki run-native     # Native AOT で実行
make SHIKI=/path/to/shiki run-interpreter # Interpreter で実行
make SHIKI=/path/to/shiki run-wasm       # Wasm (WASI) で実行
make SHIKI=/path/to/shiki compare-wasm   # Interpreter / Native / Wasm 横断比較表
make SHIKI=/path/to/shiki prove          # VerifyThis 6 問を Z3 で形式検証
make SHIKI=/path/to/shiki compare-langs  # Shiki / Go / Python 横断比較表（出力照合付き）
make check-ref                           # Go / Python 参照実装の出力照合（CI と同一）
```

<details>
<summary>各スイートの個別実行コマンド（1〜9）</summary>

#### 1. SciMark 2.0 & Julia Micro (`scimark/`)
```sh
make -C scimark SHIKI=/path/to/shiki run-native run-wasm
make -C scimark run-go run-python   # PYTHON=pypy3 で PyPy
```

#### 2. ADBench サブセット (`adbench/`)
```sh
make -C adbench SHIKI=/path/to/shiki run-native
make -C adbench run-go run-python
```

#### 3. VerifyThis / DafnyBench (`verifythis/`)
```sh
make -C verifythis SHIKI=/path/to/shiki test prove
```

#### 4. One Billion Row Challenge (`1brc/`)
```sh
make -C 1brc gen-1m
make -C 1brc SHIKI=/path/to/shiki run-native
make -C 1brc run-go run-python
# 100 万行の横断比較:
SHIKI=/path/to/shiki python3 tools/compare_langs.py --filter 1brc --onebrc-rows 1000000
```

#### 5. CLBG 未収録種目 (`clbg/`)
```sh
make -C clbg SHIKI=/path/to/shiki run-native
make -C clbg run-go run-python
```

#### 6. H2Oai db-benchmark (`db-benchmark/`)
```sh
make -C db-benchmark SHIKI=/path/to/shiki run-native
make -C db-benchmark run-go run-python
```

#### 7. Wasm ターゲット比較 (`wasm/`)
```sh
make -C wasm SHIKI=/path/to/shiki compare
make -C wasm run-go run-python
```

#### 8. TechEmpower 軽量版 (`techempower/`)
```sh
# ターミナル 1: SQLite シード & サーバー起動（いずれか 1 つ）
make -C techempower SHIKI=/path/to/shiki serve-native  # Shiki Native AOT (Linux)
make -C techempower SHIKI=/path/to/shiki serve         # Shiki Interpreter
make -C techempower serve-go                           # Go 参照実装
make -C techempower serve-python                       # Python 参照実装

# ターミナル 2: 検証 & 負荷計測（wrk → oha → Python の順に自動選択）
make -C techempower bench BENCH_ARGS="--client wrk -d 10 -c 64"
```

#### 9. 13 言語 `lang-bench` (`lang-bench/`)
```sh
cd lang-bench
./build_all.sh                   # 全 13 言語の Native & WASM をビルド
node bench_runner.mjs --verify   # 全ターゲットの 64-bit チェックサム一致を確認
node bench_runner.mjs            # 全スケール計測 -> out/results.json
node bench_wasmtime.mjs          # Wasmtime AOT (.cwasm) クロスチェック追記
node bench_shiki.mjs             # Shiki (Native / WasmGC / WASI p1) 計測統合
```

</details>

---

## 参照実装の方針と制約

<details>
<summary>参照実装（Go / MoonBit / Node.js / Python）の実装ルールと結果照合</summary>

- **置き場所**: `<スイート>/go/<名前>/main.go`、`<スイート>/moonbit/<名前>/main.mbt`（ルート [`moon.mod`](moon.mod) に統合）、`<スイート>/node/<名前>.mjs`、`<スイート>/python/<名前>.py`。Go はルート `go.mod` の 1 モジュールにまとめ、SQLite ドライバが必要な `techempower/go/` のみ別モジュールです。
- **書き方の方針**:
  - 標準ライブラリのみ使用（NumPy・pandas・npm パッケージ不使用。MoonBit は `moonbitlang/core`＋公式 `moonbitlang/regexp`・`moonbitlang/x/fs` のみ）。
  - 問題サイズ・データ生成（同一 LCG と種）・計測区間・反復回数・単スレッド条件を Shiki 版と統一しています。
  - ADBench は Go / MoonBit / Node.js / Python にテープ式逆モード自動微分（HVP は forward-over-reverse）を自前実装。db-benchmark は `map`/`Map`/`dict`＋配列で同一表を構築。pidigits は Shiki の `BigInt.div` に合わせて 0 方向切り捨て。
- **出力照合**: `tools/compare_langs.py` が計測時間を除いた標準出力を `tools/expected/` と照合します。Shiki 側のベンチマークを変更した場合は `SHIKI=... python3 tools/compare_langs.py --impl shiki-interp --update-expected` で期待出力を更新してください。

</details>

<details>
<summary>問題サイズ・既知の課題・注意点</summary>

- **問題サイズ**: `pidigits` は CLBG 標準の `N=10,000`、`db-benchmark` は 100 万行（H2O 最小規模 1,000 万行の 1/10）。`fasta`（`N=50,000`）や `regex_redux` はインタプリタでも数秒で終わる規模のため、本家 CLBG の巨大入力とは直接比較できません。
- **Shiki 側の既知の課題**:
  - `db-benchmark` 1,000 万行時は約 10 GB を消費（[shiki-lang#436](https://github.com/ks250206/shiki-lang/issues/436)）。`read_csv` の入力上限は 16 MiB。
  - `Map` は順序付き B-tree でハッシュ索引なし（[shiki-lang#437](https://github.com/ks250206/shiki-lang/issues/437)）。
  - `pidigits`（`N=10,000`）の WASI p1 / p2 60 秒超過は `v0.14.3` で解消済み（WASI p1 `9.58s` / p2 `9.85s`、WasmGC `7.39s`）。
  - `std.exact` 上限付近の `Rational` / `gcd` は桁数 2 乗スケール（[shiki-lang#435](https://github.com/ks250206/shiki-lang/issues/435)）。
- **TechEmpower**: Python 簡易クライアントは数千 req/s でクライアント側が頭打ちになるため、`wrk` または `oha` を使用してください。

</details>

---

## CI と GitHub Pages

- **検証 CI**（[`.github/workflows/ci.yml`](.github/workflows/ci.yml)）: Go（`gofmt` / `go vet` / 出力照合 / TechEmpower）、Python（CPython 3.9・3.13 / PyPy 3.10）、Shiki（`shiki-lang` main ビルド / 全 18 ファイル型検査 / VerifyThis `test` & `prove` / インタプリタ出力照合）。
- **GitHub Pages 自動公開**（[`.github/workflows/pages.yml`](.github/workflows/pages.yml)）: `site/`・`reports/`・`lang-bench/reports/` の更新時に静的サイトを組み立てて [`https://ks250206.github.io/benchmarks-shiki/`](https://ks250206.github.io/benchmarks-shiki/) へ自動デプロイします。

## ライセンス

MIT License（[LICENSE](LICENSE)）
