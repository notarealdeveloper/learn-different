# Learn Different

`assembly/` contains the selected manuscript. `ld/` contains the
typesetting sources. Run `make` to build `ld/radicalize.pdf` with Python,
LuaLaTeX, and latexmk. `make open` opens the PDF.

`make compilation` makes the author's original source available locally.
Set `LEARN_DIFFERENT_SOURCE` to that checkout or
`LEARN_DIFFERENT_REMOTE` to its Git URL.

`make install` copies the PDF under `PREFIX/lib/learn-different`.
`make develop` links it from the checkout. `PREFIX` defaults to
`~/.global`. `make uninstall` removes the installed PDF and
`make clean` clears the local build.
