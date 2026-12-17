# benchmarks-shiki

[Shiki 言語](https://github.com/ks250206/shiki-lang) の性能・表現力・形式検証能力・マルチターゲット（Interpreter / Native AOT / Wasm）を多角的に評価するためのベンチマーク集です。

`shiki-lang` 本体に含まれる [LangArena](https://github.com/ks250206/shiki-lang/tree/main/benchmarks/langarena)（50種）ではカバーされていない領域を中心に、8つのスイートを収録しています。

## 収録スイート一覧

| # | ディレクトリ | ベンチマーク | 主な評価対象 | Interpreter | Native AOT | Wasm (WASI) |
| :-: | :--- | :--- | :--- | :-: | :-: | :-: |
| 1 | [`scimark/`](scimark/) | **SciMark 2.0** + **Julia Microbenchmarks** | FFT・SOR・Monte Carlo・疎行列積・LU・数値カーネル | ○ | ○ | ○ |
| 2 | [`adbench/`](adbench/) | **ADBench サブセット** (GMM / BA / LSTM) | 言語組み込み Reverse AD (`value_and_grad`)・HVP (`hvp`) | ○ | ○ | ○ |
| 3 | [`verifythis/`](verifythis/) | **VerifyThis / DafnyBench** (6問) | `shiki prove` (Z3) の検証時間・契約/不変条件表現力 | ○ (`test`/`prove`) | — | — |
| 4 | [`1brc/`](1brc/) | **One Billion Row Challenge (1BRC)** | `Fs.open_reader`/`Io.read` ストリーミング I/O・整数パース・`Map` 更新 | ○ | ○ | — (`Fs`) |
| 5 | [`clbg/`](clbg/) | **CLBG 未収録5種** (`pidigits`, `fasta`, `reverse-complement`, `k-nucleotide`, `regex-redux`) | `BigInt` (`std.exact`)・`std.regex`・バイト列・`Map` 頻度集計 | ○ | ○ | ○ |
| 6 | [`db-benchmark/`](db-benchmark/) | **H2Oai db-benchmark サブセット** | `std.data` DataFrame の GroupBy（低/高カーディナリティ・NULL）・Join・Filter | ○ | ○ | ○ |
| 7 | [`wasm/`](wasm/) | **Wasm Direct-Path Micro + 3ターゲット比較ハーネス** | Direct 経路（ADR 0155）および全 Wasm 対応スイートの Interpreter / Native / Wasm 横断計測 | ○ | ○ | ○ |
| 8 | [`techempower/`](techempower/) | **TechEmpower Web Framework Benchmarks 軽量版** | `std.http` / `std.web` / `std.html` + SQLite (`Sql.transaction`) の `/plaintext`, `/json`, `/db`, `/fortunes` | ○ | — (`Http`/`Db`) | — |

## 前提条件

- `shiki` CLI（`shiki-lang` で `cargo build --release --locked`、およびネイティブ/Wasm ビルド用に `shiki runtime fetch` 実行済み）
- `python3`（データ生成・Wasm 横断比較・TechEmpower 検証/負荷テスト用）
- `z3`（`verifythis/` で `shiki prove` を実行する場合）
- 任意: `wasmtime`（`wasm/compare_targets.py` で Wasm 単体実行を測る場合）、`wrk` または `oha`（`techempower/bench.py` で高負荷計測する場合）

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
```

## 各スイートの実行例

### 1. SciMark 2.0 & Julia Microbenchmarks (`scimark/`)
```sh
make -C scimark SHIKI=/path/to/shiki run-native
make -C scimark SHIKI=/path/to/shiki run-wasm
```

### 2. ADBench サブセット (`adbench/`)
GMM・Bundle Adjustment・2層 LSTM について Primal 実行時間・Reverse AD 勾配計算時間（Primal 比）・中心有限差分との最大誤差・HVP 時間を計測します。
```sh
make -C adbench SHIKI=/path/to/shiki run-native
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
# 10M 行や 1B 行にする場合:
# python3 1brc/generate.py 10000000 1brc/measurements.txt
```

### 5. CLBG 未収録種目 (`clbg/`)
- `pidigits.shiki`: `std.exact.BigInt`（4096桁上限のためデフォルト `N=500`）
- `fasta.shiki` / `reverse_complement.shiki` / `k_nucleotide.shiki` / `regex_redux.shiki`: 共通の `fasta_lib.shiki` からインメモリ生成するため Interpreter / Native / Wasm すべてでそのまま動作します。
```sh
make -C clbg SHIKI=/path/to/shiki run-native
```

### 6. H2Oai db-benchmark (`db-benchmark/`)
`std.data` の 1,048,576 セル上限に合わせて 100,000 行 × 5 列（500,000 セル）のテーブルを生成し、GroupBy（Q1〜Q4）・Inner/Left Join（J1〜J2）・Filter+GroupMean（F1）を計測します。
```sh
make -C db-benchmark SHIKI=/path/to/shiki run-native
```

### 7. Wasm ターゲット比較 (`wasm/`)
- `wasm_micro.shiki`: `Async` / `Clock` / `Fs` を使わない純粋カーネル（ADR 0155 の Wasm Direct 経路に乗る構成）
- `compare_targets.py`: 全 Wasm 対応ベンチマークを Interpreter / Native AOT / Wasm で実行し Markdown 比較表を出力
```sh
make -C wasm SHIKI=/path/to/shiki compare
```

### 8. TechEmpower 軽量版 (`techempower/`)
`/plaintext`, `/json`, `/db`, `/fortunes`（HTML 自動エスケープ付き）を提供する HTTP サーバーと、SQLite シード・検証/負荷計測クライアントを同梱しています。
```sh
# ターミナル 1: SQLite シード & サーバー起動
make -C techempower SHIKI=/path/to/shiki serve

# ターミナル 2: 検証 & ベンチマーク（wrk / oha があれば自動利用、なければ Python クライアント）
make -C techempower bench
```

## ライセンス

MIT License（[LICENSE](LICENSE)）
