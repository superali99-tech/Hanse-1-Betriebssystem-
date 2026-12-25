// NovaOS 4: a desktop without the new taskbar gets it (nova-look-4 has put the old one aside).
// Plasma runs every file of this folder once per user; nova-look-4 allows it again after a way back.
(function () {
    var there = panels().some(function (p) {
        return p.widgets("org.novaos.start").length > 0;
    });
    if (!there && knownWidgetTypes.indexOf("org.novaos.start") >= 0) {
        loadTemplate("org.novaos.desktop.taskbar");
    }
})();
