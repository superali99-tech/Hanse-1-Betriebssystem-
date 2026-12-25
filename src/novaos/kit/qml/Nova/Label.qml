import QtQuick

Text {
    property bool muted: false
    property bool strong: false
    color: muted ? Theme.muted : Theme.text
    font.weight: strong ? Font.DemiBold : Font.Normal
    wrapMode: Text.WordWrap
    textFormat: Text.PlainText
    linkColor: Theme.accentText
}
