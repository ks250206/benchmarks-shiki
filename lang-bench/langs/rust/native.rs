use std::env;
use std::hint::black_box;
use std::time::Instant;

fn bench_sieve(n: i32, buf: &mut Vec<u8>) -> u64 {
    let sz = (n as usize) + 1;
    if buf.len() < sz {
        buf.resize(sz, 0);
    }
    let is_comp = &mut buf[..sz];
    is_comp.fill(0);

    let mut p: usize = 2;
    let nu = n as usize;
    while p * p <= nu {
        if is_comp[p] == 0 {
            let mut m = p * p;
            while m <= nu {
                is_comp[m] = 1;
                m += p;
            }
        }
        p += 1;
    }
    let mut sum: u64 = 0;
    for i in 2..=nu {
        if is_comp[i] == 0 {
            sum += i as u64;
        }
    }
    sum
}

fn bench_matmul(n: i32, buf: &mut Vec<f64>) -> u64 {
    let nu = n as usize;
    let nn = nu * nu;
    if buf.len() < nn * 3 {
        buf.resize(nn * 3, 0.0);
    }
    let (a, rest) = buf.split_at_mut(nn);
    let (b, c) = rest.split_at_mut(nn);
    let c = &mut c[..nn];

    for i in 0..nu {
        let row = i * nu;
        for j in 0..nu {
            a[row + j] = (((i * 131 + j * 17) & 255) as f64) * 0.00390625;
            b[row + j] = (((i * 19 + j * 97) & 255) as f64) * 0.00390625;
            c[row + j] = 0.0;
        }
    }
    for i in 0..nu {
        let irow = i * nu;
        for k in 0..nu {
            let aik = a[irow + k];
            let krow = k * nu;
            for j in 0..nu {
                c[irow + j] += aik * b[krow + j];
            }
        }
    }
    let mut acc: f64 = 0.0;
    for &v in c.iter() {
        acc += v;
    }
    (acc * 65536.0) as u64
}

fn qsort_u32(arr: &mut [u32], mut lo: usize, mut hi: usize) {
    while lo < hi {
        let mid = lo + ((hi - lo) >> 1);
        if arr[mid] < arr[lo] { arr.swap(lo, mid); }
        if arr[hi] < arr[lo] { arr.swap(lo, hi); }
        if arr[hi] < arr[mid] { arr.swap(mid, hi); }
        let pivot = arr[mid];
        let mut i = lo;
        let mut j = hi;
        loop {
            while arr[i] < pivot { i += 1; }
            while arr[j] > pivot { j -= 1; }
            if i >= j { break; }
            arr.swap(i, j);
            i += 1;
            j -= 1;
        }
        if j - lo < hi - j {
            if lo < j { qsort_u32(arr, lo, j); }
            lo = j + 1;
        } else {
            if j + 1 < hi { qsort_u32(arr, j + 1, hi); }
            hi = j;
        }
    }
}

fn bench_quicksort(n: i32, buf: &mut Vec<u32>) -> u64 {
    let nu = n as usize;
    if buf.len() < nu {
        buf.resize(nu, 0);
    }
    let arr = &mut buf[..nu];
    let mut state: u32 = 0x1234_5678;
    for x in arr.iter_mut() {
        state ^= state << 13;
        state ^= state >> 17;
        state ^= state << 5;
        *x = state;
    }
    if nu > 1 {
        qsort_u32(arr, 0, nu - 1);
    }
    let mut h: u32 = 2166136261;
    for i in 0..nu {
        if i > 0 && arr[i - 1] > arr[i] {
            return 0;
        }
        h = (h ^ arr[i]).wrapping_mul(16777619);
    }
    h as u64
}

fn solve_nqueens(all_mask: u32, cols: u32, d1: u32, d2: u32) -> u64 {
    if cols == all_mask {
        return 1;
    }
    let mut count: u64 = 0;
    let mut avail = all_mask & !(cols | d1 | d2);
    while avail != 0 {
        let bit = avail & avail.wrapping_neg();
        avail &= avail - 1;
        count += solve_nqueens(all_mask, cols | bit, (d1 | bit) << 1, (d2 | bit) >> 1);
    }
    count
}

fn bench_nqueens(n: i32) -> u64 {
    let all_mask = (1u32 << (n as u32)) - 1;
    solve_nqueens(all_mask, 0, 0, 0)
}

