// SciMark 2.0 in Go: the Go reference for scimark/scimark.shiki.
//
//  1. FFT (Radix-2 Cooley-Tukey complex FFT + inverse FFT)
//  2. SOR (2D Jacobi Successive Over-Relaxation)
//  3. Monte Carlo integration (Pi estimation)
//  4. Sparse matrix-vector multiply (Compressed Row Storage)
//  5. Dense LU factorization with partial pivoting
//
// Every kernel, problem size, data generator (LCG and seed), timed region and
// adaptive-cycle rule mirrors the Shiki program.
package main

import (
	"fmt"
	"math"
	"os"
	"strconv"
	"time"
)

const (
	pi   = 3.14159265358979323846
	lcgA = 1103515245
	lcgC = 12345
	lcgM = 2147483647
)

type rng struct {
	state int64
}

func rngNew(seed int64) rng {
	return rng{state: seed & lcgM}
}

func rngNextF64(r rng) (float64, rng) {
	r.state = (r.state*lcgA + lcgC) & lcgM
	return float64(r.state) / float64(lcgM), r
}

func rngVec(n int, r rng) ([]float64, rng) {
	v := make([]float64, n)
	for i := 0; i < n; i++ {
		var x float64
		x, r = rngNextF64(r)
		v[i] = x
	}
	return v, r
}

func rngMat(m, n int, r rng) ([][]float64, rng) {
	mat := make([][]float64, 0, m)
	for i := 0; i < m; i++ {
		var row []float64
		row, r = rngVec(n, r)
		mat = append(mat, row)
	}
	return mat, r
}

// ---------------------------------------------------------------------------
// 1. FFT (Cooley-Tukey Radix-2, interleaved [re0, im0, re1, im1, ...])
// ---------------------------------------------------------------------------

func intLog2(n int) int {
	k := 1
	log := 0
	for k < n {
		k *= 2
		log++
	}
	return log
}

func fftBitreverse(n int, data []float64) []float64 {
	j := 0
	for i := 0; i < n-1; i++ {
		ii := i << 1
		jj := j << 1
		k := n >> 1
		if i < j {
			tr := data[ii]
			ti := data[ii+1]
			data[ii] = data[jj]
			data[ii+1] = data[jj+1]
			data[jj] = tr
			data[jj+1] = ti
		}
		for k <= j {
			j -= k
			k = k >> 1
		}
		j += k
	}
	return data
}

func fftTransformInternal(n int, data []float64, direction float64) []float64 {
	if n <= 1 {
		return data
	}
	logn := intLog2(n)
	data = fftBitreverse(n, data)

	dual := 1
	for bit := 0; bit < logn; bit++ {
		wReal := 1.0
		wImag := 0.0
		theta := 2.0 * direction * pi / (2.0 * float64(dual))
		s := math.Sin(theta)
		t := math.Sin(theta / 2.0)
		s2 := 2.0 * t * t

		// a = 0
		for b := 0; b < n; b += 2 * dual {
			i := 2 * b
			j := 2 * (b + dual)
			wdReal := data[j]
			wdImag := data[j+1]
			data[j] = data[i] - wdReal
			data[j+1] = data[i+1] - wdImag
			data[i] = data[i] + wdReal
			data[i+1] = data[i+1] + wdImag
		}

		// a = 1 ..< dual
		for a := 1; a < dual; a++ {
			tmpReal := wReal - s*wImag - s2*wReal
			tmpImag := wImag + s*wReal - s2*wImag
			wReal = tmpReal
			wImag = tmpImag

			for b2 := 0; b2 < n; b2 += 2 * dual {
				i := 2 * (b2 + a)
				j := 2 * (b2 + a + dual)
				z1Real := data[j]
				z1Imag := data[j+1]
				wdReal := wReal*z1Real - wImag*z1Imag
				wdImag := wReal*z1Imag + wImag*z1Real
				data[j] = data[i] - wdReal
				data[j+1] = data[i+1] - wdImag
				data[i] = data[i] + wdReal
				data[i+1] = data[i+1] + wdImag
			}
		}
		dual *= 2
	}
	return data
}

func fftForward(n int, data []float64) []float64 {
	return fftTransformInternal(n, data, -1.0)
}

func fftInverse(n int, data []float64) []float64 {
	data = fftTransformInternal(n, data, 1.0)
	norm := 1.0 / float64(n)
	for i := 0; i < 2*n; i++ {
		data[i] = data[i] * norm
	}
	return data
}

