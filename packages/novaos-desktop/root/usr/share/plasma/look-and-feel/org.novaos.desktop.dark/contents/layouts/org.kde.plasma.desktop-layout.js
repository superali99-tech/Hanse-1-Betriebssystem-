// NovaOS default desktop layout (Plasma scripting API).
// Runs once when a user logs in for the first time.

// NovaOS 3 brings the control center and the design "Supernova" (package novaos-3)
var nova3 = knownWidgetTypes.indexOf("org.novaos.controlcenter") >= 0;

// ---- Desktop: wallpaper + widgets (calendar, system monitor, weather) ----
var desktops = desktopsForActivity(currentActivity());
for (var i = 0; i < desktops.length; i++) {
    var d = desktops[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "file:///usr/share/wallpapers/" + (nova3 ? "NovaSupernova" : "NovaAurora") + "/");
    d.writeConfig("FillMode", "2");

    if (i === 0) {
        // At the right edge, on the grid of the desktop (16): the calendar, below it processor
        // and memory, the weather below them or - on a small screen - to the left. The block
        // fits into 1024x768. (nova-look-3 of novaos-3 uses the same places.)
        var spots = function (width, height) {
            var x = 16 * Math.floor((width - 480 - 32) / 16);
            return [["org.kde.plasma.calendar", x, 32, 480, 288]].concat(nova3 ? [
                ["org.novaos.system", x, 336, 480, 208]
            ] : [
                ["org.kde.plasma.systemmonitor.cpu", x, 336, 240, 256],
                ["org.kde.plasma.systemmonitor.memory", x + 240, 336, 240, 256]
            ]).concat([
                height >= 950 ? ["org.kde.plasma.weather", x, nova3 ? 560 : 608, 480, 240]
                              : ["org.kde.plasma.weather", x - 256, 32, 240, 240]
            ]);
        };
        var geo = screenGeometry(d.screen);
        var ids = {};
        spots(geo.width, geo.height).forEach(function (s) {
            try {
                ids[s[0]] = d.addWidget(s[0], s[1], s[2], s[3], s[4]).id;
            } catch (e) {
                print("NovaOS layout: could not add " + s[0] + ": " + e);
            }
        });
        var places = function (width, height) {
            return spots(width, height).filter(function (s) { return s[0] in ids; }).map(function (s) {
                return "Applet-" + ids[s[0]] + ":" + s.slice(1).join(",") + ",0;";
            }).join("");
        };
        // Plasma does not store the places itself: without this all widgets would be in the
        // top left corner after the next login. Also for the usual screens and display scales:
        // on another monitor or with larger text Plasma would push the widgets on top of each other.
        d.currentConfigGroup = [];
        ("1280x720 1280x800 1366x768 1440x900 1600x900 1680x1050 1920x1080 1920x1200 2560x1080 2560x1440 "
         + "2560x1600 2880x1800 3440x1440 3840x2160").split(" ").forEach(function (screen) {
            [1, 1.25, 1.5, 1.75, 2].forEach(function (scale) {
                var width = Math.round(parseInt(screen) / scale);
                var height = Math.round(parseInt(screen.split("x")[1]) / scale);
                if (width >= 1000 && height >= 614) {
                    d.writeConfig("ItemGeometries-" + width + "x" + height, places(width, height));
                }
            });
        });
        d.writeConfig("ItemGeometries-" + geo.width + "x" + geo.height, places(geo.width, geo.height));
        d.writeConfig("ItemGeometriesHorizontal", places(geo.width, geo.height));
    }
}

// ---- Modern dock: one floating glass bar in the middle, as wide as its content ----
// start button, pinned apps, (separator), status icons, clock - no spacers, no pager
var panel = new Panel;
panel.location = "bottom";
panel.height = 2 * Math.floor(gridUnit * 3.3 / 2);
if ("floating" in panel) {
    panel.floating = true;
}
// glass: see-through with blur behind (NovaOS glass design)
if ("opacity" in panel) {
    panel.opacity = "translucent";
}
if ("lengthMode" in panel) {
    panel.lengthMode = "fit";
}
panel.alignment = "center";
panel.hiding = "none";

var kickoff = panel.addWidget("org.kde.plasma.kickoff");
kickoff.currentConfigGroup = ["General"];
kickoff.writeConfig("icon", "start-here-novaos");
kickoff.currentConfigGroup = ["Shortcuts"];
kickoff.writeConfig("global", "Alt+F1");

var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:firefox-esr.desktop",
    "applications:org.kde.dolphin.desktop",
    "applications:org.novaos.Store.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:org.novaos.Notes.desktop",
    "applications:systemsettings.desktop"
]);
tasks.writeConfig("iconSpacing", 2);

try {
    panel.addWidget("org.kde.plasma.marginsseparator");
} catch (e) {
    print("NovaOS layout: no separator: " + e);
}
panel.addWidget("org.kde.plasma.systemtray");
var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", "true");
clock.writeConfig("dateFormat", "shortDate");

if (nova3) {
    panel.addWidget("org.novaos.controlcenter").globalShortcut = "Meta+A";
}
