// MoonBit implementation of the exact same 5 benchmark kernels

///|
let u8_ref : Ref[FixedArray[Byte]] = { val: FixedArray::make(0, b'\x00'), }

///|
let f64_ref : Ref[FixedArray[Double]] = { val: FixedArray::make(0, 0.0), }

///|
let u32_ref : Ref[FixedArray[UInt32]] = { val: FixedArray::make(0, 0U), }

///|
fn rotl32(x : UInt32, r : Int32) -> UInt32 {
  (x << r) | (x >> (32 - r))
}

///|
pub fn bench_sieve(n : Int32) -> UInt64 {
  let sz = n + 1
  if u8_ref.val.length() < sz {
    u8_ref.val = FixedArray::make(sz, b'\x00')
  }
  let is_comp = u8_ref.val
  for i = 0; i <= n; i = i + 1 {
    is_comp[i] = b'\x00'
  }
  let mut p = 2
  while p * p <= n {
    if is_comp[p] == b'\x00' {
      let mut m = p * p
      while m <= n {
        is_comp[m] = b'\x01'
        m = m + p
      }
    }
    p = p + 1
  }
  let mut sum : UInt64 = 0UL
  for i = 2; i <= n; i = i + 1 {
    if is_comp[i] == b'\x00' {
      sum = sum + i.to_uint64()
    }
  }
  sum
}

///|
pub fn bench_matmul(n : Int32) -> UInt64 {
  let nn = n * n
  let total = nn * 3
  if f64_ref.val.length() < total {
    f64_ref.val = FixedArray::make(total, 0.0)
  }
  let buf = f64_ref.val
  let boff = nn
  let coff = nn * 2
  for i = 0; i < n; i = i + 1 {
    let row = i * n
    for j = 0; j < n; j = j + 1 {
      buf[row + j] = ((i * 131 + j * 17) & 255).to_double() * 0.00390625
      buf[boff + row + j] = ((i * 19 + j * 97) & 255).to_double() * 0.00390625
      buf[coff + row + j] = 0.0
    }
  }
  for i = 0; i < n; i = i + 1 {
    let irow = i * n
    let cirow = coff + irow
    for k = 0; k < n; k = k + 1 {
      let aik = buf[irow + k]
      let bkrow = boff + k * n
      for j = 0; j < n; j = j + 1 {
        buf[cirow + j] = buf[cirow + j] + aik * buf[bkrow + j]
      }
    }
  }
  let mut acc = 0.0
  for idx = 0; idx < nn; idx = idx + 1 {
    acc = acc + buf[coff + idx]
  }
  (acc * 65536.0).to_uint64()
}

///|
fn qsort_u32(arr : FixedArray[UInt32], lo_in : Int32, hi_in : Int32) -> Unit {
  let mut lo = lo_in
  let mut hi = hi_in
  while lo < hi {
    let mid = lo + ((hi - lo) >> 1)
    if arr[mid] < arr[lo] {
      let t = arr[lo]
      arr[lo] = arr[mid]
      arr[mid] = t
    }
    if arr[hi] < arr[lo] {
      let t = arr[lo]
      arr[lo] = arr[hi]
      arr[hi] = t
    }
    if arr[hi] < arr[mid] {
      let t = arr[mid]
      arr[mid] = arr[hi]
      arr[hi] = t
    }
    let pivot = arr[mid]
    let mut i = lo
    let mut j = hi
    while true {
      while arr[i] < pivot {
        i = i + 1
      }
      while arr[j] > pivot {
        j = j - 1
      }
      if i >= j {
        break
      }
      let t = arr[i]
      arr[i] = arr[j]
      arr[j] = t
      i = i + 1
      j = j - 1
    }
    if j - lo < hi - j {
      if lo < j {
        qsort_u32(arr, lo, j)
      }
      lo = j + 1
    } else {
      if j + 1 < hi {
        qsort_u32(arr, j + 1, hi)
      }
      hi = j
    }
  }
}

///|
pub fn bench_quicksort(n : Int32) -> UInt64 {
  if u32_ref.val.length() < n {
    u32_ref.val = FixedArray::make(n, 0U)
  }
  let arr = u32_ref.val
  let mut state : UInt32 = 0x12345678U
  for i = 0; i < n; i = i + 1 {
    state = state ^ (state << 13)
    state = state ^ (state >> 17)
    state = state ^ (state << 5)
    arr[i] = state
  }
  if n > 1 {
    qsort_u32(arr, 0, n - 1)
  }
  let mut h : UInt32 = 2166136261U
  for i = 0; i < n; i = i + 1 {
    if i > 0 && arr[i - 1] > arr[i] {
      return 0UL
    }
    h = (h ^ arr[i]) * 16777619U
  }
  h.to_uint64()
}

///|
fn solve_nqueens(
  all_mask : UInt32,
  cols : UInt32,
  d1 : UInt32,
  d2 : UInt32,
) -> UInt64 {
  if cols == all_mask {
    return 1UL
  }
  let mut count : UInt64 = 0UL
  let mut avail = all_mask & (cols | d1 | d2).lnot()
  while avail != 0U {
    let bit = avail & (0U - avail)
    avail = avail & (avail - 1U)
    count = count +
      solve_nqueens(all_mask, cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1)
  }
  count
}

