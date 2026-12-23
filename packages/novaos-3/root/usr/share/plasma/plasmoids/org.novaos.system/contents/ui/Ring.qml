// A ring with a percentage, a name and a detail. It turns orange when it is nearly full.
import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes
import org.kde.kirigami as Kirigami

Item {
    id: ring

    property string title
    property string detail
    property var value
    property color tint
    property real warnAt: 101
    readonly property bool known: value !== undefined && value !== null && !isNaN(Number(value))
    readonly property real percent: known ? Math.max(0, Math.min(100, Number(value))) : 0
    property real shown: percent
    property bool ready: false
    signal activated()

    Behavior on shown { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
    // In the first picture after signing in the ring would still be drawn small in the corner
    Timer { interval: 200; running: true; onTriggered: ring.ready = true }
    Layout.fillWidth: true
    Layout.fillHeight: true
    Layout.preferredWidth: 1   // all rings get the same width
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: title + ": " + Math.round(percent) + " %, " + detail
    Keys.onReturnPressed: activated()
    Keys.onSpacePressed: activated()

    Rectangle {
        anchors.fill: parent
        radius: 18
        color: Qt.alpha(Kirigami.Theme.textColor, mouse.pressed ? 0.12 : mouse.containsMouse ? 0.07 : 0)
        border.width: ring.activeFocus ? 2 : 0
        border.color: Kirigami.Theme.highlightColor
        Behavior on color { ColorAnimation { duration: 120 } }
    }

    Item {
        id: dial
        readonly property real size: Math.max(40, Math.min(parent.width - 16, parent.height - texts.height - 26))
        width: size
        height: size
        anchors.horizontalCenter: parent.horizontalCenter
        y: (parent.height - size - texts.height - 8) / 2

        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            opacity: ring.ready ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 250 } }
            ShapePath {
                strokeColor: Qt.alpha(Kirigami.Theme.textColor, 0.12)
                strokeWidth: dial.size * 0.09
                fillColor: "transparent"
                PathAngleArc { centerX: dial.size / 2; centerY: dial.size / 2; radiusX: dial.size * 0.455; radiusY: radiusX; startAngle: 0; sweepAngle: 360 }
            }
            ShapePath {
                strokeColor: ring.shown < 0.5 ? "transparent" : ring.percent >= ring.warnAt ? Kirigami.Theme.neutralTextColor : ring.tint
                strokeWidth: dial.size * 0.09
                fillColor: "transparent"
                capStyle: ShapePath.RoundCap
                PathAngleArc { centerX: dial.size / 2; centerY: dial.size / 2; radiusX: dial.size * 0.455; radiusY: radiusX; startAngle: -90; sweepAngle: 3.6 * ring.shown }
            }
        }
        Text {
            anchors.centerIn: parent
            text: ring.known ? Math.round(ring.percent) + " %" : "–"
            color: Kirigami.Theme.textColor
            font.family: Kirigami.Theme.defaultFont.family
            font.pixelSize: dial.size * 0.23
            font.weight: Font.DemiBold
        }
    }
    Column {
        id: texts
        anchors.top: dial.bottom
        anchors.topMargin: 8
        width: parent.width
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            text: ring.title
            color: Kirigami.Theme.textColor
            font.family: Kirigami.Theme.defaultFont.family
            font.pixelSize: 13
            font.weight: Font.DemiBold
        }
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            text: ring.detail
            color: Kirigami.Theme.textColor
            opacity: 0.7
            font.family: Kirigami.Theme.defaultFont.family
            font.pixelSize: 11
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: ring.activated()
    }
}
