;; Hand-written WebAssembly Text (WAT) implementation of the exact same 5 benchmark kernels
;; Linear memory: 192 pages = 12 MiB (0 bytes in .wasm binary!)
(module
  (memory (export "memory") 192)

  ;; 1. Sieve of Eratosthenes: bench_sieve(n: i32) -> i64
  (func (export "bench_sieve") (param $n i32) (result i64)
    (local $i i32)
    (local $p i32)
    (local $m i32)
    (local $sum i64)

    ;; zero out bytes 0..n
    (memory.fill (i32.const 0) (i32.const 0) (i32.add (local.get $n) (i32.const 1)))

    (local.set $p (i32.const 2))
    (block $break_p
      (loop $loop_p
        (br_if $break_p (i32.gt_s (i32.mul (local.get $p) (local.get $p)) (local.get $n)))
        (if (i32.eqz (i32.load8_u (local.get $p)))
          (then
            (local.set $m (i32.mul (local.get $p) (local.get $p)))
            (block $break_m
              (loop $loop_m
                (br_if $break_m (i32.gt_s (local.get $m) (local.get $n)))
                (i32.store8 (local.get $m) (i32.const 1))
                (local.set $m (i32.add (local.get $m) (local.get $p)))
                (br $loop_m)
              )
            )
          )
        )
        (local.set $p (i32.add (local.get $p) (i32.const 1)))
        (br $loop_p)
      )
    )

    (local.set $sum (i64.const 0))
    (local.set $i (i32.const 2))
    (block $break_s
      (loop $loop_s
        (br_if $break_s (i32.gt_s (local.get $i) (local.get $n)))
        (if (i32.eqz (i32.load8_u (local.get $i)))
          (then
            (local.set $sum (i64.add (local.get $sum) (i64.extend_i32_u (local.get $i))))
          )
        )
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $loop_s)
      )
    )
    (local.get $sum)
  )

  ;; 2. Dense f64 Matrix Multiply (i-k-j): bench_matmul(n: i32) -> i64
  (func (export "bench_matmul") (param $n i32) (result i64)
    (local $nn i32)
    (local $b_base i32)
    (local $c_base i32)
    (local $i i32)
    (local $j i32)
    (local $k i32)
    (local $row i32)
    (local $irow_bytes i32)
    (local $krow_bytes i32)
    (local $ci_addr i32)
    (local $bk_addr i32)
    (local $aik f64)
    (local $acc f64)
    (local $idx i32)
    (local $off i32)

    (local.set $nn (i32.mul (local.get $n) (local.get $n)))
    (local.set $b_base (i32.shl (local.get $nn) (i32.const 3)))
    (local.set $c_base (i32.shl (local.get $b_base) (i32.const 1)))

    ;; Initialize A, B, C
    (local.set $i (i32.const 0))
    (block $bi
      (loop $li
        (br_if $bi (i32.ge_s (local.get $i) (local.get $n)))
        (local.set $row (i32.mul (local.get $i) (local.get $n)))
        (local.set $j (i32.const 0))
        (block $bj
          (loop $lj
            (br_if $bj (i32.ge_s (local.get $j) (local.get $n)))
            (local.set $off (i32.shl (i32.add (local.get $row) (local.get $j)) (i32.const 3)))
            ;; a[row+j] = ((i*131 + j*17) & 255) * 0.00390625
            (f64.store (local.get $off)
              (f64.mul
                (f64.convert_i32_s
                  (i32.and
                    (i32.add (i32.mul (local.get $i) (i32.const 131)) (i32.mul (local.get $j) (i32.const 17)))
                    (i32.const 255)))
                (f64.const 0.00390625)))
            ;; b[row+j] = ((i*19 + j*97) & 255) * 0.00390625
            (f64.store (i32.add (local.get $b_base) (local.get $off))
              (f64.mul
                (f64.convert_i32_s
                  (i32.and
                    (i32.add (i32.mul (local.get $i) (i32.const 19)) (i32.mul (local.get $j) (i32.const 97)))
                    (i32.const 255)))
                (f64.const 0.00390625)))
            ;; c[row+j] = 0.0
            (f64.store (i32.add (local.get $c_base) (local.get $off)) (f64.const 0.0))
            (local.set $j (i32.add (local.get $j) (i32.const 1)))
            (br $lj)
          )
        )
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $li)
      )
    )

    ;; Multiply i-k-j
    (local.set $i (i32.const 0))
    (block $mi
      (loop $mli
        (br_if $mi (i32.ge_s (local.get $i) (local.get $n)))
        (local.set $irow_bytes (i32.shl (i32.mul (local.get $i) (local.get $n)) (i32.const 3)))
        (local.set $k (i32.const 0))
        (block $mk
          (loop $mlk
            (br_if $mk (i32.ge_s (local.get $k) (local.get $n)))
            (local.set $aik (f64.load (i32.add (local.get $irow_bytes) (i32.shl (local.get $k) (i32.const 3)))))
            (local.set $krow_bytes (i32.add (local.get $b_base) (i32.shl (i32.mul (local.get $k) (local.get $n)) (i32.const 3))))
            (local.set $ci_addr (i32.add (local.get $c_base) (local.get $irow_bytes)))
            (local.set $bk_addr (local.get $krow_bytes))
            (local.set $j (i32.const 0))
            (block $mj
              (loop $mlj
                (br_if $mj (i32.ge_s (local.get $j) (local.get $n)))
                (f64.store (local.get $ci_addr)
                  (f64.add
                    (f64.load (local.get $ci_addr))
                    (f64.mul (local.get $aik) (f64.load (local.get $bk_addr)))))
                (local.set $ci_addr (i32.add (local.get $ci_addr) (i32.const 8)))
                (local.set $bk_addr (i32.add (local.get $bk_addr) (i32.const 8)))
                (local.set $j (i32.add (local.get $j) (i32.const 1)))
                (br $mlj)
              )
            )
            (local.set $k (i32.add (local.get $k) (i32.const 1)))
            (br $mlk)
          )
        )
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $mli)
      )
    )

    ;; Checksum
    (local.set $acc (f64.const 0.0))
    (local.set $idx (i32.const 0))
    (block $bsum
      (loop $lsum
        (br_if $bsum (i32.ge_s (local.get $idx) (local.get $nn)))
        (local.set $acc (f64.add (local.get $acc) (f64.load (i32.add (local.get $c_base) (i32.shl (local.get $idx) (i32.const 3))))))
        (local.set $idx (i32.add (local.get $idx) (i32.const 1)))
        (br $lsum)
      )
    )
    (i64.trunc_f64_u (f64.mul (local.get $acc) (f64.const 65536.0)))
  )

  ;; 3. Median-of-3 Hoare Quicksort on u32 array at offset 0
  (func $qsort_u32 (param $lo i32) (param $hi i32)
    (local $mid i32)
    (local $a i32)
    (local $b i32)
    (local $pivot i32)
    (local $i i32)
    (local $j i32)

    (block $done
      (loop $outer
        (br_if $done (i32.ge_s (local.get $lo) (local.get $hi)))
        (local.set $mid (i32.add (local.get $lo) (i32.shr_s (i32.sub (local.get $hi) (local.get $lo)) (i32.const 1))))

        ;; if arr[mid] < arr[lo] swap
        (local.set $a (i32.load (i32.shl (local.get $lo) (i32.const 2))))
        (local.set $b (i32.load (i32.shl (local.get $mid) (i32.const 2))))
        (if (i32.lt_u (local.get $b) (local.get $a))
          (then
            (i32.store (i32.shl (local.get $lo) (i32.const 2)) (local.get $b))
            (i32.store (i32.shl (local.get $mid) (i32.const 2)) (local.get $a))
          )
        )
        ;; if arr[hi] < arr[lo] swap
        (local.set $a (i32.load (i32.shl (local.get $lo) (i32.const 2))))
        (local.set $b (i32.load (i32.shl (local.get $hi) (i32.const 2))))
        (if (i32.lt_u (local.get $b) (local.get $a))
          (then
            (i32.store (i32.shl (local.get $lo) (i32.const 2)) (local.get $b))
            (i32.store (i32.shl (local.get $hi) (i32.const 2)) (local.get $a))
          )
        )
        ;; if arr[hi] < arr[mid] swap
        (local.set $a (i32.load (i32.shl (local.get $mid) (i32.const 2))))
        (local.set $b (i32.load (i32.shl (local.get $hi) (i32.const 2))))
        (if (i32.lt_u (local.get $b) (local.get $a))
          (then
            (i32.store (i32.shl (local.get $mid) (i32.const 2)) (local.get $b))
            (i32.store (i32.shl (local.get $hi) (i32.const 2)) (local.get $a))
          )
        )

        (local.set $pivot (i32.load (i32.shl (local.get $mid) (i32.const 2))))
        (local.set $i (local.get $lo))
        (local.set $j (local.get $hi))

        (block $part_done
          (loop $part_loop
            (block $bi
              (loop $li
                (br_if $bi (i32.ge_u (i32.load (i32.shl (local.get $i) (i32.const 2))) (local.get $pivot)))
                (local.set $i (i32.add (local.get $i) (i32.const 1)))
                (br $li)
              )
            )
            (block $bj
              (loop $lj
                (br_if $bj (i32.le_u (i32.load (i32.shl (local.get $j) (i32.const 2))) (local.get $pivot)))
                (local.set $j (i32.sub (local.get $j) (i32.const 1)))
                (br $lj)
              )
            )
            (br_if $part_done (i32.ge_s (local.get $i) (local.get $j)))
            (local.set $a (i32.load (i32.shl (local.get $i) (i32.const 2))))
            (local.set $b (i32.load (i32.shl (local.get $j) (i32.const 2))))
            (i32.store (i32.shl (local.get $i) (i32.const 2)) (local.get $b))
            (i32.store (i32.shl (local.get $j) (i32.const 2)) (local.get $a))
            (local.set $i (i32.add (local.get $i) (i32.const 1)))
            (local.set $j (i32.sub (local.get $j) (i32.const 1)))
            (br $part_loop)
          )
        )

        (if (i32.lt_s (i32.sub (local.get $j) (local.get $lo)) (i32.sub (local.get $hi) (local.get $j)))
          (then
            (if (i32.lt_s (local.get $lo) (local.get $j))
              (then (call $qsort_u32 (local.get $lo) (local.get $j)))
            )
            (local.set $lo (i32.add (local.get $j) (i32.const 1)))
          )
          (else
            (if (i32.lt_s (i32.add (local.get $j) (i32.const 1)) (local.get $hi))
              (then (call $qsort_u32 (i32.add (local.get $j) (i32.const 1)) (local.get $hi)))
            )
            (local.set $hi (local.get $j))
          )
        )
        (br $outer)
      )
    )
  )

  (func (export "bench_quicksort") (param $n i32) (result i64)
    (local $i i32)
    (local $state i32)
    (local $h i32)
    (local $cur i32)
    (local $prev i32)

    (local.set $state (i32.const 0x12345678))
    (local.set $i (i32.const 0))
    (block $bfill
      (loop $lfill
        (br_if $bfill (i32.ge_s (local.get $i) (local.get $n)))
        (local.set $state (i32.xor (local.get $state) (i32.shl (local.get $state) (i32.const 13))))
        (local.set $state (i32.xor (local.get $state) (i32.shr_u (local.get $state) (i32.const 17))))
        (local.set $state (i32.xor (local.get $state) (i32.shl (local.get $state) (i32.const 5))))
        (i32.store (i32.shl (local.get $i) (i32.const 2)) (local.get $state))
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $lfill)
      )
    )

    (if (i32.gt_s (local.get $n) (i32.const 1))
      (then (call $qsort_u32 (i32.const 0) (i32.sub (local.get $n) (i32.const 1))))
    )

    (local.set $h (i32.const -2128831035)) ;; 2166136261u
    (local.set $prev (i32.const 0))
    (local.set $i (i32.const 0))
    (block $bchk
      (loop $lchk
        (br_if $bchk (i32.ge_s (local.get $i) (local.get $n)))
        (local.set $cur (i32.load (i32.shl (local.get $i) (i32.const 2))))
        (if (i32.and (i32.gt_s (local.get $i) (i32.const 0)) (i32.gt_u (local.get $prev) (local.get $cur)))
          (then (return (i64.const 0)))
        )
        (local.set $prev (local.get $cur))
        (local.set $h (i32.mul (i32.xor (local.get $h) (local.get $cur)) (i32.const 16777619)))
        (local.set $i (i32.add (local.get $i) (i32.const 1)))
        (br $lchk)
      )
    )
    (i64.extend_i32_u (local.get $h))
  )

  ;; 4. Bitmask Backtracking N-Queens
  (func $solve_nqueens (param $all_mask i32) (param $cols i32) (param $d1 i32) (param $d2 i32) (result i64)
    (local $count i64)
    (local $avail i32)
    (local $bit i32)

    (if (i32.eq (local.get $cols) (local.get $all_mask))
      (then (return (i64.const 1)))
    )
    (local.set $count (i64.const 0))
    (local.set $avail
      (i32.and (local.get $all_mask)
        (i32.xor (i32.or (local.get $cols) (i32.or (local.get $d1) (local.get $d2))) (i32.const -1))))
    (block $bdone
      (loop $bloop
        (br_if $bdone (i32.eqz (local.get $avail)))
        (local.set $bit (i32.and (local.get $avail) (i32.sub (i32.const 0) (local.get $avail))))
        (local.set $avail (i32.and (local.get $avail) (i32.sub (local.get $avail) (i32.const 1))))
        (local.set $count
          (i64.add (local.get $count)
            (call $solve_nqueens
              (local.get $all_mask)
              (i32.or (local.get $cols) (local.get $bit))
              (i32.shl (i32.or (local.get $d1) (local.get $bit)) (i32.const 1))
              (i32.shr_u (i32.or (local.get $d2) (local.get $bit)) (i32.const 1)))))
        (br $bloop)
      )
    )
    (local.get $count)
  )

  (func (export "bench_nqueens") (param $n i32) (result i64)
    (call $solve_nqueens
      (i32.sub (i32.shl (i32.const 1) (local.get $n)) (i32.const 1))
      (i32.const 0) (i32.const 0) (i32.const 0))
  )

  ;; 5. ChaCha20 20-round block stream mixing
  (func (export "bench_chacha20") (param $n_blocks i32) (result i64)
    (local $acc i32)
    (local $blk i32)
    (local $r i32)
    (local $x0 i32) (local $x1 i32) (local $x2 i32) (local $x3 i32)
    (local $x4 i32) (local $x5 i32) (local $x6 i32) (local $x7 i32)
    (local $x8 i32) (local $x9 i32) (local $x10 i32) (local $x11 i32)
    (local $x12 i32) (local $x13 i32) (local $x14 i32) (local $x15 i32)

    (local.set $acc (i32.const 0))
    (local.set $blk (i32.const 0))
    (block $bblk
      (loop $lblk
        (br_if $bblk (i32.ge_u (local.get $blk) (local.get $n_blocks)))
        (local.set $x0  (i32.const 0x61707865))
        (local.set $x1  (i32.const 0x3320646e))
        (local.set $x2  (i32.const 0x79622d32))
        (local.set $x3  (i32.const 0x6b206574))
        (local.set $x4  (i32.const 0x03020100))
        (local.set $x5  (i32.const 0x07060504))
        (local.set $x6  (i32.const 0x0b0a0908))
        (local.set $x7  (i32.const 0x0f0e0d0c))
        (local.set $x8  (i32.const 0x13121110))
        (local.set $x9  (i32.const 0x17161514))
        (local.set $x10 (i32.const 0x1b1a1918))
        (local.set $x11 (i32.const 0x1f1e1d1c))
        (local.set $x12 (local.get $blk))
        (local.set $x13 (i32.const 0x09000000))
        (local.set $x14 (i32.const 0x4a000000))
        (local.set $x15 (i32.const 0x00000000))

        (local.set $r (i32.const 0))
        (block $brnd
          (loop $lrnd
            (br_if $brnd (i32.ge_u (local.get $r) (i32.const 10)))

            ;; Col 0: 0,4,8,12
            (local.set $x0 (i32.add (local.get $x0) (local.get $x4)))
            (local.set $x12 (i32.rotl (i32.xor (local.get $x12) (local.get $x0)) (i32.const 16)))
            (local.set $x8 (i32.add (local.get $x8) (local.get $x12)))
            (local.set $x4 (i32.rotl (i32.xor (local.get $x4) (local.get $x8)) (i32.const 12)))
            (local.set $x0 (i32.add (local.get $x0) (local.get $x4)))
            (local.set $x12 (i32.rotl (i32.xor (local.get $x12) (local.get $x0)) (i32.const 8)))
            (local.set $x8 (i32.add (local.get $x8) (local.get $x12)))
            (local.set $x4 (i32.rotl (i32.xor (local.get $x4) (local.get $x8)) (i32.const 7)))

            ;; Col 1: 1,5,9,13
            (local.set $x1 (i32.add (local.get $x1) (local.get $x5)))
            (local.set $x13 (i32.rotl (i32.xor (local.get $x13) (local.get $x1)) (i32.const 16)))
            (local.set $x9 (i32.add (local.get $x9) (local.get $x13)))
            (local.set $x5 (i32.rotl (i32.xor (local.get $x5) (local.get $x9)) (i32.const 12)))
            (local.set $x1 (i32.add (local.get $x1) (local.get $x5)))
            (local.set $x13 (i32.rotl (i32.xor (local.get $x13) (local.get $x1)) (i32.const 8)))
            (local.set $x9 (i32.add (local.get $x9) (local.get $x13)))
            (local.set $x5 (i32.rotl (i32.xor (local.get $x5) (local.get $x9)) (i32.const 7)))

            ;; Col 2: 2,6,10,14
            (local.set $x2 (i32.add (local.get $x2) (local.get $x6)))
            (local.set $x14 (i32.rotl (i32.xor (local.get $x14) (local.get $x2)) (i32.const 16)))
            (local.set $x10 (i32.add (local.get $x10) (local.get $x14)))
            (local.set $x6 (i32.rotl (i32.xor (local.get $x6) (local.get $x10)) (i32.const 12)))
            (local.set $x2 (i32.add (local.get $x2) (local.get $x6)))
            (local.set $x14 (i32.rotl (i32.xor (local.get $x14) (local.get $x2)) (i32.const 8)))
            (local.set $x10 (i32.add (local.get $x10) (local.get $x14)))
            (local.set $x6 (i32.rotl (i32.xor (local.get $x6) (local.get $x10)) (i32.const 7)))

            ;; Col 3: 3,7,11,15
            (local.set $x3 (i32.add (local.get $x3) (local.get $x7)))
            (local.set $x15 (i32.rotl (i32.xor (local.get $x15) (local.get $x3)) (i32.const 16)))
            (local.set $x11 (i32.add (local.get $x11) (local.get $x15)))
            (local.set $x7 (i32.rotl (i32.xor (local.get $x7) (local.get $x11)) (i32.const 12)))
            (local.set $x3 (i32.add (local.get $x3) (local.get $x7)))
            (local.set $x15 (i32.rotl (i32.xor (local.get $x15) (local.get $x3)) (i32.const 8)))
            (local.set $x11 (i32.add (local.get $x11) (local.get $x15)))
            (local.set $x7 (i32.rotl (i32.xor (local.get $x7) (local.get $x11)) (i32.const 7)))

            ;; Diag 0: 0,5,10,15
            (local.set $x0 (i32.add (local.get $x0) (local.get $x5)))
            (local.set $x15 (i32.rotl (i32.xor (local.get $x15) (local.get $x0)) (i32.const 16)))
            (local.set $x10 (i32.add (local.get $x10) (local.get $x15)))
            (local.set $x5 (i32.rotl (i32.xor (local.get $x5) (local.get $x10)) (i32.const 12)))
            (local.set $x0 (i32.add (local.get $x0) (local.get $x5)))
            (local.set $x15 (i32.rotl (i32.xor (local.get $x15) (local.get $x0)) (i32.const 8)))
            (local.set $x10 (i32.add (local.get $x10) (local.get $x15)))
            (local.set $x5 (i32.rotl (i32.xor (local.get $x5) (local.get $x10)) (i32.const 7)))

            ;; Diag 1: 1,6,11,12
            (local.set $x1 (i32.add (local.get $x1) (local.get $x6)))
            (local.set $x12 (i32.rotl (i32.xor (local.get $x12) (local.get $x1)) (i32.const 16)))
            (local.set $x11 (i32.add (local.get $x11) (local.get $x12)))
            (local.set $x6 (i32.rotl (i32.xor (local.get $x6) (local.get $x11)) (i32.const 12)))
            (local.set $x1 (i32.add (local.get $x1) (local.get $x6)))
            (local.set $x12 (i32.rotl (i32.xor (local.get $x12) (local.get $x1)) (i32.const 8)))
            (local.set $x11 (i32.add (local.get $x11) (local.get $x12)))
            (local.set $x6 (i32.rotl (i32.xor (local.get $x6) (local.get $x11)) (i32.const 7)))

            ;; Diag 2: 2,7,8,13
            (local.set $x2 (i32.add (local.get $x2) (local.get $x7)))
            (local.set $x13 (i32.rotl (i32.xor (local.get $x13) (local.get $x2)) (i32.const 16)))
            (local.set $x8 (i32.add (local.get $x8) (local.get $x13)))
            (local.set $x7 (i32.rotl (i32.xor (local.get $x7) (local.get $x8)) (i32.const 12)))
            (local.set $x2 (i32.add (local.get $x2) (local.get $x7)))
            (local.set $x13 (i32.rotl (i32.xor (local.get $x13) (local.get $x2)) (i32.const 8)))
            (local.set $x8 (i32.add (local.get $x8) (local.get $x13)))
            (local.set $x7 (i32.rotl (i32.xor (local.get $x7) (local.get $x8)) (i32.const 7)))

            ;; Diag 3: 3,4,9,14
            (local.set $x3 (i32.add (local.get $x3) (local.get $x4)))
            (local.set $x14 (i32.rotl (i32.xor (local.get $x14) (local.get $x3)) (i32.const 16)))
            (local.set $x9 (i32.add (local.get $x9) (local.get $x14)))
            (local.set $x4 (i32.rotl (i32.xor (local.get $x4) (local.get $x9)) (i32.const 12)))
            (local.set $x3 (i32.add (local.get $x3) (local.get $x4)))
            (local.set $x14 (i32.rotl (i32.xor (local.get $x14) (local.get $x3)) (i32.const 8)))
            (local.set $x9 (i32.add (local.get $x9) (local.get $x14)))
            (local.set $x4 (i32.rotl (i32.xor (local.get $x4) (local.get $x9)) (i32.const 7)))

            (local.set $r (i32.add (local.get $r) (i32.const 1)))
            (br $lrnd)
          )
        )

        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x0)  (i32.const 0x61707865))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x1)  (i32.const 0x3320646e))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x2)  (i32.const 0x79622d32))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x3)  (i32.const 0x6b206574))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x4)  (i32.const 0x03020100))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x5)  (i32.const 0x07060504))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x6)  (i32.const 0x0b0a0908))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x7)  (i32.const 0x0f0e0d0c))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x8)  (i32.const 0x13121110))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x9)  (i32.const 0x17161514))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x10) (i32.const 0x1b1a1918))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x11) (i32.const 0x1f1e1d1c))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x12) (local.get $blk)))       (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x13) (i32.const 0x09000000))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x14) (i32.const 0x4a000000))) (i32.const 0x9e3779b9)))
        (local.set $acc (i32.add (i32.xor (i32.rotl (local.get $acc) (i32.const 5)) (i32.add (local.get $x15) (i32.const 0x00000000))) (i32.const 0x9e3779b9)))

        (local.set $blk (i32.add (local.get $blk) (i32.const 1)))
        (br $lblk)
      )
    )
    (i64.extend_i32_u (local.get $acc))
  )
)
