import QtQuick
import "."
Rectangle {
    id:p
    property string label:""
    property bool selected:false
    property bool compact:false
    property bool available:true
    signal clicked()
    implicitHeight:34
    implicitWidth:Math.max(compact ? (selected ? 38 : 28) : 34, txt.implicitWidth + (compact ? 14 : 24))
    radius:8
    color:selected ? Theme.accent : mouse.containsMouse ? Theme.border : Theme.surface
    opacity:available ? 1 : 0.5
    Behavior on implicitWidth { NumberAnimation { duration:200; easing.type:Easing.OutCubic } }
    Behavior on color { ColorAnimation { duration:180 } }
    Text { id:txt; anchors.centerIn:parent; text:p.label; font.pixelSize:13; font.weight:Font.DemiBold; color:p.selected ? Theme.onAccent : Theme.fg }
    MouseArea { property bool keyChoice:true;  id:mouse; anchors.fill:parent; enabled:p.available; hoverEnabled:true; cursorShape:Qt.PointingHandCursor; onClicked:p.clicked() }
}
