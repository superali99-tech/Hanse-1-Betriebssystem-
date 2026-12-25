// NovaOS Update: the system, the apps and what was updated when.
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import Nova

Window {
    id: window
    width: 1020
    height: 760
    minimumWidth: 560
    minimumHeight: 460
    visible: true
    color: Theme.paper
    title: qsTr("Updates")

    property string page: "system"
    readonly property bool narrow: width < 860
    readonly property bool searching: Updates.job.kind === "search"
    function open(id) { page = id }

    onClosing: close => close.accepted = System.mayClose()
    Shortcut { sequences: [StandardKey.Quit, "Ctrl+W"]; onActivated: window.close() }
    Shortcut { sequences: [StandardKey.Refresh]; onActivated: again.clicked() }

    Item {
        id: head
        width: parent.width
        height: 72
        Label {
            visible: !window.narrow
            x: 28
            anchors.verticalCenter: parent.verticalCenter
            text: qsTr("Updates")
            font.pixelSize: 24
            font.weight: Font.Bold
            font.letterSpacing: -0.3
        }
        Tabs {
            anchors.verticalCenter: parent.verticalCenter
            x: window.narrow ? 20 : Math.round((parent.width - width) / 2)
            here: window.page
            tabs: [
                { id: "system", title: qsTr("System"), count: Updates.data.state === "found" || Updates.data.state === "ready" ? Updates.data.count : 0 },
                { id: "apps", title: qsTr("Apps"), count: AppUpdates.data.updates.filter(u => u.id !== "blocks" && AppUpdates.jobs[u.id]?.state !== "done").length },
                { id: "history", title: qsTr("History"), count: 0 }]
            onChosen: id => window.open(id)
        }
        Round {
            id: again
            anchors { right: parent.right; rightMargin: 24; verticalCenter: parent.verticalCenter }
            glyph: "view-refresh-symbolic"
            tip: qsTr("Search for updates")
            enabled: !Updates.job.kind && !AppUpdates.busy
            onClicked: { Updates.search(); AppUpdates.search() }
            RotationAnimator on rotation { running: window.searching; from: 0; to: 360; duration: 900; loops: Animation.Infinite; onRunningChanged: if (!running) again.rotation = 0 }
        }
    }

    component Leaf: Loader {
        property string name
        anchors { left: parent.left; right: parent.right; top: head.bottom; bottom: parent.bottom }
        active: false
        visible: opacity > 0
        opacity: window.page === name ? 1 : 0
        focus: window.page === name
        onOpacityChanged: if (opacity > 0) active = true
        Behavior on opacity { NumberAnimation { duration: 130 } }
        Component.onCompleted: if (window.page === name) active = true
    }
    Leaf { name: "system"; source: "SystemPage.qml" }
    Leaf { name: "apps"; source: "AppsPage.qml" }
    Leaf { name: "history"; source: "HistoryPage.qml" }

    Toast { id: toast }
    Connections { target: System; function onToast(text) { toast.show(text) } }
    Component.onCompleted: { Updates.refresh(); AppUpdates.refresh(); Log.refresh() }
}
