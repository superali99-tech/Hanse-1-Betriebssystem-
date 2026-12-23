#!/bin/sh
# KDE Plasma runs this before it closes the desktop (log out, restart, switch off).
# While packages are being installed, systemd refuses to restart or switch off. Plasma does not expect that: it has
# closed the desktop by then, and the screen would stay black for ever. So wait here, with a message, until the
# installation is finished - then everything goes on by itself.

blocked() {
	busctl --timeout=5 get-property org.freedesktop.login1 /org/freedesktop/login1 \
		org.freedesktop.login1.Manager BlockInhibited 2>/dev/null | grep -qw shutdown
}

blocked || exit 0

case "${LANGUAGE:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
de*)
	title="Einen Moment noch …"
	text="Es wird gerade noch etwas installiert. Danach geht es von selbst weiter – bitte nicht ausschalten." ;;
*)
	title="One moment …"
	text="Something is still being installed. Everything goes on by itself afterwards – please do not switch off." ;;
esac
notify-send -u critical -a NovaOS -i nova-updates "$title" "$text" 2>/dev/null

while blocked; do
	sleep 1
done
exit 0
