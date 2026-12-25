"""Packages in words people know: "Desktop", "Grafik", "Nova Browser" instead of 40 names - and whether installing
them needs a restart."""

from __future__ import annotations

import re

from novaos.common.i18n import _

# key, pattern, sign, the running system uses it: installed at a restart
AREAS = (
    ("kernel", r"linux-(image|modules|base)|firmware-|intel-microcode|amd64-microcode|grub|shim|initramfs|plymouth|dracut", "computer-symbolic", True),
    ("novaos", r"novaos-", "system-software-update-symbolic", False),
    ("browser", r"firefox", "globe-symbolic", False),
    ("graphics", r"mesa|lib(gl(?!ib)|egl|gbm|glx|gles|vulkan|drm|x11|xcb|wayland|xkb)|vulkan|xserver|xwayland|nvidia|va-driver|xorg", "monitor-symbolic", True),
    ("desktop", r"plasma|kwin|libkwin|libplasma|kf6|libkf6|lib\w*kde|qml6|libqt6|qt6|python3-pyqt6|sddm|kde|breeze|kio|kscreen|libkscreen|"
                r"powerdevil|xdg-desktop-portal|layer-shell|liblayershell", "desktop-symbolic", True),
    ("sound", r"pipewire|libpipewire|wireplumber|libwireplumber|libspa|alsa|libasound|pulseaudio|libpulse", "audio-volume-high-symbolic", True),
    ("network", r"network-manager|libnm|wpasupplicant|wpa|iwd|modemmanager|bluez|libbluetooth|wireless|openvpn", "network-wireless-symbolic", True),
    ("office", r"libreoffice|python3-uno|ure$|uno-libs", "applications-office-symbolic", False),
    ("print", r"cups|libcups|hplip|printer-driver|sane|libsane|ghostscript|libgs", "printer-symbolic", False),
    ("media", r"ffmpeg|lib(av|sw|gst|vlc|x26|de265|heif|vpx|aom|dav1d|jpeg|png|tiff|webp)|gstreamer|vlc|mpv", "multimedia-player-symbolic", False),
    ("safety", r"openssl|lib(ssl|gnutls|nss|gcrypt|crypt|pam|polkit)|ca-certificates|gnupg|gpg|polkitd|sudo|openssh|apparmor", "security-high-symbolic", True),
    ("base", r"lib(c6|c-bin|c-l10n|systemd|udev|dbus|glib2|stdc\+\+|gcc|apt|python3)|locales|systemd|udev|dbus|util-linux|bash|coreutils|dpkg|apt$|"
             r"python3(\.\d+)?(-minimal|-stdlib)?$|perl|flatpak|libflatpak", "drive-harddisk-symbolic", True),
)
NOVAOS_AT_ONCE = re.compile(r"novaos-(apps|browser|disk|neo|perseid|archive-keyring)$")


def names() -> dict[str, str]:
    return {"kernel": _("System core"), "novaos": "NovaOS", "browser": "Nova Browser", "graphics": _("Graphics"), "desktop": _("Desktop"),
            "sound": _("Sound"), "network": _("Network and Bluetooth"), "office": _("Office"), "print": _("Printers and scanners"),
            "media": _("Pictures and films"), "safety": _("Security"), "base": _("Basic system"), "more": _("Other parts")}


def area(package: str) -> str:
    return next((key for key, pattern, _sign, _restart in AREAS if re.match(pattern, package)), "more")


def needs_restart(packages: list[str]) -> bool:
    restart = {key for key, _pattern, _sign, at_restart in AREAS if at_restart}
    return any(area(p) in restart or (p.startswith("novaos-") and not NOVAOS_AT_ONCE.match(p)) for p in packages)


def summary(packages: list[str]) -> list[dict]:
    """The areas of these packages in the order above: key, title, icon, count."""
    found: dict[str, int] = {}
    for p in packages:
        key = area(p)
        found[key] = found.get(key, 0) + 1
    titles, signs = names(), {key: sign for key, _pattern, sign, _restart in AREAS}
    order = [key for key, *_rest in AREAS] + ["more"]
    return [{"key": key, "title": titles[key], "icon": signs.get(key, "package-symbolic"), "count": found[key]}
            for key in sorted(found, key=lambda k: (k != "novaos", order.index(k)))]
