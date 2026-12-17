// Julia Microbenchmarks in Go: the Go reference for scimark/julia_micro.shiki
// (https://github.com/JuliaLang/Microbenchmarks).
//
//   - recursion_fibonacci: fib(20) == 6765
//   - parse_integers: hex format + parse round-trip
//   - userfunc_mandelbrot: Mandelbrot escape sum == 14791
//   - recursion_quicksort: 5000 float64 elements
//   - iteration_pi_sum: 500 x 10000 Basel series
//   - matrix_statistics: 5x5 random matrix norm statistics
//   - matrix_multiply: dense matrix multiplication
//
// Every kernel, problem size, data generator (LCG and seed) and the
// warmup + best-of-N timing mirrors the Shiki program.
package main

import (
	"fmt"
	"math"
	"strconv"
	"time"
)

const mask31 = 2147483647

func lcgNext(state int64) int64 {
	return ((state * 1103515245) + 12345) & mask31
}

// 1. Recursive Fibonacci
func fib(n int64) int64 {
	if n < 2 {
		return n
	}
	return fib(n-1) + fib(n-2)
}

// 2. Integer Parsing (base-16 round-trip)
func parseHex(s string) int64 {
	acc := int64(0)
	for _, c := range s {
		code := int64(c)
		var digit int64
		if code >= 48 && code <= 57 {
			digit = code - 48
		} else if code >= 97 && code <= 102 {
			digit = code - 87
		} else {
			digit = code - 55
		}
		acc = acc*16 + digit
	}
	return acc
}

func parseIntegers(trials int) int {
	state := int64(42)
	ok := 0
	for t := 0; t < trials; t++ {
		state = lcgNext(state)
		hex := strconv.FormatInt(state, 16)
		back := parseHex(hex)
		if back == state {
			ok++
		}
	}
	return ok
}

// 3. Mandelbrot (matches Julia Microbenchmarks grid: -2.0..0.5 step 0.1, -1.0..1.0 step 0.1)
func mandelPoint(cr, ci float64) int {
	zr := cr
	zi := ci
	for n := 0; n < 80; n++ {
		if zr*zr+zi*zi > 4.0 {
			return n
		}
		nr := zr*zr - zi*zi + cr
		ni := 2.0*zr*zi + ci
		zr = nr
		zi = ni
	}
	return 80
}

func mandelPerf() int {
	sum := 0
	for r := 0; r <= 25; r++ {
		cr := -2.0 + float64(r)*0.1
		for i := 0; i <= 20; i++ {
			ci := -1.0 + float64(i)*0.1
			sum += mandelPoint(cr, ci)
		}
	}
	return sum
}

// 4. Quicksort (5000 float64 values)
func qsortRec(a []float64, lo, hi int) []float64 {
	i := lo
	j := hi
	pivot := a[(lo+hi)/2]
	for i <= j {
		for a[i] < pivot {
			i++
		}
		for a[j] > pivot {
			j--
		}
		if i <= j {
			tmp := a[i]
			a[i] = a[j]
			a[j] = tmp
			i++
			j--
		}
	}
	if lo < j {
		a = qsortRec(a, lo, j)
	}
	if i < hi {
		a = qsortRec(a, i, hi)
	}
	return a
}

func quicksortPerf(n int) bool {
	state := int64(12345)
	arr := make([]float64, n)
	for i := 0; i < n; i++ {
		state = lcgNext(state)
		arr[i] = float64(state) / float64(mask31)
	}
	arr = qsortRec(arr, 0, n-1)
	for i := 1; i < n; i++ {
		if arr[i-1] > arr[i] {
			return false
		}
	}
	return true
}

// 5. Pi Sum
func piSum() float64 {
	sum := 0.0
	for r := 0; r < 500; r++ {
		sum = 0.0
		for k := 1; k <= 10000; k++ {
			kf := float64(k)
			sum += 1.0 / (kf * kf)
		}
	}
	return sum
}

// 6. Random Matrix Statistics (5x5 Gram trace statistics over t trials)
func matMulSmall(a, b []float64, rows, inner, cols int) []float64 {
	out := make([]float64, rows*cols)
	for i := 0; i < rows; i++ {
		for j := 0; j < cols; j++ {
			s := 0.0
			for k := 0; k < inner; k++ {
				s += a[i*inner+k] * b[k*cols+j]
			}
			out[i*cols+j] = s
		}
	}
	return out
}