///|
pub fn bench_nqueens(n : Int32) -> UInt64 {
  let all_mask = (1U << n) - 1U
  solve_nqueens(all_mask, 0U, 0U, 0U)
}

///|
pub fn bench_chacha20(n_blocks : Int32) -> UInt64 {
  let i0 = 0x61707865U
  let i1 = 0x3320646eU
  let i2 = 0x79622d32U
  let i3 = 0x6b206574U
  let i4 = 0x03020100U
  let i5 = 0x07060504U
  let i6 = 0x0b0a0908U
  let i7 = 0x0f0e0d0cU
  let i8 = 0x13121110U
  let i9 = 0x17161514U
  let i10 = 0x1b1a1918U
  let i11 = 0x1f1e1d1cU
  let i13 = 0x09000000U
  let i14 = 0x4a000000U
  let i15 = 0x00000000U

  let mut acc : UInt32 = 0U
  let nb = n_blocks.reinterpret_as_uint()
  let mut blk : UInt32 = 0U
  while blk < nb {
    let mut x0 = i0
    let mut x1 = i1
    let mut x2 = i2
    let mut x3 = i3
    let mut x4 = i4
    let mut x5 = i5
    let mut x6 = i6
    let mut x7 = i7
    let mut x8 = i8
    let mut x9 = i9
    let mut x10 = i10
    let mut x11 = i11
    let mut x12 = blk
    let mut x13 = i13
    let mut x14 = i14
    let mut x15 = i15

    for _r = 0; _r < 10; _r = _r + 1 {
      x0 = x0 + x4
      x12 = rotl32(x12 ^ x0, 16)
      x8 = x8 + x12
      x4 = rotl32(x4 ^ x8, 12)
      x0 = x0 + x4
      x12 = rotl32(x12 ^ x0, 8)
      x8 = x8 + x12
      x4 = rotl32(x4 ^ x8, 7)

      x1 = x1 + x5
      x13 = rotl32(x13 ^ x1, 16)
      x9 = x9 + x13
      x5 = rotl32(x5 ^ x9, 12)
      x1 = x1 + x5
      x13 = rotl32(x13 ^ x1, 8)
      x9 = x9 + x13
      x5 = rotl32(x5 ^ x9, 7)

      x2 = x2 + x6
      x14 = rotl32(x14 ^ x2, 16)
      x10 = x10 + x14
      x6 = rotl32(x6 ^ x10, 12)
      x2 = x2 + x6
      x14 = rotl32(x14 ^ x2, 8)
      x10 = x10 + x14
      x6 = rotl32(x6 ^ x10, 7)

      x3 = x3 + x7
      x15 = rotl32(x15 ^ x3, 16)
      x11 = x11 + x15
      x7 = rotl32(x7 ^ x11, 12)
      x3 = x3 + x7
      x15 = rotl32(x15 ^ x3, 8)
      x11 = x11 + x15
      x7 = rotl32(x7 ^ x11, 7)

      x0 = x0 + x5
      x15 = rotl32(x15 ^ x0, 16)
      x10 = x10 + x15
      x5 = rotl32(x5 ^ x10, 12)
      x0 = x0 + x5
      x15 = rotl32(x15 ^ x0, 8)
      x10 = x10 + x15
      x5 = rotl32(x5 ^ x10, 7)

      x1 = x1 + x6
      x12 = rotl32(x12 ^ x1, 16)
      x11 = x11 + x12
      x6 = rotl32(x6 ^ x11, 12)
      x1 = x1 + x6
      x12 = rotl32(x12 ^ x1, 8)
      x11 = x11 + x12
      x6 = rotl32(x6 ^ x11, 7)

      x2 = x2 + x7
      x13 = rotl32(x13 ^ x2, 16)
      x8 = x8 + x13
      x7 = rotl32(x7 ^ x8, 12)
      x2 = x2 + x7
      x13 = rotl32(x13 ^ x2, 8)
      x8 = x8 + x13
      x7 = rotl32(x7 ^ x8, 7)

      x3 = x3 + x4
      x14 = rotl32(x14 ^ x3, 16)
      x9 = x9 + x14
      x4 = rotl32(x4 ^ x9, 12)
      x3 = x3 + x4
      x14 = rotl32(x14 ^ x3, 8)
      x9 = x9 + x14
      x4 = rotl32(x4 ^ x9, 7)
    }

    acc = (rotl32(acc, 5) ^ (x0 + i0)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x1 + i1)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x2 + i2)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x3 + i3)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x4 + i4)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x5 + i5)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x6 + i6)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x7 + i7)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x8 + i8)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x9 + i9)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x10 + i10)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x11 + i11)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x12 + blk)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x13 + i13)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x14 + i14)) + 0x9e3779b9U
    acc = (rotl32(acc, 5) ^ (x15 + i15)) + 0x9e3779b9U

    blk = blk + 1U
  }
  acc.to_uint64()
}
