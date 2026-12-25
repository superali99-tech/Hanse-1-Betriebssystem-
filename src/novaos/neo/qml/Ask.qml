// Where you write: text, files, thinking, the model, send or stop.
import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import QtQuick.Templates as T
import Nova

Rectangle {
    id: root
    property alias text: words.text
    readonly property bool busy: Talk.state !== ""
    readonly property bool tight: width < 520
    signal models()
    function take() { words.forceActiveFocus() }
    function put(text) { words.text = text; words.cursorPosition = text.length; take() }
    function send() {
        if (busy || words.text.trim() === "") return
        const text = words.text
        words.text = ""
        Talk.ask(text)
    }
    implicitHeight: column.implicitHeight + 20
    radius: 24
    color: drop.containsDrag ? Theme.accentSoft : Theme.card
    border.width: words.activeFocus || drop.containsDrag ? 2 : 1
    border.color: words.activeFocus || drop.containsDrag ? Theme.accent : Theme.line

    DropArea { id: drop; anchors.fill: parent; keys: ["text/uri-list"]; onDropped: event => { for (const url of event.urls) Talk.attach(url.toString()) } }
    FileDialog {
        id: files
        title: qsTr("Attach a file")
        fileMode: FileDialog.OpenFiles
        nameFilters: [qsTr("Texts and documents") + " (*.txt *.md *.pdf *.docx *.odt *.csv *.json *.xml *.html *.py *.js *.ts *.c *.cpp *.h *.java *.sh *.log *.yaml *.yml)", qsTr("All files") + " (*)"]
        onAccepted: { for (const url of selectedFiles) Talk.attach(url.toString()) }
    }
    ColumnLayout {
        id: column
        x: 12; y: 10
        width: parent.width - 24
        spacing: 6
        Flow {
            visible: Talk.files.length > 0
            Layout.fillWidth: true
            Layout.topMargin: 4
            spacing: 6
            Repeater {
                model: Talk.files
                Rectangle {
                    required property var modelData
                    required property int index
                    width: chip.implicitWidth + 16; height: 32; radius: 10; color: Theme.field
                    Row { id: chip; x: 11; anchors.verticalCenter: parent.verticalCenter; spacing: 7
                        Glyph { name: "text-x-generic-symbolic"; size: 15; color: Theme.muted; anchors.verticalCenter: parent.verticalCenter }
                        Label { text: modelData.name; font.pixelSize: 13; width: Math.min(implicitWidth, 220); elide: Text.ElideMiddle; wrapMode: Text.NoWrap; anchors.verticalCenter: parent.verticalCenter }
                        Round { size: 24; glyph: "window-close-symbolic"; tip: qsTr("Take away"); onClicked: Talk.detach(index) } }
                }
            }
        }
        Flickable {
            id: area
            Layout.fillWidth: true
            Layout.topMargin: 2
            implicitHeight: Math.min(190, words.implicitHeight)
            contentWidth: width
            contentHeight: words.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            function see(r) { if (contentY > r.y) contentY = r.y; else if (contentY + height < r.y + r.height) contentY = r.y + r.height - height }
            T.TextArea {
                id: words
                width: area.width
                leftPadding: 10; rightPadding: 10; topPadding: 10; bottomPadding: 10
                wrapMode: TextEdit.Wrap
                textFormat: TextEdit.PlainText
                color: Theme.text
                selectionColor: Theme.accent
                selectedTextColor: Theme.onAccent
                font.pixelSize: 16
                placeholderText: Talk.here === "" ? qsTr("Ask Neo or give an order …") : qsTr("Answer …")
                Accessible.name: placeholderText
                onCursorRectangleChanged: area.see(cursorRectangle)
                Text { x: 10; y: 10; visible: words.length === 0 && words.preeditText === ""; text: words.placeholderText; font: words.font; color: Theme.muted }
                Keys.onPressed: event => {
                    if ((event.key === Qt.Key_Return || event.key === Qt.Key_Enter) && !(event.modifiers & (Qt.ShiftModifier | Qt.ControlModifier))) {
                        event.accepted = true
                        root.send()
                    } else if (event.key === Qt.Key_Escape && root.busy) { event.accepted = true; Talk.stop() }
                }
            }
        }
        RowLayout {
            spacing: 6
            Round { size: 38; glyph: "mail-attachment-symbolic"; tip: qsTr("Attach a file"); onClicked: files.open() }
            T.AbstractButton {
                id: think
                visible: Talk.canThink
                implicitWidth: thinkRow.implicitWidth + 26; implicitHeight: 34
                hoverEnabled: true
                Accessible.name: qsTr("Think first")
                onClicked: Talk.setThink(!Talk.think)
                HoverHandler { cursorShape: Qt.PointingHandCursor }
                background: Rectangle { radius: 17; color: Talk.think ? Theme.accentSoft : think.hovered ? Theme.hover : "transparent"; border.width: 1; border.color: Talk.think ? Theme.accent : Theme.line }
                contentItem: Item { Row { id: thinkRow; anchors.centerIn: parent; spacing: 7
                    Glyph { name: "help-hint-symbolic"; size: 16; color: Talk.think ? Theme.accentText : Theme.text; anchors.verticalCenter: parent.verticalCenter }
                    Text { visible: !root.tight; text: qsTr("Think first"); color: Talk.think ? Theme.accentText : Theme.text; font.pixelSize: 13; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter } } }
            }
            Item { Layout.fillWidth: true }
            T.AbstractButton {
                id: model
                implicitWidth: modelRow.implicitWidth + 24; implicitHeight: 34
                hoverEnabled: true
                Accessible.name: qsTr("Choose the model")
                onClicked: root.models()
                HoverHandler { cursorShape: Qt.PointingHandCursor }
                background: Rectangle { radius: 17; color: model.hovered ? Theme.hover : "transparent" }
                contentItem: Item { Row { id: modelRow; anchors.centerIn: parent; spacing: 6
                    Text { text: Talk.modelName || qsTr("Choose a model"); color: Theme.muted; font.pixelSize: 13; font.weight: Font.Medium; anchors.verticalCenter: parent.verticalCenter }
                    Glyph { name: "go-down-symbolic"; size: 13; color: Theme.muted; anchors.verticalCenter: parent.verticalCenter } } }
            }
            T.AbstractButton {
                id: go
                implicitWidth: 40; implicitHeight: 40
                enabled: root.busy || words.text.trim() !== ""
                hoverEnabled: true
                Accessible.name: root.busy ? qsTr("Stop") : qsTr("Send")
                onClicked: root.busy ? Talk.stop() : root.send()
                HoverHandler { cursorShape: Qt.PointingHandCursor }
                background: Rectangle {
                    radius: 20
                    opacity: go.enabled ? 1 : 0.35
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: go.down ? "#2f9fe0" : "#38b6f5" } GradientStop { position: 1; color: go.down ? "#8d4ff0" : "#8b6bff" } }
                }
                contentItem: Item {
                    Rectangle { visible: root.busy; anchors.centerIn: parent; width: 13; height: 13; radius: 3; color: "#ffffff" }
                    Text { visible: !root.busy; anchors.centerIn: parent; anchors.verticalCenterOffset: -1; text: "↑"; color: "#ffffff"; font.pixelSize: 22; font.weight: Font.Bold }
                }
            }
        }
    }
}
