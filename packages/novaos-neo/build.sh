#!/bin/bash
# The compiled engine is given with NOVAOS_NEO_ENGINE=DIR (made by engine.sh in about 4 minutes). Without the variable
# this package is skipped (exit code 77): the update channel keeps the finished package, build-pc-update.yml.
set -euo pipefail
STAGE="$1"
ENGINE="${NOVAOS_NEO_ENGINE:-}"
[ -n "$ENGINE" ] || exit 77
[ -x "$ENGINE/llama-server" ] || { echo "no engine in $ENGINE" >&2; exit 1; }
mkdir -p "$STAGE/usr/lib/novaos-neo" "$STAGE/usr/share/doc/novaos-neo"
cp -a "$ENGINE/." "$STAGE/usr/lib/novaos-neo/"
mv "$STAGE"/usr/lib/novaos-neo/LICENSE* "$STAGE/usr/share/doc/novaos-neo/"
