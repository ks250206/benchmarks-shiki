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
		/usr/bin/time -f "elapsed=%es" $(SHIKI) prove "$$f" || exit 1; \
	done

run: test

clean:
	rm -rf target
