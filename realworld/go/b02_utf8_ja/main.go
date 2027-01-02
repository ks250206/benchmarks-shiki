package main

import (
	"fmt"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"
)

const mask int64 = 0x7FFFFFFF

func makeDocs(n int) []string {
	parts := []string{
		"次世代のプログラミング言語「Shiki」は 安全性 & 高速性 を両立します <検証済み>",
		"日本語のテキスト処理では マルチバイトUTF-8 と「正規表現」の性能が重要です",
		"コンパイラ最適化「インライン展開」と「ループ最適化」で 実行時間 < 10ms を実現",
		"データ分析基盤の構築には「高速パース」と 'HTMLエスケープ' & \"JSON出力\" が不可欠",
		"並行処理ランタイム「非同期タスク」は 低レイテンシ & 高スループット を目指す",
		"形式検証ツール「Z3ソルバ」により 境界チェック & 契約違反 を事前に検出します",
		"クラウド環境では「コンテナ起動」と 小型バイナリ < 1MB が運用コストを下げる",
		"機械学習パイプライン「自動微分」では テンソル演算 & 勾配計算 を高速に実行する",
	}
	out := make([]string, 0, n)
	for i := 0; i < n; i++ {
		a := parts[i%8]
		b := parts[(i*3+1)%8]
		out = append(out, a+" "+b+" #"+strconv.Itoa(i%97))
	}
	return out
}

func htmlEscape(s string) string {
	var sb strings.Builder
	sb.Grow(len(s) + 16)
	for i := 0; i < len(s); i++ {
		switch s[i] {
		case '&':
			sb.WriteString("&amp;")
		case '<':
			sb.WriteString("&lt;")
		case '>':
			sb.WriteString("&gt;")
		case '"':
			sb.WriteString("&quot;")
		case '\'':
			sb.WriteString("&#39;")
		default:
			sb.WriteByte(s[i])
		}
	}
	return sb.String()
}

func runeSlice(s string, start, end int) string {
	byteStart := len(s)
	byteEnd := len(s)
	idx := 0
	for i := 0; i < len(s); {
		if idx == start {
			byteStart = i
		}
		if idx == end {
			byteEnd = i
			break
		}
		_, sz := utf8.DecodeRuneInString(s[i:])
		i += sz
		idx++
	}
	if byteStart > byteEnd {
		return ""
	}
	return s[byteStart:byteEnd]
}

func runJaTokenizeFreq(docs []string) int64 {
	freq := make(map[string]int64, 128)
	var totalTokens int64
	for _, d := range docs {
		toks := strings.Fields(d)
		totalTokens += int64(len(toks))
		for _, w := range toks {
			freq[w]++
		}
	}
	var maxC int64
	uniqueC := int64(len(freq))
	for k, v := range freq {
		if v > maxC {
			maxC = v
		}
		uniqueC = (uniqueC + int64(len(k))*3 + v) & mask
	}
	return (totalTokens + maxC*7 + uniqueC) & mask
}

func runJaHtmlSlice(docs []string) int64 {
	var acc int64
	for _, d := range docs {
		esc := htmlEscape(d)
		sub := runeSlice(d, 4, 24)
		acc = (acc + int64(len(esc))*13 + int64(len(sub))*7) & mask
	}
	return acc
}

func runJaRegex(docs []string, re *regexp.Regexp) int64 {
	var acc int64
	for _, d := range docs {
		ms := re.FindAllString(d, -1)
		for _, m := range ms {
			acc = (acc + int64(len(m)) + 1) & mask
		}
	}
	return acc
}

func medianMs(samples []int64) float64 {
	slices.Sort(samples)
	return float64(samples[len(samples)/2]) / 1e6
}

func main() {
	docs := makeDocs(12000)
	re := regexp.MustCompile("「([^」]+)」")

	_ = runJaTokenizeFreq(docs)
	_ = runJaHtmlSlice(docs)
	_ = runJaRegex(docs, re)

	t2a := make([]int64, 0, 5)
	var c2a int64
	for range 5 {
		s0 := time.Now()
		c2a = runJaTokenizeFreq(docs)
		t2a = append(t2a, time.Since(s0).Nanoseconds())
	}

	t2b := make([]int64, 0, 5)
	var c2b int64
	for range 5 {
		s0 := time.Now()
		c2b = runJaHtmlSlice(docs)
		t2b = append(t2b, time.Since(s0).Nanoseconds())
	}

	t2c := make([]int64, 0, 5)
	var c2c int64
	for range 5 {
		s0 := time.Now()
		c2c = runJaRegex(docs, re)
		t2c = append(t2c, time.Since(s0).Nanoseconds())
	}

	fmt.Printf("RESULT 2A_ja_tokenize_freq checksum=%d median_ms=%.6f\n", c2a, medianMs(t2a))
	fmt.Printf("RESULT 2B_ja_html_slice checksum=%d median_ms=%.6f\n", c2b, medianMs(t2b))
	fmt.Printf("RESULT 2C_ja_regex checksum=%d median_ms=%.6f\n", c2c, medianMs(t2c))
}
