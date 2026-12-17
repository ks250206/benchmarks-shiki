# benchmarks-shiki

[Shiki 言語](https://github.com/ks250206/shiki-lang) の性能・表現力・形式検証能力・マルチターゲット（Interpreter / Native AOT / Wasm）を多角的に評価するためのベンチマーク集です。

`shiki-lang` 本体に含まれる [LangArena](https://github.com/ks250206/shiki-lang/tree/main/benchmarks/langarena)（50種）ではカバーされていない領域を中心に、8つのスイートを収録しています。VerifyThis を除く各ベンチマークには、比較の基準となる **Go 版と Python 版の参照実装**があり、Shiki と同じ結果を出すことを CI で確かめています（[参照実装](#go--python-参照実装)）。

## 収録スイート一覧

| # | ディレクトリ | ベンチマーク | 主な評価対象 | Interpreter | Native AOT | Wasm (WASI) | Go / Python 参照 |
| :-: | :--- | :--- | :--- | :-: | :-: | :-: | :-: |
| 1 | [`scimark/`](scimark/) | **SciMark 2.0** + **Julia Microbenchmarks** | FFT・SOR・Monte Carlo・疎行列積・LU・数値カーネル | ○ | ○ | ○ | ○ |
| 2 | [`adbench/`](adbench/) | **ADBench サブセット** (GMM / BA / LSTM) | 言語組み込み Reverse AD (`value_and_grad`)・HVP (`hvp`) | ○ | ○ | ○ | ○ |
| 3 | [`verifythis/`](verifythis/) | **VerifyThis / DafnyBench** (6問) | `shiki prove` (Z3) の検証時間・契約/不変条件表現力 | ○ (`test`/`prove`) | — | — | — |
| 4 | [`1brc/`](1brc/) | **One Billion Row Challenge (1BRC)** | `Fs.open_reader`/`Io.read` ストリーミング I/O・整数パース・`Map` 更新 | ○ | ○ | — (`Fs`) | ○ |
| 5 | [`clbg/`](clbg/) | **CLBG 未収録5種** (`pidigits`, `fasta`, `reverse-complement`, `k-nucleotide`, `regex-redux`) | `BigInt` (`std.exact`)・`std.regex`・バイト列・`Map` 頻度集計 | ○ | ○ | ○ | ○ |
| 6 | [`db-benchmark/`](db-benchmark/) | **H2Oai db-benchmark サブセット** | `std.data` DataFrame の GroupBy（低/高カーディナリティ・NULL）・Join・Filter | ○ | ○ | ○ | ○ |
| 7 | [`wasm/`](wasm/) | **Wasm Direct-Path Micro + 3ターゲット比較ハーネス** | Direct 経路（ADR 0155）および全 Wasm 対応スイートの Interpreter / Native / Wasm 横断計測 | ○ | ○ | ○ | ○ |
| 8 | [`techempower/`](techempower/) | **TechEmpower Web Framework Benchmarks 軽量版** | `std.http` / `std.web` / `std.html` + SQLite (`Sql.transaction`) の `/plaintext`, `/json`, `/db`, `/fortunes` | ○ | — (`Http`/`Db`) | — | ○ |

## 前提条件

- `shiki` CLI（`shiki-lang` で `cargo build --release --locked`、およびネイティブ/Wasm ビルド用に `shiki runtime fetch` 実行済み）
- Python 3.9 以上（データ生成・比較ツール・TechEmpower の検証/負荷テスト・Python 参照実装。参照実装は CPython と PyPy の両方で動きます）
- Go 1.22 以上（Go 参照実装。標準ライブラリだけを使い、TechEmpower の Go 版だけが SQLite ドライバ `modernc.org/sqlite` を取得します）
- `z3`（`verifythis/` で `shiki prove` を実行する場合）
- 任意: Wasm の実行だけを測るランタイム。`wasmtime` CLI か、`pip install wasmtime` で入る Python パッケージ（`wasm/compare_targets.py` が自動で使います）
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

# Shiki / Go / CPython / PyPy の横断比較表（出力の一致も確認）
make SHIKI=/path/to/shiki compare-langs

# Go / Python 参照実装が Shiki と同じ結果を出すかだけを確認（CI と同じ）
make check-ref
```

## Go / Python 参照実装

Shiki の数字が速いのか遅いのかを判断できるよう、VerifyThis を除く全ベンチマークに Go 版と Python 版を用意しています。

- **置き場所:** `<スイート>/go/<名前>/main.go` と `<スイート>/python/<名前>.py`。Go はリポジトリ直下の `go.mod` の1モジュールにまとめ、SQLite ドライバが要る `techempower/go/` だけ別モジュールにしています。
- **書き方の方針:**
  - 標準ライブラリだけを使います（NumPy・pandas などは使いません）。
  - 問題サイズ・データの生成（同じ LCG と種）・計測区間・反復の決め方は Shiki 版と同じです。
  - 数値カーネル（SciMark、Julia、wasm_micro、ADBench）はループ単位で書き写しています。文字列処理や集計（CLBG、1BRC、db-benchmark）は、同じ処理を各言語のふつうの書き方（`map`/`dict`、`strings.Builder`、`str.translate` など）で書いています。
  - 並列化はしていません。
- **個別の注意:**
  - ADBench は Go にも Python にも自動微分がないため、テープ式の逆モード自動微分を自前で実装しています。HVP は有限差分ではなく forward-over-reverse の正確な値です。
  - db-benchmark はデータフレームライブラリを使わず、`map`/`dict` とスライスで同じ表を作ります。
  - pidigits は Go が `math/big`、Python が組み込みの整数です。Shiki の `BigInt.div` に合わせて 0 方向に切り捨てて割ります。
  - TechEmpower の Go 版は `net/http` と `modernc.org/sqlite`（cgo 不要）、Python 版は `http.server` と `sqlite3` です。
- **結果の照合:** `tools/compare_langs.py` は各実装の標準出力から計測時間（と ADBench の `max_fd_err`、見出しの実装名）を伏せ、Shiki の出力から作った `tools/expected/` と比べます。CI は Go、CPython 3.9 / 3.13、PyPy、Shiki インタプリタの出力をこの期待出力と照合し、TechEmpower の3サーバーも `bench.py --verify-only` で確かめます。Shiki 側のベンチマークを変えたときは `SHIKI=... python3 tools/compare_langs.py --impl shiki-interp --update-expected` で期待出力を作り直してください。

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
- `wasm_micro.shiki`: `Async` / `Clock` / `Fs` を使わない純粋カーネル（ADR 0155 の Wasm Direct 経路に乗る構成）
- `compare_targets.py`: 全 Wasm 対応ベンチマークを Interpreter / Native AOT / Wasm で実行し Markdown 比較表を出力
  - Wasm の列は `shiki build --target wasm` を計測の外で済ませ、実行だけを測ります。ランタイムは `wasmtime` CLI（`wasmtime compile` で事前コンパイルし `wasmtime run --allow-precompiled` を計測）、なければ `wasmtime` Python パッケージ（`run_wasm.py` がコンパイルと実行を分けて計測）を使います。どちらもないときだけ `shiki run --target wasm`（ビルドとコンパイル込み）になり、表の見出しと注記にそう表示します。`WASM_RUNNER=cli|python|shiki` で選べます。
```sh
make -C wasm SHIKI=/path/to/shiki compare
make -C wasm run-go run-python   # wasm_micro の Go / Python 参照実装
```

### 8. TechEmpower 軽量版 (`techempower/`)
`/plaintext`, `/json`, `/db`, `/fortunes`（HTML 自動エスケープ付き）を提供する HTTP サーバーと、SQLite シード・検証/負荷計測クライアントを同梱しています。
```sh
# ターミナル 1: SQLite シード & サーバー起動（どれか1つ）
make -C techempower SHIKI=/path/to/shiki serve   # Shiki
make -C techempower serve-go                     # Go 参照実装
make -C techempower serve-python                 # Python 参照実装

# ターミナル 2: 検証 & ベンチマーク（wrk → oha → Python クライアントの順に自動選択）
make -C techempower bench
make -C techempower bench BENCH_ARGS="--client wrk -d 10 -c 64"
```
- `bench.py` は最後に各エンドポイントの req/s をまとめて表示します。`--verify-only` で検証だけを行います。
- Python クライアントは数千 req/s で頭打ちになり、サーバーではなくクライアントの速さを測ってしまいます。そのため使うときは警告を出します。`wrk` か `oha` を入れてください。

## 実測結果サンプル

計測環境: Intel Xeon 2.1 GHz（4コア）・Linux x86-64 / `shiki 1.44.0-dev`（shiki-lang `784291f`）/ Go 1.24.7 / CPython 3.13.18 / PyPy 7.3.15（Python 3.9）/ wasmtime 39.0.1 / Z3 4.8.12。サーバーと負荷クライアントは同じマシンで動かしています。

### 言語横断比較（`make compare-langs`、3回の最良値）

| Benchmark | Shiki interp | Shiki native | Go | CPython | PyPy |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `wasm/wasm_micro` | 1.085s | 0.169s | 0.059s | 1.954s | 0.290s |
| `scimark/scimark` | 62.62 MFLOPS | 456.99 MFLOPS | 1525.10 MFLOPS | 41.47 MFLOPS | 680.35 MFLOPS |
| `scimark/julia_micro` | 1.663s | 0.152s | 0.091s | 3.270s | 0.383s |
| `adbench/adbench` | 0.102s | 0.037s | 0.015s | 0.126s | 0.308s |
| `clbg/pidigits`（N=10,000） | 3.893s | 3.087s | 3.056s | 6.486s | 5.149s |
| `clbg/fasta` | 0.124s | 0.028s | 0.009s | 0.100s | 0.094s |
| `clbg/reverse_complement` | 0.183s | 0.039s | 0.012s | 0.108s | 0.120s |
| `clbg/k_nucleotide` | 1.527s | 0.529s | 0.047s | 0.187s | 0.227s |
| `clbg/regex_redux` | 0.074s | 0.023s | 0.173s | 0.123s | 0.178s |
| `db-benchmark/db_benchmark`（100万行） | 42.117s | 9.277s | 0.612s | 3.156s | 1.346s |
| `1brc/onebrc`（10万行） | 1.495s | 0.088s | 0.008s | 0.059s | 0.072s |
| `1brc/onebrc`（100万行、`--onebrc-rows 1000000`） | 14.861s | 0.833s | 0.048s | 0.421s | 0.266s |

- 時間はプロセス全体の経過時間（起動を含む、小さいほど高速）で、SciMark だけは Composite MFLOPS（大きいほど高速）です。Shiki インタプリタの時間には構文解析と型検査も含まれます。
- すべての実装の出力が `tools/expected/` と一致しています。
- Shiki のネイティブは、数値カーネル（wasm_micro・SciMark・Julia・ADBench）と fasta・reverse-complement・regex-redux では CPython より速く、Go と比べると 1.7〜3.3 倍の時間です（SciMark は MFLOPS が Go の約 3 分の 1）。regex-redux は Go の `regexp` が遅いため、Shiki のほうが速く出ます。
- pidigits（N=10,000）は、ネイティブが Go の `math/big` とほぼ同じ時間で、CPython の約 2 倍の速さです。
- 一方、`Map` と文字列を多用する集計（k-nucleotide・1BRC）と `std.data`（db-benchmark）は、ネイティブでも CPython の 1.5〜3 倍の時間がかかります（[shiki-lang#437](https://github.com/ks250206/shiki-lang/issues/437)、[#436](https://github.com/ks250206/shiki-lang/issues/436)）。

### 3ターゲット横断比較（`make compare-wasm`）

| Benchmark | Interpreter | Native AOT | Wasm (wasmtime, run only) | Wasm Size |
| :--- | ---: | ---: | ---: | ---: |
| `wasm/wasm_micro` | 1.092s | 0.158s | 0.306s | 1088 KiB |
| `scimark/scimark` | 66.58 MFLOPS | 505.64 MFLOPS | 323.29 MFLOPS | 1277 KiB |
| `scimark/julia_micro` | 1.724s | 0.157s | 0.262s | 1182 KiB |
| `adbench/adbench` | 0.105s | 0.033s | 0.055s | 1279 KiB |
| `clbg/pidigits` | 3.724s | 2.719s | 5.782s | 1480 KiB |
| `clbg/fasta` | 0.127s | 0.027s | 0.055s | 1425 KiB |
| `clbg/reverse_complement` | 0.246s | 0.053s | 0.064s | 1480 KiB |
| `clbg/k_nucleotide` | 1.533s | 0.545s | 0.913s | 1475 KiB |
| `clbg/regex_redux` | 0.073s | 0.025s | 0.043s | 2604 KiB |
| `db-benchmark` | 38.806s | 8.555s | 8.418s | 2471 KiB |

- Wasm は `wasmtime compile` で事前コンパイルしたモジュールの実行時間で、`shiki build --target wasm` とコンパイルは含みません。ネイティブの 1.0〜2.1 倍（SciMark は MFLOPS が約 0.64 倍）に収まります。

### TechEmpower（`bench.py --client wrk`、`wrk -t4 -c32 -d5s`、単位 req/s）

| Endpoint | Shiki（インタプリタ） | Go | CPython | PyPy |
| :--- | ---: | ---: | ---: | ---: |
| `/plaintext` | 20,000 | 132,559 | 9,873 | 15,035 |
| `/json` | 19,280 | 135,083 | 7,150 | 16,584 |
| `/db` | 8,039 | 58,434 | 3,020 | 13,218 |
| `/fortunes` | 2,853 | 24,795 | 1,039 | 3,138 |

- Shiki のサーバーは `Http`/`Database` を使うためインタプリタでしか動きません。それでも `/plaintext`・`/json` は CPython（`http.server`）より速く、Go の約 7 分の 1 です。Go・CPython・PyPy の列は shiki-lang `4b90df0` のときの計測で、Shiki の列だけ計り直しています。

### VerifyThis（`make prove`）

全6ファイル・16関数すべて `verified`（`binary_search` 0.837s / `dutch_national_flag` 0.367s / `insertion_sort` 0.131s / `max_element` 0.142s / `kadane` 0.142s / `ring_buffer` 0.162s）。

## 制約と注意

- **問題サイズ:**
  - pidigits は CLBG 標準の N=10,000、db-benchmark は 100 万行（H2O の最小規模 1,000 万行の 10 分の 1）です。
  - fasta（N=50,000）や regex-redux などは、インタプリタでも数秒で終わるように本家より小さくしています。数十ミリ秒で終わるため、起動時間の比重が大きくなります。本家の数字（CLBG の fasta は N=25,000,000 など）とは直接比べられません。
- **Shiki 側の既知の課題:**
  - db-benchmark を 1,000 万行にすると、Shiki は約 10 GB のメモリを使います（[shiki-lang#436](https://github.com/ks250206/shiki-lang/issues/436)）。`read_csv` の入力は 16 MiB までなので、1,000 万行の CSV は読めません。
  - `Map` は順序付きの B-tree で、ハッシュの索引がありません（[shiki-lang#437](https://github.com/ks250206/shiki-lang/issues/437)）。
  - `std.exact` の上限近く（数十万桁以上）の `Rational` と `gcd` は、GCD が桁数の 2 乗に比例するので遅くなります（[shiki-lang#435](https://github.com/ks250206/shiki-lang/issues/435)）。pidigits は整数の演算だけなので影響しません。
- **TechEmpower:** Shiki 版はインタプリタでしか動きません。負荷クライアントは `wrk` か `oha` を使ってください。Python の簡易クライアントでは数千 req/s で頭打ちになります。
- **参照実装の位置づけ:** Go / Python 版は「同じ処理を各言語の標準ライブラリだけで素直に書いたもの」で、各言語の最速実装ではありません（CLBG の最速版のような並列化や SIMD は使っていません）。

## CI

GitHub Actions（`.github/workflows/ci.yml`）で次を確かめます。

- **Go:** `gofmt`、`go vet`、全ベンチマークの出力の照合、TechEmpower Go サーバーの検証
- **Python:** CPython 3.9 / 3.13 と PyPy で、全ベンチマークの出力の照合と TechEmpower Python サーバーの検証
- **Shiki:** `shiki-lang` の main をビルドし、全18ファイルの型検査、VerifyThis の `test` と `prove`、インタプリタの出力の照合

## ライセンス

MIT License（[LICENSE](LICENSE)）
