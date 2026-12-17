// Package fastalib is the Go reference for clbg/fasta_lib.shiki: the shared
// CLBG FASTA generator (exact CLBG LCG parameters and tables) used by the
// fasta, reverse_complement, k_nucleotide and regex_redux references.
package fastalib

import "strings"

const (
	im      = 139968
	ia      = 3877
	ic      = 29573
	lineLen = 60
)

// ALU is the CLBG repeat sequence used for the ">ONE" record.
const ALU = "GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGGGAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGAGACCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAAAATACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCAGCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCGGGAGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA"

type prob struct {
	ch byte
	p  float64
}

func makeCumulative(probs []prob) []prob {
	out := make([]prob, 0, len(probs))
	cp := 0.0
	for _, e := range probs {
		cp += e.p
		out = append(out, prob{e.ch, cp})
	}
	return out
}

// repeatFasta writes the header and n bytes of seq repeated cyclically,
// LINE_LEN bytes per line, each line terminated by "\n".
func repeatFasta(header, seq string, n int) string {
	var b strings.Builder
	b.Grow(len(header) + 1 + n + n/lineLen + 1)
	b.WriteString(header)
	b.WriteByte('\n')
	// Long enough that ext[pos:pos+take] never runs off the end for
	// pos < len(seq) and take <= lineLen.
	ext := strings.Repeat(seq, lineLen/len(seq)+2)
	pos := 0
	for remaining := n; remaining > 0; {
		take := min(remaining, lineLen)
		b.WriteString(ext[pos : pos+take])
		b.WriteByte('\n')
		pos = (pos + take) % len(seq)
		remaining -= take
	}
	return b.String()
}

// randomFasta writes the header and n bytes drawn from the cumulative table
// with the CLBG LCG, LINE_LEN bytes per line. It returns the final seed.
func randomFasta(header string, table []prob, n, seed int) (string, int) {
	var b strings.Builder
	b.Grow(len(header) + 1 + n + n/lineLen + 1)
	b.WriteString(header)
	b.WriteByte('\n')
	line := make([]byte, lineLen)
	last := table[len(table)-1].ch
	for remaining := n; remaining > 0; {
		take := min(remaining, lineLen)
		for i := 0; i < take; i++ {
			seed = (seed*ia + ic) % im
			r := float64(seed) / float64(im)
			chosen := last
			for _, e := range table {
				if r < e.p {
					chosen = e.ch
					break
				}
			}
			line[i] = chosen
		}
		b.Write(line[:take])
		b.WriteByte('\n')
		remaining -= take
	}
	return b.String(), seed
}

// GenerateFasta returns the CLBG fasta output for n as one string:
// ">ONE" (2n bytes of ALU), ">TWO" (3n IUB bytes, seed 42) and
// ">THREE" (5n Homo sapiens bytes, continuing the seed).
func GenerateFasta(n int) string {
	iub := makeCumulative([]prob{
		{'a', 0.27}, {'c', 0.12}, {'g', 0.12}, {'t', 0.27},
		{'B', 0.02}, {'D', 0.02}, {'H', 0.02}, {'K', 0.02},
		{'M', 0.02}, {'N', 0.02}, {'R', 0.02}, {'S', 0.02},
		{'V', 0.02}, {'W', 0.02}, {'Y', 0.02},
	})
	homosapiens := makeCumulative([]prob{
		{'a', 0.3029549426680},
		{'c', 0.1979883004921},
		{'g', 0.1975473066391},
		{'t', 0.3015094502008},
	})
	s1 := repeatFasta(">ONE Homo sapiens alu", ALU, n*2)
	s2, seed1 := randomFasta(">TWO IUB ambiguity codes", iub, n*3, 42)
	s3, _ := randomFasta(">THREE Homo sapiens frequency", homosapiens, n*5, seed1)
	return s1 + s2 + s3
}
