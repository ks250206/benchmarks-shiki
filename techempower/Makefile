SHIKI ?= shiki
PYTHON ?= python3
GO ?= go
DB ?= techempower.sqlite3

.PHONY: check seed serve bench clean serve-go serve-python

check:
	$(SHIKI) check server.shiki

$(DB): seed.py
	$(PYTHON) seed.py $(DB)

seed: $(DB)

serve: $(DB)
	$(SHIKI) run server.shiki --policy policy.json

bench:
	$(PYTHON) bench.py $(BENCH_ARGS)

# Reference servers (Go / Python), same endpoints on 127.0.0.1:8080
serve-go: $(DB)
	cd go && $(GO) run ./server --db $(abspath $(DB))

serve-python: $(DB)
	$(PYTHON) python/server.py --db $(DB)

clean:
	rm -f $(DB)
