SHIKI ?= shiki
PYTHON ?= python3
GO ?= go

.PHONY: check build run run-interpreter run-native run-wasm clean run-go run-python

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

# Reference implementations (Go / Python)
run-go:
	$(GO) run ./go/adbench

run-python:
	$(PYTHON) python/adbench.py

clean:
	rm -rf target