func benchFFT(n int, minSeconds float64) (float64, error) {
	xInit, _ := rngVec(2*n, rngNew(101010))
	// Shiki arrays are values: x starts as an independent copy of x_init.
	x := make([]float64, len(xInit))
	copy(x, xInit)
	cycles := 1
	elapsed := 0.0
	for {
		t0 := time.Now()
		for c := 0; c < cycles; c++ {
			x = fftForward(n, x)
			x = fftInverse(n, x)
		}
		elapsed = float64(time.Since(t0).Nanoseconds()) / 1.0e9
		if elapsed >= minSeconds {
			break
		}
		cycles *= 2
	}
	// Verify round-trip accuracy against initial vector
	diff := 0.0
	for i := 0; i < 2*n; i++ {
		d := x[i] - xInit[i]
		diff += d * d
	}
	rms := math.Sqrt(diff / float64(2*n))
	if rms > 1.0e-10 {
		return 0, fmt.Errorf("FFT verification failed: rms=%s", strconv.FormatFloat(rms, 'f', -1, 64))
	}
	nf := float64(n)
	flops := (5.0*nf-2.0)*float64(intLog2(n)) + 2.0*(nf+1.0)
	return flops * float64(cycles) / elapsed * 1.0e-6, nil
}

// ---------------------------------------------------------------------------
// 2. SOR (Jacobi Successive Over-Relaxation)
// ---------------------------------------------------------------------------

func sorExecute(omega float64, g [][]float64, numIterations int) [][]float64 {
	m := len(g)
	n := len(g[0])
	omegaOverFour := omega * 0.25
	oneMinusOmega := 1.0 - omega
	mm1 := m - 1
	nm1 := n - 1
	for p := 0; p < numIterations; p++ {
		for i := 1; i < mm1; i++ {
			gi := g[i]
			gim1 := g[i-1]
			gip1 := g[i+1]
			for j := 1; j < nm1; j++ {
				gi[j] = omegaOverFour*(gim1[j]+gip1[j]+gi[j-1]+gi[j+1]) + oneMinusOmega*gi[j]
			}
			g[i] = gi
		}
	}
	return g
}

func benchSOR(n int, minSeconds float64) (float64, error) {
	g, _ := rngMat(n, n, rngNew(101010))
	cycles := 1
	elapsed := 0.0
	for {
		t0 := time.Now()
		g = sorExecute(1.25, g, cycles)
		elapsed = float64(time.Since(t0).Nanoseconds()) / 1.0e9
		if elapsed >= minSeconds {
			break
		}
		cycles *= 2
	}
	nf := float64(n - 1)
	flops := nf * nf * float64(cycles) * 6.0
	return flops / elapsed * 1.0e-6, nil
}

// ---------------------------------------------------------------------------
// 3. Monte Carlo Integration
// ---------------------------------------------------------------------------

func montecarloIntegrate(numSamples int) float64 {
	state := int64(113)
	underCurve := 0
	for c := 0; c < numSamples; c++ {
		state = (state*lcgA + lcgC) & lcgM
		x := float64(state) / float64(lcgM)
		state = (state*lcgA + lcgC) & lcgM
		y := float64(state) / float64(lcgM)
		if x*x+y*y <= 1.0 {
			underCurve++
		}
	}
	return float64(underCurve) / float64(numSamples) * 4.0
}

func benchMonteCarlo(minSeconds float64) (float64, error) {
	cycles := 1024
	elapsed := 0.0
	piEst := 0.0
	for {
		t0 := time.Now()
		piEst = montecarloIntegrate(cycles)
		elapsed = float64(time.Since(t0).Nanoseconds()) / 1.0e9
		if elapsed >= minSeconds {
			break
		}
		cycles *= 2
	}
	if math.Abs(piEst-pi) > 0.1 {
		return 0, fmt.Errorf("MonteCarlo verification failed: pi=%s", strconv.FormatFloat(piEst, 'f', -1, 64))
	}
	flops := float64(cycles) * 4.0
	return flops / elapsed * 1.0e-6, nil
}

// ---------------------------------------------------------------------------
// 4. Sparse Matrix-Vector Multiply (Compressed Row Storage)
// ---------------------------------------------------------------------------

func sparseMatmul(y, val []float64, row, col []int, x []float64, numIterations int) []float64 {
	m := len(row) - 1
	for p := 0; p < numIterations; p++ {
		for r := 0; r < m; r++ {
			sum := 0.0
			rowR := row[r]
			rowRp1 := row[r+1]
			for i := rowR; i < rowRp1; i++ {
				sum += x[col[i]] * val[i]
			}
			y[r] = sum
		}
	}
	return y
}

