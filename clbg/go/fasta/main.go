// Command fasta is the Go reference for clbg/fasta.shiki: it times generating
// the CLBG FASTA text in memory with the shared fastalib generator.
package main

import (
	"fmt"
	"strconv"
	"strings"
	"time"

	"github.com/ks250206/benchmarks-shiki/clbg/go/fastalib"
)

func main() {
	n := 50000

	check := fastalib.GenerateFasta(10)
	if !strings.HasPrefix(check, ">ONE Homo sapiens alu\nGGCCGGGCGCGGTGGCTCAC") {
		panic("assertion failed: generate_fasta(10) prefix")
	}

	start := time.Now()
	text := fastalib.GenerateFasta(n)
	elapsed := time.Since(start).Seconds()

	fmt.Println("fasta(N=" + strconv.Itoa(n) + "): bytes=" + strconv.Itoa(len(text)) + ", elapsed=" + strconv.FormatFloat(elapsed, 'f', 4, 64) + " s")
}
