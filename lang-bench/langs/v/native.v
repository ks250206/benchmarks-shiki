import os
import time

@[inline]
fn rotl32(x u32, r u32) u32 {
	return (x << r) | (x >> (32 - r))
}

fn bench_sieve(n int, mut is_comp []u8) u64 {
	sz := n + 1
	if is_comp.len < sz {
		is_comp = []u8{len: sz}
	}
	for i in 0 .. sz {
		is_comp[i] = 0
	}
	for p := 2; p * p <= n; p++ {
		if is_comp[p] == 0 {
			for m := p * p; m <= n; m += p {
				is_comp[m] = 1
			}
		}
	}
	mut sum := u64(0)
	for i := 2; i <= n; i++ {
		if is_comp[i] == 0 {
			sum += u64(i)
		}
	}
	return sum
}

fn bench_matmul(n int, mut buf []f64) u64 {
	nn := n * n
	if buf.len < nn * 3 {
		buf = []f64{len: nn * 3}
	}
	boff := nn
	coff := nn * 2
	for i in 0 .. n {
		row := i * n
		for j in 0 .. n {
			buf[row + j] = f64((i * 131 + j * 17) & 255) * 0.00390625
			buf[boff + row + j] = f64((i * 19 + j * 97) & 255) * 0.00390625
			buf[coff + row + j] = 0.0
		}
	}
	for i in 0 .. n {
		irow := i * n
		cirow := coff + irow
		for k in 0 .. n {
			aik := buf[irow + k]
			bkrow := boff + k * n
			for j in 0 .. n {
				buf[cirow + j] += aik * buf[bkrow + j]
			}
		}
	}
	mut acc := f64(0.0)
	for idx in 0 .. nn {
		acc += buf[coff + idx]
	}
	return u64(acc * 65536.0)
}

fn qsort_u32(mut arr []u32, lo_in int, hi_in int) {
	mut lo := lo_in
	mut hi := hi_in
	for lo < hi {
		mid := lo + ((hi - lo) >> 1)
		if arr[mid] < arr[lo] {
			t := arr[lo]; arr[lo] = arr[mid]; arr[mid] = t
		}
		if arr[hi] < arr[lo] {
			t := arr[lo]; arr[lo] = arr[hi]; arr[hi] = t
		}
		if arr[hi] < arr[mid] {
			t := arr[mid]; arr[mid] = arr[hi]; arr[hi] = t
		}
		pivot := arr[mid]
		mut i := lo
		mut j := hi
		for {
			for arr[i] < pivot { i++ }
			for arr[j] > pivot { j-- }
			if i >= j { break }
			t := arr[i]; arr[i] = arr[j]; arr[j] = t
			i++
			j--
		}
		if j - lo < hi - j {
			if lo < j { qsort_u32(mut arr, lo, j) }
			lo = j + 1
		} else {
			if j + 1 < hi { qsort_u32(mut arr, j + 1, hi) }
			hi = j
		}
	}
}

fn bench_quicksort(n int, mut arr []u32) u64 {
	if arr.len < n {
		arr = []u32{len: n}
	}
	mut state := u32(0x12345678)
	for i in 0 .. n {
		state ^= state << 13
		state ^= state >> 17
		state ^= state << 5
		arr[i] = state
	}
	if n > 1 {
		qsort_u32(mut arr, 0, n - 1)
	}
	mut h := u32(2166136261)
	for i in 0 .. n {
		if i > 0 && arr[i - 1] > arr[i] {
			return 0
		}
		h = (h ^ arr[i]) * u32(16777619)
	}
	return u64(h)
}

fn solve_nqueens(all_mask u32, cols u32, d1 u32, d2 u32) u64 {
	if cols == all_mask {
		return 1
	}
	mut count := u64(0)
	mut avail := all_mask & ~(cols | d1 | d2)
	for avail != 0 {
		bit := avail & (u32(0) - avail)
		avail &= avail - 1
		count += solve_nqueens(all_mask, cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1)
	}
	return count
}

fn bench_nqueens(n int) u64 {
	all_mask := (u32(1) << u32(n)) - 1
	return solve_nqueens(all_mask, 0, 0, 0)
}

