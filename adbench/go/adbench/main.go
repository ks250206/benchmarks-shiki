// Command adbench is the Go reference implementation of adbench/adbench.shiki:
// an ADBench subset (https://github.com/microsoft/ADBench) with
//  1. GMM  (Gaussian Mixture Model negative log-likelihood + Wishart prior)
//  2. BA   (Bundle Adjustment: Rodrigues rotation + radial distortion + Zach robustifier)
//  3. LSTM (2-layer Long Short-Term Memory sequence negative log-likelihood)
//
// Go has no automatic differentiation, so ad.go implements a small tape-based
// reverse-mode AD (gradient) with an exact forward-over-reverse Hessian-vector
// product. Each objective has a plain float64 version (primal timing, finite
// differences) and a taped version (gradient, HVP); see objectives.go.
// Gradients are verified against central finite differences.
//
// Run from the repository root: go run ./adbench/go/adbench
package main

import (
	"fmt"
	"math"
	"os"
	"strconv"
	"time"
)

const mask31 int64 = 2147483647

func lcg(state int64) int64 {
	return (state*1103515245 + 12345) & mask31
}

func makeVec(n int, seed int64, scale float64) []float64 {
	s := seed
	v := make([]float64, n)
	for i := 0; i < n; i++ {
		s = lcg(s)
		v[i] = (float64(s)/float64(mask31) - 0.5) * 2.0 * scale
	}
	return v
}

// fixed mirrors Shiki's F64.to_fixed(n).
func fixed(x float64, n int) string { return strconv.FormatFloat(x, 'f', n, 64) }

// f64String mirrors Shiki's F64.to_string(): shortest round-trip digits.
func f64String(x float64) string { return strconv.FormatFloat(x, 'f', -1, 64) }

// checkGrad verifies the reverse-mode gradient against central finite
// differences on the first checkDims coordinates.
func checkGrad(p, grad []float64, f func([]float64) float64, checkDims int) (float64, error) {
	eps := 1.0e-6
	n := min(checkDims, len(p))
	maxErr := 0.0
	for i := 0; i < n; i++ {
		pPlus := append([]float64(nil), p...)
		pPlus[i] = p[i] + eps
		pMinus := append([]float64(nil), p...)
		pMinus[i] = p[i] - eps
		fd := (f(pPlus) - f(pMinus)) / (2.0 * eps)
		err := math.Abs(grad[i] - fd)
		if err > maxErr {
			maxErr = err
		}
	}
	if maxErr > 1.0e-4 {
		return 0, fmt.Errorf("gradient check failed: max_err=%s", f64String(maxErr))
	}
	return maxErr, nil
}

func msSince(t0 time.Time) float64 {
	return float64(time.Since(t0).Nanoseconds()) / 1.0e6
}

var sink float64

func runADBench(
	name string,
	params, v []float64,
	f func([]float64) float64,
	ft func(*Tape, []Var) Var,
	iters int,
	runHVP bool,
) error {
	// Verify gradient accuracy once
	val, g, err := valueAndGrad(params, ft)
	if err != nil {
		return err
	}
	maxErr, err := checkGrad(params, g, f, 8)
	if err != nil {
		return err
	}

	// Primal timing
	t0 := time.Now()
	acc := 0.0
	for it := 0; it < iters; it++ {
		acc += f(params)
	}
	primalMs := msSince(t0) / float64(iters)

	// Reverse-mode gradient timing
	t1 := time.Now()
	for it := 0; it < iters; it++ {
		_, gi, err := valueAndGrad(params, ft)
		if err != nil {
			return err
		}
		acc += gi[0]
	}
	gradMs := msSince(t1) / float64(iters)
	ratio := 0.0
	if primalMs > 0.0 {
		ratio = gradMs / primalMs
	}

	line := name + " (dim=" + strconv.Itoa(len(params)) + "): primal=" + fixed(primalMs, 3) +
		"ms, grad=" + fixed(gradMs, 3) + "ms (" + fixed(ratio, 2) + "x), max_fd_err=" +
		f64String(maxErr) + ", f=" + fixed(val, 4)

	if runHVP {
		t2 := time.Now()
		hv, err := hvp(params, v, ft)
		if err != nil {
			return err
		}
		hvpMs := msSince(t2)
		line += ", hvp=" + fixed(hvpMs, 3) + "ms (hv[0]=" + fixed(hv[0], 4) + ")"
	}
	sink = acc
	fmt.Println(line)
	return nil
}

func run() error {
	fmt.Println("ADBench Subset (Go Reverse AD + HVP)")

	// 1. GMM: K=5 components, D=4 dimensions, N=32 observations
	gmmK, gmmD, gmmN := 5, 4, 32
	gmmDim := gmmK + gmmK*gmmD*2 + gmmK*(gmmD*(gmmD-1)/2)
	gmmParams := makeVec(gmmDim, 101, 0.3)
	gmmV := makeVec(gmmDim, 102, 0.5)
	gmmX := makeVec(gmmN*gmmD, 103, 1.0)
	if err := runADBench(
		"GMM (K=5, D=4, N=32)",
		gmmParams,
		gmmV,
		func(p []float64) float64 { return gmmObjective(p, gmmX, gmmK, gmmD, gmmN) },
		func(t *Tape, p []Var) Var { return gmmObjectiveT(t, p, gmmX, gmmK, gmmD, gmmN) },
		5,
		true,
	); err != nil {
		return err
	}

	// 2. Bundle Adjustment: 4 cameras, 12 3D points, 32 observations
	nCams, nPts, nObs := 4, 12, 32
	baDim := nCams*11 + nPts*3 + nObs
	baParams := makeVec(baDim, 201, 0.2)
	// Keep focal lengths positive and z-coordinates well away from zero
	for c := 0; c < nCams; c++ {
		baParams[c*11+5] = -5.0
		baParams[c*11+6] = 1.5
	}
	for pi := 0; pi < nPts; pi++ {
		baParams[nCams*11+pi*3+2] = 3.0 + float64(pi)*0.1
	}
	baV := makeVec(baDim, 202, 0.5)
	obsCam := make([]int, nObs)
	obsPt := make([]int, nObs)
	for i := 0; i < nObs; i++ {
		obsCam[i] = i % nCams
		obsPt[i] = i % nPts
	}
	obsUV := makeVec(nObs*2, 203, 0.5)
	if err := runADBench(
		"BA (cams=4, pts=12, obs=32)",
		baParams,
		baV,
		func(p []float64) float64 { return baObjective(p, obsCam, obsPt, obsUV, nCams, nPts) },
		func(t *Tape, p []Var) Var { return baObjectiveT(t, p, obsCam, obsPt, obsUV, nCams, nPts) },
		5,
		true,
	); err != nil {
		return err
	}

	// 3. LSTM: 2 layers, hidden=16, seq_len=16
	layers, hDim, seqLen := 2, 16, 16
	lstmDim := layers*8*hDim + 3*hDim
	lstmParams := makeVec(lstmDim, 301, 0.4)
	lstmV := makeVec(lstmDim, 302, 0.5)
	lstmSeq := makeVec(seqLen*hDim, 303, 0.5)
	return runADBench(
		"LSTM (L=2, H=16, T=16)",
		lstmParams,
		lstmV,
		func(p []float64) float64 { return lstmObjective(p, lstmSeq, layers, hDim, seqLen) },
		func(t *Tape, p []Var) Var { return lstmObjectiveT(t, p, lstmSeq, layers, hDim, seqLen) },
		5,
		false,
	)
}

func main() {
	if err := run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
