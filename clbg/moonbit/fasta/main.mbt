///|
fn main {
  let n = 50000
  let t0 = @bench.monotonic_clock_start()
  let text = @fastalib.generate_fasta(n)
  let elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
  if !text.has_prefix(">ONE Homo sapiens alu\n") {
    abort("bad header")
  }
  // FASTA output is pure ASCII, so UTF-16 length == UTF-8 byte length.
  println(
    "fasta(N=\{n}): bytes=\{text.length()}, elapsed=\{@benchutil.fmt_fixed(elapsed, 4)} s",
  )
}
