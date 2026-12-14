.DEFAULT_GOAL := build

LEARN_DIFFERENT_SOURCE ?= $(HOME)/Desktop/stuff/books/learn-different
LEARN_DIFFERENT_REMOTE ?=

.PHONY: ld open compilation clean build
build:
	$(MAKE) -C ld pdf

open: ld

ld:
	$(MAKE) -C ld

compilation:
	sh fetch-compilation.sh "$(LEARN_DIFFERENT_SOURCE)" "$(LEARN_DIFFERENT_REMOTE)"

clean:
	$(MAKE) -C ld clean

PREFIX ?= $(HOME)/.global
edition := ld/radicalize.pdf
docdir := $(DESTDIR)$(PREFIX)/lib/learn-different

.PHONY: install develop uninstall
install: build
	install -Dm644 "$(edition)" "$(docdir)/radicalize.pdf"

develop: build
	mkdir -p "$(docdir)"
	ln -sfnT "$(abspath $(edition))" "$(docdir)/radicalize.pdf"

uninstall:
	rm -f -- "$(docdir)/radicalize.pdf"


.PHONY: db
db: ; @cat -- README.md
