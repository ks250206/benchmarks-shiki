///|
pub fn round_half_away(x : Double) -> Double {
  let ax = x.abs()
  let mut r = ax.floor()
  if ax - r >= 0.5 {
    r = r + 1.0
  }
  if x < 0.0 {
    -r
  } else {
    r
  }
}

///|
pub fn fmt_fixed(x : Double, digits : Int) -> String {
  let neg = x < 0.0
  let ax = x.abs()
  let mut scale = 1L
  let mut scale_f = 1.0
  for i = 0; i < digits; i = i + 1 {
    scale = scale * 10L
    scale_f = scale_f * 10.0
  }
  let scaled = (ax * scale_f + 0.5).floor().to_int64()
  let sign = if neg && scaled > 0L { "-" } else { "" }
  if digits <= 0 {
    return sign + scaled.to_string()
  }
  let int_part = scaled / scale
  let frac_part = scaled % scale
  let frac_str = frac_part.to_string()
  let sb = StringBuilder::new()
  sb.write_string(sign)
  sb.write_string(int_part.to_string())
  sb.write_char('.')
  for i = frac_str.length(); i < digits; i = i + 1 {
    sb.write_char('0')
  }
  sb.write_string(frac_str)
  sb.to_string()
}

///|
pub fn fmt_pad_left(s : String, width : Int) -> String {
  if s.length() >= width {
    return s
  }
  let sb = StringBuilder::new()
  for i = s.length(); i < width; i = i + 1 {
    sb.write_char(' ')
  }
  sb.write_string(s)
  sb.to_string()
}

///|
pub fn fmt_pad_right(s : String, width : Int) -> String {
  if s.length() >= width {
    return s
  }
  let sb = StringBuilder::new()
  sb.write_string(s)
  for i = s.length(); i < width; i = i + 1 {
    sb.write_char(' ')
  }
  sb.to_string()
}
