// The taskbar of NovaOS 4 (Plasma scripting): at the bottom, from edge to edge, always there.
//   start and search | apps ........ status icons | control center | clock | show desktop
// The default layout, the changeover from NovaOS 3 (updates/novaos-4.js), "Repair the taskbar" in the
// settings and "Add panel" on the desktop all use this file. ~/.config/novaos-4rc has the choices:
// [Taskbar] centered=true|false, launchers=<comma separated, taken over from NovaOS 3>
var choice = ConfigFile("novaos-4rc");
choice.group = "Taskbar";
var pinned = String(choice.readEntry("launchers") || "").split(",").filter(function (x) { return x !== ""; });
if (pinned.length === 0) {
    pinned = ["org.kde.dolphin", "firefox-esr", "org.novaos.Neo", "org.novaos.Store", "org.novaos.Settings"].map(function (id) {
        return "applications:" + id + ".desktop";
    });
}

var panel = new Panel;
panel.location = "bottom";
panel.height = 2 * Math.ceil(gridUnit * 3 / 2);
panel.floating = false;
panel.opacity = "translucent";
panel.lengthMode = "fill";
panel.alignment = "center";
panel.hiding = "none";
// While no taskbar is on the screen yet, Plasma 6.3 writes these three where it does not look for them later
// (in "Horizontal<width>" instead of the panel's own group) - so they are written to the right place as well.
var view = ConfigFile(ConfigFile("plasmashellrc", "PlasmaViews"), "Panel " + panel.id);
view.writeEntry("floating", 0);
view.writeEntry("panelOpacity", 2);
view.writeEntry("panelLengthMode", 0);

if (String(choice.readEntry("centered")) !== "false") {
    panel.addWidget("org.kde.plasma.panelspacer");      // a second one follows: the apps are in the middle
}
var start = panel.addWidget("org.novaos.start");
start.currentConfigGroup = ["Shortcuts"];
start.writeConfig("global", "Alt+F1");                  // needed for the Windows key, too

var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", pinned);
tasks.writeConfig("iconSpacing", 1);
tasks.writeConfig("maxStripes", 1);
tasks.writeConfig("fill", false);
tasks.writeConfig("middleClickAction", "NewInstance");

panel.addWidget("org.kde.plasma.panelspacer");
panel.addWidget("org.kde.plasma.systemtray");
panel.addWidget("org.novaos.controlcenter").globalShortcut = "Meta+A";

var clock = panel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateDisplayFormat", 2);              // the date below the time
clock.writeConfig("dateFormat", "shortDate");
clock.writeConfig("autoFontAndSize", false);
clock.writeConfig("fontFamily", "Inter");
clock.writeConfig("fontWeight", 500);
clock.writeConfig("fontSize", 10);

panel.addWidget("org.novaos.showdesktop");
