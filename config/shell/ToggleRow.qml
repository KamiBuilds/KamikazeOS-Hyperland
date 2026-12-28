import QtQuick
import QtQuick.Layouts
import "."
Rectangle {
    id:r
    property string title
    property string detail
    property bool checked
    property bool available:true
    signal toggle()
    property bool separateSwitch:false
    signal details()
    implicitHeight:70; radius:28; color:hover.containsMouse?Theme.border:Theme.surface
    opacity:available?1:0.55
    Behavior on color { ColorAnimation { duration:180 } }
    Column {
        anchors.left:parent.left; anchors.leftMargin:20; anchors.verticalCenter:parent.verticalCenter
        width:parent.width-100; spacing:4
        Text { text:r.title; width:parent.width; elide:Text.ElideRight; textFormat:Text.PlainText; color:Theme.fg; font.bold:true; font.pixelSize:15 }
        Text { width:parent.width; text:r.detail; textFormat:Text.PlainText; elide:Text.ElideRight; color:Theme.muted; font.pixelSize:12 }
    }
    Rectangle {
        anchors.right:parent.right; anchors.rightMargin:18; anchors.verticalCenter:parent.verticalCenter
        width:48; height:26; radius:13; color:r.checked?Theme.accent:Theme.bg
        Behavior on color { ColorAnimation { duration:160 } }
        Rectangle {
            x:r.checked?25:3; y:3; width:20; height:20; radius:10; color:r.checked?Theme.onAccent:Theme.muted
            Behavior on x { NumberAnimation { duration:200; easing.type:Easing.OutCubic } }
        }
    }
    MouseArea { property bool keyChoice:true;  id:hover; anchors.fill:parent; enabled:r.available; hoverEnabled:true; cursorShape:Qt.PointingHandCursor; onClicked:mouse=>{ if(r.separateSwitch && mouse && mouse.x < r.width-84)r.details(); else r.toggle() } }
}
