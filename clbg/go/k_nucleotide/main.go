// Command k_nucleotide is the Go reference for clbg/k_nucleotide.shiki: it
// extracts >THREE from the in-memory CLBG FASTA text and counts 1-mer, 2-mer
// and target oligo frequencies with a hash map per k.
package main

import (
	"fmt"
	"sort"
	"strconv"
	"strings"
	"time"

	"github.com/ks250206/benchmarks-shiki/clbg/go/fastalib"
)

func extractThree(fastaText string) string {
	inThree := false
	var parts []string
	for _, line := range strings.Split(fastaText, "\n") {
		if strings.HasPrefix(line, ">THREE") {
			inThree = true
		} else if strings.HasPrefix(line, ">") {
			inThree = false
		} else if inThree && line != "" {
			parts = append(parts, strings.ToUpper(line))
		}
	}
	return strings.Join(parts, "")
}

// countKmers counts every length-k substring of seq (ASCII, so byte offsets
// equal character offsets).
func countKmers(seq string, k int) map[string]int {
	n := len(seq)
	counts := make(map[string]int)
	if n < k {
		return counts
	}
	for i := 0; i <= n-k; i++ {
		counts[seq[i:i+k]]++
	}
	return counts
}

type merCount struct {
	mer string
	cnt int
}

func printFrequencies(seq string, k int) {
	counts := countKmers(seq, k)
	total := float64(len(seq) - k + 1)
	pairs := make([]merCount, 0, len(counts))
	for mer, cnt := range counts {
		pairs = append(pairs, merCount{mer, cnt})
	}
	// Same order as sorting (-count, mer) tuples ascending.
	sort.Slice(pairs, func(i, j int) bool {
		if pairs[i].cnt != pairs[j].cnt {
			return pairs[i].cnt > pairs[j].cnt
		}
		return pairs[i].mer < pairs[j].mer
	})
	for _, p := range pairs {
		pct := float64(p.cnt) * 100.0 / total
		fmt.Println(p.mer + " " + strconv.FormatFloat(pct, 'f', 3, 64))
	}
	fmt.Println("")
}

func main() {
	n := 25000

	input := fastalib.GenerateFasta(n)
	start := time.Now()
	seq := extractThree(input)
	printFrequencies(seq, 1)
	printFrequencies(seq, 2)

	targets := []string{"GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT"}
	for _, target := range targets {
		counts := countKmers(seq, len(target))
		c := counts[target]
		fmt.Println(strconv.Itoa(c) + "\t" + target)
	}
	elapsed := time.Since(start).Seconds()
	fmt.Println("k-nucleotide(N=" + strconv.Itoa(n) + "): elapsed=" + strconv.FormatFloat(elapsed, 'f', 4, 64) + " s")
}
