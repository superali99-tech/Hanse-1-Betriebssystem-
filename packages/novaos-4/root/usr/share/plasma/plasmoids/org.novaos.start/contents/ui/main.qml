// Start menu of NovaOS 4. The button and the search field in the taskbar are StartButton, the menu is
// StartMenu. Apps, search results and recent files come from the same models as Plasma's own menu.
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.private.kicker as Kicker

PlasmoidItem {
    id: root

    readonly property bool german: String(Qt.locale().uiLanguages[0] || Qt.locale().name).startsWith("de")
    function tr(de, en) { return german ? de : en; }

    readonly property bool dark: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    property string query: ""            // what is typed in the search field
    property bool searchFirst: false     // opened with the search field of the taskbar

    readonly property var pinned: apps.favoritesModel
    property var allApps: null
    readonly property alias results: runner
    readonly property alias recent: recentFiles
    readonly property var session: sessionPart.item
    readonly property var tool: toolPart.item

    // new apps of NovaOS 4: pinned once, also for somebody who already had an own selection
    readonly property var firstPins: ["firefox-esr.desktop", "org.novaos.Neo.desktop", "org.kde.dolphin.desktop", "org.novaos.Store.desktop",
        "org.novaos.Settings.desktop", "org.novaos.Perseid.desktop", "org.novaos.Notes.desktop", "org.novaos.Calendar.desktop",
        "org.kde.gwenview.desktop", "org.kde.haruna.desktop", "org.kde.kcalc.desktop", "org.kde.konsole.desktop",
        "org.novaos.TaskManager.desktop", "org.novaos.Disk.desktop", "org.novaos.Updates.desktop", "org.novaos.Help.desktop"]

    function close() { expanded = false; }
    function run(command) {
        close();
        if (tool) {
            tool.run(command);
        }
    }

    Kicker.RootModel {
        id: apps
        autoPopulate: false
        appletInterface: root
        appNameFormat: 0
        flat: true
        sorted: true
        showSeparators: false
        showTopLevelItems: true
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false
        showRecentDocs: false
        showPowerSession: false
        showFavoritesPlaceholder: false

        function findAll() {
            for (let i = 0; i < count; ++i) {
                const model = modelForRow(i);
                if (model && model.description === "KICKER_ALL_MODEL") {
                    root.allApps = model;
                    return;
                }
            }
        }
        onCountChanged: findAll()
        onRefreshed: findAll()

        Component.onCompleted: {
            // the same place as Plasma's menu: what was pinned in NovaOS 3 is here again
            favoritesModel.initForClient("org.kde.plasma.kickoff.favorites.instance-" + Plasmoid.id);
            if (!Plasmoid.configuration.favoritesPortedToKAstats) {
                if (favoritesModel.count < 1) {
                    favoritesModel.portOldFavorites(root.firstPins);
                }
                Plasmoid.configuration.favoritesPortedToKAstats = true;
            }
            refresh();
            newPins.start();
        }
    }
    Timer {
        id: newPins
        interval: 1500
        onTriggered: {
            if (Plasmoid.configuration.pinned < 4) {
                ["org.novaos.Neo.desktop", "org.novaos.Settings.desktop", "org.novaos.Perseid.desktop"].forEach((id, i) => {
                    if (!apps.favoritesModel.isFavorite("applications:" + id)) {
                        apps.favoritesModel.addFavorite("applications:" + id, i + 1);
                    }
                });
                Plasmoid.configuration.pinned = 4;
            }
        }
    }
    Kicker.RunnerModel {
        id: runner
        appletInterface: root
        favoritesModel: apps.favoritesModel
        mergeResults: true
        query: root.query
        onRequestUpdateQuery: text => root.query = text
    }
    Kicker.RecentUsageModel {
        id: recentFiles
        favoritesModel: apps.favoritesModel
        shownItems: Kicker.RecentUsageModel.OnlyDocs
    }
    Loader { id: sessionPart; source: "Session.qml" }
    Loader { id: toolPart; source: "Runner.qml" }

    Plasmoid.icon: Plasmoid.configuration.icon
    Plasmoid.status: expanded ? PlasmaCore.Types.RequiresAttentionStatus : PlasmaCore.Types.PassiveStatus
    toolTipMainText: tr("Start", "Start")
    toolTipSubText: tr("Apps, Suche und Ausschalten – auch mit der Windows-Taste", "Apps, search and switching off – also with the Windows key")

    preferredRepresentation: compactRepresentation
    hideOnWindowDeactivate: true
    activationTogglesExpanded: true
    compactRepresentation: StartButton { menu: root }
    fullRepresentation: StartMenu { menu: root }

    // All popups of the taskbar (this one, calendar, status, control center) keep a small distance to it and
    // have four round corners. Plasma does that only for a floating taskbar.
    function floatPopups() {
        const bar = Plasmoid.containment;
        if (bar && !(bar.containmentDisplayHints & PlasmaCore.Types.ContainmentPrefersFloatingApplets)) {
            bar.containmentDisplayHints |= PlasmaCore.Types.ContainmentPrefersFloatingApplets;
        }
    }
    Connections {
        target: Plasmoid.containment
        function onContainmentDisplayHintsChanged() {
            Qt.callLater(root.floatPopups);
        }
    }

    onExpandedChanged: open => {
        if (!open) {
            searchFirst = false;
        }
    }
    Component.onCompleted: {
        Plasmoid.removeInternalAction("configure");
        floatPopups();
    }
}
