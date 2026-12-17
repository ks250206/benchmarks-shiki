// Pure compute microbenchmarks in Go: the Go reference for wasm/wasm_micro.shiki.
//
// The same four fixed-work kernels as the Shiki program (Collatz length sum,
// Takeuchi recursion, 1D heat diffusion stencil, Sieve of Eratosthenes), with
// the same sizes and output.
package main

import (
	"fmt"
	"strconv"
)

// 1. Tight scalar integer loop (Collatz length sum up to 200,000)
func collatzSum(limit int64) int64 {
	total := int64(0)
	for start := int64(1); start <= limit; start++ {
		n := start
		steps := int64(0)
		for n > 1 {
			if (n & 1) == 0 {
				n = n >> 1
			} else {
				n = 3*n + 1
			}
			steps++
		}
		total += steps
	}
	return total
}

// 2. Recursive call-speed kernel (Takeuchi function tak(24, 16, 8))
func tak(x, y, z int64) int64 {
	if y < x {
		return tak(tak(x-1, y, z), tak(y-1, z, x), tak(z-1, x, y))
	}
	return z
}

// 3. Dense float64 1D heat diffusion stencil (in-place array updates)
func heat1D(n, steps int) float64 {
	a := make([]float64, n)
	b := make([]float64, n)
	a[n/2] = 1000.0
	for s := 0; s < steps; s++ {
		for i := 1; i < n-1; i++ {
			b[i] = 0.25*a[i-1] + 0.5*a[i] + 0.25*a[i+1]
		}
		for i := 1; i < n-1; i++ {
			a[i] = 0.25*b[i-1] + 0.5*b[i] + 0.25*b[i+1]
		}
	}
	return a[n/2]
}

// 4. Sieve of Eratosthenes up to 2,000,000
func sieveCount(limit int) int64 {
	isPrime := make([]bool, limit+1)
	for i := range isPrime {
		isPrime[i] = true
	}
	isPrime[0] = false
	isPrime[1] = false
	p := 2
	for p*p <= limit {
		if isPrime[p] {
			m := p * p
			for m <= limit {
				isPrime[m] = false
				m += p
			}
		}
		p++
	}
	count := int64(0)
	for i := 2; i <= limit; i++ {
		if isPrime[i] {
			count++
		}
	}
	return count
}

func main() {
	c := collatzSum(200000)
	t := tak(24, 16, 8)
	h := heat1D(1000, 1000)
	s := sieveCount(2000000)

	if t != 9 {
		panic("assertion failed: t == 9")
	}
	if s != 148933 {
		panic("assertion failed: s == 148933")
	}
	fmt.Println("collatz_sum(200k)=" + strconv.FormatInt(c, 10))
	fmt.Println("tak(24,16,8)=" + strconv.FormatInt(t, 10))
	fmt.Println("heat_1d(1000,1000)=" + strconv.FormatFloat(h, 'f', 6, 64))
	fmt.Println("sieve_count(2M)=" + strconv.FormatInt(s, 10))
}
