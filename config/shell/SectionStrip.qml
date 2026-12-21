import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import "."
ColumnLayout {
    id:nav
    property bool keyboardMode:false
    required property int current
    readonly property var order:[5,6,1,7,8,0,2,4,3]
    signal pick(int page)
    signal closeRequested()
    readonly property var names:["System","Wi-Fi & network","Homelab","Quick actions","Proxmox","Music","Audio outputs","Bluetooth","Weather"]
    readonly property var glyphs:[0xf108,0xf1eb,0xf0ac,0xf013,0xf233,0xf001,0xf028,0xf293,0xf0c2]
    FontLoader { id:icons; source:Theme.iconFontUrl }
    spacing:12
    RowLayout {
        Layout.fillWidth:true; spacing:2
        Repeater {
            model:nav.order
            Rectangle {
                id:tile
                required property int modelData
                property bool active:nav.current===modelData
                Layout.fillWidth:true; Layout.preferredWidth:42; implicitHeight:42; radius:21
                color:active?Theme.surface:touch.containsMouse?Theme.border:"transparent"
                scale:touch.pressed?0.86:touch.containsMouse?1.06:1
                Behavior on scale { NumberAnimation { duration:120 } }
                Behavior on color { ColorAnimation { duration:160 } }
                Text {
                    anchors.centerIn:parent; font.family:icons.name; font.pixelSize:30
                    text:String.fromCharCode(nav.glyphs[tile.modelData])
                    color:tile.active?Theme.accent:Theme.fg
                }
                MouseArea {
                    id:touch; anchors.fill:parent; hoverEnabled:true
                    cursorShape:Qt.PointingHandCursor
                    onClicked:nav.pick(tile.modelData)
                }
                ToolTip.visible:touch.containsMouse
                ToolTip.delay:320
                ToolTip.text:nav.names[modelData]
                Accessible.name:nav.names[modelData]
                Accessible.role:Accessible.Button
                Accessible.onPressAction:nav.pick(modelData)
            }
        }
    }
    Rectangle { Layout.fillWidth:true; implicitHeight:1; color:Theme.border }
    RowLayout {
        Layout.fillWidth:true
        Text { text:nav.names[nav.current].toUpperCase(); font.pixelSize:13; font.bold:true; font.letterSpacing:2; color:Theme.accent; Layout.fillWidth:true }
        Text { visible:nav.keyboardMode; text:"Esc · Return to app"; color:Theme.muted; font.pixelSize:11 }
        Pill { label:"×"; onClicked:nav.closeRequested() }
    }
}
