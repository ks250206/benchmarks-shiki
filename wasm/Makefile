SHIKI ?= shiki
PYTHON ?= python3
GO ?= go

.PHONY: check build build-wasm run run-interpreter run-native run-wasm compare clean run-go run-python

check:
	$(SHIKI) check wasm_micro.shiki

target:
	mkdir -p target

build: target/wasm_micro_native target/wasm_micro.wasm

build-wasm: target/wasm_micro.wasm

target/wasm_micro_native: wasm_micro.shiki | target
	$(SHIKI) build wasm_micro.shiki --target native -o $@

target/wasm_micro.wasm: wasm_micro.shiki | target
	$(SHIKI) build wasm_micro.shiki --target wasm -o $@

run: run-wasm

run-interpreter:
	$(SHIKI) run wasm_micro.shiki

run-native: target/wasm_micro_native
	./target/wasm_micro_native

run-wasm:
	$(SHIKI) run wasm_micro.shiki --target wasm

compare:
	SHIKI="$(SHIKI)" $(PYTHON) compare_targets.py

# Reference implementations (Go / Python)
run-go:
	$(GO) run ./go/wasm_micro

run-python:
	$(PYTHON) python/wasm_micro.py

clean:
	rm -rf target
