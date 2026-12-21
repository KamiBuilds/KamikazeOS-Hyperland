import QtQuick
import QtQuick.Layouts
import "."
ColumnLayout {
    id: m
    property string name: ""
    property string detail: ""
    property real value: 0
    property color accent: Theme.accent
    spacing: 6
    RowLayout {
        Layout.fillWidth: true
        Text { text: m.name; color: Theme.fg; font.pixelSize: 14; font.weight: Font.DemiBold }
        Item { Layout.fillWidth: true }
        Text { text: m.detail; color: Theme.muted; font.pixelSize: 12 }
        Text { text: Math.round(m.value) + "%"; color: m.accent; font.pixelSize: 13; font.weight: Font.Bold }
    }
    Rectangle {
        Layout.fillWidth: true; height: 7; radius: 4; color: Theme.border
        Rectangle {
            height: parent.height; width: parent.width * Math.max(0, Math.min(m.value,100))/100
            radius: 4; color: m.accent
            Behavior on width { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        }
    }
}
