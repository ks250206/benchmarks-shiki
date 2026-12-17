SHIKI ?= shiki
DB ?= techempower.sqlite3

.PHONY: check seed serve bench clean

check:
	$(SHIKI) check server.shiki

$(DB): seed.py
	python3 seed.py $(DB)

seed: $(DB)

serve: $(DB)
	$(SHIKI) run server.shiki --policy policy.json

bench:
	python3 bench.py

clean:
	rm -f $(DB)
