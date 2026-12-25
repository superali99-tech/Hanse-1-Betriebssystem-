// A line for text; "secret": a password with an eye to look at it.
import QtQuick
import QtQuick.Templates as T

T.TextField {
    id: root
    property string glyph
    property bool secret: false
    property bool shown: false
    property bool clearable: false
    implicitWidth: 240
    implicitHeight: 38
    leftPadding: glyph !== "" ? 38 : 14
    rightPadding: secret || clearable ? 38 : 14
    color: Theme.text
    selectionColor: Theme.accent
    selectedTextColor: Theme.onAccent
    placeholderTextColor: Theme.muted
    verticalAlignment: TextInput.AlignVCenter
    echoMode: secret && !shown ? TextInput.Password : TextInput.Normal
    inputMethodHints: secret ? Qt.ImhSensitiveData | Qt.ImhNoPredictiveText : Qt.ImhNone
    selectByMouse: true
    Accessible.name: placeholderText
    background: Rectangle {
        radius: 10
        color: Theme.field
        border.width: root.activeFocus ? 2 : 1
        border.color: root.activeFocus ? Theme.accent : Theme.line
        opacity: root.enabled ? 1 : 0.5
    }
    Text {
        anchors.fill: parent
        anchors.leftMargin: root.leftPadding
        anchors.rightMargin: root.rightPadding
        visible: root.length === 0 && root.preeditText === ""
        text: root.placeholderText
        font: root.font
        color: Theme.muted
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    Glyph { visible: root.glyph !== ""; x: 13; anchors.verticalCenter: parent.verticalCenter; name: root.glyph; size: 16; color: Theme.muted }
    Round {
        visible: root.secret || (root.clearable && root.length > 0)
        size: 30
        anchors.right: parent.right
        anchors.rightMargin: 4
        anchors.verticalCenter: parent.verticalCenter
        glyph: root.secret ? (root.shown ? "password-show-off" : "password-show-on") : "edit-clear-symbolic"
        tip: root.secret ? (root.shown ? qsTr("Hide") : qsTr("Show")) : qsTr("Clear")
        focusPolicy: Qt.NoFocus
        onClicked: if (root.secret) root.shown = !root.shown; else root.clear()
    }
}
