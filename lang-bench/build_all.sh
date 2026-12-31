#!/usr/bin/env bash
set -euo pipefail

export PATH="$HOME/.blood/bin:$HOME/.moon/bin:$HOME/.local/bin:/opt/cargo/bin:/usr/local/go/bin:/opt/nvm/current/bin:$PATH"

ROOT="$(cd "$(dirname "$0")" && pwd)"
OUT="$ROOT/out"
mkdir -p "$OUT/native" "$OUT/native_stripped" "$OUT/wasm"

echo "=== 1. Assembler (x86-64 NASM + WAT) ==="
nasm -f elf64 "$ROOT/langs/asm/native.asm" -o "$OUT/asm_native.o"
ld -static -o "$OUT/native/asm" "$OUT/asm_native.o"
wat2wasm "$ROOT/langs/asm/bench.wat" -o "$OUT/wasm/asm.wasm"

echo "=== 2. C++ (Clang++ 18 -O3) ==="
clang++ -O3 -march=native "$ROOT/langs/cpp/native.cpp" -o "$OUT/native/cpp"
clang++ --target=wasm32 -O3 -msimd128 -mbulk-memory -nostdlib \
  -Wl,--no-entry -Wl,--export=bench_sieve -Wl,--export=bench_matmul \
  -Wl,--export=bench_quicksort -Wl,--export=bench_nqueens -Wl,--export=bench_chacha20 \
  "$ROOT/langs/cpp/wasm.cpp" -o "$OUT/wasm/cpp.wasm"

echo "=== 3. Rust (rustc -O, LTO fat, 1 CGU, panic=abort) ==="
rustc -C opt-level=3 -C lto=fat -C codegen-units=1 -C panic=abort -C target-cpu=native \
  "$ROOT/langs/rust/native.rs" -o "$OUT/native/rust"
rustc --target wasm32-unknown-unknown --crate-type cdylib \
  -C opt-level=3 -C lto=fat -C codegen-units=1 -C panic=abort -C target-feature=+simd128 \
  "$ROOT/langs/rust/wasm.rs" -o "$OUT/wasm/rust.wasm"

echo "=== 4. Blood (v0.0.24) ==="
(cd "$ROOT/langs/blood/native" && blood check && blood build --release -o "$OUT/native/blood")
(cd "$ROOT/langs/blood/wasm" && blood check && blood build root --emit cdylib --target wasm32-unknown-unknown -o "$OUT/wasm/blood.wasm")

echo "=== 5. Go (v1.24.3) ==="
(cd "$ROOT/langs/go/native" && go build -o "$OUT/native/go" .)
(cd "$ROOT/langs/go/wasm" && GOOS=wasip1 GOARCH=wasm go build -buildmode=c-shared -o "$OUT/wasm/go.wasm" .)

echo "=== 6. Zig (v0.17.1 -O ReleaseFast) ==="
zig build-exe "$ROOT/langs/zig/native.zig" -O ReleaseFast -mcpu=native -femit-bin="$OUT/native/zig"
zig build-exe "$ROOT/langs/zig/wasm.zig" -target wasm32-freestanding -mcpu=generic+simd128 \
  -O ReleaseFast -fno-entry \
  --export=bench_sieve --export=bench_matmul --export=bench_quicksort \
  --export=bench_nqueens --export=bench_chacha20 \
  -femit-bin="$OUT/wasm/zig.wasm"

echo "=== 7. Odin (dev-2026-12a -o:speed) ==="
odin build "$ROOT/langs/odin/native.odin" -file -o:speed -microarch:native -out:"$OUT/native/odin"
odin build "$ROOT/langs/odin/wasm.odin" -file -target:freestanding_wasm32 -build-mode:obj -o:speed -out:"$OUT/odin_w.o"
wasm-ld "$OUT/odin_w.o" -o "$OUT/wasm/odin.wasm" --no-entry \
  --export=bench_sieve --export=bench_matmul --export=bench_quicksort \
  --export=bench_nqueens --export=bench_chacha20

echo "=== 8. V (v0.5.3 -prod) ==="
v -prod -cc clang -cflags "-O3 -march=native" -o "$OUT/native/v" "$ROOT/langs/v/native.v"
v -b wasm -prod -o "$OUT/wasm/v.wasm" "$ROOT/langs/v/wasm.v"

echo "=== 9. MoonBit (native + wasm + wasm-gc) ==="
(cd "$ROOT/langs/moonbit" && moon build cmd/main --target native --release && moon build wasm_export --target wasm --release && moon build wasm_export --target wasm-gc --release)
cp "$ROOT/langs/moonbit/_build/native/release/build/cmd/main/main.exe" "$OUT/native/moonbit"
cp "$ROOT/langs/moonbit/_build/wasm/release/build/wasm_export/wasm_export.wasm" "$OUT/wasm/moonbit.wasm"
cp "$ROOT/langs/moonbit/_build/wasm-gc/release/build/wasm_export/wasm_export.wasm" "$OUT/wasm/moonbit-gc.wasm"

echo "=== 10. OCaml 5.4.0 (native + wasm_of_ocaml) ==="
(
  eval "$(opam env --switch=5.4.0)"
  ocamlopt -O2 -I "$ROOT/langs/ocaml" "$ROOT/langs/ocaml/clock_stub.c" "$ROOT/langs/ocaml/native.ml" -o "$OUT/native/ocaml"
  ocamlc "$ROOT/langs/ocaml/wasm.ml" -o "$OUT/ocaml_byte.bc"
  rm -rf "$OUT/wasm/ocaml.cjs" "$OUT/wasm/ocaml.assets"
  wasm_of_ocaml "$OUT/ocaml_byte.bc" -o "$OUT/wasm/ocaml.cjs"
)

echo "=== 11. OxCaml 5.4.0+ox (native, if switch ready) ==="
if opam switch list --short | grep -qx '5.4.0+ox'; then
  (
    eval "$(opam env --switch=5.4.0+ox)"
    ocamlopt -O3 -I "$ROOT/langs/ocaml" "$ROOT/langs/ocaml/clock_stub.c" "$ROOT/langs/ocaml/native.ml" -o "$OUT/native/oxcaml"
  )
else
  echo "SKIP: OxCaml 5.4.0+ox switch not ready yet"
fi

echo "=== 12. Shiki v0.13.0 (Stage 2 Native AOT + WASI p1 + WasmGC) ==="
if command -v shiki >/dev/null 2>&1; then
  shiki build "$ROOT/langs/shiki/bench.shiki" --target native --pipeline core -o "$OUT/native/shiki"
  shiki build "$ROOT/langs/shiki/wasm_all.shiki" --target wasm --pipeline core -o "$OUT/wasm/shiki.wasm"
  shiki build "$ROOT/langs/shiki/wasm_all.shiki" --target wasm-gc --pipeline core -o "$OUT/wasm/shiki-gc.wasm"
else
  echo "SKIP: shiki not on PATH"
fi

echo "=== Create stripped copies for size comparison ==="
for bin in "$OUT/native/"*; do
  name="$(basename "$bin")"
  cp "$bin" "$OUT/native_stripped/$name"
  strip "$OUT/native_stripped/$name" 2>/dev/null || true
done

echo "=== Build Summary ==="
ls -lh "$OUT/native/" "$OUT/wasm/"
