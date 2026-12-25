#!/bin/bash
# NovaOS 4: os-release of NovaOS 4, the two global themes "NovaOS 4 Dark" and "NovaOS 4 Light" from look/ and the
# apps that are new in NovaOS 4 (src/novaos/kit is what they are made of).
set -euo pipefail
STAGE="$1"
SRC="$NOVAOS_ROOT/packages/novaos-4"
. "$NOVAOS_ROOT/VERSION.sh"
mkdir -p "$STAGE/usr/lib/novaos"
cat > "$STAGE/usr/lib/novaos/os-release-4" <<EOT
PRETTY_NAME="NovaOS 4 Beta (Quasar)"
NAME="NovaOS"
VERSION_ID="4"
VERSION="4 Beta (Quasar)"
VERSION_CODENAME=${NOVAOS_DEBIAN_BASE}
ID=novaos
ID_LIKE=debian
HOME_URL="https://github.com/superali99-tech/Hanse-1-Betriebssystem-"
SUPPORT_URL="https://github.com/superali99-tech/Hanse-1-Betriebssystem-/issues"
BUG_REPORT_URL="https://github.com/superali99-tech/Hanse-1-Betriebssystem-/issues"
LOGO=novaos4
NOVAOS_CODENAME="Quasar"
DEBIAN_BASE="${NOVAOS_DEBIAN_VERSION} (${NOVAOS_DEBIAN_BASE})"
EOT
look() {   # ID SCHEME MODE MODUS
	local d="$STAGE/usr/share/plasma/look-and-feel/$1"
	mkdir -p "$d/contents/layouts" "$d/contents/splash/images"
	local f
	for f in metadata.json defaults; do
		sed -e "s/@ID@/$1/g" -e "s/@SCHEME@/$2/g" -e "s/@MODE@/$3/g" -e "s/@MODUS@/$4/g" "$SRC/look/$f" \
			> "$d/$([ "$f" = defaults ] && echo contents/)$f"
	done
	cp "$SRC/look/layout.js" "$d/contents/layouts/org.kde.plasma.desktop-layout.js"
	cp "$SRC/look/Splash.qml" "$d/contents/splash/"
	cp "$SRC/look/star.svg" "$d/contents/splash/images/"
	[ ! -d "$SRC/look/previews/$1" ] || cp -r "$SRC/look/previews/$1" "$d/contents/previews"
}
look org.novaos.quasar.dark QuasarDark Dark Dunkel
look org.novaos.quasar QuasarLight Light Hell
PY="$STAGE/usr/lib/python3/dist-packages/novaos"
mkdir -p "$PY" "$STAGE/usr/bin"
cp -r "$NOVAOS_ROOT/src/novaos/kit" "$NOVAOS_ROOT/src/novaos/settings" "$PY/"
for app in settings; do
	cat > "$STAGE/usr/bin/nova-$app" <<EOT
#!/usr/bin/python3
import sys
from novaos.$app.main import main
sys.exit(main())
EOT
	chmod 0755 "$STAGE/usr/bin/nova-$app"
done
find "$STAGE" -name __pycache__ -prune -exec rm -rf {} +
