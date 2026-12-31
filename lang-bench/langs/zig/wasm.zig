const std = @import("std");

var scratch: [12 * 1024 * 1024]u8 align(16) = undefined;

inline fn rotl32(x: u32, comptime r: u5) u32 {
    return (x << r) | (x >> @as(u5, @intCast(32 - @as(u6, r))));
}

export fn bench_sieve(n: i32) u64 {
    const nu: usize = @intCast(n);
    const is_comp = scratch[0 .. nu + 1];
    @memset(is_comp, 0);

    var p: usize = 2;
    while (p * p <= nu) : (p += 1) {
        if (is_comp[p] == 0) {
            var m: usize = p * p;
            while (m <= nu) : (m += p) {
                is_comp[m] = 1;
            }
        }
    }
    var sum: u64 = 0;
    var i: usize = 2;
    while (i <= nu) : (i += 1) {
        if (is_comp[i] == 0) {
            sum += @as(u64, i);
        }
    }
    return sum;
}

export fn bench_matmul(n: i32) u64 {
    const nu: usize = @intCast(n);
    const nn = nu * nu;
    const buf: []f64 = @alignCast(std.mem.bytesAsSlice(f64, scratch[0 .. nn * 3 * 8]));
    const a = buf[0..nn];
    const b = buf[nn .. nn * 2];
    const c = buf[nn * 2 .. nn * 3];

    for (0..nu) |i| {
        const row = i * nu;
        for (0..nu) |j| {
            a[row + j] = @as(f64, @floatFromInt((i * 131 + j * 17) & 255)) * 0.00390625;
            b[row + j] = @as(f64, @floatFromInt((i * 19 + j * 97) & 255)) * 0.00390625;
            c[row + j] = 0.0;
        }
    }
    for (0..nu) |i| {
        const irow = i * nu;
        for (0..nu) |k| {
            const aik = a[irow + k];
            const krow = k * nu;
            for (0..nu) |j| {
                c[irow + j] += aik * b[krow + j];
            }
        }
    }
    var acc: f64 = 0.0;
    for (c) |v| {
        acc += v;
    }
    return @intFromFloat(acc * 65536.0);
}

fn qsortU32(arr: []u32, lo_in: usize, hi_in: usize) void {
    var lo = lo_in;
    var hi = hi_in;
    while (lo < hi) {
        const mid = lo + ((hi - lo) >> 1);
        if (arr[mid] < arr[lo]) std.mem.swap(u32, &arr[lo], &arr[mid]);
        if (arr[hi] < arr[lo]) std.mem.swap(u32, &arr[lo], &arr[hi]);
        if (arr[hi] < arr[mid]) std.mem.swap(u32, &arr[mid], &arr[hi]);
        const pivot = arr[mid];
        var i = lo;
        var j = hi;
        while (true) {
            while (arr[i] < pivot) i += 1;
            while (arr[j] > pivot) j -= 1;
            if (i >= j) break;
            std.mem.swap(u32, &arr[i], &arr[j]);
            i += 1;
            j -= 1;
        }
        if (j - lo < hi - j) {
            if (lo < j) qsortU32(arr, lo, j);
            lo = j + 1;
        } else {
            if (j + 1 < hi) qsortU32(arr, j + 1, hi);
            hi = j;
        }
    }
}

export fn bench_quicksort(n: i32) u64 {
    const nu: usize = @intCast(n);
    const arr: []u32 = @alignCast(std.mem.bytesAsSlice(u32, scratch[0 .. nu * 4]));
    var state: u32 = 0x12345678;
    for (arr) |*x| {
        state ^= state << 13;
        state ^= state >> 17;
        state ^= state << 5;
        x.* = state;
    }
    if (nu > 1) qsortU32(arr, 0, nu - 1);

    var h: u32 = 2166136261;
    for (0..nu) |i| {
        if (i > 0 and arr[i - 1] > arr[i]) return 0;
        h = (h ^ arr[i]) *% 16777619;
    }
    return @as(u64, h);
}

fn solveNqueens(all_mask: u32, cols: u32, d1: u32, d2: u32) u64 {
    if (cols == all_mask) return 1;
    var count: u64 = 0;
    var avail = all_mask & ~(cols | d1 | d2);
    while (avail != 0) {
        const bit = avail & (0 -% avail);
        avail &= avail - 1;
        count += solveNqueens(all_mask, cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1);
    }
    return count;
}

export fn bench_nqueens(n: i32) u64 {
    const all_mask: u32 = (@as(u32, 1) << @intCast(n)) - 1;
    return solveNqueens(all_mask, 0, 0, 0);
}

inline fn qr(a: *u32, b: *u32, c: *u32, d: *u32) void {
    a.* +%= b.*; d.* ^= a.*; d.* = rotl32(d.*, 16);
    c.* +%= d.*; b.* ^= c.*; b.* = rotl32(b.*, 12);
    a.* +%= b.*; d.* ^= a.*; d.* = rotl32(d.*, 8);
    c.* +%= d.*; b.* ^= c.*; b.* = rotl32(b.*, 7);
}

export fn bench_chacha20(n_blocks: i32) u64 {
    const init = [16]u32{
        0x61707865, 0x3320646e, 0x79622d32, 0x6b206574,
        0x03020100, 0x07060504, 0x0b0a0908, 0x0f0e0d0c,
        0x13121110, 0x17161514, 0x1b1a1918, 0x1f1e1d1c,
        0x00000000, 0x09000000, 0x4a000000, 0x00000000,
    };
    var acc: u32 = 0;
    const nb: u32 = @intCast(n_blocks);
    var blk: u32 = 0;
    while (blk < nb) : (blk += 1) {
        var x0 = init[0]; var x1 = init[1]; var x2 = init[2]; var x3 = init[3];
        var x4 = init[4]; var x5 = init[5]; var x6 = init[6]; var x7 = init[7];
        var x8 = init[8]; var x9 = init[9]; var x10 = init[10]; var x11 = init[11];
        var x12 = blk; var x13 = init[13]; var x14 = init[14]; var x15 = init[15];

        var r: u32 = 0;
        while (r < 10) : (r += 1) {
            qr(&x0, &x4, &x8, &x12);
            qr(&x1, &x5, &x9, &x13);
            qr(&x2, &x6, &x10, &x14);
            qr(&x3, &x7, &x11, &x15);
            qr(&x0, &x5, &x10, &x15);
            qr(&x1, &x6, &x11, &x12);
            qr(&x2, &x7, &x8, &x13);
            qr(&x3, &x4, &x9, &x14);
        }

        const out = [16]u32{
            x0 +% init[0], x1 +% init[1], x2 +% init[2], x3 +% init[3],
            x4 +% init[4], x5 +% init[5], x6 +% init[6], x7 +% init[7],
            x8 +% init[8], x9 +% init[9], x10 +% init[10], x11 +% init[11],
            x12 +% blk, x13 +% init[13], x14 +% init[14], x15 +% init[15],
        };
        for (out) |w| {
            acc = (rotl32(acc, 5) ^ w) +% 0x9e3779b9;
        }
    }
    return @as(u64, acc);
}
