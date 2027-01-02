use regex::Regex;
use std::collections::HashMap;
use std::hint::black_box;
use std::time::Instant;

const MASK: i64 = 0x7FFF_FFFF;

fn make_docs(n: usize) -> Vec<String> {
    let parts = [
        "次世代のプログラミング言語「Shiki」は 安全性 & 高速性 を両立します <検証済み>",
        "日本語のテキスト処理では マルチバイトUTF-8 と「正規表現」の性能が重要です",
        "コンパイラ最適化「インライン展開」と「ループ最適化」で 実行時間 < 10ms を実現",
        "データ分析基盤の構築には「高速パース」と 'HTMLエスケープ' & \"JSON出力\" が不可欠",
        "並行処理ランタイム「非同期タスク」は 低レイテンシ & 高スループット を目指す",
        "形式検証ツール「Z3ソルバ」により 境界チェック & 契約違反 を事前に検出します",
        "クラウド環境では「コンテナ起動」と 小型バイナリ < 1MB が運用コストを下げる",
        "機械学習パイプライン「自動微分」では テンソル演算 & 勾配計算 を高速に実行する",
    ];
    let mut out = Vec::with_capacity(n);
    for i in 0..n {
        let a = parts[i % 8];
        let b = parts[(i * 3 + 1) % 8];
        out.push(format!("{} {} #{}", a, b, i % 97));
    }
    out
}

fn html_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 16);
    for ch in s.chars() {
        match ch {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '"' => out.push_str("&quot;"),
            '\'' => out.push_str("&#39;"),
            _ => out.push(ch),
        }
    }
    out
}

#[inline(never)]
fn run_ja_tokenize_freq(docs: &[String]) -> i64 {
    let mut freq: HashMap<&str, i64> = HashMap::new();
    let mut total_tokens: i64 = 0;
    for d in docs {
        for w in d.split_whitespace() {
            total_tokens += 1;
            *freq.entry(w).or_insert(0) += 1;
        }
    }
    let mut max_c: i64 = 0;
    let mut unique_c: i64 = freq.len() as i64;
    for (k, v) in &freq {
        if *v > max_c {
            max_c = *v;
        }
        unique_c = (unique_c + (k.len() as i64) * 3 + *v) & MASK;
    }
    (total_tokens + max_c * 7 + unique_c) & MASK
}

#[inline(never)]
fn run_ja_html_slice(docs: &[String]) -> i64 {
    let mut acc: i64 = 0;
    for d in docs {
        let esc = html_escape(d);
        let mut ci = d.char_indices();
        let start = ci.nth(4).map(|(b, _)| b).unwrap_or(d.len());
        let end = ci.nth(19).map(|(b, _)| b).unwrap_or(d.len());
        let sub = &d[start..end];
        acc = (acc + (esc.len() as i64) * 13 + (sub.len() as i64) * 7) & MASK;
    }
    acc
}

#[inline(never)]
fn run_ja_regex(docs: &[String], re: &Regex) -> i64 {
    let mut acc: i64 = 0;
    for d in docs {
        for m in re.find_iter(d) {
            acc = (acc + (m.as_str().len() as i64) + 1) & MASK;
        }
    }
    acc
}

fn median_ms(mut samples: Vec<u128>) -> f64 {
    samples.sort_unstable();
    samples[samples.len() / 2] as f64 / 1_000_000.0
}

fn main() {
    let docs = make_docs(12_000);
    let re = Regex::new("「([^」]+)」").unwrap();

    // Warmup
    black_box(run_ja_tokenize_freq(&docs));
    black_box(run_ja_html_slice(&docs));
    black_box(run_ja_regex(&docs, &re));

    let mut t2a = Vec::with_capacity(5);
    let mut c2a = 0;
    for _ in 0..5 {
        let s0 = Instant::now();
        c2a = run_ja_tokenize_freq(black_box(&docs));
        t2a.push(s0.elapsed().as_nanos());
    }

    let mut t2b = Vec::with_capacity(5);
    let mut c2b = 0;
    for _ in 0..5 {
        let s0 = Instant::now();
        c2b = run_ja_html_slice(black_box(&docs));
        t2b.push(s0.elapsed().as_nanos());
    }

    let mut t2c = Vec::with_capacity(5);
    let mut c2c = 0;
    for _ in 0..5 {
        let s0 = Instant::now();
        c2c = run_ja_regex(black_box(&docs), &re);
        t2c.push(s0.elapsed().as_nanos());
    }

    println!("RESULT 2A_ja_tokenize_freq checksum={} median_ms={:.6}", c2a, median_ms(t2a));
    println!("RESULT 2B_ja_html_slice checksum={} median_ms={:.6}", c2b, median_ms(t2b));
    println!("RESULT 2C_ja_regex checksum={} median_ms={:.6}", c2c, median_ms(t2c));
}
