# benchmarks-shiki

[Shiki 言語](https://github.com/ks250206/shiki-lang) の性能・表現力・形式検証能力・マルチターゲット（Interpreter / Native AOT / Wasm）を多角的に評価するためのベンチマーク集です。

`shiki-lang` 本体に含まれる [LangArena](https://github.com/ks250206/shiki-lang/tree/main/benchmarks/langarena)（50種）ではカバーされていない領域を中心に、8つのスイートを収録しています。VerifyThis を除く各ベンチマークには、比較の基準となる **Go / MoonBit（native・wasm-gc・wasm）/ Node.js / Python の参照実装**があり、Shiki と同じ結果を出すことを確かめています（[参照実装](#参照実装go--moonbit--nodejs--python)）。

## 収録スイート一覧

| # | ディレクトリ | ベンチマーク | 主な評価対象 | Interpreter | Native AOT | Wasm (WASI) | 参照実装 |
| :-: | :--- | :--- | :--- | :-: | :-: | :-: | :-: |
| 1 | [`scimark/`](scimark/) | **SciMark 2.0** + **Julia Microbenchmarks** | FFT・SOR・Monte Carlo・疎行列積・LU・数値カーネル | ○ | ○ | ○ | Go / MoonBit / Node.js / Python |
| 2 | [`adbench/`](adbench/) | **ADBench サブセット** (GMM / BA / LSTM) | 言語組み込み Reverse AD (`value_and_grad`)・HVP (`hvp`) | ○ | ○ | ○ | Go / MoonBit / Node.js / Python |
| 3 | [`verifythis/`](verifythis/) | **VerifyThis / DafnyBench** (6問) | `shiki prove` (Z3) の検証時間・契約/不変条件表現力 | ○ (`test`/`prove`) | — | — | — |
| 4 | [`1brc/`](1brc/) | **One Billion Row Challenge (1BRC)** | `Fs.open_reader`/`Io.read` ストリーミング I/O・整数パース・`Map` 更新 | ○ | ○ | ○ (`--dir`) | Go / MoonBit / Node.js / Python |
| 5 | [`clbg/`](clbg/) | **CLBG 未収録5種** (`pidigits`, `fasta`, `reverse-complement`, `k-nucleotide`, `regex-redux`) | `BigInt` (`std.exact`)・`std.regex`・バイト列・`Map` 頻度集計 | ○ | ○ | ○ | Go / MoonBit / Node.js / Python |
| 6 | [`db-benchmark/`](db-benchmark/) | **H2Oai db-benchmark サブセット** | `std.data` DataFrame の GroupBy（低/高カーディナリティ・NULL）・Join・Filter | ○ | ○ | ○ | Go / MoonBit / Node.js / Python |
| 7 | [`wasm/`](wasm/) | **Wasm Direct-Path Micro + 3ターゲット比較ハーネス** | WASI p1 / WASI p2 / WasmGC および全 Wasm 対応スイートの Interpreter / Native / Wasm 横断計測 | ○ | ○ | ○ (`p1`/`p2`/`gc`) | Go / MoonBit / Node.js / Python |
| 8 | [`techempower/`](techempower/) | **TechEmpower Web Framework Benchmarks 軽量版** | `std.http` / `std.web` / `std.html` + SQLite (`Sql.transaction`) の `/plaintext`, `/json`, `/db`, `/fortunes` | ○ | ○ (Linux) | — | Go / Node.js / Python |

## 前提条件

- `shiki` CLI（`v0.10.0` 以上：配布版 CLI、または `shiki-lang` で Stage 2 セルフホスト + `shiki-providers` / `shiki-host-providers` / `shiki_providers.wasm` ビルド済み）
- Python 3.9 以上（データ生成・比較ツール・TechEmpower の検証/負荷テスト・Python 参照実装。参照実装は CPython と PyPy の両方で動きます）
- Go 1.22 以上（Go 参照実装。標準ライブラリだけを使い、TechEmpower の Go 版だけが SQLite ドライバ `modernc.org/sqlite` を取得します）
- 任意: MoonBit（`moon` / `moonc` / `moonrun`。`native` / `wasm-gc` / `wasm` の全 3 ターゲットで 11 本をビルド・実行。`moonbitlang/core` + 公式 `moonbitlang/regexp`・`moonbitlang/x` のみ使用）
- 任意: Node.js 24 以上（Node.js 参照実装 12 本 — 組み込み `node:http`・`node:sqlite` を含む外部 npm 依存ゼロ — および Shiki `--target wasm-gc` 実行）
- `z3`（`verifythis/` で `shiki prove` を実行する場合）
- 任意: Wasmtime 51 以上（`--target wasm` / `--target wasip2` の直接出力モジュールを実行。GC・関数参照・例外を有効にして実行します）
- 任意: `wrk` または `oha`（`techempower/bench.py` で負荷を計測する場合。どちらもないと Python 製の簡易クライアントで測りますが、クライアント側が先に頭打ちになります）

## クイックスタート

`SHIKI` 変数で `shiki` バイナリのパスを指定できます（デフォルトは `PATH` 上の `shiki`）。

```sh
# 全18エントリーファイルの型チェック
make SHIKI=/path/to/shiki check

# Native AOT ビルド（対応全スイート）
make SHIKI=/path/to/shiki build

# Native AOT で実行
make SHIKI=/path/to/shiki run-native

# Interpreter で実行
make SHIKI=/path/to/shiki run-interpreter

# Wasm (WASI) で実行
make SHIKI=/path/to/shiki run-wasm

# Interpreter / Native AOT / Wasm 横断比較テーブルを生成
make SHIKI=/path/to/shiki compare-wasm

# VerifyThis 6問を Z3 で形式検証（時間計測付き）
make SHIKI=/path/to/shiki prove

# Go / Python 参照実装を実行（PYTHON=pypy3 で PyPy）
make run-go
make run-python

# Shiki / Go / MoonBit (native, wasm-gc, wasm) / Node.js / CPython / PyPy の横断比較表（出力の一致も確認）
make SHIKI=/path/to/shiki compare-langs
python3 tools/compare_langs.py --impl moonbit-native,moonbit-wasm-gc,moonbit-wasm,node --repeat 3 --check

# Go / Python 参照実装が Shiki と同じ結果を出すかだけを確認（CI と同じ）
make check-ref
```

## 参照実装（Go / MoonBit / Node.js / Python）

Shiki の数字が速いのか遅いのかを多角的に判断できるよう、VerifyThis を除く全ベンチマークに Go・MoonBit（`native` / `wasm-gc` / `wasm`）・Node.js・Python 版を用意しています（TechEmpower は Go / Node.js / Python）。

- **置き場所:** `<スイート>/go/<名前>/main.go`、`<スイート>/moonbit/<名前>/main.mbt`（ルート [`moon.mod`](moon.mod) に統合）、`<スイート>/node/<名前>.mjs`、`<スイート>/python/<名前>.py`。Go はリポジトリ直下の `go.mod` の1モジュールにまとめ、SQLite ドライバが要る `techempower/go/` だけ別モジュールにしています。
- **書き方の方針:**
  - 標準ライブラリだけを使います（NumPy・pandas・npm パッケージなどは使いません。MoonBit は `moonbitlang/core` に加え公式の `moonbitlang/regexp`・`moonbitlang/x/fs` のみ使用）。
  - 問題サイズ・データの生成（同じ LCG と種）・計測区間・反復の決め方は Shiki 版と同じです。
  - 数値カーネル（SciMark、Julia、wasm_micro、ADBench）はループ単位で書き写しています。文字列処理や集計（CLBG、1BRC、db-benchmark）は、同じ処理を各言語のふつうの書き方（`map`/`Map`/`dict`、`strings.Builder`/`StringBuilder`、`str.translate` など）で書いています。
  - 並列化はしていません。
- **個別の注意:**
  - ADBench は Go・MoonBit・Node.js・Python のいずれも自動微分を持たないため、テープ式の逆モード自動微分を自前で実装しています。HVP は有限差分ではなく forward-over-reverse の正確な値です。
  - db-benchmark はデータフレームライブラリを使わず、`map`/`Map`/`dict` と配列で同じ表を作ります。
  - pidigits は Go が `math/big`、MoonBit が `moonbitlang/core/bigint`、Node.js が組み込み `BigInt`、Python が組み込みの整数です。Shiki の `BigInt.div` に合わせて 0 方向に切り捨てて割ります。
  - TechEmpower は Go 版が `net/http` + `modernc.org/sqlite`（cgo 不要）、Node.js 版が組み込み `node:http` + `node:sqlite`（`DatabaseSync`）、Python 版が `http.server` + `sqlite3` です。
- **結果の照合:** `tools/compare_langs.py` は各実装の標準出力から計測時間（と ADBench の `max_fd_err`、見出しの実装名）を伏せ、Shiki の出力から作った `tools/expected/` と比べます。CI は Go、CPython 3.9 / 3.13、PyPy、Shiki インタプリタの出力をこの期待出力と照合し、TechEmpower のサーバーも `bench.py --verify-only` で確かめます。Shiki 側のベンチマークを変えたときは `SHIKI=... python3 tools/compare_langs.py --impl shiki-interp --update-expected` で期待出力を作り直してください。

## 各スイートの実行例

### 1. SciMark 2.0 & Julia Microbenchmarks (`scimark/`)
```sh
make -C scimark SHIKI=/path/to/shiki run-native
make -C scimark SHIKI=/path/to/shiki run-wasm
make -C scimark run-go        # Go 参照実装
make -C scimark run-python    # Python 参照実装（PYTHON=pypy3 で PyPy）
```

### 2. ADBench サブセット (`adbench/`)
GMM・Bundle Adjustment・2層 LSTM について Primal 実行時間・Reverse AD 勾配計算時間（Primal 比）・中心有限差分との最大誤差・HVP 時間を計測します。
```sh
make -C adbench SHIKI=/path/to/shiki run-native
make -C adbench run-go run-python
```

### 3. VerifyThis / DafnyBench (`verifythis/`)
`binary_search` / `dutch_national_flag` / `insertion_sort` / `max_element` / `kadane` / `ring_buffer` の6問を収録。
```sh
make -C verifythis SHIKI=/path/to/shiki test
make -C verifythis SHIKI=/path/to/shiki prove
```

### 4. One Billion Row Challenge (`1brc/`)
`Fs.open_reader` + `Io.read`（1 MiB チャンク）でストリーミング処理するため、`Fs.read_text` の 64 MiB 上限を超える巨大な `measurements.txt` でも動作します。
```sh
make -C 1brc gen-1m
make -C 1brc SHIKI=/path/to/shiki run-native
make -C 1brc run-go run-python
# 10M 行や 1B 行にする場合:
# python3 1brc/generate.py 10000000 1brc/measurements.txt
# 言語横断の比較（データは 1brc/target/ に生成）:
# SHIKI=/path/to/shiki python3 tools/compare_langs.py --filter 1brc --onebrc-rows 1000000
```

### 5. CLBG 未収録種目 (`clbg/`)
- `pidigits.shiki`: `std.exact.BigInt` で CLBG 標準の `N=10,000` 桁を求めます（`std.exact` は 1 MiB、約 100 万桁まで）。
- `fasta.shiki` / `reverse_complement.shiki` / `k_nucleotide.shiki` / `regex_redux.shiki`: 共通の `fasta_lib.shiki` からインメモリ生成するため Interpreter / Native / Wasm すべてでそのまま動作します。
```sh
make -C clbg SHIKI=/path/to/shiki run-native
make -C clbg run-go run-python
```

### 6. H2Oai db-benchmark (`db-benchmark/`)
1,000,000 行 × 5 列のテーブル（H2O の最小規模 1,000 万行の 10 分の 1）を生成し、GroupBy（Q1〜Q4）・Inner/Left Join（J1〜J2）・Filter+GroupMean（F1）を計測します。3実装の `N_ROWS`（Go は `nRows`）を 10,000,000 にすれば 1,000 万行でも動きます（Shiki はネイティブで約 2 分・約 10 GB、インタプリタで約 8 分）。
```sh
make -C db-benchmark SHIKI=/path/to/shiki run-native
make -C db-benchmark run-go run-python
```

### 7. Wasm ターゲット比較 (`wasm/`)
- `wasm_micro.shiki`: `Async` / `Clock` / `Fs` を使わない純粋カーネル（WASI p1 / WASI p2 / WasmGC すべてで動作）
- `compare_targets.py`: 全 Wasm 対応ベンチマークを Interpreter / Native AOT / WASI p1 (`--target wasm`) / WASI p2 (`--target wasip2`) / WasmGC (`--target wasm-gc`) で実行し Markdown 比較表を出力
  - WASI p1 / p2 は Wasmtime 51+（`-W gc=y,function-references=y,exceptions=y,max-wasm-stack=8388608 --env=SHIKI_WASI_CLOCK=1`）で事前コンパイル済みの実行時間のみを計測します。`WASM_RUNNER=cli|python|shiki` や `WASM_TIMEOUT` で調整可能です。
```sh
make -C wasm SHIKI=/path/to/shiki compare
make -C wasm run-go run-python   # wasm_micro の Go / Python 参照実装
```

### 8. TechEmpower 軽量版 (`techempower/`)
`/plaintext`, `/json`, `/db`, `/fortunes`（HTML 自動エスケープ付き）を提供する HTTP サーバーと、SQLite シード・検証/負荷計測クライアントを同梱しています。Shiki v0.10.0 からは Linux 上で Native AOT ビルド（`serve-native`）にも対応しました。
```sh
# ターミナル 1: SQLite シード & サーバー起動（どれか1つ）
make -C techempower SHIKI=/path/to/shiki serve         # Shiki (Interpreter)
make -C techempower SHIKI=/path/to/shiki serve-native  # Shiki (Native AOT, Linux)
make -C techempower serve-go                           # Go 参照実装
make -C techempower serve-python                       # Python 参照実装

# ターミナル 2: 検証 & ベンチマーク（wrk → oha → Python クライアントの順に自動選択）
make -C techempower bench
make -C techempower bench BENCH_ARGS="--client wrk -d 10 -c 64"
```
- `bench.py` は最後に各エンドポイントの req/s をまとめて表示します。`--verify-only` で検証だけを行います。
- Python クライアントは数千 req/s で頭打ちになり、サーバーではなくクライアントの速さを測ってしまいます。そのため使うときは警告を出します。`wrk` か `oha` を入れてください。

## 実測結果サンプル（`shiki 0.10.0`）

詳細な分析・グラフ・計算量スケール検証（$O(N)$ vs $O(N^2)$）は **[2026-12-25 ベンチマーク・スケール検証レポート](reports/2026-12-25-v0.10.0-benchmark.md)** を参照してください。

計測環境: Intel Xeon 2.30 GHz（4コア）・RAM 15 GiB・Linux x86-64 / `shiki 0.10.0`（`shiki-lang` タグ `v0.10.0` / `d8ac2aa`、Stage 2 セルフホスト + Native/WASI プロバイダー）/ Go 1.24.3 / MoonBit `moonc v1.0.0-rc3`（`moon 0.1.20261218`、`native` / `wasm-gc` / `wasm` via `moonrun`）/ Node.js 24.24.0（V8 13.6、標準ライブラリ `node:http`・`node:sqlite` のみ）/ CPython 3.12.16 / PyPy 7.3.15（Python 3.9.18）/ Wasmtime 51.0.0 / Z3 4.8.12 / wrk 4.1.0。サーバーと負荷クライアントは同じマシンで動かしています。

### 言語横断比較（`tools/compare_langs.py --repeat 3 --check`、3回の最良値）

| Benchmark | Shiki interp | Shiki native | Go 1.24 | MoonBit native | MoonBit wasm-gc | MoonBit wasm | Node.js 24 | CPython 3.12 | PyPy 7.3 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `wasm/wasm_micro` | 2.508s | 0.430s | 0.084s | 0.095s | 0.189s | 0.311s | 0.325s | 3.819s | 0.426s |
| `scimark/scimark` | 36.34 MFLOPS | 148.26 MFLOPS | 1019.26 MFLOPS | 865.66 MFLOPS | 713.31 MFLOPS | 494.21 MFLOPS | 591.36 MFLOPS | 19.35 MFLOPS | 422.70 MFLOPS |
| `scimark/julia_micro` | 3.408s | 0.798s | 0.166s | 0.059s | 0.208s | 0.534s | 0.381s | 9.017s | 0.500s |
| `adbench/adbench` | 0.946s | 0.091s | 0.022s | 0.015s | 0.072s | 0.074s | 0.168s | 0.313s | 0.445s |
| `clbg/pidigits`（N=10,000） | 5.973s | 15.253s | 4.975s | 5.570s | 26.077s | 14.287s | 16.772s | 9.327s | 8.390s |
| `clbg/fasta` | 1.409s | 0.094s | 0.014s | 0.016s | 0.038s | 0.042s | 0.120s | 0.233s | 0.141s |
| `clbg/reverse_complement` | 1.533s | 0.185s | 0.018s | 0.023s | 0.059s | 0.071s | 0.155s | 0.235s | 0.164s |
| `clbg/k_nucleotide` | 3.250s | 1.956s | 0.088s | 0.130s | 0.241s | 0.228s | 0.259s | 0.525s | 0.313s |
| `clbg/regex_redux` | 1.365s | **0.065s** | 0.294s | 1.541s | 0.871s | 4.470s | 0.124s | 0.225s | 0.232s |
| `db-benchmark/db_benchmark`（100万行） | 11.589s | 3.677s | 0.947s | 1.521s | 2.092s | 3.473s | 1.612s | 6.734s | 2.604s |
| `1brc/onebrc`（10万行） | 1.933s | 0.315s | 0.011s | 0.017s | 1.401s | 0.077s | 0.117s | 0.146s | 0.103s |
| `1brc/onebrc`（100万行、`--onebrc-rows 1000000`） | 3.767s | 3.171s | 0.068s | 0.139s | 13.069s | 0.530s | 0.442s | 1.186s | 0.376s |

- 時間はプロセス全体の経過時間（起動を含む、小さいほど高速）で、SciMark だけは Composite MFLOPS（大きいほど高速）です。Shiki インタプリタの時間には構文解析と型検査も含まれます。
- すべての実装（Shiki / Go / MoonBit 3ターゲット / Node.js / CPython / PyPy）の出力が `tools/expected/` と一致しています。
- Shiki Native AOT は `regex_redux`（`0.065s`）で全 9 実装中 1 位、`adbench`（`0.091s`）と `fasta`（`0.094s`）でも Node.js 24 や Python 勢を上回り、`db-benchmark`（`3.677s`）は CPython の **1.8 倍高速**です。
- MoonBit Native は `julia_micro`（`0.059s`）・`adbench`（`0.015s`）で全実装中 1 位、`wasm_micro`・`scimark`・`fasta`・`pidigits` でも Go に肉薄しました。MoonBit Wasm は `.wasm` サイズが **6.7〜36 KiB**（`regex_redux` のみ 167〜190 KiB）と極めて小さく、数値・DataFrame では `wasm-gc`、BigInt・ファイル I/O（`1brc`）では線形メモリ `wasm` が優位でした。
- `pidigits`（N=10,000）は Stage 2 Native が `libshiki_providers.a` 境界越しに `std.exact.BigInt` を呼ぶため、インタプリタ（`5.973s`）より遅く出ています（`15.253s`、[shiki-lang#777](https://github.com/ks250206/shiki-lang/issues/777)）。`k_nucleotide` や `1brc` の `Map` / 文字列更新も引き続き最適化余地があります（[shiki-lang#437](https://github.com/ks250206/shiki-lang/issues/437)）。

### マルチターゲット横断比較（Shiki WASI / WasmGC & MoonBit Wasm）

| Benchmark | Shiki Interp | Shiki Native | Shiki WASI p1 | p1 Size | Shiki WASI p2 | p2 Size | MoonBit Wasm-GC | Mbt GC Size | MoonBit Wasm | Mbt Wasm Size |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `wasm/wasm_micro` | 2.553s | 0.529s | 0.430s | 61 KiB *(GC: 14 KiB)* | 0.311s | 66 KiB | **0.189s** | **6.7 KiB** | 0.311s | 8.6 KiB |
| `scimark/scimark` | 35.32 MFLOPS | 146.68 MFLOPS | 202.90 MFLOPS | 216 KiB | 191.49 MFLOPS | 223 KiB | **713.31 MFLOPS** | **18.3 KiB** | 494.21 MFLOPS | 20.4 KiB |
| `scimark/julia_micro` | 4.598s | 0.772s | 0.713s | 137 KiB | 0.762s | 143 KiB | **0.208s** | **9.6 KiB** | 0.534s | 12.8 KiB |
| `adbench/adbench` | 1.216s | 0.186s | **0.055s** | 696 KiB | **0.056s** | 702 KiB | 0.072s | **35.9 KiB** | 0.074s | 43.6 KiB |
| `clbg/pidigits`（10k） | 6.079s | 16.140s | TIMEOUT (>60s) | 6142 KiB | TIMEOUT (>60s) | 6149 KiB | 26.077s | **14.0 KiB** | **14.287s** | 20.6 KiB |
| `clbg/fasta` | 1.386s | 0.095s | 0.164s | 82 KiB | 0.157s | 88 KiB | **0.038s** | **8.8 KiB** | 0.042s | 11.2 KiB |
| `clbg/reverse_complement` | 1.501s | 0.187s | 19.160s | 134 KiB | 18.721s | 140 KiB | **0.059s** | **10.6 KiB** | 0.071s | 14.1 KiB |
| `clbg/k_nucleotide` | 4.689s | 1.996s | TIMEOUT (>60s) | 157 KiB | TIMEOUT (>60s) | 163 KiB | 0.241s | **15.3 KiB** | **0.228s** | 19.7 KiB |
| `clbg/regex_redux` | 1.336s | 0.065s | **0.260s** | 6145 KiB | 0.273s | 6152 KiB | 0.871s | 189.6 KiB | 4.470s | **167.2 KiB** |
| `db-benchmark`（1M） | 11.393s | 3.772s | 15.882s | 521 KiB | 15.819s | 527 KiB | **2.092s** | **28.8 KiB** | 3.473s | 33.2 KiB |
| `1brc/onebrc`（1M） | 3.767s | 3.171s | 2.260s | 257 KiB | 2.252s | 273 KiB | 13.069s | **25.7 KiB** | **0.530s** | 36.5 KiB |

- Shiki WASI p1 / p2 は Wasmtime 51.0.0（`-W gc=y,function-references=y,exceptions=y,max-wasm-stack=8388608 --env=SHIKI_WASI_CLOCK=1`）で事前コンパイル済みの実行時間のみ計測。`adbench`（`0.055s`）と `regex_redux`（`0.260s`）では MoonBit Wasm をも上回りました。Shiki WasmGC（Node 24）は `wasm_micro` で 14 KiB / steady `0.420s`。
- 一方、Shiki WASI の `reverse_complement`（$\alpha=2.00$）と `k_nucleotide`（$\alpha=1.97$）は $O(N^2)$ スケーリングになり、`pidigits`（$\alpha=2.39$）も WASI リアクター経由で急激に悪化します（[shiki-lang#775](https://github.com/ks250206/shiki-lang/issues/775)・[#777](https://github.com/ks250206/shiki-lang/issues/777)、詳細は [2026-12-25 レポート](reports/2026-12-25-v0.10.0-benchmark.md#6-スケール検証計算量-on--on-log-n--on2-の実測比較)）。

### TechEmpower（`bench.py --client wrk`、`wrk -t4 -c32 -d5s`、単位 req/s）

| Endpoint | Shiki Interp | Shiki Native AOT | Go 1.24 | Node.js 24 | CPython 3.12 | PyPy 7.3 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `/plaintext` | 23,354 | **42,610** | 59,558 | 16,223 | 4,687 | 8,139 |
| `/json` | 22,545 | **35,841** | 58,903 | 15,651 | 4,052 | 9,730 |
| `/db` | 3,317 | **4,501** | 23,023 | 8,506 | 2,113 | 6,354 |
| `/fortunes` | 2,665 | **2,235** | 10,450 | 5,802 | 666 | 2,064 |

- Shiki Native AOT は `/plaintext`（**42,610 req/s**）と `/json`（**35,841 req/s**）で Node.js 24 の **2.3〜2.6 倍**・CPython の **8.8〜9.1 倍**（Go の 61〜72%）を達成。`/db`・`/fortunes` はプリペアドステートメントを再利用する Node.js 24 が Shiki Native の 1.9〜2.6 倍高速でした（[shiki-lang#776](https://github.com/ks250206/shiki-lang/issues/776)）。

### VerifyThis（`make prove`）

全6ファイル・16関数すべて `verified`（`binary_search` 0.380s / `dutch_national_flag` 0.661s / `insertion_sort` 0.222s / `max_element` 0.231s / `kadane` 0.247s / `ring_buffer` 0.269s）。

### スケール検証サマリー（実測べき指数 $\alpha$, $T(N) \propto N^\alpha$）

| スイート（理論） | Shiki Interp | Shiki Native | Shiki WASI p1 | Go 1.24 | CPython 3.12 | PyPy 7.3 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `1brc` ($O(N)$) | 0.99 ($O(N)$) | 0.91 ($O(N)$) | 1.03 ($O(N)$) | 0.98 ($O(N)$) | 1.00 ($O(N)$) | 0.72* ($O(N)$) |
| `db-benchmark` ($O(N)$) | 0.96 ($O(N)$) | 1.01 ($O(N)$) | 0.98 ($O(N)$) | 0.92 ($O(N)$) | 1.02 ($O(N)$) | 1.00 ($O(N)$) |
| `clbg/fasta` ($O(N)$) | 0.99 ($O(N)$) | 1.02 ($O(N)$) | 1.07 ($O(N)$) | 0.99 ($O(N)$) | 1.00 ($O(N)$) | 0.51* ($O(N)$) |
| `clbg/reverse_complement` ($O(N)$) | 0.97 ($O(N)$) | 1.00 ($O(N)$) | **2.00 ($O(N^2)$)** | 1.00 ($O(N)$) | 1.02 ($O(N)$) | 0.97 ($O(N)$) |
| `clbg/k_nucleotide` ($O(N \log K)$) | 1.06 ($O(N)$) | 1.02 ($O(N)$) | **1.97 ($O(N^2)$)** | 1.04 ($O(N)$) | 1.02 ($O(N)$) | 0.62* ($O(N)$) |
| `clbg/pidigits` ($O(N^2)$) | 1.30† ($O(N^2)$) | 1.32† ($O(N^2)$) | **2.39 ($O(N^{2.4})$)** | 1.95 ($O(N^2)$) | 2.04 ($O(N^2)$) | 1.82 ($O(N^2)$) |

詳細グラフとステージ別分析は [`reports/2026-12-25-v0.10.0-benchmark.md`](reports/2026-12-25-v0.10.0-benchmark.md) を参照してください。

## 制約と注意

- **問題サイズ:**
  - pidigits は CLBG 標準の N=10,000、db-benchmark は 100 万行（H2O の最小規模 1,000 万行の 10 分の 1）です。
  - fasta（N=50,000）や regex-redux などは、インタプリタでも数秒で終わるように本家より小さくしています。数十ミリ秒で終わるため、起動時間の比重が大きくなります。本家の数字（CLBG の fasta は N=25,000,000 など）とは直接比べられません。
- **Shiki 側の既知の課題:**
  - db-benchmark を 1,000 万行にすると、Shiki は約 10 GB のメモリを使います（[shiki-lang#436](https://github.com/ks250206/shiki-lang/issues/436)）。`read_csv` の入力は 16 MiB までなので、1,000 万行の CSV は読めません。
  - `Map` は順序付きの B-tree で、ハッシュの索引がありません（[shiki-lang#437](https://github.com/ks250206/shiki-lang/issues/437)）。
  - WASI（WasmGC ベース）の配列伸長・コレクション更新はインプレース最適化されないため、`reverse_complement`・`k_nucleotide` のようなループ更新は $O(N^2)$ になります。
  - `std.exact` の上限近く（数十万桁以上）の `Rational` と `gcd` は、GCD が桁数の 2 乗に比例するので遅くなります（[shiki-lang#435](https://github.com/ks250206/shiki-lang/issues/435)）。
- **TechEmpower:** Shiki v0.10.0 では Linux Native AOT でのビルド・実行に対応しました。負荷クライアントは `wrk` か `oha` を使ってください。Python の簡易クライアントでは数千 req/s で頭打ちになります。
- **参照実装の位置づけ:** Go / Python 版は「同じ処理を各言語の標準ライブラリだけで素直に書いたもの」で、各言語の最速実装ではありません（CLBG の最速版のような並列化や SIMD は使っていません）。

## CI

GitHub Actions（`.github/workflows/ci.yml`）で次を確かめます。

- **Go:** `gofmt`、`go vet`、全ベンチマークの出力の照合、TechEmpower Go サーバーの検証
- **Python:** CPython 3.9 / 3.13 と PyPy で、全ベンチマークの出力の照合と TechEmpower Python サーバーの検証
- **Shiki:** `shiki-lang` の main をビルドし、全18ファイルの型検査、VerifyThis の `test` と `prove`、インタプリタの出力の照合

## ライセンス

MIT License（[LICENSE](LICENSE)）
