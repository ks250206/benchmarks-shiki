///|
extern "C" fn now_ns() -> UInt64 = "mbt_now_ns"

///|
fn parse_int(s : String) -> Int32 {
  let mut v = 0
  for i = 0; i < s.length(); i = i + 1 {
    let c = s[i].to_int()
    if c >= 48 && c <= 57 {
      v = v * 10 + (c - 48)
    }
  }
  v
}

///|
fn main {
  let args = @env.args()
  if args.length() < 5 {
    return
  }
  let bench = args[1]
  let n = parse_int(args[2])
  let warmup = parse_int(args[3])
  let runs = parse_int(args[4])

  let run_one = fn() -> UInt64 {
    match bench {
      "sieve" => @langbench.bench_sieve(n)
      "matmul" => @langbench.bench_matmul(n)
      "quicksort" => @langbench.bench_quicksort(n)
      "nqueens" => @langbench.bench_nqueens(n)
      "chacha20" => @langbench.bench_chacha20(n)
      _ => 0UL
    }
  }

  let mut checksum : UInt64 = 0UL
  for _w = 0; _w < warmup; _w = _w + 1 {
    checksum = run_one()
  }
  let times = FixedArray::make(runs, 0UL)
  for r = 0; r < runs; r = r + 1 {
    let t0 = now_ns()
    checksum = run_one()
    let t1 = now_ns()
    times[r] = t1 - t0
  }
  let buf = StringBuilder()
  buf.write_string(checksum.to_string())
  for r = 0; r < runs; r = r + 1 {
    buf.write_char(' ')
    buf.write_string(times[r].to_string())
  }
  println(buf.to_string())
}
