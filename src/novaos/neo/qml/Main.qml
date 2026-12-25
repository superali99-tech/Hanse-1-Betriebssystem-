// Neo AI: conversations at the left, in the middle the one that is open - or the start page.
import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import QtQuick.Window
import Nova

Window {
    id: window
    width: 1120
    height: 780
    minimumWidth: 480
    minimumHeight: 460
    visible: true
    color: Theme.paper
    title: "Neo AI"

    property string page: "talk"
    readonly property bool narrow: width < 860
    property bool sideOpen: false
    readonly property bool empty: Talk.here === ""
    function showTalk() { page = "talk"; sideOpen = false; ask.take() }
    function showModels() { page = "models"; sideOpen = false }

    onClosing: close => close.accepted = System.mayClose()
    Shortcut { sequences: [StandardKey.Quit, "Ctrl+W"]; onActivated: window.close() }
    Shortcut { sequences: [StandardKey.New]; onActivated: { Talk.fresh(); window.showTalk() } }
    Connections { target: Talk; function onNeedsModel() { need.open() } }

    // ------------------------------------------------------ the conversation
    Item {
        id: main
        anchors { left: side.docked ? side.right : parent.left; right: parent.right; top: parent.top; bottom: parent.bottom }
        visible: window.page === "talk"
        readonly property int inner: Math.min(820, width - 40)

        Round { visible: window.narrow; x: 12; y: 12; z: 3; glyph: "application-menu-symbolic"; tip: qsTr("Conversations"); onClicked: window.sideOpen = true }

        Flickable {
            id: scroll
            anchors { left: parent.left; right: parent.right; top: parent.top; bottom: ask.top; bottomMargin: 10 }
            visible: !window.empty
            contentWidth: width
            contentHeight: said.implicitHeight + 60
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            property bool follow: true
            function toEnd() { contentY = Math.max(0, contentHeight - height) }
            onContentHeightChanged: if (follow) toEnd()
            onHeightChanged: if (follow) toEnd()
            onMovementStarted: follow = false
            onMovementEnded: follow = contentY > contentHeight - height - 60
            Connections { target: Talk; function onCame() { scroll.follow = true; Qt.callLater(scroll.toEnd) } }
            Column {
                id: said
                x: Math.round((scroll.width - width) / 2)
                y: window.narrow ? 54 : 30
                width: main.inner
                spacing: 24
                Repeater { id: lines; model: Talk.said; delegate: Line { width: said.width; last: index === lines.count - 1 } }
            }
            T.ScrollBar.vertical: T.ScrollBar { id: bar; width: 12; padding: 3; visible: scroll.contentHeight > scroll.height + 1; contentItem: Rectangle { radius: 3; color: Theme.text; opacity: bar.pressed ? 0.45 : bar.hovered ? 0.32 : 0.18 } onPressedChanged: scroll.follow = !pressed && scroll.contentY > scroll.contentHeight - scroll.height - 60 }
        }
        Round {
            visible: scroll.visible && !scroll.follow && scroll.contentHeight > scroll.height + 80
            z: 3
            anchors { bottom: ask.top; bottomMargin: 18; horizontalCenter: ask.horizontalCenter }
            glyph: "go-down-symbolic"
            tip: qsTr("To the end")
            background: Rectangle { radius: 18; color: Theme.card; border.width: 1; border.color: Theme.line }
            onClicked: { scroll.follow = true; scroll.toEnd() }
        }

        // the start page
        ColumnLayout {
            id: start
            visible: window.empty
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.max(30, ask.y - implicitHeight - 34)
            width: main.inner
            spacing: 6
            Star { aura: true; size: main.height < 600 ? 64 : 92; Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: 18 }
            Label { text: Talk.greeting; font.pixelSize: window.narrow ? 28 : 36; font.weight: Font.Bold; font.letterSpacing: -0.6; Layout.alignment: Qt.AlignHCenter }
            Label { text: qsTr("I am Neo. I think right here on your PC."); muted: true; font.pixelSize: 16; Layout.alignment: Qt.AlignHCenter }
        }
        Ask {
            id: ask
            width: main.inner
            x: Math.round((parent.width - width) / 2)
            y: window.empty ? Math.round(Math.min(parent.height * 0.52, parent.height - height - tips.height - 44)) : parent.height - height - 38
            Behavior on y { enabled: !window.empty && window.visible; NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
            onModels: window.showModels()
            Component.onCompleted: take()
        }
        Label {
            visible: !window.empty
            anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 12 }
            text: qsTr("Neo can be wrong. Check what matters.")
            muted: true
            font.pixelSize: 12
        }

        // ideas, and as long as there is no model: how to get one
        ColumnLayout {
            id: tips
            visible: window.empty
            x: ask.x
            width: ask.width
            anchors { top: ask.bottom; topMargin: 20 }
            spacing: 12
            Rectangle {
                id: get
                readonly property var best: Models.data.models.find(m => m.advised) ?? ({})
                visible: Talk.model === ""
                Layout.fillWidth: true
                implicitHeight: getRow.implicitHeight + 30
                radius: 18
                color: Theme.accentSoft
                ColumnLayout {
                    id: getRow
                    x: 18; y: 15
                    width: parent.width - 36
                    spacing: 10
                    RowLayout {
                        spacing: 14
                        ColumnLayout {
                            spacing: 2
                            Layout.fillWidth: true
                            Label { text: Models.job.id ? qsTr("Neo is getting its head") : qsTr("Neo still needs a model to think with"); font.weight: Font.Bold; font.pixelSize: 15; Layout.fillWidth: true }
                            Label { text: Models.job.id ? (Models.job.text ?? "") : qsTr("%1 is loaded once (%2) and then works without internet. Orders like “open Firefox” work already.").arg(get.best.name).arg(get.best.size); muted: true; font.pixelSize: 13; Layout.fillWidth: true }
                        }
                        Push { visible: !Models.job.id; main: true; glyph: "download-symbolic"; text: (get.best.half ?? 0) > 0 ? qsTr("Go on (%1 %)").arg(get.best.half) : qsTr("Fetch"); onClicked: Models.load(get.best.id) }
                        Push { visible: !Models.job.id && !window.narrow; text: qsTr("Others"); onClicked: window.showModels() }
                        Push { visible: !!Models.job.id; text: qsTr("Pause"); onClicked: Models.pause() }
                    }
                    Meter { visible: !!Models.job.id; Layout.fillWidth: true; value: (Models.job.percent ?? 0) / 100 }
                }
            }
            Flow {
                Layout.fillWidth: true
                spacing: 8
                Repeater {
                    model: [{ icon: "help-hint-symbolic", text: qsTr("What can you do?"), go: true },
                            { icon: "alarm-symbolic", text: qsTr("Set a timer for 10 minutes"), go: true },
                            { icon: "document-edit-symbolic", text: qsTr("Write an invitation to my birthday"), go: false },
                            { icon: "weather-clear-symbolic", text: qsTr("How does a rainbow come about?"), go: true }]
                    T.AbstractButton {
                        id: tip
                        required property var modelData
                        implicitWidth: tipRow.implicitWidth + 28; implicitHeight: 38
                        hoverEnabled: true
                        Accessible.name: modelData.text
                        onClicked: modelData.go ? Talk.ask(modelData.text) : ask.put(modelData.text + " ")
                        HoverHandler { cursorShape: Qt.PointingHandCursor }
                        background: Rectangle { radius: 19; color: tip.hovered ? Theme.hover : Theme.card; border.width: 1; border.color: tip.visualFocus ? Theme.accent : Theme.line }
                        contentItem: Item { Row { id: tipRow; anchors.centerIn: parent; spacing: 8
                            Glyph { name: tip.modelData.icon; size: 16; color: Theme.accentText; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: tip.modelData.text; color: Theme.text; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter } } }
                    }
                }
            }
        }
    }

    ModelPage {
        anchors.fill: main
        visible: window.page === "models"
        onVisibleChanged: if (visible) Models.refresh()
        onBack: window.showTalk()
    }

    Rectangle { visible: window.narrow && window.sideOpen; anchors.fill: parent; z: 4; color: Qt.rgba(0, 0, 0, 0.4); TapHandler { onTapped: window.sideOpen = false } }
    Side {
        id: side
        readonly property bool docked: !window.narrow
        z: 5
        width: 272
        height: parent.height
        x: docked || window.sideOpen ? 0 : -width
        Behavior on x { enabled: window.narrow; NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
        page: window.page === "models" ? "models" : "talk"
        onFresh: { Talk.fresh(); window.showTalk() }
        onChosen: id => { Talk.open(id); window.showTalk() }
        onModels: window.showModels()
    }

    Sheet {
        id: need
        readonly property var best: Models.data.models.find(m => m.advised) ?? ({})
        title: qsTr("One more step")
        text: qsTr("To answer questions Neo needs a model. %1 fits this PC: %2, loaded once. Your question is asked as soon as it is there.").arg(best.name).arg(best.size)
        icon: "nova-neo-symbolic"
        tint: "#6d5dfc"
        buttons: [Push { text: qsTr("Others"); onClicked: { need.close(); window.showModels() } },
                  Push { text: qsTr("Fetch"); main: true; glyph: "download-symbolic"; onClicked: { need.close(); Models.load(need.best.id) } }]
    }
    Toast { id: toast }
    Connections { target: System; function onToast(text) { toast.show(text) } }
    Component.onCompleted: Models.refresh()
}
