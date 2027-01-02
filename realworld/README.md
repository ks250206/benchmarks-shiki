# Real-World 4-Language Benchmark Suite (`realworld/`)

アルゴリズム系マイクロベンチマーク（LangArena / `lang-bench` / Core 8）では測りきれない**実用アプリケーション開発上の 5 つの盲点**を、**Shiki (`v0.15.2` Native AOT) / Rust (`1.100.0` `-O3`) / Go (`1.24.3`) / Node.js (`v22.23.5`)** の 4 言語で完全同一ロジック・チェックサム 100% 一致のもと比較するベンチマークスイートです。

## 5 つの計測軸

| # | ベンチマーク | 計測内容 | 出力チェックサム |
| :-: | :--- | :--- | ---: |
| 1 | `01_abstraction` | 40 万件 `Order` 構造体に対する **1A 手書きループ** vs **1B `iter().filter().map().fold()` + `Result`/`?`** vs **1C `dyn Trait` / Interface 動的ディスパッチ**（抽象化ペナルティ `1B/1A`・`1C/1A`） | `1667385924` (全3種同一) |
| 2 | `02_utf8_ja` | 日本語マルチバイト UTF-8 文書 12,000 件に対する **2A 空白トークン化 + Map 頻度集計**・**2B HTML エスケープ + 文字インデックス `substring(4, 24)`**・**2C 正規表現 `「([^」]+)」` 抽出** | `366491` / `41416880` / `579000` |
| 3 | `03_concurrent_rc` | 共有設定 512 件 + 127 ノード二分木の生成/破棄 8,000 ジョブでの **3A 単一スレッド vs 4 ワーカー並列**（Shiki の atomic RC 切替・スケーリング）および **3B 511 ノード木 + 32 件 Map のリクエスト単位 p50/p95/p99/max 遅延**（RC vs GC テールレイテンシ） | `1500902591` / `82340661` |
| 4 | `04_db_json_html` | SQLite (`realworld.sqlite3`: ユーザー 500 名・注文 2,483 件) に対する 1,000 リクエストの **2 クエリ発行 → 行マッピング → HTML エスケープ描画 → JSON エンコード** 一気通貫パイプライン（総時間・req/s・p50/p99 µs） | `385002336` |
| 5 | ビルド体験 | 4 バイナリのビルド時間・`strip` 後バイナリサイズ（Shiki / Rust / Go） | — |

## 再現方法

```bash
cd realworld
python3 seed_db.py                   # realworld.sqlite3 を決定的シードで生成
SHIKI_BIN=/path/to/shiki python3 run_all.py
python3 gen_chart.py                 # SVG グラフを再生成
```

- 実行結果は `reports/data/2027-01-02-realworld-4lang.json` に保存され、全 10 指標で 4 言語のチェックサムが 1 ビットでも異なると即座にアサート失敗します。
- SQLite は Shiki・Rust・Go すべて同一のシステム `libsqlite3`（Node.js は組み込み `node:sqlite`）を使用し、外部ネットワーク不要で再現可能です。
