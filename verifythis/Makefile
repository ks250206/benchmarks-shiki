SHIKI ?= shiki
PROBLEMS := \
	binary_search.shiki \
	dutch_national_flag.shiki \
	insertion_sort.shiki \
	max_element.shiki \
	kadane.shiki \
	ring_buffer.shiki

.PHONY: check test prove run clean

check:
	@for f in $(PROBLEMS); do \
		echo "=== check $$f ==="; \
		$(SHIKI) check "$$f" || exit 1; \
	done

test:
	@for f in $(PROBLEMS); do \
		echo "=== test $$f ==="; \
		$(SHIKI) test "$$f" || exit 1; \
	done

prove:
	@for f in $(PROBLEMS); do \
		echo "=== prove $$f ==="; \
		python3 -c 'import subprocess, sys, time; t0=time.perf_counter(); rc=subprocess.call([sys.argv[1], "prove", sys.argv[2]]); print(f"elapsed={time.perf_counter()-t0:.3f}s"); sys.exit(rc)' "$(SHIKI)" "$$f" || exit 1; \
	done

run: test

clean:
	rm -rf target
