package main

import (
	"fmt"
	"math/bits"
	"os"
	"strconv"
	"time"
)

func benchSieve(n int32, buf *[]byte) uint64 {
	sz := int(n) + 1
	if len(*buf) < sz {
		*buf = make([]byte, sz)
	}
	isComp := (*buf)[:sz]
	clear(isComp)

	for p := 2; p*p <= int(n); p++ {
		if isComp[p] == 0 {
			for m := p * p; m <= int(n); m += p {
				isComp[m] = 1
			}
		}
	}
	var sum uint64
	for i := 2; i <= int(n); i++ {
		if isComp[i] == 0 {
			sum += uint64(i)
		}
	}
	return sum
}

func benchMatmul(n int32, buf *[]float64) uint64 {
	nu := int(n)
	nn := nu * nu
	if len(*buf) < nn*3 {
		*buf = make([]float64, nn*3)
	}
	a := (*buf)[:nn]
	b := (*buf)[nn : nn*2]
	c := (*buf)[nn*2 : nn*3]

	for i := 0; i < nu; i++ {
		row := i * nu
		for j := 0; j < nu; j++ {
			a[row+j] = float64((i*131+j*17)&255) * 0.00390625
			b[row+j] = float64((i*19+j*97)&255) * 0.00390625
			c[row+j] = 0.0
		}
	}
	for i := 0; i < nu; i++ {
		irow := i * nu
		for k := 0; k < nu; k++ {
			aik := a[irow+k]
			krow := k * nu
			for j := 0; j < nu; j++ {
				c[irow+j] += aik * b[krow+j]
			}
		}
	}
	var acc float64
	for idx := 0; idx < nn; idx++ {
		acc += c[idx]
	}
	return uint64(acc * 65536.0)
}

func qsortU32(arr []uint32, lo, hi int) {
	for lo < hi {
		mid := lo + ((hi - lo) >> 1)
		if arr[mid] < arr[lo] {
			arr[lo], arr[mid] = arr[mid], arr[lo]
		}
		if arr[hi] < arr[lo] {
			arr[lo], arr[hi] = arr[hi], arr[lo]
		}
		if arr[hi] < arr[mid] {
			arr[mid], arr[hi] = arr[hi], arr[mid]
		}
		pivot := arr[mid]
		i := lo
		j := hi
		for {
			for arr[i] < pivot {
				i++
			}
			for arr[j] > pivot {
				j--
			}
			if i >= j {
				break
			}
			arr[i], arr[j] = arr[j], arr[i]
			i++
			j--
		}
		if j-lo < hi-j {
			if lo < j {
				qsortU32(arr, lo, j)
			}
			lo = j + 1
		} else {
			if j+1 < hi {
				qsortU32(arr, j+1, hi)
			}
			hi = j
		}
	}
}

func benchQuicksort(n int32, buf *[]uint32) uint64 {
	nu := int(n)
	if len(*buf) < nu {
		*buf = make([]uint32, nu)
	}
	arr := (*buf)[:nu]
	var state uint32 = 0x12345678
	for i := 0; i < nu; i++ {
		state ^= state << 13
		state ^= state >> 17
		state ^= state << 5
		arr[i] = state
	}
	if nu > 1 {
		qsortU32(arr, 0, nu-1)
	}
	var h uint32 = 2166136261
	for i := 0; i < nu; i++ {
		if i > 0 && arr[i-1] > arr[i] {
			return 0
		}
		h = (h ^ arr[i]) * 16777619
	}
	return uint64(h)
}

func solveNqueens(allMask, cols, d1, d2 uint32) uint64 {
	if cols == allMask {
		return 1
	}
	var count uint64
	avail := allMask & ^(cols | d1 | d2)
	for avail != 0 {
		bit := avail & -avail
		avail &= avail - 1
		count += solveNqueens(allMask, cols|bit, (d1|bit)<<1, (d2|bit)>>1)
	}
	return count
}

