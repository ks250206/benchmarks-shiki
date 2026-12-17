SHIKI ?= shiki
PYTHON ?= python3
GO ?= go

.PHONY: check build run run-interpreter run-native run-wasm clean run-go run-python

check:
	$(SHIKI) check db_benchmark.shiki

target:
	mkdir -p target

build: target/db_benchmark_shiki

target/db_benchmark_shiki: db_benchmark.shiki | target
	$(SHIKI) build db_benchmark.shiki --target native -o $@

run: run-native

run-interpreter:
	$(SHIKI) run db_benchmark.shiki

run-native: build
	./target/db_benchmark_shiki

run-wasm:
	$(SHIKI) run db_benchmark.shiki --target wasm

# Reference implementations (Go / Python)
run-go:
	$(GO) run ./go/db_benchmark

run-python:
	$(PYTHON) python/db_benchmark.py

clean:
	rm -rf target
