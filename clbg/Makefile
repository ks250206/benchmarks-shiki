SHIKI ?= shiki
PYTHON ?= python3
GO ?= go
BENCHES := pidigits fasta reverse_complement k_nucleotide regex_redux

.PHONY: check build run run-interpreter run-native run-wasm clean run-go run-python

check:
	@for b in $(BENCHES); do \
		echo "=== check $$b ==="; \
		$(SHIKI) check "$$b.shiki" || exit 1; \
	done

target:
	mkdir -p target

build: $(patsubst %,target/%_shiki,$(BENCHES))

target/pidigits_shiki: pidigits.shiki | target
	$(SHIKI) build pidigits.shiki --target native -o $@

target/fasta_shiki: fasta.shiki fasta_lib.shiki | target
	$(SHIKI) build fasta.shiki --target native -o $@

target/reverse_complement_shiki: reverse_complement.shiki fasta_lib.shiki | target
	$(SHIKI) build reverse_complement.shiki --target native -o $@

target/k_nucleotide_shiki: k_nucleotide.shiki fasta_lib.shiki | target
	$(SHIKI) build k_nucleotide.shiki --target native -o $@

target/regex_redux_shiki: regex_redux.shiki fasta_lib.shiki | target
	$(SHIKI) build regex_redux.shiki --target native -o $@

run: run-native

run-interpreter:
	@for b in $(BENCHES); do \
		echo "=== interpreter $$b ==="; \
		$(SHIKI) run "$$b.shiki" || exit 1; \
	done

run-native: build
	@for b in $(BENCHES); do \
		echo "=== native $$b ==="; \
		./target/$${b}_shiki || exit 1; \
	done

run-wasm:
	@for b in $(BENCHES); do \
		echo "=== wasm $$b ==="; \
		$(SHIKI) run "$$b.shiki" --target wasm || exit 1; \
	done

# Reference implementations (Go / Python)
run-go:
	@for b in $(BENCHES); do \
		echo "=== go $$b ==="; \
		$(GO) run "./go/$$b" || exit 1; \
	done

run-python:
	@for b in $(BENCHES); do \
		echo "=== python $$b ==="; \
		$(PYTHON) "python/$$b.py" || exit 1; \
	done

clean:
	rm -rf target
