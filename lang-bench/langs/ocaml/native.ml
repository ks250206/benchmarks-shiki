external now_ns : unit -> int64 = "caml_now_ns"

let u8buf = ref (Bytes.create 0)
let f64buf = ref (Array.create_float 0)
let u32buf = ref (Array.make 0 0)

let mask32 = 0xffffffff

let[@inline always] rotl32 x r =
  (((x lsl r) lor (x lsr (32 - r))) land mask32)

(* 1. Sieve of Eratosthenes *)
let bench_sieve n =
  let sz = n + 1 in
  if Bytes.length !u8buf < sz then u8buf := Bytes.create sz;
  let is_comp = !u8buf in
  Bytes.fill is_comp 0 sz '\x00';
  let p = ref 2 in
  while !p * !p <= n do
    let pv = !p in
    if Char.code (Bytes.get is_comp pv) = 0 then begin
      let m = ref (pv * pv) in
      while !m <= n do
        Bytes.set is_comp !m '\x01';
        m := !m + pv
      done
    end;
    p := pv + 1
  done;
  let sum = ref 0 in
  for i = 2 to n do
    if Char.code (Bytes.get is_comp i) = 0 then
      sum := !sum + i
  done;
  !sum

(* 2. Dense f64 Matrix Multiply (i-k-j) *)
let bench_matmul n =
  let nn = n * n in
  let total = nn * 3 in
  if Array.length !f64buf < total then f64buf := Array.create_float total;
  let buf = !f64buf in
  let boff = nn in
  let coff = nn * 2 in
  for i = 0 to n - 1 do
    let row = i * n in
    for j = 0 to n - 1 do
      buf.(row + j) <- float_of_int ((i * 131 + j * 17) land 255) *. 0.00390625;
      buf.(boff + row + j) <- float_of_int ((i * 19 + j * 97) land 255) *. 0.00390625;
      buf.(coff + row + j) <- 0.0
    done
  done;
  for i = 0 to n - 1 do
    let irow = i * n in
    let cirow = coff + irow in
    for k = 0 to n - 1 do
      let aik = buf.(irow + k) in
      let bkrow = boff + k * n in
      for j = 0 to n - 1 do
        buf.(cirow + j) <- buf.(cirow + j) +. (aik *. buf.(bkrow + j))
      done
    done
  done;
  let acc = ref 0.0 in
  for idx = 0 to nn - 1 do
    acc := !acc +. buf.(coff + idx)
  done;
  int_of_float (!acc *. 65536.0)

(* 3. Median-of-3 Hoare Quicksort on u32 array (stored as unsigned 0..2^32-1 in 63-bit OCaml int) *)
let rec qsort_u32 (arr : int array) lo_in hi_in =
  let lo = ref lo_in in
  let hi = ref hi_in in
  while !lo < !hi do
    let l = !lo in
    let h = !hi in
    let mid = l + ((h - l) lsr 1) in
    if arr.(mid) < arr.(l) then (let t = arr.(l) in arr.(l) <- arr.(mid); arr.(mid) <- t);
    if arr.(h) < arr.(l) then (let t = arr.(l) in arr.(l) <- arr.(h); arr.(h) <- t);
    if arr.(h) < arr.(mid) then (let t = arr.(mid) in arr.(mid) <- arr.(h); arr.(h) <- t);
    let pivot = arr.(mid) in
    let i = ref l in
    let j = ref h in
    let go = ref true in
    while !go do
      while arr.(!i) < pivot do incr i done;
      while arr.(!j) > pivot do decr j done;
      if !i >= !j then
        go := false
      else begin
        let iv = !i and jv = !j in
        let t = arr.(iv) in
        arr.(iv) <- arr.(jv);
        arr.(jv) <- t;
        i := iv + 1;
        j := jv - 1
      end
    done;
    let jv = !j in
    if jv - l < h - jv then begin
      if l < jv then qsort_u32 arr l jv;
      lo := jv + 1
    end else begin
      if jv + 1 < h then qsort_u32 arr (jv + 1) h;
      hi := jv
    end
  done

let bench_quicksort n =
  if Array.length !u32buf < n then u32buf := Array.make n 0;
  let arr = !u32buf in
  let state = ref 0x12345678 in
  for i = 0 to n - 1 do
    let s = !state in
    let s = (s lxor (s lsl 13)) land mask32 in
    let s = (s lxor (s lsr 17)) land mask32 in
    let s = (s lxor (s lsl 5)) land mask32 in
    state := s;
    arr.(i) <- s
  done;
  if n > 1 then qsort_u32 arr 0 (n - 1);
  let h = ref 2166136261 in
  let ok = ref true in
  for i = 0 to n - 1 do
    if i > 0 && arr.(i - 1) > arr.(i) then ok := false;
    h := ((!h lxor arr.(i)) * 16777619) land mask32
  done;
  if !ok then !h else 0

