SHIKI ?= shiki

.PHONY: check build run run-interpreter run-native run-wasm clean

check:
	$(SHIKI) check scimark.shiki
	$(SHIKI) check julia_micro.shiki

target:
	mkdir -p target

build: target/scimark_shiki target/julia_micro_shiki

target/scimark_shiki: scimark.shiki | target
	$(SHIKI) build scimark.shiki --target native -o $@

target/julia_micro_shiki: julia_micro.shiki | target
	$(SHIKI) build julia_micro.shiki --target native -o $@

run: run-native

run-interpreter:
	$(SHIKI) run scimark.shiki
	$(SHIKI) run julia_micro.shiki

run-native: build
	./target/scimark_shiki
	./target/julia_micro_shiki

run-wasm:
	$(SHIKI) run scimark.shiki --target wasm
	$(SHIKI) run julia_micro.shiki --target wasm

clean:
	rm -rf target
