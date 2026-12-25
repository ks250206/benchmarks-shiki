SHIKI ?= shiki
PYTHON ?= python3
GO ?= go
NODE ?= node
DB ?= techempower.sqlite3

.PHONY: check seed build-native serve serve-native bench clean serve-go serve-python serve-node

check:
	$(SHIKI) check server.shiki

$(DB): seed.py
	$(PYTHON) seed.py $(DB)

seed: $(DB)

target:
	mkdir -p target

build-native: target/server_shiki

target/server_shiki: server.shiki | target
	$(SHIKI) build server.shiki --target native -o $@

serve: $(DB)
	$(SHIKI) run server.shiki --policy policy.json

serve-native: $(DB) target/server_shiki
	./target/server_shiki --policy policy.json

bench:
	$(PYTHON) bench.py $(BENCH_ARGS)

# Reference servers (Go / Node.js / Python), same endpoints on 127.0.0.1:8080
serve-go: $(DB)
	cd go && $(GO) run ./server --db $(abspath $(DB))

serve-node: $(DB)
	$(NODE) node/server.mjs --db $(DB)

serve-python: $(DB)
	$(PYTHON) python/server.py --db $(DB)

clean:
	rm -rf $(DB) target
