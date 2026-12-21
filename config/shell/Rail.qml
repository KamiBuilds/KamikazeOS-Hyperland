import QtQuick
import Quickshell.Hyprland
import "."
Rectangle {
    id:rail
    property string clock
    property bool opened
    property int battery:-1
    property var desktop:({})
    readonly property var audio:(desktop.audio || []).find(a=>a.default) || (desktop.audio || [])[0]
    signal menu()
    signal launch()
    signal switchTo(int number)
    color:Qt.rgba(Theme.bg.r,Theme.bg.g,Theme.bg.b,0.91)
    FontLoader { id:icons; source:Theme.iconFontUrl }
    component Icon: Text {
        font.family:icons.name
        font.pixelSize:17
        color:Theme.fg
        anchors.verticalCenter:parent.verticalCenter
    }
    Row {
        id:left
        x:8; height:parent.height
        Item {
            width:42;height:rail.height
            Icon { anchors.horizontalCenter:parent.horizontalCenter; text:"\uf00a"; color:launchHit.containsMouse?Theme.fg:Theme.accent }
            MouseArea { id:launchHit;anchors.fill:parent;hoverEnabled:true;onClicked:rail.launch() }
        }
        Repeater {
            model:5
            Item {
                required property int index
                property bool chosen:Hyprland.focusedWorkspace?.id===index+1
                width:rail.width<560?25:34;height:rail.height
                Rectangle {
                    anchors.horizontalCenter:parent.horizontalCenter;anchors.bottom:parent.bottom
                    width:parent.chosen?20:hit.containsMouse?8:0;height:2;radius:1;color:Theme.accent
                    Behavior on width { NumberAnimation { duration:170;easing.type:Easing.OutCubic } }
                }
                Text { anchors.centerIn:parent;text:parent.index+1;font.pixelSize:13;font.bold:parent.chosen;color:parent.chosen?Theme.accent:hit.containsMouse?Theme.fg:Theme.muted }
                MouseArea { id:hit;anchors.fill:parent;hoverEnabled:true;onClicked:rail.switchTo(parent.index+1) }
            }
        }
    }
    Text {
        x:left.x+left.width+24;anchors.verticalCenter:parent.verticalCenter
        width:Math.max(0,rail.width/2-x-120);elide:Text.ElideRight
        visible:width>120 && !!rail.desktop.media?.playing
        text:"♫    "+(rail.desktop.media?.title || "");font.pixelSize:12;color:Theme.muted
        textFormat:Text.PlainText
    }
    Text { anchors.centerIn:parent;text:rail.clock;visible:rail.width>=670;font.pixelSize:13;color:Theme.fg }
    Rectangle {
        anchors.right:parent.right;height:parent.height;width:status.width+34
        color:trigger.containsMouse || rail.opened?Theme.surface:"transparent"
        Row {
            id:status;anchors.centerIn:parent;spacing:14;height:parent.height
            Icon { visible:rail.width>420 && !!rail.desktop.network?.wifi; text:"\uf1eb";color:rail.desktop.network?.ssid?Theme.fg:Theme.muted }
            Icon { visible:rail.width>420 && !!rail.audio; text:rail.audio?.muted?"\uf026":"\uf028" }
            Text { anchors.verticalCenter:parent.verticalCenter;visible:rail.battery>=0 && rail.width>300;text:rail.battery+"%";font.pixelSize:13;color:rail.battery<20?Theme.accent:Theme.fg }
            Icon { text:"\uf078";color:Theme.accent;rotation:rail.opened?180:0;Behavior on rotation { NumberAnimation { duration:180 } } }
        }
        MouseArea {id:trigger;anchors.fill:parent;hoverEnabled:true;onClicked:rail.menu()}
    }
}
