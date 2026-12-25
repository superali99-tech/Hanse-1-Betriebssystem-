import QtQuick
import QtQuick.Layouts
import Nova

Page {
    title: qsTr("Mouse and touchpad")
    parentTitle: qsTr("Bluetooth and devices")
    Component.onCompleted: Pointer.refresh()

    Repeater {
        model: Pointer.data.devices.length
        Card {
            id: card
            readonly property var d: Pointer.data.devices[index] ?? ({ id: "", name: "", speed: 50 })
            title: (d.touchpad ? qsTr("Touchpad") : qsTr("Mouse")) + " – " + d.name
            Entry { title: qsTr("Speed"); Slide { at: card.d.speed; showValue: false; name: qsTr("Speed"); implicitWidth: 240; onMoved2: v => Pointer.set(card.d.id, "speed", v) } }
            Entry { visible: card.d.canNatural === true; title: qsTr("Natural scrolling"); hint: qsTr("The page follows the finger, as on a phone"); Toggle { on: card.d.natural === true; name: qsTr("Natural scrolling"); onSwitched: on => Pointer.set(card.d.id, "natural", on) } }
            Entry { visible: card.d.canTap === true; title: qsTr("Tap to click"); Toggle { on: card.d.tap === true; name: qsTr("Tap to click"); onSwitched: on => Pointer.set(card.d.id, "tap", on) } }
            Entry { visible: card.d.canLeft === true; title: qsTr("For left-handed people"); hint: qsTr("Swaps the two buttons"); Toggle { on: card.d.left === true; name: qsTr("For left-handed people"); onSwitched: on => Pointer.set(card.d.id, "left", on) } }
        }
    }
    Card {
        visible: Pointer.data.ready && Pointer.data.devices.length === 0
        Entry { icon: "input-mouse-symbolic"; title: qsTr("Speed and scrolling"); hint: qsTr("Opens the page of the desktop for your mouse"); link: true; onClicked: System.open("systemsettings", ["kcm_mouse"]) }
        Entry { icon: "input-touchpad-symbolic"; title: qsTr("Touchpad"); link: true; onClicked: System.open("systemsettings", ["kcm_touchpad"]) }
    }
    Card {
        title: qsTr("Pointer")
        Entry {
            title: qsTr("Size of the pointer")
            Segments { at: Pointer.data.size; choices: [{ value: 24, text: qsTr("Normal") }, { value: 36, text: qsTr("Large") }, { value: 48, text: qsTr("Very large") }]; onPicked: v => Pointer.setSize(v) }
        }
        Entry { title: qsTr("Pointer gets large when shaken"); hint: qsTr("Helps to find it on a large screen"); Toggle { on: Pointer.data.shake; name: qsTr("Pointer gets large when shaken"); onSwitched: on => Pointer.setShake(on) } }
    }
}
