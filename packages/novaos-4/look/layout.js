// Desktop of NovaOS 4 for a new user: the wallpaper "Quasar" and the new taskbar, nothing else on the desktop.
desktopsForActivity(currentActivity()).forEach(function (d) {
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/NovaQuasar/");
    d.writeConfig("FillMode", "2");
});
loadTemplate("org.novaos.desktop.taskbar");