#[inline(always)]
fn qr(a: &mut u32, b: &mut u32, c: &mut u32, d: &mut u32) {
    *a = a.wrapping_add(*b); *d ^= *a; *d = d.rotate_left(16);
    *c = c.wrapping_add(*d); *b ^= *c; *b = b.rotate_left(12);
    *a = a.wrapping_add(*b); *d ^= *a; *d = d.rotate_left(8);
    *c = c.wrapping_add(*d); *b ^= *c; *b = b.rotate_left(7);
}

fn bench_chacha20(n_blocks: i32) -> u64 {
    const INIT: [u32; 16] = [
        0x61707865, 0x3320646e, 0x79622d32, 0x6b206574,
        0x03020100, 0x07060504, 0x0b0a0908, 0x0f0e0d0c,
        0x13121110, 0x17161514, 0x1b1a1918, 0x1f1e1d1c,
        0x00000000, 0x09000000, 0x4a000000, 0x00000000,
    ];
    let mut acc: u32 = 0;
    for blk in 0..(n_blocks as u32) {
        let (mut x0, mut x1, mut x2, mut x3) = (INIT[0], INIT[1], INIT[2], INIT[3]);
        let (mut x4, mut x5, mut x6, mut x7) = (INIT[4], INIT[5], INIT[6], INIT[7]);
        let (mut x8, mut x9, mut x10, mut x11) = (INIT[8], INIT[9], INIT[10], INIT[11]);
        let (mut x12, mut x13, mut x14, mut x15) = (blk, INIT[13], INIT[14], INIT[15]);

        for _ in 0..10 {
            qr(&mut x0, &mut x4, &mut x8, &mut x12);
            qr(&mut x1, &mut x5, &mut x9, &mut x13);
            qr(&mut x2, &mut x6, &mut x10, &mut x14);
            qr(&mut x3, &mut x7, &mut x11, &mut x15);
            qr(&mut x0, &mut x5, &mut x10, &mut x15);
            qr(&mut x1, &mut x6, &mut x11, &mut x12);
            qr(&mut x2, &mut x7, &mut x8, &mut x13);
            qr(&mut x3, &mut x4, &mut x9, &mut x14);
        }

        let out = [
            x0.wrapping_add(INIT[0]), x1.wrapping_add(INIT[1]), x2.wrapping_add(INIT[2]), x3.wrapping_add(INIT[3]),
            x4.wrapping_add(INIT[4]), x5.wrapping_add(INIT[5]), x6.wrapping_add(INIT[6]), x7.wrapping_add(INIT[7]),
            x8.wrapping_add(INIT[8]), x9.wrapping_add(INIT[9]), x10.wrapping_add(INIT[10]), x11.wrapping_add(INIT[11]),
            x12.wrapping_add(blk), x13.wrapping_add(INIT[13]), x14.wrapping_add(INIT[14]), x15.wrapping_add(INIT[15]),
        ];
        for w in out {
            acc = (acc.rotate_left(5) ^ w).wrapping_add(0x9e3779b9);
        }
    }
    acc as u64
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 5 {
        eprintln!("usage: {} <bench> <n> <warmup> <runs>", args[0]);
        std::process::exit(1);
    }
    let bench = args[1].as_str();
    let n: i32 = args[2].parse().unwrap();
    let warmup: usize = args[3].parse().unwrap();
    let runs: usize = args[4].parse().unwrap();

    let mut u8buf = Vec::new();
    let mut f64buf = Vec::new();
    let mut u32buf = Vec::new();

    let mut run_one = || -> u64 {
        match bench {
            "sieve" => bench_sieve(black_box(n), &mut u8buf),
            "matmul" => bench_matmul(black_box(n), &mut f64buf),
            "quicksort" => bench_quicksort(black_box(n), &mut u32buf),
            "nqueens" => bench_nqueens(black_box(n)),
            "chacha20" => bench_chacha20(black_box(n)),
            _ => {
                eprintln!("unknown bench: {bench}");
                std::process::exit(2);
            }
        }
    };

    for _ in 0..warmup {
        black_box(run_one());
    }
    let mut times = Vec::with_capacity(runs);
    let mut checksum = 0u64;
    for _ in 0..runs {
        let t0 = Instant::now();
        checksum = black_box(run_one());
        let dt = t0.elapsed().as_nanos() as u64;
        times.push(dt);
    }
    print!("{checksum}");
    for t in times {
        print!(" {t}");
    }
    println!();
}