fn bench_chacha20(n_blocks int) u64 {
	init := [u32(0x61707865), 0x3320646e, 0x79622d32, 0x6b206574,
		0x03020100, 0x07060504, 0x0b0a0908, 0x0f0e0d0c,
		0x13121110, 0x17161514, 0x1b1a1918, 0x1f1e1d1c,
		0x00000000, 0x09000000, 0x4a000000, 0x00000000]!
	mut acc := u32(0)
	for blk := u32(0); blk < u32(n_blocks); blk++ {
		mut x0 := init[0]; mut x1 := init[1]; mut x2 := init[2]; mut x3 := init[3]
		mut x4 := init[4]; mut x5 := init[5]; mut x6 := init[6]; mut x7 := init[7]
		mut x8 := init[8]; mut x9 := init[9]; mut x10 := init[10]; mut x11 := init[11]
		mut x12 := blk; mut x13 := init[13]; mut x14 := init[14]; mut x15 := init[15]

		for _ in 0 .. 10 {
			x0 += x4; x12 ^= x0; x12 = rotl32(x12, 16)
			x8 += x12; x4 ^= x8; x4 = rotl32(x4, 12)
			x0 += x4; x12 ^= x0; x12 = rotl32(x12, 8)
			x8 += x12; x4 ^= x8; x4 = rotl32(x4, 7)

			x1 += x5; x13 ^= x1; x13 = rotl32(x13, 16)
			x9 += x13; x5 ^= x9; x5 = rotl32(x5, 12)
			x1 += x5; x13 ^= x1; x13 = rotl32(x13, 8)
			x9 += x13; x5 ^= x9; x5 = rotl32(x5, 7)

			x2 += x6; x14 ^= x2; x14 = rotl32(x14, 16)
			x10 += x14; x6 ^= x10; x6 = rotl32(x6, 12)
			x2 += x6; x14 ^= x2; x14 = rotl32(x14, 8)
			x10 += x14; x6 ^= x10; x6 = rotl32(x6, 7)

			x3 += x7; x15 ^= x3; x15 = rotl32(x15, 16)
			x11 += x15; x7 ^= x11; x7 = rotl32(x7, 12)
			x3 += x7; x15 ^= x3; x15 = rotl32(x15, 8)
			x11 += x15; x7 ^= x11; x7 = rotl32(x7, 7)

			x0 += x5; x15 ^= x0; x15 = rotl32(x15, 16)
			x10 += x15; x5 ^= x10; x5 = rotl32(x5, 12)
			x0 += x5; x15 ^= x0; x15 = rotl32(x15, 8)
			x10 += x15; x5 ^= x10; x5 = rotl32(x5, 7)

			x1 += x6; x12 ^= x1; x12 = rotl32(x12, 16)
			x11 += x12; x6 ^= x11; x6 = rotl32(x6, 12)
			x1 += x6; x12 ^= x1; x12 = rotl32(x12, 8)
			x11 += x12; x6 ^= x11; x6 = rotl32(x6, 7)

			x2 += x7; x13 ^= x2; x13 = rotl32(x13, 16)
			x8 += x13; x7 ^= x8; x7 = rotl32(x7, 12)
			x2 += x7; x13 ^= x2; x13 = rotl32(x13, 8)
			x8 += x13; x7 ^= x8; x7 = rotl32(x7, 7)

			x3 += x4; x14 ^= x3; x14 = rotl32(x14, 16)
			x9 += x14; x4 ^= x9; x4 = rotl32(x4, 12)
			x3 += x4; x14 ^= x3; x14 = rotl32(x14, 8)
			x9 += x14; x4 ^= x9; x4 = rotl32(x4, 7)
		}

		acc = (rotl32(acc, 5) ^ (x0 + init[0])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x1 + init[1])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x2 + init[2])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x3 + init[3])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x4 + init[4])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x5 + init[5])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x6 + init[6])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x7 + init[7])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x8 + init[8])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x9 + init[9])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x10 + init[10])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x11 + init[11])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x12 + blk)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x13 + init[13])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x14 + init[14])) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x15 + init[15])) + 0x9e3779b9
	}
	return u64(acc)
}

fn main() {
	if os.args.len < 5 {
		exit(1)
	}
	bench := os.args[1]
	n := os.args[2].int()
	warmup := os.args[3].int()
	runs := os.args[4].int()

	mut u8buf := []u8{}
	mut f64buf := []f64{}
	mut u32buf := []u32{}

	if bench == 'sieve' {
		u8buf = []u8{len: n + 1}
	} else if bench == 'matmul' {
		f64buf = []f64{len: n * n * 3}
	} else if bench == 'quicksort' {
		u32buf = []u32{len: n}
	}

	mut checksum := u64(0)
	for _ in 0 .. warmup {
		match bench {
			'sieve' { checksum = bench_sieve(n, mut u8buf) }
			'matmul' { checksum = bench_matmul(n, mut f64buf) }
			'quicksort' { checksum = bench_quicksort(n, mut u32buf) }
			'nqueens' { checksum = bench_nqueens(n) }
			'chacha20' { checksum = bench_chacha20(n) }
			else { exit(2) }
		}
	}

	mut times := []i64{len: runs}
	for r in 0 .. runs {
		t0 := time.sys_mono_now()
		match bench {
			'sieve' { checksum = bench_sieve(n, mut u8buf) }
			'matmul' { checksum = bench_matmul(n, mut f64buf) }
			'quicksort' { checksum = bench_quicksort(n, mut u32buf) }
			'nqueens' { checksum = bench_nqueens(n) }
			'chacha20' { checksum = bench_chacha20(n) }
			else { exit(2) }
		}
		t1 := time.sys_mono_now()
		times[r] = i64(t1 - t0)
	}

	print('${checksum}')
	for t in times {
		print(' ${t}')
	}
	println('')
}
