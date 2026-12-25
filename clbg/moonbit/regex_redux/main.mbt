///|
fn compile_re(pat : String) -> @regexp.Regexp {
  @regexp.compile(pat) catch {
    _ => abort("invalid regexp: " + pat)
  }
}

///|
fn count_matches(re : @regexp.Regexp, text : String) -> Int {
  let mut count = 0
  let mut cur : StringView = text[:]
  while true {
    match re.match_(cur) {
      Some(m) => {
        count += 1
        cur = m.after()
      }
      None => break
    }
  }
  count
}

///|
fn replace_all(re : @regexp.Regexp, text : String, repl : String) -> String {
  let sb = StringBuilder::new(size_hint=text.length())
  let mut cur : StringView = text[:]
  while true {
    match re.match_(cur) {
      Some(m) => {
        sb.write_view(m.before())
        sb.write_string(repl)
        cur = m.after()
      }
      None => {
        sb.write_view(cur)
        break
      }
    }
  }
  sb.to_string()
}

///|
fn main {
  let n = 25000
  let input_text = @fastalib.generate_fasta(n)
  let t0 = @bench.monotonic_clock_start()

  let initial_len = input_text.length()
  let strip_re = compile_re(">[^\n]*\n|\n")
  let seq = replace_all(strip_re, input_text, "")
  let code_len = seq.length()

  let variants = [
    "agggtaaa|tttaccct", "[cgt]gggtaaa|tttaccc[acg]", "a[act]ggtaaa|tttacc[agt]t",
    "ag[act]gtaaa|tttac[agt]ct", "agg[act]taaa|ttta[agt]cct", "aggg[acg]aaa|ttt[cgt]ccct",
    "agggt[cgt]aa|tt[acg]accct", "agggta[cgt]a|t[acg]taccct", "agggtaa[cgt]|[acg]ttaccct",
  ]
  for pat in variants {
    let re = compile_re(pat)
    let cnt = count_matches(re, seq)
    println("\{pat} \{cnt}")
  }

  let subs : Array[(String, String)] = [
    ("tHa[Nt]", "<4>"),
    ("aND|caN|Ha[DS]|WaS", "<3>"),
    ("a[NSt]|BY", "<2>"),
    ("<[^>]*>", "|"),
    ("\\|[^|][^|]*\\|", "-"),
  ]
  let mut transformed = seq
  for sub in subs {
    let re = compile_re(sub.0)
    transformed = replace_all(re, transformed, sub.1)
  }

  let elapsed = @bench.monotonic_clock_end(t0) / 1.0e6
  println("")
  println(initial_len)
  println(code_len)
  println(transformed.length())
  println("regex-redux(N=\{n}): elapsed=\{@benchutil.fmt_fixed(elapsed, 4)} s")
}
