///|
fn make_complement_table() -> FixedArray[Char] {
  let tbl = FixedArray::makei(256, fn(i) { i.unsafe_to_char() })
  let pairs : Array[(Int, Char)] = [
    (65, 'T'),
    (97, 'T'),
    (84, 'A'),
    (116, 'A'),
    (85, 'A'),
    (117, 'A'),
    (67, 'G'),
    (99, 'G'),
    (71, 'C'),
    (103, 'C'),
    (77, 'K'),
    (109, 'K'),
    (75, 'M'),
    (107, 'M'),
    (82, 'Y'),
    (114, 'Y'),
    (89, 'R'),
    (121, 'R'),
    (87, 'W'),
    (119, 'W'),
    (83, 'S'),
    (115, 'S'),
    (86, 'B'),
    (118, 'B'),
    (66, 'V'),
    (98, 'V'),
    (72, 'D'),
    (104, 'D'),
    (68, 'H'),
    (100, 'H'),
    (78, 'N'),
    (110, 'N'),
  ]
  for p in pairs {
    tbl[p.0] = p.1
  }
  tbl
}

///|
fn flush_section(
  out : StringBuilder,
  header : StringView,
  seq : Array[Int],
  tbl : FixedArray[Char],
) -> Unit {
  out.write_view(header)
  out.write_char('\n')
  let mut pos = seq.length()
  while pos > 0 {
    let take = if pos >= 60 { 60 } else { pos }
    for _ in 0..<take {
      pos -= 1
      out.write_char(tbl[seq[pos]])
    }
    out.write_char('\n')
  }
  seq.clear()
}

///|
fn reverse_complement(fasta_text : String) -> String {
  let tbl = make_complement_table()
  let out = StringBuilder::new(size_hint=fasta_text.length())
  let seq : Array[Int] = Array::new(capacity=262144)
  let mut has_header = false
  let mut cur_header : StringView = ""
  let len = fasta_text.length()
  let mut start = 0
  for i in 0..<=len {
    if i == len || fasta_text.code_unit_at(i).to_int() == 10 {
      if i > start {
        if fasta_text.code_unit_at(start).to_int() == 62 {
          // '>'
          if has_header {
            flush_section(out, cur_header, seq, tbl)
          }
          cur_header = fasta_text[start:i]
          has_header = true
        } else {
          for j in start..<i {
            seq.push(fasta_text.code_unit_at(j).to_int())
          }
        }
      }
      start = i + 1
    }
  }
  if has_header {
    flush_section(out, cur_header, seq, tbl)
  }
  out.to_string()
}

///|
fn main {
  let n = 50000
  let sample = reverse_complement(">TEST\nACGTacgt\n")
  if sample != ">TEST\nACGTACGT\n" {
    abort("sample failed: " + sample)
  }
  let input = @fastalib.generate_fasta(n)
  let t0 = @bench.monotonic_clock_start()
  let output = reverse_complement(input)
  let elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
  println(
    "reverse-complement(N=\{n}): bytes=\{output.length()}, elapsed=\{@benchutil.fmt_fixed(elapsed, 4)} s",
  )
}
