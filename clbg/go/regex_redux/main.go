// Command regex_redux is the Go reference for clbg/regex_redux.shiki: it
// strips FASTA headers/newlines from the in-memory CLBG FASTA text, counts the
// 9 canonical DNA regex variants and applies the 5 canonical IUB
// substitutions, sequentially, with the standard regexp package (RE2).
package main

import (
	"fmt"
	"regexp"
	"strconv"
	"time"

	"github.com/ks250206/benchmarks-shiki/clbg/go/fastalib"
)

func main() {
	n := 25000

	input := fastalib.GenerateFasta(n)
	start := time.Now()

	initialLen := len(input)
	seq := regexp.MustCompile(">[^\n]*\n|\n").ReplaceAllLiteralString(input, "")
	codeLen := len(seq)

	variants := []string{
		"agggtaaa|tttaccct",
		"[cgt]gggtaaa|tttaccc[acg]",
		"a[act]ggtaaa|tttacc[agt]t",
		"ag[act]gtaaa|tttac[agt]ct",
		"agg[act]taaa|ttta[agt]cct",
		"aggg[acg]aaa|ttt[cgt]ccct",
		"agggt[cgt]aa|tt[acg]accct",
		"agggta[cgt]a|t[acg]taccct",
		"agggtaa[cgt]|[acg]ttaccct",
	}
	for _, pat := range variants {
		matches := regexp.MustCompile(pat).FindAllString(seq, -1)
		fmt.Println(pat + " " + strconv.Itoa(len(matches)))
	}

	subs := []struct{ pat, repl string }{
		{"tHa[Nt]", "<4>"},
		{"aND|caN|Ha[DS]|WaS", "<3>"},
		{"a[NSt]|BY", "<2>"},
		{"<[^>]*>", "|"},
		{"\\|[^|][^|]*\\|", "-"},
	}
	transformed := seq
	for _, s := range subs {
		transformed = regexp.MustCompile(s.pat).ReplaceAllLiteralString(transformed, s.repl)
	}

	elapsed := time.Since(start).Seconds()
	fmt.Println("")
	fmt.Println(initialLen)
	fmt.Println(codeLen)
	fmt.Println(len(transformed))
	fmt.Println("regex-redux(N=" + strconv.Itoa(n) + "): elapsed=" + strconv.FormatFloat(elapsed, 'f', 4, 64) + " s")
}