func benchSparse(n, nz int, minSeconds float64) (float64, error) {
	r := rngNew(101010)
	x, r1 := rngVec(n, r)
	r = r1
	y := make([]float64, n)

	nr := nz / n
	anz := nr * n
	val, _ := rngVec(anz, r)
	col := make([]int, anz)
	row := make([]int, n+1)

	for i := 0; i < n; i++ {
		rowr := row[i]
		row[i+1] = rowr + nr
		step := 1
		if nr > 0 && i/nr >= 1 {
			step = i / nr
		}
		for j := 0; j < nr; j++ {
			col[rowr+j] = (j * step) % n
		}
	}

	cycles := 1
	elapsed := 0.0
	for {
		t0 := time.Now()
		y = sparseMatmul(y, val, row, col, x, cycles)
		elapsed = float64(time.Since(t0).Nanoseconds()) / 1.0e9
		if elapsed >= minSeconds {
			break
		}
		cycles *= 2
	}
	flops := float64(anz) * 2.0 * float64(cycles)
	return flops / elapsed * 1.0e-6, nil
}

// ---------------------------------------------------------------------------
// 5. Dense LU Factorization with Partial Pivoting
// ---------------------------------------------------------------------------

func luFactor(a [][]float64) ([][]float64, []int) {
	m := len(a)
	n := len(a[0])
	minMN := min(m, n)
	pivot := make([]int, minMN)

	for j := 0; j < minMN; j++ {
		jp := j
		t := math.Abs(a[j][j])
		for i := j + 1; i < m; i++ {
			ab := math.Abs(a[i][j])
			if ab > t {
				jp = i
				t = ab
			}
		}
		pivot[j] = jp

		if a[jp][j] == 0.0 {
			return a, pivot
		}

		if jp != j {
			tmp := a[j]
			a[j] = a[jp]
			a[jp] = tmp
		}

		if j < m-1 {
			recp := 1.0 / a[j][j]
			for k := j + 1; k < m; k++ {
				rowK := a[k]
				rowK[j] = rowK[j] * recp
				a[k] = rowK
			}
		}

		if j < minMN-1 {
			aj := a[j]
			for ii := j + 1; ii < m; ii++ {
				aii := a[ii]
				aiiJ := aii[j]
				for jj := j + 1; jj < n; jj++ {
					aii[jj] = aii[jj] - aiiJ*aj[jj]
				}
				a[ii] = aii
			}
		}
	}
	return a, pivot
}

// copyMat returns an independent copy of a (Shiki arrays are values, so the
// factorization of the copy must leave a untouched).
func copyMat(a [][]float64) [][]float64 {
	out := make([][]float64, 0, len(a))
	for _, row := range a {
		out = append(out, append([]float64(nil), row...))
	}
	return out
}

func benchLU(n int, minSeconds float64) (float64, error) {
	a, _ := rngMat(n, n, rngNew(101010))
	cycles := 1
	elapsed := 0.0
	lastLU := a
	for {
		t0 := time.Now()
		for c := 0; c < cycles; c++ {
			factored, _ := luFactor(copyMat(a))
			lastLU = factored
		}
		elapsed = float64(time.Since(t0).Nanoseconds()) / 1.0e9
		if elapsed >= minSeconds {
			break
		}
		cycles *= 2
	}
	v := lastLU[0][0]
	if math.IsNaN(v) || math.IsInf(v, 0) {
		return 0, fmt.Errorf("LU verification failed: non-finite pivot")
	}
	nf := float64(n)
	flops := (2.0 / 3.0) * nf * nf * nf * float64(cycles)
	return flops / elapsed * 1.0e-6, nil
}

func run() error {
	minSeconds := 1.0

	fftMflops, err := benchFFT(1024, minSeconds)
	if err != nil {
		return err
	}
	sorMflops, err := benchSOR(100, minSeconds)
	if err != nil {
		return err
	}
	mcMflops, err := benchMonteCarlo(minSeconds)
	if err != nil {
		return err
	}
	sparseMflops, err := benchSparse(1000, 5000, minSeconds)
	if err != nil {
		return err
	}
	luMflops, err := benchLU(100, minSeconds)
	if err != nil {
		return err
	}
	composite := (fftMflops + sorMflops + mcMflops + sparseMflops + luMflops) / 5.0

	f2 := func(x float64) string { return strconv.FormatFloat(x, 'f', 2, 64) }
	fmt.Println("SciMark 2.0 (Go)")
	fmt.Println("Composite Score:       " + f2(composite) + " MFLOPS")
	fmt.Println("FFT (1024):            " + f2(fftMflops) + " MFLOPS")
	fmt.Println("SOR (100x100):         " + f2(sorMflops) + " MFLOPS")
	fmt.Println("MonteCarlo:            " + f2(mcMflops) + " MFLOPS")
	fmt.Println("Sparse matmult (1000): " + f2(sparseMflops) + " MFLOPS")
	fmt.Println("LU (100x100):          " + f2(luMflops) + " MFLOPS")
	return nil
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
