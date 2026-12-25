#!/bin/bash
# The built game (its "dist" folder) is given with NOVAOS_PERSEID_GAME=DIR. Its source code is in a repository of its own
# and does not belong here. Without the variable this package is skipped (exit code 77): the update channel keeps the
# finished package, .github/workflows/build-pc-update.yml.
set -euo pipefail
STAGE="$1"
GAME="${NOVAOS_PERSEID_GAME:-}"
[ -n "$GAME" ] || exit 77
[ -f "$GAME/index.html" ] && [ -f "$GAME/lizenzen.txt" ] || { echo "no built game in $GAME" >&2; exit 1; }
if [ -n "$(find "$GAME" \( -name '*.ts' -o -name '*.map' -o -name '*.jks' -o -name '*.py' -o -name '.*' -o -name 'package*.json' \) ! -path "$GAME" -print -quit)" ]; then
	echo "$GAME holds more than the built game" >&2
	exit 1
fi
mkdir -p "$STAGE/usr/share/novaos-perseid"
cp -r "$GAME" "$STAGE/usr/share/novaos-perseid/game"
find "$STAGE/usr/share/novaos-perseid" -type f -exec chmod 0644 {} +
