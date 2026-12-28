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
        Text { text: m.name === "CPU" ? (m.value > 0 && m.value < 0.1 ? "<0.1%" : m.value.toFixed(1) + "%") : Math.round(m.value) + "%"; color: m.accent; font.pixelSize: 13; font.weight: Font.Bold }
    }
    Rectangle {
        Layout.fillWidth: true; height: 7; radius: 4; color: Theme.border
        Rectangle {
            height: parent.height; width: m.value > 0 ? Math.max(1, parent.width * Math.min(m.value,100)/100) : 0
            radius: 4; color: m.accent
            Behavior on width { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        }
    }
}
