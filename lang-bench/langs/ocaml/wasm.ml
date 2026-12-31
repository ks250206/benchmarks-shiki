(* OCaml WASM (wasm_of_ocaml) benchmark — note: wasm_of_ocaml uses 31-bit OCaml int,
   so we use Int32 for 32-bit unsigned ops & Int64 for 64-bit sums! *)

let u8buf = ref (Bytes.create 0)
let f64buf = ref (Array.create_float 0)
let u32buf = ref (Array.make 0 0l)

let[@inline always] rotl32 x r =
  Int32.logor (Int32.shift_left x r) (Int32.shift_right_logical x (32 - r))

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
  let sum = ref 0L in
  for i = 2 to n do
    if Char.code (Bytes.get is_comp i) = 0 then
      sum := Int64.add !sum (Int64.of_int i)
  done;
  !sum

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
  Int64.of_float (!acc *. 65536.0)

let[@inline always] u32_lt a b =
  Int32.unsigned_compare a b < 0

let[@inline always] u32_gt a b =
  Int32.unsigned_compare a b > 0

let rec qsort_u32 (arr : int32 array) lo_in hi_in =
  let lo = ref lo_in in
  let hi = ref hi_in in
  while !lo < !hi do
    let l = !lo in
    let h = !hi in
    let mid = l + ((h - l) lsr 1) in
    if u32_lt arr.(mid) arr.(l) then (let t = arr.(l) in arr.(l) <- arr.(mid); arr.(mid) <- t);
    if u32_lt arr.(h) arr.(l) then (let t = arr.(l) in arr.(l) <- arr.(h); arr.(h) <- t);
    if u32_lt arr.(h) arr.(mid) then (let t = arr.(mid) in arr.(mid) <- arr.(h); arr.(h) <- t);
    let pivot = arr.(mid) in
    let i = ref l in
    let j = ref h in
    let go = ref true in
    while !go do
      while u32_lt arr.(!i) pivot do incr i done;
      while u32_gt arr.(!j) pivot do decr j done;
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
  if Array.length !u32buf < n then u32buf := Array.make n 0l;
  let arr = !u32buf in
  let state = ref 0x12345678l in
  for i = 0 to n - 1 do
    let s = !state in
    let s = Int32.logxor s (Int32.shift_left s 13) in
    let s = Int32.logxor s (Int32.shift_right_logical s 17) in
    let s = Int32.logxor s (Int32.shift_left s 5) in
    state := s;
    arr.(i) <- s
  done;
  if n > 1 then qsort_u32 arr 0 (n - 1);
  let h = ref 0x811c9dc5l in
  let fnv_prime = 16777619l in
  let ok = ref true in
  for i = 0 to n - 1 do
    if i > 0 && u32_gt arr.(i - 1) arr.(i) then ok := false;
    h := Int32.mul (Int32.logxor !h arr.(i)) fnv_prime
  done;
  if !ok then Int64.logand (Int64.of_int32 !h) 0xffffffffL else 0L

let rec solve_nqueens all_mask cols d1 d2 =
  if cols = all_mask then 1
  else begin
    let count = ref 0 in
    let avail = ref (all_mask land (lnot (cols lor d1 lor d2))) in
    while !avail <> 0 do
      let a = !avail in
      let bit = a land (-a) in
      avail := a land (a - 1);
      count := !count + solve_nqueens all_mask (cols lor bit) ((d1 lor bit) lsl 1) ((d2 lor bit) lsr 1)
    done;
    !count
  end

let bench_nqueens n =
  let all_mask = (1 lsl n) - 1 in
  Int64.of_int (solve_nqueens all_mask 0 0 0)

let bench_chacha20 n_blocks =
  let i0 = 0x61707865l and i1 = 0x3320646el and i2 = 0x79622d32l and i3 = 0x6b206574l in
  let i4 = 0x03020100l and i5 = 0x07060504l and i6 = 0x0b0a0908l and i7 = 0x0f0e0d0cl in
  let i8 = 0x13121110l and i9 = 0x17161514l and i10 = 0x1b1a1918l and i11 = 0x1f1e1d1cl in
  let i13 = 0x09000000l and i14 = 0x4a000000l and i15 = 0x00000000l in
  let k_gold = 0x9e3779b9l in
  let acc = ref 0l in
  for blk = 0 to n_blocks - 1 do
    let blk32 = Int32.of_int blk in
    let x0 = ref i0 and x1 = ref i1 and x2 = ref i2 and x3 = ref i3 in
    let x4 = ref i4 and x5 = ref i5 and x6 = ref i6 and x7 = ref i7 in
    let x8 = ref i8 and x9 = ref i9 and x10 = ref i10 and x11 = ref i11 in
    let x12 = ref blk32 and x13 = ref i13 and x14 = ref i14 and x15 = ref i15 in
    let[@inline always] qr a b c d =
      a := Int32.add !a !b; d := rotl32 (Int32.logxor !d !a) 16;
      c := Int32.add !c !d; b := rotl32 (Int32.logxor !b !c) 12;
      a := Int32.add !a !b; d := rotl32 (Int32.logxor !d !a) 8;
      c := Int32.add !c !d; b := rotl32 (Int32.logxor !b !c) 7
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
      acc := Int32.add (Int32.logxor (rotl32 !acc 5) v) k_gold
    in
    mix (Int32.add !x0 i0);
    mix (Int32.add !x1 i1);
    mix (Int32.add !x2 i2);
    mix (Int32.add !x3 i3);
    mix (Int32.add !x4 i4);
    mix (Int32.add !x5 i5);
    mix (Int32.add !x6 i6);
    mix (Int32.add !x7 i7);
    mix (Int32.add !x8 i8);
    mix (Int32.add !x9 i9);
    mix (Int32.add !x10 i10);
    mix (Int32.add !x11 i11);
    mix (Int32.add !x12 blk32);
    mix (Int32.add !x13 i13);
    mix (Int32.add !x14 i14);
    mix (Int32.add !x15 i15)
  done;
  Int64.logand (Int64.of_int32 !acc) 0xffffffffL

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
  let checksum = ref 0L in
  for _w = 1 to warmup do
    checksum := run_one ()
  done;
  let times = Array.make runs 0L in
  for r = 0 to runs - 1 do
    let t0 = Sys.time () in
    checksum := run_one ();
    let t1 = Sys.time () in
    times.(r) <- Int64.of_float ((t1 -. t0) *. 1e9)
  done;
  Printf.printf "%Ld" !checksum;
  for r = 0 to runs - 1 do
    Printf.printf " %Ld" times.(r)
  done;
  print_newline ()
