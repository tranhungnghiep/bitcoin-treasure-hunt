.NOTPARALLEL:
PY ?= python3
export PYTHONDONTWRITEBYTECODE := 1
export MPLCONFIGDIR := $(CURDIR)/build/mpl
export XDG_CACHE_HOME := $(CURDIR)/build/cache
.PHONY: all examples test fetch figure pdf
all: examples test
examples:
	mkdir -p results
	$(PY) src/examples.py
	$(PY) src/replay.py
test:
	$(PY) -m unittest discover -s tests -v
fetch:
	$(PY) src/fetch_history.py --full
figure:
	mkdir -p figures
	$(PY) src/mechanism_figure.py
	pdftoppm -png -scale-to 1800 -singlefile figures/mechanism.pdf figures/sharing
pdf:
	mkdir -p build
	latexmk -pdf -halt-on-error -interaction=nonstopmode -outdir=build whitepaper.tex
	cp build/whitepaper.pdf Bitcoin-Treasure-Hunt-White-Paper-v0.4.pdf
