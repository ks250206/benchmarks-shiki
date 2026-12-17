SHIKI ?= shiki
PYTHON ?= python3
GO ?= go
SUITES := scimark adbench verifythis 1brc clbg db-benchmark wasm techempower
NATIVE_SUITES := scimark adbench 1brc clbg db-benchmark wasm
WASM_SUITES := scimark adbench clbg db-benchmark wasm
REF_SUITES := scimark adbench 1brc clbg db-benchmark wasm

.PHONY: check build prove run-native run-interpreter run-wasm compare-wasm run-go run-python compare-langs check-ref clean

check:
	@for d in $(SUITES); do \
		echo "=== check $$d ==="; \
		$(MAKE) -C $$d SHIKI="$(SHIKI)" check || exit 1; \
	done

build:
	@for d in $(NATIVE_SUITES); do \
		echo "=== build $$d ==="; \
		$(MAKE) -C $$d SHIKI="$(SHIKI)" build || exit 1; \
	done

prove:
	$(MAKE) -C verifythis SHIKI="$(SHIKI)" prove

run-native:
	@for d in $(NATIVE_SUITES); do \
		echo "=== run-native $$d ==="; \
		$(MAKE) -C $$d SHIKI="$(SHIKI)" run-native || exit 1; \
	done

run-interpreter:
	@for d in $(NATIVE_SUITES); do \
		echo "=== run-interpreter $$d ==="; \
		$(MAKE) -C $$d SHIKI="$(SHIKI)" run-interpreter || exit 1; \
	done

run-wasm:
	@for d in $(WASM_SUITES); do \
		echo "=== run-wasm $$d ==="; \
		$(MAKE) -C $$d SHIKI="$(SHIKI)" run-wasm || exit 1; \
	done

compare-wasm:
	$(MAKE) -C wasm SHIKI="$(SHIKI)" PYTHON="$(PYTHON)" compare

# Go / Python reference implementations
run-go:
	@for d in $(REF_SUITES); do \
		echo "=== run-go $$d ==="; \
		$(MAKE) -C $$d GO="$(GO)" PYTHON="$(PYTHON)" run-go || exit 1; \
	done

run-python:
	@for d in $(REF_SUITES); do \
		echo "=== run-python $$d ==="; \
		$(MAKE) -C $$d PYTHON="$(PYTHON)" run-python || exit 1; \
	done

# Shiki vs Go vs Python (CPython / PyPy) timing table, with output check
compare-langs:
	SHIKI="$(SHIKI)" PYTHON="$(PYTHON)" $(PYTHON) tools/compare_langs.py

# Check that the Go and Python references print the same results as Shiki (tools/expected)
check-ref:
	PYTHON="$(PYTHON)" $(PYTHON) tools/compare_langs.py --impl go,python --check

clean:
	@for d in $(SUITES); do \
		$(MAKE) -C $$d clean; \
	done
	rm -rf target
