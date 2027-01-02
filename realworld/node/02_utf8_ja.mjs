import { performance } from "node:perf_hooks";

const MASK = 0x7fffffff;

function makeDocs(n) {
  const parts = [
    "次世代のプログラミング言語「Shiki」は 安全性 & 高速性 を両立します <検証済み>",
    "日本語のテキスト処理では マルチバイトUTF-8 と「正規表現」の性能が重要です",
    "コンパイラ最適化「インライン展開」と「ループ最適化」で 実行時間 < 10ms を実現",
    "データ分析基盤の構築には「高速パース」と 'HTMLエスケープ' & \"JSON出力\" が不可欠",
    "並行処理ランタイム「非同期タスク」は 低レイテンシ & 高スループット を目指す",
    "形式検証ツール「Z3ソルバ」により 境界チェック & 契約違反 を事前に検出します",
    "クラウド環境では「コンテナ起動」と 小型バイナリ < 1MB が運用コストを下げる",
    "機械学習パイプライン「自動微分」では テンソル演算 & 勾配計算 を高速に実行する",
  ];
  const out = new Array(n);
  for (let i = 0; i < n; i++) {
    const a = parts[i % 8];
    const b = parts[(i * 3 + 1) % 8];
    out[i] = `${a} ${b} #${i % 97}`;
  }
  return out;
}

const ESC_MAP = {
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
};

function htmlEscape(s) {
  return s.replace(/[&<>"']/g, (ch) => ESC_MAP[ch]);
}

function runJaTokenizeFreq(docs) {
  const freq = new Map();
  let totalTokens = 0;
  for (let i = 0; i < docs.length; i++) {
    const toks = docs[i].trim().split(/\s+/);
    totalTokens += toks.length;
    for (let j = 0; j < toks.length; j++) {
      const w = toks[j];
      freq.set(w, (freq.get(w) ?? 0) + 1);
    }
  }
  let maxC = 0;
  let uniqueC = freq.size;
  for (const [k, v] of freq) {
    if (v > maxC) maxC = v;
    uniqueC = (uniqueC + Buffer.byteLength(k, "utf8") * 3 + v) & MASK;
  }
  return (totalTokens + maxC * 7 + uniqueC) & MASK;
}

function runJaHtmlSlice(docs) {
  let acc = 0;
  for (let i = 0; i < docs.length; i++) {
    const d = docs[i];
    const esc = htmlEscape(d);
    const sub = d.slice(4, 24);
    acc =
      (acc +
        Buffer.byteLength(esc, "utf8") * 13 +
        Buffer.byteLength(sub, "utf8") * 7) &
      MASK;
  }
  return acc;
}

function runJaRegex(docs, re) {
  let acc = 0;
  for (let i = 0; i < docs.length; i++) {
    for (const m of docs[i].matchAll(re)) {
      acc = (acc + Buffer.byteLength(m[0], "utf8") + 1) & MASK;
    }
  }
  return acc;
}

function medianMs(samples) {
  samples.sort((a, b) => a - b);
  return samples[Math.floor(samples.length / 2)];
}

const docs = makeDocs(12000);
const re = /「([^」]+)」/g;

runJaTokenizeFreq(docs);
runJaHtmlSlice(docs);
runJaRegex(docs, re);

const t2a = [];
let c2a = 0;
for (let i = 0; i < 5; i++) {
  const s0 = performance.now();
  c2a = runJaTokenizeFreq(docs);
  t2a.push(performance.now() - s0);
}

const t2b = [];
let c2b = 0;
for (let i = 0; i < 5; i++) {
  const s0 = performance.now();
  c2b = runJaHtmlSlice(docs);
  t2b.push(performance.now() - s0);
}

const t2c = [];
let c2c = 0;
for (let i = 0; i < 5; i++) {
  const s0 = performance.now();
  c2c = runJaRegex(docs, re);
  t2c.push(performance.now() - s0);
}

console.log(`RESULT 2A_ja_tokenize_freq checksum=${c2a} median_ms=${medianMs(t2a).toFixed(6)}`);
console.log(`RESULT 2B_ja_html_slice checksum=${c2b} median_ms=${medianMs(t2b).toFixed(6)}`);
console.log(`RESULT 2C_ja_regex checksum=${c2c} median_ms=${medianMs(t2c).toFixed(6)}`);
