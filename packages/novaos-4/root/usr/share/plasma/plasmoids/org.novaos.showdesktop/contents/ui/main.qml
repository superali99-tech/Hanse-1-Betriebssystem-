// The narrow strip in the corner: click = show the desktop, click again = all windows back.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kwindowsystem
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root

    readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property bool german: String(Qt.locale().uiLanguages[0] || Qt.locale().name).startsWith("de")

    function toggle() {
        KWindowSystem.showingDesktop = !KWindowSystem.showingDesktop;
    }

    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    Plasmoid.onActivated: toggle()
    preferredRepresentation: fullRepresentation
    toolTipMainText: german ? "Desktop anzeigen" : "Show the desktop"
    toolTipSubText: ""

    fullRepresentation: MouseArea {
        Layout.minimumWidth: root.vertical ? 0 : 12
        Layout.maximumWidth: root.vertical ? Infinity : 12
        Layout.minimumHeight: root.vertical ? 12 : 0
        Layout.maximumHeight: root.vertical ? 12 : Infinity
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: root.toolTipMainText
        Accessible.onPressAction: root.toggle()
        onClicked: root.toggle()
        Rectangle {
            anchors.centerIn: parent
            width: root.vertical ? parent.width * 0.5 : 2
            height: root.vertical ? 2 : parent.height * (parent.containsMouse ? 0.62 : 0.40)
            radius: 1
            color: Kirigami.Theme.textColor
            opacity: parent.containsMouse || KWindowSystem.showingDesktop ? 0.75 : 0.28
            Behavior on opacity { NumberAnimation { duration: 120 } }
            Behavior on height { NumberAnimation { duration: 120 } }
        }
    }
}
