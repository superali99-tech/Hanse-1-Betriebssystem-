// The button in the taskbar: network, sound and battery in one rounded pill.
// Click: open. Mouse wheel: volume. Middle button: sound on/off.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

MouseArea {
    id: pill

    required property var cc
    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property int side: Kirigami.Units.largeSpacing + 2
    readonly property int iconSize: Math.round(Math.max(16, Math.min(22, (vertical ? width : height) * 0.5)))
    property bool wasExpanded: false
    property int wheelRest: 0

    Layout.minimumWidth: vertical ? 0 : icons.implicitWidth + 2 * side
    Layout.maximumWidth: vertical ? Infinity : Layout.minimumWidth
    Layout.minimumHeight: vertical ? icons.implicitHeight + 2 * side : 0
    Layout.maximumHeight: vertical ? Layout.minimumHeight : Infinity

    hoverEnabled: true
    acceptedButtons: Qt.LeftButton | Qt.MiddleButton
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: cc.toolTipMainText
    Accessible.description: cc.toolTipSubText
    Accessible.onPressAction: cc.expanded = !cc.expanded

    onPressed: wasExpanded = cc.expanded
    onClicked: mouse => {
        if (mouse.button === Qt.MiddleButton) {
            if (cc.audio) {
                cc.audio.toggleMute();
            }
        } else {
            cc.expanded = !wasExpanded;
        }
    }
    onWheel: wheel => {
        wheelRest += (wheel.inverted ? -1 : 1) * (wheel.angleDelta.y || -wheel.angleDelta.x);
        const steps = Math.trunc(wheelRest / 120);
        wheelRest -= steps * 120;
        if (steps !== 0 && cc.audio) {
            cc.audio.change(steps * 5);
        }
    }
    Keys.onPressed: event => {
        if ([Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Select].includes(event.key)) {
            cc.expanded = !cc.expanded;
            event.accepted = true;
        }
    }

    // Plasma draws a line above the open item; here the pill itself gets darker
    readonly property var openLine: parent?.parent?.expandedFeedback ?? null
    Binding {
        target: pill.openLine
        property: "imagePath"
        value: ""
        when: pill.openLine !== null
    }

    Rectangle {
        anchors.centerIn: parent
        width: pill.vertical ? Math.min(parent.width, icons.implicitWidth + 2 * pill.side) : parent.width
        height: pill.vertical ? parent.height : Math.min(parent.height, icons.implicitHeight + 2 * pill.side)
        radius: Math.min(width, height) / 2
        color: Kirigami.Theme.textColor
        opacity: pill.cc.expanded ? 0.17 : pill.containsMouse || pill.activeFocus ? 0.12 : 0.06
        Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }

    GridLayout {
        id: icons
        anchors.centerIn: parent
        flow: pill.vertical ? GridLayout.TopToBottom : GridLayout.LeftToRight
        rows: pill.vertical ? -1 : 1
        columns: pill.vertical ? 1 : -1
        rowSpacing: Kirigami.Units.largeSpacing
        columnSpacing: Kirigami.Units.largeSpacing

        PillIcon { source: pill.cc.net ? pill.cc.net.iconName : ""; visible: pill.cc.net !== null }
        PillIcon { source: pill.cc.audio ? pill.cc.audio.iconName : ""; visible: pill.cc.audio !== null }
        PillIcon { source: pill.cc.battery ? pill.cc.battery.iconName : ""; visible: pill.cc.battery !== null && pill.cc.battery.available }
        // nothing of this on the computer: still something to click on
        PillIcon { source: "configure-symbolic"; visible: pill.cc.net === null && pill.cc.audio === null }
    }

    component PillIcon: Kirigami.Icon {
        implicitWidth: pill.iconSize
        implicitHeight: pill.iconSize
        isMask: true
        color: Kirigami.Theme.textColor
    }
}
