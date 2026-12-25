# NovaOS 4: its defaults come first (/usr/share/novaos/config-4), own settings of a user still win.
# Once per user the desktop is changed over before it starts (nova-look-4).
# (read in by Plasma at the start of a session: no "exit" here)
if [ -d /usr/share/novaos/config-4 ]; then
	case ":${XDG_CONFIG_DIRS:-}:" in
		*:/usr/share/novaos/config-4:*) ;;
		*) export XDG_CONFIG_DIRS="/usr/share/novaos/config-4:${XDG_CONFIG_DIRS:-/etc/xdg}" ;;
	esac
	if [ -x /usr/libexec/novaos/nova-look-4 ] &&
			[ "$(cat "${XDG_STATE_HOME:-$HOME/.local/state}/novaos/look-4" 2>/dev/null)" != 1 ]; then
		timeout 10 /usr/libexec/novaos/nova-look-4 || true
	fi
fi
