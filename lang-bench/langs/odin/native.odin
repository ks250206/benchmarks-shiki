package main

import "core:fmt"
import "core:os"
import "core:strconv"
import "core:time"
import "core:math/bits"

scratch: [12 * 1024 * 1024]u8

bench_sieve :: proc(n: i32) -> u64 {
    nu := int(n)
    is_comp := scratch[:nu + 1]
    for i in 0..=nu {
        is_comp[i] = 0
    }
    for p := 2; p * p <= nu; p += 1 {
        if is_comp[p] == 0 {
            for m := p * p; m <= nu; m += p {
                is_comp[m] = 1
            }
        }
    }
    sum: u64 = 0
    for i := 2; i <= nu; i += 1 {
        if is_comp[i] == 0 {
            sum += u64(i)
        }
    }
    return sum
}

bench_matmul :: proc(n: i32) -> u64 {
    nu := int(n)
    nn := nu * nu
    fbuf := ([^]f64)(&scratch[0])
    a := fbuf[:nn]
    b := fbuf[nn : nn * 2]
    c := fbuf[nn * 2 : nn * 3]

    for i in 0..<nu {
        row := i * nu
        for j in 0..<nu {
            a[row + j] = f64((i * 131 + j * 17) & 255) * 0.00390625
            b[row + j] = f64((i * 19 + j * 97) & 255) * 0.00390625
            c[row + j] = 0.0
        }
    }
    for i in 0..<nu {
        irow := i * nu
        for k in 0..<nu {
            aik := a[irow + k]
            krow := k * nu
            for j in 0..<nu {
                c[irow + j] += aik * b[krow + j]
            }
        }
    }
    acc: f64 = 0.0
    for idx in 0..<nn {
        acc += c[idx]
    }
    return u64(acc * 65536.0)
}

qsort_u32 :: proc(arr: []u32, lo_in, hi_in: int) {
    lo := lo_in
    hi := hi_in
    for lo < hi {
        mid := lo + ((hi - lo) >> 1)
        if arr[mid] < arr[lo] { arr[lo], arr[mid] = arr[mid], arr[lo] }
        if arr[hi] < arr[lo]  { arr[lo], arr[hi] = arr[hi], arr[lo] }
        if arr[hi] < arr[mid] { arr[mid], arr[hi] = arr[hi], arr[mid] }
        pivot := arr[mid]
        i := lo
        j := hi
        for {
            for arr[i] < pivot { i += 1 }
            for arr[j] > pivot { j -= 1 }
            if i >= j { break }
            arr[i], arr[j] = arr[j], arr[i]
            i += 1
            j -= 1
        }
        if j - lo < hi - j {
            if lo < j { qsort_u32(arr, lo, j) }
            lo = j + 1
        } else {
            if j + 1 < hi { qsort_u32(arr, j + 1, hi) }
            hi = j
        }
    }
}

bench_quicksort :: proc(n: i32) -> u64 {
    nu := int(n)
    ubuf := ([^]u32)(&scratch[0])
    arr := ubuf[:nu]
    state: u32 = 0x12345678
    for i in 0..<nu {
        state ~= state << 13
        state ~= state >> 17
        state ~= state << 5
        arr[i] = state
    }
    if nu > 1 {
        qsort_u32(arr, 0, nu - 1)
    }
    h: u32 = 2166136261
    for i in 0..<nu {
        if i > 0 && arr[i - 1] > arr[i] { return 0 }
        h = (h ~ arr[i]) * 16777619
    }
    return u64(h)
}

solve_nqueens :: proc(all_mask, cols, d1, d2: u32) -> u64 {
    if cols == all_mask { return 1 }
    count: u64 = 0
    avail := all_mask & ~(cols | d1 | d2)
    for avail != 0 {
        bit := avail & (0 - avail)
        avail &= avail - 1
        count += solve_nqueens(all_mask, cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1)
    }
    return count
}

bench_nqueens :: proc(n: i32) -> u64 {
    all_mask: u32 = (u32(1) << u32(n)) - 1
    return solve_nqueens(all_mask, 0, 0, 0)
}

qr :: #force_inline proc(a, b, c, d: ^u32) {
    a^ += b^; d^ ~= a^; d^ = bits.rotate_left32(d^, 16)
    c^ += d^; b^ ~= c^; b^ = bits.rotate_left32(b^, 12)
    a^ += b^; d^ ~= a^; d^ = bits.rotate_left32(d^, 8)
    c^ += d^; b^ ~= c^; b^ = bits.rotate_left32(b^, 7)
}

bench_chacha20 :: proc(n_blocks: i32) -> u64 {
    init := [16]u32{
        0x61707865, 0x3320646e, 0x79622d32, 0x6b206574,
        0x03020100, 0x07060504, 0x0b0a0908, 0x0f0e0d0c,
        0x13121110, 0x17161514, 0x1b1a1918, 0x1f1e1d1c,
        0x00000000, 0x09000000, 0x4a000000, 0x00000000,
    }
    acc: u32 = 0
    nb := u32(n_blocks)
    for blk: u32 = 0; blk < nb; blk += 1 {
        x0, x1, x2, x3 := init[0], init[1], init[2], init[3]
        x4, x5, x6, x7 := init[4], init[5], init[6], init[7]
        x8, x9, x10, x11 := init[8], init[9], init[10], init[11]
        x12, x13, x14, x15 := blk, init[13], init[14], init[15]

        for _ in 0..<10 {
            qr(&x0, &x4, &x8, &x12)
            qr(&x1, &x5, &x9, &x13)
            qr(&x2, &x6, &x10, &x14)
            qr(&x3, &x7, &x11, &x15)
            qr(&x0, &x5, &x10, &x15)
            qr(&x1, &x6, &x11, &x12)
            qr(&x2, &x7, &x8, &x13)
            qr(&x3, &x4, &x9, &x14)
        }

        out := [16]u32{
            x0 + init[0], x1 + init[1], x2 + init[2], x3 + init[3],
            x4 + init[4], x5 + init[5], x6 + init[6], x7 + init[7],
            x8 + init[8], x9 + init[9], x10 + init[10], x11 + init[11],
            x12 + blk, x13 + init[13], x14 + init[14], x15 + init[15],
        }
        for i in 0..<16 {
            acc = (bits.rotate_left32(acc, 5) ~ out[i]) + 0x9e3779b9
        }
    }
    return u64(acc)
}

sink: u64

main :: proc() {
    if len(os.args) < 5 {
        os.exit(1)
    }
    bench := os.args[1]
    n_val, _ := strconv.parse_int(os.args[2])
    w_val, _ := strconv.parse_int(os.args[3])
    r_val, _ := strconv.parse_int(os.args[4])
    n := i32(n_val)

    run_one :: proc(b: string, n: i32) -> u64 {
        switch b {
        case "sieve": return bench_sieve(n)
        case "matmul": return bench_matmul(n)
        case "quicksort": return bench_quicksort(n)
        case "nqueens": return bench_nqueens(n)
        case "chacha20": return bench_chacha20(n)
        }
        os.exit(2)
    }

    for _ in 0..<w_val {
        sink = run_one(bench, n)
    }

    times := make([]i64, r_val)
    checksum: u64 = 0
    for r in 0..<r_val {
        t0 := time.tick_now()
        checksum = run_one(bench, n)
        dt := time.tick_since(t0)
        sink = checksum
        times[r] = time.duration_nanoseconds(dt)
    }

    fmt.printf("%d", checksum)
    for t in times {
        fmt.printf(" %d", t)
    }
    fmt.println()
}
