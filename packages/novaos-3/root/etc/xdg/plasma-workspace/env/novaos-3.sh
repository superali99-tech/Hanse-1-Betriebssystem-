# NovaOS 3: the design "Supernova" for this user, once, before the desktop starts.
# (read in by Plasma at the start of a session: no "exit" here)
if [ -x /usr/libexec/novaos/nova-look-3 ] &&
		[ "$(cat "${XDG_STATE_HOME:-$HOME/.local/state}/novaos/look-3" 2>/dev/null)" != 1 ]; then
	timeout 10 /usr/libexec/novaos/nova-look-3 || true
fi
# back from NovaOS 4: the desktop as it was before (nova-look-4 kept a copy)
if [ -f "${XDG_STATE_HOME:-$HOME/.local/state}/novaos/look-4" ] && [ ! -e /usr/libexec/novaos/nova-look-4 ]; then
	timeout 10 /usr/libexec/novaos/nova-look-back || true
fi
