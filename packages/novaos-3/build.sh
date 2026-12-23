#!/bin/bash
# NovaOS 3: os-release of NovaOS 3, the boot screen theme (animation and pictures of novaos-desktop,
# with the wordmark "NovaOS 3" and the glow of NovaOS 3 - artwork/generate_supernova.py), the
# global themes "NovaOS" and "NovaOS Dark" with the look of NovaOS 3 and the design of the login screen.
set -euo pipefail
STAGE="$1"
. "$NOVAOS_ROOT/VERSION.sh"
mkdir -p "$STAGE/usr/lib/novaos"
cat > "$STAGE/usr/lib/novaos/os-release-3" <<EOT
PRETTY_NAME="NovaOS 3 (Supernova)"
NAME="NovaOS"
VERSION_ID="3"
VERSION="3 (Supernova)"
VERSION_CODENAME=${NOVAOS_DEBIAN_BASE}
ID=novaos
ID_LIKE=debian
HOME_URL="https://github.com/superali99-tech/Hanse-1-Betriebssystem-"
SUPPORT_URL="https://github.com/superali99-tech/Hanse-1-Betriebssystem-/issues"
BUG_REPORT_URL="https://github.com/superali99-tech/Hanse-1-Betriebssystem-/issues"
LOGO=novaos
NOVAOS_CODENAME="Supernova"
DEBIAN_BASE="${NOVAOS_DEBIAN_VERSION} (${NOVAOS_DEBIAN_BASE})"
EOT
P1="$NOVAOS_ROOT/packages/novaos-desktop/root/usr/share/plymouth/themes/novaos"
P3="$STAGE/usr/share/plymouth/themes/novaos3"
mkdir -p "$P3"
for f in "$P1"/*.png; do   # everything that NovaOS 3 does not have itself
	[ -e "$P3/$(basename "$f")" ] || cp "$f" "$P3/"
done
cp "$P1/novaos.script" "$P3/novaos3.script"
cat > "$P3/novaos3.plymouth" <<EOT
[Plymouth Theme]
Name=NovaOS 3
Description=NovaOS 3 boot screen "Supernova": stars, flash, logo and a ring of lights with the progress
ModuleName=script

[script]
ImageDir=/usr/share/plymouth/themes/novaos3
ScriptFile=/usr/share/plymouth/themes/novaos3/novaos3.script
EOT
# DEBIAN/preinst puts these files of novaos-desktop aside
LOOKS=usr/share/plasma/look-and-feel
for d in org.novaos.desktop org.novaos.desktop.dark; do
	mkdir -p "$STAGE/$LOOKS/$d/contents/splash"
	cp -r "$NOVAOS_ROOT/packages/novaos-3/previews/$d" "$STAGE/$LOOKS/$d/contents/previews"   # shown in the settings
	sed -e '/^\[plasmarc\]/,/^$/ s/^name=.*/name=novaos3/' -e 's/^Image=.*/Image=NovaSupernova/' \
		"$NOVAOS_ROOT/packages/novaos-desktop/root/$LOOKS/$d/contents/defaults" > "$STAGE/$LOOKS/$d/contents/defaults"
	cp "$NOVAOS_ROOT/packages/novaos-3/splash/Splash.qml" "$STAGE/$LOOKS/$d/contents/splash/Splash.qml"
done
# login screen: dark round glass (etc/sddm.conf.d/20-novaos-3.conf points to this folder)
mkdir -p "$STAGE/usr/share/novaos/login-3"
printf '[Theme]\nname=novaos3\n' > "$STAGE/usr/share/novaos/login-3/plasmarc"
{ cat "$NOVAOS_ROOT/packages/novaos-desktop/root/usr/share/color-schemes/NovaDark.colors"; printf '\n[Icons]\nTheme=breeze-dark\n'; } \
	> "$STAGE/usr/share/novaos/login-3/kdeglobals"
find "$STAGE" -name __pycache__ -prune -exec rm -rf {} +