func benchNqueens(n int32) uint64 {
	allMask := (uint32(1) << uint32(n)) - 1
	return solveNqueens(allMask, 0, 0, 0)
}

func qr(a, b, c, d *uint32) {
	*a += *b
	*d ^= *a
	*d = bits.RotateLeft32(*d, 16)
	*c += *d
	*b ^= *c
	*b = bits.RotateLeft32(*b, 12)
	*a += *b
	*d ^= *a
	*d = bits.RotateLeft32(*d, 8)
	*c += *d
	*b ^= *c
	*b = bits.RotateLeft32(*b, 7)
}

func benchChacha20(nBlocks int32) uint64 {
	init := [16]uint32{
		0x61707865, 0x3320646e, 0x79622d32, 0x6b206574,
		0x03020100, 0x07060504, 0x0b0a0908, 0x0f0e0d0c,
		0x13121110, 0x17161514, 0x1b1a1918, 0x1f1e1d1c,
		0x00000000, 0x09000000, 0x4a000000, 0x00000000,
	}
	var acc uint32
	for blk := uint32(0); blk < uint32(nBlocks); blk++ {
		x0, x1, x2, x3 := init[0], init[1], init[2], init[3]
		x4, x5, x6, x7 := init[4], init[5], init[6], init[7]
		x8, x9, x10, x11 := init[8], init[9], init[10], init[11]
		x12, x13, x14, x15 := blk, init[13], init[14], init[15]

		for r := 0; r < 10; r++ {
			qr(&x0, &x4, &x8, &x12)
			qr(&x1, &x5, &x9, &x13)
			qr(&x2, &x6, &x10, &x14)
			qr(&x3, &x7, &x11, &x15)
			qr(&x0, &x5, &x10, &x15)
			qr(&x1, &x6, &x11, &x12)
			qr(&x2, &x7, &x8, &x13)
			qr(&x3, &x4, &x9, &x14)
		}

		out := [16]uint32{
			x0 + init[0], x1 + init[1], x2 + init[2], x3 + init[3],
			x4 + init[4], x5 + init[5], x6 + init[6], x7 + init[7],
			x8 + init[8], x9 + init[9], x10 + init[10], x11 + init[11],
			x12 + blk, x13 + init[13], x14 + init[14], x15 + init[15],
		}
		for i := 0; i < 16; i++ {
			acc = (bits.RotateLeft32(acc, 5) ^ out[i]) + 0x9e3779b9
		}
	}
	return uint64(acc)
}

var sink uint64

func main() {
	if len(os.Args) < 5 {
		fmt.Fprintf(os.Stderr, "usage: %s <bench> <n> <warmup> <runs>\n", os.Args[0])
		os.Exit(1)
	}
	bench := os.Args[1]
	n64, _ := strconv.ParseInt(os.Args[2], 10, 32)
	n := int32(n64)
	warmup, _ := strconv.Atoi(os.Args[3])
	runs, _ := strconv.Atoi(os.Args[4])

	var u8buf []byte
	var f64buf []float64
	var u32buf []uint32

	runOne := func() uint64 {
		switch bench {
		case "sieve":
			return benchSieve(n, &u8buf)
		case "matmul":
			return benchMatmul(n, &f64buf)
		case "quicksort":
			return benchQuicksort(n, &u32buf)
		case "nqueens":
			return benchNqueens(n)
		case "chacha20":
			return benchChacha20(n)
		default:
			fmt.Fprintf(os.Stderr, "unknown bench: %s\n", bench)
			os.Exit(2)
			return 0
		}
	}

	for w := 0; w < warmup; w++ {
		sink = runOne()
	}
	times := make([]int64, runs)
	var checksum uint64
	for r := 0; r < runs; r++ {
		t0 := time.Now()
		checksum = runOne()
		times[r] = time.Since(t0).Nanoseconds()
		sink = checksum
	}
	fmt.Printf("%d", checksum)
	for _, t := range times {
		fmt.Printf(" %d", t)
	}
	fmt.Println()
}