func randMatStat(t int) (float64, float64) {
	n := 5
	state := int64(98765)
	v := make([]float64, t)
	w := make([]float64, t)
	for i := 0; i < t; i++ {
		// Generate 5x20 matrix P (4 blocks of 5x5)
		p := make([]float64, n*4*n)
		for k := 0; k < n*4*n; k++ {
			state = lcgNext(state)
			p[k] = float64(state)/float64(mask31) - 0.5
		}
		// P * P_t is 5x5 -> trace((P * P_t)^4)
		pt := make([]float64, 4*n*n)
		for r := 0; r < n; r++ {
			for c := 0; c < 4*n; c++ {
				pt[c*n+r] = p[r*(4*n)+c]
			}
		}
		m1 := matMulSmall(p, pt, n, 4*n, n)
		m2 := matMulSmall(m1, m1, n, n, n)
		m4 := matMulSmall(m2, m2, n, n, n)
		tr := 0.0
		for d := 0; d < n; d++ {
			tr += m4[d*n+d]
		}
		v[i] = tr
		w[i] = tr * 0.5
	}
	meanV := 0.0
	meanW := 0.0
	for i := 0; i < t; i++ {
		meanV += v[i]
		meanW += w[i]
	}
	meanV = meanV / float64(t)
	meanW = meanW / float64(t)
	varV := 0.0
	varW := 0.0
	for i := 0; i < t; i++ {
		dv := v[i] - meanV
		dw := w[i] - meanW
		varV += dv * dv
		varW += dw * dw
	}
	return math.Sqrt(varV/float64(t-1)) / meanV, math.Sqrt(varW/float64(t-1)) / meanW
}

// 7. Dense Matrix Multiply (n x n)
func randMatMul(n int) float64 {
	state := int64(54321)
	a := make([][]float64, 0, n)
	b := make([][]float64, 0, n)
	for r := 0; r < n; r++ {
		ra := make([]float64, n)
		rb := make([]float64, n)
		for j := 0; j < n; j++ {
			state = lcgNext(state)
			ra[j] = float64(state) / float64(mask31)
			state = lcgNext(state)
			rb[j] = float64(state) / float64(mask31)
		}
		a = append(a, ra)
		b = append(b, rb)
	}
	// Transpose b for cache-friendly inner loop
	bt := make([][]float64, 0, n)
	for j := 0; j < n; j++ {
		col := make([]float64, n)
		for i := 0; i < n; i++ {
			col[i] = b[i][j]
		}
		bt = append(bt, col)
	}
	acc := 0.0
	for i := 0; i < n; i++ {
		ai := a[i]
		for j := 0; j < n; j++ {
			btj := bt[j]
			s := 0.0
			for k := 0; k < n; k++ {
				s += ai[k] * btj[k]
			}
			if i == j {
				acc += s
			}
		}
	}
	return acc
}

// Package-level sinks keep the compiler from discarding benchmark results
// (the Shiki closures do `let _ = ...`).
var (
	sinkInt   int64
	sinkBool  bool
	sinkFloat float64
)

func benchMs(name string, runs int, work func()) {
	// Warmup
	work()
	bestNs := int64(math.MaxInt64)
	for r := 0; r < runs; r++ {
		t0 := time.Now()
		work()
		dt := time.Since(t0).Nanoseconds()
		if dt < bestNs {
			bestNs = dt
		}
	}
	ms := float64(bestNs) / 1.0e6
	fmt.Println(name + ": " + strconv.FormatFloat(ms, 'f', 3, 64) + " ms")
}

func assert(cond bool, what string) {
	if !cond {
		panic("assertion failed: " + what)
	}
}

func main() {
	assert(fib(20) == 6765, "fib(20) == 6765")
	assert(parseIntegers(1000) == 1000, "parse_integers(1000) == 1000")
	assert(mandelPerf() == 14791, "mandel_perf() == 14791")
	assert(quicksortPerf(5000), "quicksort_perf(5000)")
	assert(math.Abs(piSum()-1.6448340718480652) < 1.0e-12, "(pi_sum() - 1.6448340718480652).abs() < 1.0e-12")

	fmt.Println("Julia Microbenchmarks (Go, best of 5 runs)")
	benchMs("recursion_fibonacci (fib 20)", 5, func() { sinkInt = fib(20) })
	benchMs("parse_integers (1000 hex)", 5, func() { sinkInt = int64(parseIntegers(1000)) })
	benchMs("userfunc_mandelbrot", 5, func() { sinkInt = int64(mandelPerf()) })
	benchMs("recursion_quicksort (5000)", 5, func() { sinkBool = quicksortPerf(5000) })
	benchMs("iteration_pi_sum", 5, func() { sinkFloat = piSum() })
	benchMs("matrix_statistics (t=1000)", 5, func() { sinkFloat, _ = randMatStat(1000) })
	benchMs("matrix_multiply (200x200)", 3, func() { sinkFloat = randMatMul(200) })
}
