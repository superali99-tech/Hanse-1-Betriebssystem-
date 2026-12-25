#!/bin/bash
# The built game is in the folder "game" (or in NOVAOS_PERSEID_GAME=DIR). Its source code is in a repository of its own
# and does not belong here. The package has a version number of its own: a published version is not built again, see
# .github/workflows/build-pc-update.yml - for a new state of the game raise the version in DEBIAN/control.
set -euo pipefail
STAGE="$1"
GAME="${NOVAOS_PERSEID_GAME:-$NOVAOS_ROOT/packages/novaos-perseid/game}"
[ -f "$GAME/index.html" ] && [ -f "$GAME/lizenzen.txt" ] || { echo "no built game in $GAME" >&2; exit 1; }
if [ -n "$(find "$GAME" \( -name '*.ts' -o -name '*.map' -o -name '*.jks' -o -name '*.py' -o -name '.*' -o -name 'package*.json' \) ! -path "$GAME" -print -quit)" ]; then
	echo "$GAME holds more than the built game" >&2
	exit 1
fi
mkdir -p "$STAGE/usr/share/novaos-perseid"
cp -r "$GAME" "$STAGE/usr/share/novaos-perseid/game"
find "$STAGE/usr/share/novaos-perseid" -type f -exec chmod 0644 {} +
