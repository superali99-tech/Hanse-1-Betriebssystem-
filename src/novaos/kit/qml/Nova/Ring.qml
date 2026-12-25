// A ring that fills, 0..1; with "turning" it goes round while nobody knows how long it takes.
import QtQuick
import QtQuick.Shapes

Item {
    id: root
    property real value: 0
    property bool turning: false
    property real thick: Math.max(4, width * 0.07)
    property color color: Theme.accent
    property color track: Theme.field
    default property alias content: middle.data
    implicitWidth: 120
    implicitHeight: 120
    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: root.track
            strokeWidth: root.thick
            fillColor: "transparent"
            PathAngleArc { centerX: root.width / 2; centerY: root.height / 2; radiusX: (root.width - root.thick) / 2; radiusY: radiusX; startAngle: 0; sweepAngle: 360 }
        }
    }
    Shape {
        id: arc
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        visible: root.turning || root.value > 0.004
        ShapePath {
            strokeColor: root.color
            strokeWidth: root.thick
            capStyle: ShapePath.RoundCap
            fillColor: "transparent"
            PathAngleArc {
                centerX: root.width / 2
                centerY: root.height / 2
                radiusX: (root.width - root.thick) / 2
                radiusY: radiusX
                startAngle: -90
                sweepAngle: root.turning ? 80 : 360 * Math.max(0, Math.min(1, root.value))
                Behavior on sweepAngle { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
            }
        }
        RotationAnimator on rotation { running: root.turning && root.visible; from: 0; to: 360; duration: 1000; loops: Animation.Infinite }
        rotation: 0
    }
    onTurningChanged: if (!turning) arc.rotation = 0
    Item { id: middle; anchors.fill: parent; anchors.margins: root.thick * 1.6 }
}
