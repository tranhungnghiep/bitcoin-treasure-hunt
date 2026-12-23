.NOTPARALLEL:
PY ?= python3
NODE ?= node
export PYTHONDONTWRITEBYTECODE := 1
export MPLCONFIGDIR := $(CURDIR)/build/mpl
export XDG_CACHE_HOME := $(CURDIR)/build/cache
TEX = LC_ALL=C LANG=C latexmk -pdf -halt-on-error -interaction=nonstopmode -outdir=build
.PHONY: all examples test test-calculator fetch figure legacy-figure pdf
all: examples test
examples:
	mkdir -p results
	@echo "Earlier examples and independent monthly replay (results/)"
	$(PY) src/examples.py
	$(PY) src/replay.py
	@echo "White paper v0.5 and technical notes (results/v05/)"
	$(PY) src/transition.py
test:
	$(PY) -m unittest discover -s tests -v
test-calculator:
	$(NODE) tests/test_calculator.js
fetch:
	$(PY) src/fetch_history.py --full
figure:
	mkdir -p build figures
	$(TEX) figures/rule.tex
	$(TEX) figures/curve.tex
	$(TEX) figures/reserve.tex
	cp build/rule.pdf build/curve.pdf build/reserve.pdf figures/
	pdftoppm -png -scale-to 1700 -singlefile figures/rule.pdf figures/rule
	pdftoppm -png -scale-to 1700 -singlefile figures/curve.pdf figures/curve
	pdftoppm -png -scale-to 1700 -singlefile figures/reserve.pdf figures/reserve
legacy-figure:
	mkdir -p figures
	$(PY) src/mechanism_figure.py
	pdftoppm -png -scale-to 1800 -singlefile figures/mechanism.pdf figures/sharing
pdf:
	mkdir -p build
	$(TEX) whitepaper.tex
	$(TEX) technical-notes.tex
	cp build/whitepaper.pdf Bitcoin-Treasure-Hunt-White-Paper-v0.5.pdf
	cp build/technical-notes.pdf Bitcoin-Treasure-Hunt-Technical-Notes-v0.5.pdf
