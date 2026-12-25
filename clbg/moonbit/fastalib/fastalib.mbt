///|
const IM : Int = 139968

///|
const IA : Int = 3877

///|
const IC : Int = 29573

///|
const LINE_LEN : Int = 60

///|
const ALU : String = "GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGGGAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGAGACCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAAAATACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCAGCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCGGGAGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCCAGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA"

///|
fn make_cumulative(probs : Array[(Char, Double)]) -> Array[(Char, Double)] {
  let mut cp = 0.0
  let out : Array[(Char, Double)] = []
  for pair in probs {
    cp += pair.1
    out.push((pair.0, cp))
  }
  out
}

///|
fn repeat_fasta(sb : StringBuilder, header : String, seq : String, n : Int) -> Unit {
  let seq_len = seq.length()
  sb.write_string(header)
  sb.write_char('\n')
  let mut remaining = n
  let mut pos = 0
  while remaining > 0 {
    let take = if remaining < LINE_LEN { remaining } else { LINE_LEN }
    for _ in 0..<take {
      sb.write_char(seq.code_unit_at(pos).to_int().unsafe_to_char())
      pos += 1
      if pos == seq_len {
        pos = 0
      }
    }
    sb.write_char('\n')
    remaining -= take
  }
}

///|
fn random_fasta(
  sb : StringBuilder,
  header : String,
  table : Array[(Char, Double)],
  n : Int,
  seed_in : Int,
) -> Int {
  sb.write_string(header)
  sb.write_char('\n')
  let mut seed = seed_in
  let mut remaining = n
  let tlen = table.length()
  let last = table[tlen - 1].0
  let im_f = IM.to_double()
  while remaining > 0 {
    let take = if remaining < LINE_LEN { remaining } else { LINE_LEN }
    for _ in 0..<take {
      seed = (seed * IA + IC) % IM
      let r = seed.to_double() / im_f
      let mut chosen = last
      for j in 0..<tlen {
        if r < table[j].1 {
          chosen = table[j].0
          break
        }
      }
      sb.write_char(chosen)
    }
    sb.write_char('\n')
    remaining -= take
  }
  seed
}

///|
pub fn generate_fasta(n : Int) -> String {
  let iub = make_cumulative([
    ('a', 0.27),
    ('c', 0.12),
    ('g', 0.12),
    ('t', 0.27),
    ('B', 0.02),
    ('D', 0.02),
    ('H', 0.02),
    ('K', 0.02),
    ('M', 0.02),
    ('N', 0.02),
    ('R', 0.02),
    ('S', 0.02),
    ('V', 0.02),
    ('W', 0.02),
    ('Y', 0.02),
  ])
  let homosapiens = make_cumulative([
    ('a', 0.3029549426680),
    ('c', 0.1979883004921),
    ('g', 0.1975473066391),
    ('t', 0.3015094502008),
  ])
  let sb = StringBuilder::new(size_hint=n * 11)
  repeat_fasta(sb, ">ONE Homo sapiens alu", ALU, n * 2)
  let seed1 = random_fasta(sb, ">TWO IUB ambiguity codes", iub, n * 3, 42)
  ignore(
    random_fasta(sb, ">THREE Homo sapiens frequency", homosapiens, n * 5, seed1),
  )
  sb.to_string()
}
