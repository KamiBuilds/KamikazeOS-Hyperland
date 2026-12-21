import QtQuick
import Quickshell.Hyprland
import "."
Item {
    id:rail
    property string clock
    property bool opened
    signal menu()
    signal launch()
    signal switchTo(int number)
    component Blade: Rectangle {
        radius:5
        color:Theme.glass
        border.color:Theme.border
        transform: Matrix4x4 { matrix:Qt.matrix4x4(1,-0.23,0,5, 0,1,0,0, 0,0,1,0, 0,0,0,1) }
    }
    Blade { x:13;y:6;width:286;height:40 }
    Row {
        x:16; anchors.verticalCenter:parent.verticalCenter;spacing:4
        Item {
            width:46;height:36
            Text { anchors.centerIn:parent;text:"K /";font.bold:true;font.italic:true;font.pixelSize:17;color:Theme.accent }
            MouseArea { anchors.fill:parent;onClicked:rail.launch() }
        }
        Repeater {
            model:5
            Item {
                required property int index
                property bool chosen:Hyprland.focusedWorkspace?.id===index+1
                width:42;height:36
                Blade { anchors.centerIn:parent;width:39;height:30;color:parent.chosen?Theme.accent:hit.containsMouse?Theme.surface:"transparent";border.width:0
                    Behavior on color { ColorAnimation { duration:170 } }
                }
                Text { anchors.centerIn:parent;text:"0"+(parent.index+1);font.pixelSize:13;font.bold:true;color:parent.chosen?Theme.onAccent:Theme.fg }
                MouseArea { id:hit;anchors.fill:parent;hoverEnabled:true;onClicked:rail.switchTo(parent.index+1) }
            }
        }
    }
    Rectangle { x:318;y:25;height:1;width:Math.max(0,rail.width/2-435);color:Theme.border }
    Blade { anchors.horizontalCenter:parent.horizontalCenter;y:6;height:40;width:206;visible:rail.width>=850 }
    Text { anchors.centerIn:parent;text:rail.clock;visible:rail.width>=850;font.pixelSize:14;font.letterSpacing:1;color:Theme.fg }
    Rectangle { x:rail.width/2+117;y:25;height:1;width:Math.max(0,rail.width/2-240);color:Theme.border }
    Item {
        x:rail.width-105;y:6;width:92;height:40
        Blade { anchors.fill:parent;color:rail.opened||trigger.containsMouse?Theme.accent:Theme.glass }
        Row {
            anchors.centerIn:parent;spacing:4
            Repeater { model:3;Rectangle {required property int index;width:3;height:9+index*4;y:9-index*2;color:rail.opened||trigger.containsMouse?Theme.onAccent:Theme.fg;rotation:13} }
            Text { text:"  ⌄";font.pixelSize:20;color:rail.opened||trigger.containsMouse?Theme.onAccent:Theme.fg;rotation:rail.opened?180:0;Behavior on rotation { NumberAnimation { duration:190 } } }
        }
        MouseArea {id:trigger;anchors.fill:parent;hoverEnabled:true;onClicked:rail.menu()}
    }
}
