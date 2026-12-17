SHIKI ?= shiki
PYTHON ?= python3
GO ?= go
ROWS ?= 100000
DATA ?= measurements.txt

.PHONY: check build gen gen-100k gen-1m gen-10m run run-interpreter run-native clean run-go run-python

check:
	$(SHIKI) check onebrc.shiki

target:
	mkdir -p target

build: target/onebrc_shiki

target/onebrc_shiki: onebrc.shiki | target
	$(SHIKI) build onebrc.shiki --target native -o $@

$(DATA): generate.py
	$(PYTHON) generate.py $(ROWS) $(DATA)

gen:
	$(PYTHON) generate.py $(ROWS) $(DATA)

gen-100k:
	$(PYTHON) generate.py 100000 $(DATA)

gen-1m:
	$(PYTHON) generate.py 1000000 $(DATA)

gen-10m:
	$(PYTHON) generate.py 10000000 $(DATA)

run: run-native

run-interpreter: $(DATA)
	$(SHIKI) run onebrc.shiki --policy policy.json -- $(DATA)

run-native: build $(DATA)
	./target/onebrc_shiki --policy policy.json -- $(DATA)

# Reference implementations (Go / Python)
run-go: $(DATA)
	$(GO) run ./go/onebrc $(DATA)

run-python: $(DATA)
	$(PYTHON) python/onebrc.py $(DATA)

clean:
	rm -rf target measurements.txt
