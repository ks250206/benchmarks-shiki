// Command pidigits is the Go reference for clbg/pidigits.shiki: Gibbons'
// unbounded spigot algorithm (Mobius linear fractional transformation) on
// math/big integers.
package main

import (
	"fmt"
	"math/big"
	"strconv"
	"strings"
	"time"
)

func pidigits(limit int) string {
	q := big.NewInt(1)
	r := big.NewInt(0)
	t := big.NewInt(1)
	k := int64(1)
	n := int64(3)
	l := int64(3)

	three := big.NewInt(3)
	four := big.NewInt(4)
	ten := big.NewInt(10)

	lhs := new(big.Int)
	nt := new(big.Int)
	num := new(big.Int)
	nr := new(big.Int)
	bl := new(big.Int)
	den := new(big.Int)

	var digits strings.Builder
	count := 0
	for count < limit {
		// lhs = 4q + r - t; nt = n * t
		lhs.Mul(q, four)
		lhs.Add(lhs, r)
		lhs.Sub(lhs, t)
		nt.SetInt64(n)
		nt.Mul(nt, t)
		if lhs.Cmp(nt) < 0 {
			digits.WriteString(strconv.FormatInt(n, 10))
			count++
			// nr = (r - nt) * 10
			nr.Sub(r, nt)
			nr.Mul(nr, ten)
			// next_n = ((3q + r) * 10) / t - 10n  (/ truncates toward zero)
			num.Mul(q, three)
			num.Add(num, r)
			num.Mul(num, ten)
			nextN := num.Quo(num, t).Int64() - 10*n
			q.Mul(q, ten)
			r, nr = nr, r
			n = nextN
		} else {
			bl.SetInt64(l)
			// nr = (q + q + r) * l
			nr.Add(q, q)
			nr.Add(nr, r)
			nr.Mul(nr, bl)
			// nn = (q * 7k + 2 + r * l) / (t * l)  (/ truncates toward zero)
			num.Mul(q, big.NewInt(7*k))
			num.Add(num, big.NewInt(2))
			den.Mul(r, bl)
			num.Add(num, den)
			den.Mul(t, bl)
			nn := num.Quo(num, den).Int64()
			q.Mul(q, big.NewInt(k))
			t.Mul(t, bl)
			l += 2
			k++
			n = nn
			r, nr = nr, r
		}
	}
	return digits.String()
}

func main() {
	n := 10000

	// Self-test first 30 digits of pi
	sample := pidigits(30)
	if sample != "314159265358979323846264338327" {
		panic("assertion failed: pidigits(30) self-test")
	}

	start := time.Now()
	out := pidigits(n)
	elapsed := time.Since(start).Seconds()

	tailStart := 0
	if len(out) > 20 {
		tailStart = len(out) - 20
	}
	fmt.Println("pidigits(" + strconv.Itoa(n) + "): first10=" + out[:min(10, len(out))] + " ... last20=" + out[tailStart:])
	fmt.Println("elapsed: " + strconv.FormatFloat(elapsed, 'f', 4, 64) + " s")
}
