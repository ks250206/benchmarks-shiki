// V native WASM backend implementation of the exact same 5 kernels

fn rotl32(x u32, r u32) u32 {
	return (x << r) | (x >> (32 - r))
}

@[export: 'bench_sieve']
pub fn bench_sieve(n int) u64 {
	sz := n + 1
	mut is_comp := []u8{len: sz}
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

@[export: 'bench_matmul']
pub fn bench_matmul(n int) u64 {
	nn := n * n
	mut a := []f64{len: nn}
	mut b := []f64{len: nn}
	mut c := []f64{len: nn}
	for i := 0; i < n; i++ {
		row := i * n
		for j := 0; j < n; j++ {
			a[row + j] = f64((i * 131 + j * 17) & 255) * 0.00390625
			b[row + j] = f64((i * 19 + j * 97) & 255) * 0.00390625
			c[row + j] = 0.0
		}
	}
	for i := 0; i < n; i++ {
		irow := i * n
		for k := 0; k < n; k++ {
			aik := a[irow + k]
			krow := k * n
			for j := 0; j < n; j++ {
				c[irow + j] += aik * b[krow + j]
			}
		}
	}
	mut acc := f64(0.0)
	for idx := 0; idx < nn; idx++ {
		acc += c[idx]
	}
	return u64(acc * 65536.0)
}

@[export: 'bench_quicksort']
pub fn bench_quicksort(n int) u64 {
	mut arr := []u32{len: n}
	mut state := u32(0x12345678)
	for i := 0; i < n; i++ {
		state ^= state << 13
		state ^= state >> 17
		state ^= state << 5
		arr[i] = state
	}
	if n > 1 {
		mut slo := []int{len: 64}
		mut shi := []int{len: 64}
		mut sp := 0
		slo[0] = 0
		shi[0] = n - 1
		sp = 1
		for sp > 0 {
			sp--
			mut lo := slo[sp]
			mut hi := shi[sp]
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
					if lo < j {
						slo[sp] = lo
						shi[sp] = j
						sp++
					}
					lo = j + 1
				} else {
					if j + 1 < hi {
						slo[sp] = j + 1
						shi[sp] = hi
						sp++
					}
					hi = j
				}
			}
		}
	}
	mut h := u32(2166136261)
	for i := 0; i < n; i++ {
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

@[export: 'bench_nqueens']
pub fn bench_nqueens(n int) u64 {
	all_mask := (u32(1) << u32(n)) - 1
	return solve_nqueens(all_mask, 0, 0, 0)
}

@[export: 'bench_chacha20']
pub fn bench_chacha20(n_blocks int) u64 {
	k0 := u32(0x61707865); k1 := u32(0x3320646e); k2 := u32(0x79622d32); k3 := u32(0x6b206574)
	k4 := u32(0x03020100); k5 := u32(0x07060504); k6 := u32(0x0b0a0908); k7 := u32(0x0f0e0d0c)
	k8 := u32(0x13121110); k9 := u32(0x17161514); k10 := u32(0x1b1a1918); k11 := u32(0x1f1e1d1c)
	k13 := u32(0x09000000); k14 := u32(0x4a000000); k15 := u32(0x00000000)

	mut acc := u32(0)
	for blk := u32(0); blk < u32(n_blocks); blk++ {
		mut x0 := k0; mut x1 := k1; mut x2 := k2; mut x3 := k3
		mut x4 := k4; mut x5 := k5; mut x6 := k6; mut x7 := k7
		mut x8 := k8; mut x9 := k9; mut x10 := k10; mut x11 := k11
		mut x12 := blk; mut x13 := k13; mut x14 := k14; mut x15 := k15

		for r := 0; r < 10; r++ {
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

		acc = (rotl32(acc, 5) ^ (x0 + k0)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x1 + k1)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x2 + k2)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x3 + k3)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x4 + k4)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x5 + k5)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x6 + k6)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x7 + k7)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x8 + k8)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x9 + k9)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x10 + k10)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x11 + k11)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x12 + blk)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x13 + k13)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x14 + k14)) + 0x9e3779b9
		acc = (rotl32(acc, 5) ^ (x15 + k15)) + 0x9e3779b9
	}
	return u64(acc)
}
