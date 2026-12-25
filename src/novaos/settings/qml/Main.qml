// Nova Settings: at the left the areas and the search, at the right the page.
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import QtQuick.Templates as T
import Nova

Window {
    id: window
    width: 1080
    height: 740
    minimumWidth: 560
    minimumHeight: 420
    visible: true
    color: Theme.paper
    title: qsTr("Settings")

    property string page: "system"
    property var history: []
    readonly property bool narrow: width < 820
    readonly property var pages: Guide.pages
    function info(id) { return pages.find(p => p.id === id) ?? pages[0] }
    function open(id) {
        if (id === page && loader.source.toString() !== "") return
        if (loader.source.toString() !== "") history = history.concat([page])
        page = id
        search.clear()
        loader.arrive(1)
    }
    function back() {
        const above = info(page).above
        page = above !== "" ? above : history.length ? history[history.length - 1] : "system"
        history = history.slice(0, -1)
        loader.arrive(-1)
    }

    Shortcut { sequences: [StandardKey.Find]; onActivated: search.forceActiveFocus() }
    Shortcut { sequences: [StandardKey.Back, "Alt+Left"]; onActivated: window.back() }
    Shortcut { sequences: [StandardKey.Quit, "Ctrl+W"]; onActivated: window.close() }

    Item {
        id: sidebar
        width: window.narrow ? 68 : 276
        height: parent.height

        T.AbstractButton {
            id: me
            x: 12
            y: 16
            width: parent.width - 24
            height: 60
            hoverEnabled: true
            Accessible.name: qsTr("Account")
            onClicked: window.open("account")
            background: Rectangle { radius: 12; color: me.hovered ? Theme.hover : "transparent"; border.width: me.visualFocus ? 2 : 0; border.color: Theme.accent }
            contentItem: RowLayout {
                spacing: 12
                Avatar { size: window.narrow ? 36 : 44; Layout.leftMargin: window.narrow ? 4 : 8 }
                ColumnLayout {
                    visible: !window.narrow
                    spacing: 1
                    Layout.fillWidth: true
                    Label { text: Account.data.name; strong: true; font.pixelSize: 15; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
                    Label { text: Account.data.mail !== "" ? Account.data.mail : qsTr("Account on this PC"); muted: true; font.pixelSize: 12; elide: Text.ElideRight; wrapMode: Text.NoWrap; Layout.fillWidth: true }
                }
            }
        }

        Field {
            id: search
            visible: !window.narrow
            x: 14
            y: 90
            width: parent.width - 28
            glyph: "search-symbolic"
            clearable: true
            placeholderText: qsTr("Find a setting")
            Keys.onDownPressed: list.forceActiveFocus()
            Keys.onEscapePressed: clear()
            onAccepted: if (list.hits.length) window.open(list.hits[0].id)
        }

        ListView {
            id: list
            readonly property var hits: search.text.trim() !== "" ? Guide.search(search.text) : []
            readonly property bool searching: search.text.trim() !== "" && !window.narrow
            x: 8
            y: window.narrow ? 88 : 140
            width: parent.width - 12
            height: parent.height - y - 8
            clip: true
            spacing: 2
            boundsBehavior: Flickable.StopAtBounds
            keyNavigationEnabled: true
            activeFocusOnTab: true
            model: searching ? hits : window.pages.filter(p => p.above === "")
            Keys.onReturnPressed: if (currentIndex >= 0) window.open(model[currentIndex].id)
            delegate: T.ItemDelegate {
                id: item
                required property var modelData
                required property int index
                readonly property bool here: !list.searching && (window.page === modelData.id || window.info(window.page).above === modelData.id)
                width: list.width - 6
                height: list.searching ? 52 : 44
                hoverEnabled: true
                Accessible.name: modelData.title
                onClicked: window.open(modelData.id)
                background: Rectangle {
                    radius: 11
                    color: item.here ? Theme.accentSoft : item.hovered ? Theme.hover : "transparent"
                    border.width: list.activeFocus && list.currentIndex === item.index ? 2 : 0
                    border.color: Theme.accent
                    Rectangle { visible: item.here; x: 0; width: 3; height: 18; radius: 2; color: Theme.accent; anchors.verticalCenter: parent.verticalCenter }
                }
                contentItem: Item {
                    Tile { id: tile; x: 12; size: 28; name: item.modelData.icon; tint: item.modelData.color; anchors.verticalCenter: parent.verticalCenter }
                    Column {
                        visible: !window.narrow
                        x: 52
                        width: parent.width - 60
                        anchors.verticalCenter: parent.verticalCenter
                        Label { width: parent.width; text: item.modelData.title; elide: Text.ElideRight; wrapMode: Text.NoWrap; font.weight: item.here ? Font.DemiBold : Font.Normal }
                        Label { width: parent.width; visible: text !== ""; text: item.modelData.way ?? ""; muted: true; font.pixelSize: 11; elide: Text.ElideRight; wrapMode: Text.NoWrap }
                    }
                }
            }
            Label {
                visible: list.searching && list.count === 0
                x: 16
                y: 10
                width: parent.width - 32
                text: qsTr("Nothing found. Try another word.")
                muted: true
            }
        }
    }

    Rectangle {
        anchors.left: sidebar.right
        anchors.right: parent.right
        height: parent.height
        color: Theme.side
        topLeftRadius: 16
        Rectangle { anchors.fill: parent; topLeftRadius: 16; color: "transparent"; border.width: 1; border.color: Theme.line; opacity: 0.7 }
        Loader {
            id: loader
            anchors.fill: parent
            property int side: 1
            function arrive(direction) {
                side = direction
                setSource("pages/" + window.page + ".qml")
                come.restart()
                if (item) item.forceActiveFocus()
            }
            Connections { target: loader.item; ignoreUnknownSignals: true; function onBack() { window.back() } }
            transform: Translate { id: shift }
            ParallelAnimation {
                id: come
                NumberAnimation { target: loader; property: "opacity"; from: 0; to: 1; duration: 150 }
                NumberAnimation { target: shift; property: "x"; from: 22 * loader.side; to: 0; duration: 190; easing.type: Easing.OutCubic }
            }
        }
    }

    Toast { id: toast }
    Connections { target: System; function onToast(text) { toast.show(text) } }
    Component.onCompleted: { Account.refresh(); if (loader.source.toString() === "") loader.arrive(1) }
}
