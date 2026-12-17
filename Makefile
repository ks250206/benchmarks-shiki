SHIKI ?= shiki
SUITES := scimark adbench verifythis 1brc clbg db-benchmark wasm techempower
NATIVE_SUITES := scimark adbench 1brc clbg db-benchmark wasm
WASM_SUITES := scimark adbench clbg db-benchmark wasm

.PHONY: check build prove run-native run-interpreter run-wasm compare-wasm clean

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
	$(MAKE) -C wasm SHIKI="$(SHIKI)" compare

clean:
	@for d in $(SUITES); do \
		$(MAKE) -C $$d clean; \
	done
