///|
fn extract_three(fasta_text : String) -> String {
  let sb = StringBuilder::new(size_hint=fasta_text.length() / 2)
  let mut in_three = false
  let len = fasta_text.length()
  let mut start = 0
  for i in 0..<=len {
    if i == len || fasta_text.code_unit_at(i).to_int() == 10 {
      if i > start {
        let first = fasta_text.code_unit_at(start).to_int()
        if first == 62 {
          // '>'
          in_three = fasta_text[start:i].has_prefix(">THREE")
        } else if in_three {
          for j in start..<i {
            let c = fasta_text.code_unit_at(j).to_int()
            let up = if c >= 97 && c <= 122 { c - 32 } else { c }
            sb.write_char(up.unsafe_to_char())
          }
        }
      }
      start = i + 1
    }
  }
  sb.to_string()
}

///|
fn count_kmers(seq : String, k : Int) -> Map[StringView, Int] {
  let n = seq.length()
  let counts : Map[StringView, Int] = {}
  if n < k {
    return counts
  }
  let end = n - k
  for i in 0..<=end {
    let key = seq[i:i + k]
    match counts.get(key) {
      Some(v) => counts[key] = v + 1
      None => counts[key] = 1
    }
  }
  counts
}

///|
fn print_frequencies(seq : String, k : Int) -> Unit {
  let counts = count_kmers(seq, k)
  let total = (seq.length() - k + 1).to_double()
  let pairs : Array[(String, Int)] = []
  counts.each(fn(k_view, v) { pairs.push((k_view.to_string(), v)) })
  pairs.sort_by(fn(a, b) {
    if b.1 != a.1 {
      b.1 - a.1
    } else {
      a.0.compare(b.0)
    }
  })
  for p in pairs {
    let pct = p.1.to_double() * 100.0 / total
    println("\{p.0} \{@benchutil.fmt_fixed(pct, 3)}")
  }
  println("")
}

///|
fn main {
  let n = 25000
  let input = @fastalib.generate_fasta(n)
  let t0 = @bench.monotonic_clock_start()
  let seq = extract_three(input)
  print_frequencies(seq, 1)
  print_frequencies(seq, 2)

  let targets = [
    "GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT",
  ]
  for target in targets {
    let counts = count_kmers(seq, target.length())
    let cnt = match counts.get(target[:]) {
      Some(v) => v
      None => 0
    }
    println("\{cnt}\t\{target}")
  }
  let elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
  println("k-nucleotide(N=\{n}): elapsed=\{@benchutil.fmt_fixed(elapsed, 4)} s")
}
