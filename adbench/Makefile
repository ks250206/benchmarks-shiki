SHIKI ?= shiki

.PHONY: check build run run-interpreter run-native run-wasm clean

check:
	$(SHIKI) check adbench.shiki

target:
	mkdir -p target

build: target/adbench_shiki

target/adbench_shiki: adbench.shiki | target
	$(SHIKI) build adbench.shiki --target native -o $@

run: run-native

run-interpreter:
	$(SHIKI) run adbench.shiki

run-native: build
	./target/adbench_shiki

run-wasm:
	$(SHIKI) run adbench.shiki --target wasm

clean:
	rm -rf target
