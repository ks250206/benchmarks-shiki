// Command reverse_complement is the Go reference for
// clbg/reverse_complement.shiki: it reverse-complements every record of the
// in-memory CLBG FASTA text, 60 bases per output line.
package main

import (
	"fmt"
	"strconv"
	"strings"
	"time"

	"github.com/ks250206/benchmarks-shiki/clbg/go/fastalib"
)

func makeComplementTable() *[256]byte {
	var tbl [256]byte
	for i := range tbl {
		tbl[i] = byte(i)
	}
	// A/a->T, T/t->A, U/u->A, C/c->G, G/g->C, M/m->K, K/k->M, R/r->Y,
	// Y/y->R, W/w->W, S/s->S, V/v->B, B/b->V, H/h->D, D/d->H, N/n->N
	const from = "ATUCGMKRYWSVBHDNatucgmkrywsvbhdn"
	const to = "TAAGCKMYRWSBVDHNTAAGCKMYRWSBVDHN"
	for i := 0; i < len(from); i++ {
		tbl[from[i]] = to[i]
	}
	return &tbl
}

// reverseComplementSeq complements raw in reverse order and splits the result
// into lines of 60 bytes joined by "\n" (no trailing newline).
func reverseComplementSeq(raw []byte, tbl *[256]byte) string {
	n := len(raw)
	rc := make([]byte, n)
	for i, c := range raw {
		rc[n-1-i] = tbl[c]
	}
	var b strings.Builder
	b.Grow(n + n/60)
	for i := 0; i < n; i += 60 {
		if i > 0 {
			b.WriteByte('\n')
		}
		b.Write(rc[i:min(i+60, n)])
	}
	return b.String()
}

func reverseComplement(fastaText string) string {
	tbl := makeComplementTable()
	var out []string
	curHeader := ""
	var seq []byte

	for _, line := range strings.Split(fastaText, "\n") {
		if strings.HasPrefix(line, ">") {
			if curHeader != "" {
				out = append(out, curHeader, reverseComplementSeq(seq, tbl))
				seq = seq[:0]
			}
			curHeader = line
		} else if line != "" {
			seq = append(seq, line...)
		}
	}
	if curHeader != "" {
		out = append(out, curHeader, reverseComplementSeq(seq, tbl))
	}
	return strings.Join(out, "\n") + "\n"
}

func main() {
	n := 50000

	sample := reverseComplement(">TEST\nACGTacgt\n")
	if sample != ">TEST\nACGTACGT\n" {
		panic("assertion failed: reverse_complement self-test")
	}

	input := fastalib.GenerateFasta(n)
	start := time.Now()
	output := reverseComplement(input)
	elapsed := time.Since(start).Seconds()

	fmt.Println("reverse-complement(N=" + strconv.Itoa(n) + "): bytes=" + strconv.Itoa(len(output)) + ", elapsed=" + strconv.FormatFloat(elapsed, 'f', 4, 64) + " s")
}
