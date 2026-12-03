.DEFAULT_GOAL := open

PYTHON ?= python3
LATEXMK ?= latexmk
OPEN ?= $(if $(filter Darwin,$(shell uname -s)),open,xdg-open)

SOURCES := $(wildcard ../assembly/*.txt ../assembly/*.md)

.PHONY: open pdf clean
open: radicalize.pdf
	$(OPEN) "$<"

pdf: radicalize.pdf

radicalize.pdf: master.tex layout.tex title-page.tex typeset.py images/title-picture.png $(SOURCES) Makefile
	$(PYTHON) typeset.py ../assembly .build/chapters
	$(LATEXMK) -lualatex -halt-on-error -interaction=nonstopmode -outdir=.build -jobname=radicalize master.tex
	cp .build/radicalize.pdf "$@"

clean:
	rm -rf .build
	rm -f radicalize.pdf
