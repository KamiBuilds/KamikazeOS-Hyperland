import QtQuick
import "."
Rectangle {
    id:tape
    property bool playing:false
    property string title:""
    implicitHeight:132;radius:16;color:Theme.surface;border.color:Theme.border
    Rectangle {
        x:16;y:12;width:parent.width-32;height:38;radius:7;color:Theme.accent
        Text { anchors.centerIn:parent;width:parent.width-24;elide:Text.ElideRight;textFormat:Text.PlainText;text:"A   /   "+tape.title;font.bold:true;font.italic:true;color:Theme.onAccent }
    }
    Rectangle {
        anchors.horizontalCenter:parent.horizontalCenter;y:61;width:215;height:54;radius:27;color:Theme.bg
        Rectangle { anchors.centerIn:parent;width:120;height:4;color:Theme.border }
        Repeater {
            model:2
            Rectangle {
                required property int index
                x:index===0?7:166;y:6;width:42;height:42;radius:21;color:Theme.panel;border.width:3;border.color:Theme.muted
                Text { anchors.centerIn:parent;text:"✳";font.pixelSize:28;color:Theme.accent }
                RotationAnimation on rotation { from:0;to:360;duration:2400;loops:Animation.Infinite;running:tape.playing&&tape.visible }
            }
        }
    }
}
