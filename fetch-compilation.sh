#!/bin/sh
set -eu
source=$1
remote=$2

if test -d compilation; then exit 0; fi
if test -e compilation || test -L compilation; then
    printf '%s
' 'compilation exists and is not a usable directory' >&2
    exit 1
fi
if test -d "$source"; then
    ln -sT -- "$(realpath -- "$source")" compilation || test -d compilation
    exit
fi
if test -z "$remote"; then
    printf 'No compilation source at %s. Set the source or remote first.
' "$source" >&2
    exit 1
fi
temporary=$(mktemp -d compilation.tmp.XXXXXX)
trap 'rm -rf -- "$temporary"' EXIT
trap 'exit 1' HUP INT TERM
git clone -- "$remote" "$temporary/tree"
mv -nT -- "$temporary/tree" compilation
test -d compilation