(* 4. Bitmask Backtracking N-Queens *)
let rec solve_nqueens all_mask cols d1 d2 =
  if cols = all_mask then 1
  else begin
    let count = ref 0 in
    let avail = ref (all_mask land (lnot (cols lor d1 lor d2))) in
    while !avail <> 0 do
      let a = !avail in
      let bit = a land ((-a) land mask32) in
      avail := a land (a - 1);
      count := !count + solve_nqueens all_mask (cols lor bit) (((d1 lor bit) lsl 1) land mask32) ((d2 lor bit) lsr 1)
    done;
    !count
  end

let bench_nqueens n =
  let all_mask = (1 lsl n) - 1 in
  solve_nqueens all_mask 0 0 0

(* 5. ChaCha20 20-round block stream mixing *)
let bench_chacha20 n_blocks =
  let i0 = 0x61707865 and i1 = 0x3320646e and i2 = 0x79622d32 and i3 = 0x6b206574 in
  let i4 = 0x03020100 and i5 = 0x07060504 and i6 = 0x0b0a0908 and i7 = 0x0f0e0d0c in
  let i8 = 0x13121110 and i9 = 0x17161514 and i10 = 0x1b1a1918 and i11 = 0x1f1e1d1c in
  let i13 = 0x09000000 and i14 = 0x4a000000 and i15 = 0x00000000 in
  let acc = ref 0 in
  for blk = 0 to n_blocks - 1 do
    let x0 = ref i0 and x1 = ref i1 and x2 = ref i2 and x3 = ref i3 in
    let x4 = ref i4 and x5 = ref i5 and x6 = ref i6 and x7 = ref i7 in
    let x8 = ref i8 and x9 = ref i9 and x10 = ref i10 and x11 = ref i11 in
    let x12 = ref blk and x13 = ref i13 and x14 = ref i14 and x15 = ref i15 in
    let[@inline always] qr a b c d =
      a := (!a + !b) land mask32; d := rotl32 (!d lxor !a) 16;
      c := (!c + !d) land mask32; b := rotl32 (!b lxor !c) 12;
      a := (!a + !b) land mask32; d := rotl32 (!d lxor !a) 8;
      c := (!c + !d) land mask32; b := rotl32 (!b lxor !c) 7
    in
    for _r = 0 to 9 do
      qr x0 x4 x8 x12;
      qr x1 x5 x9 x13;
      qr x2 x6 x10 x14;
      qr x3 x7 x11 x15;
      qr x0 x5 x10 x15;
      qr x1 x6 x11 x12;
      qr x2 x7 x8 x13;
      qr x3 x4 x9 x14
    done;
    let[@inline always] mix v =
      acc := (((rotl32 !acc 5) lxor v) + 0x9e3779b9) land mask32
    in
    mix ((!x0 + i0) land mask32);
    mix ((!x1 + i1) land mask32);
    mix ((!x2 + i2) land mask32);
    mix ((!x3 + i3) land mask32);
    mix ((!x4 + i4) land mask32);
    mix ((!x5 + i5) land mask32);
    mix ((!x6 + i6) land mask32);
    mix ((!x7 + i7) land mask32);
    mix ((!x8 + i8) land mask32);
    mix ((!x9 + i9) land mask32);
    mix ((!x10 + i10) land mask32);
    mix ((!x11 + i11) land mask32);
    mix ((!x12 + blk) land mask32);
    mix ((!x13 + i13) land mask32);
    mix ((!x14 + i14) land mask32);
    mix ((!x15 + i15) land mask32)
  done;
  !acc

let () =
  if Array.length Sys.argv < 5 then exit 1;
  let bench = Sys.argv.(1) in
  let n = int_of_string Sys.argv.(2) in
  let warmup = int_of_string Sys.argv.(3) in
  let runs = int_of_string Sys.argv.(4) in
  let run_one () =
    match bench with
    | "sieve" -> bench_sieve n
    | "matmul" -> bench_matmul n
    | "quicksort" -> bench_quicksort n
    | "nqueens" -> bench_nqueens n
    | "chacha20" -> bench_chacha20 n
    | _ -> exit 2
  in
  let checksum = ref 0 in
  for _w = 1 to warmup do
    checksum := run_one ()
  done;
  let times = Array.make runs 0L in
  for r = 0 to runs - 1 do
    let t0 = now_ns () in
    checksum := run_one ();
    let t1 = now_ns () in
    times.(r) <- Int64.sub t1 t0
  done;
  Printf.printf "%d" !checksum;
  for r = 0 to runs - 1 do
    Printf.printf " %Ld" times.(r)
  done;
  print_newline ()
