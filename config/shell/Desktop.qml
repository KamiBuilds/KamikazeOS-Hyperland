import QtQuick
import QtQuick.Controls
import QtCore
import Quickshell
import Quickshell.Wayland
import "."
PanelWindow {
    id:desk
    property bool editing:false
    screen:Quickshell.screens[0]
    anchors { top:true; bottom:true; left:true; right:true }
    exclusiveZone:0
    color:"transparent"
    WlrLayershell.namespace:"kami-desktop"
    WlrLayershell.layer:editing?WlrLayer.Overlay:WlrLayer.Bottom
    WlrLayershell.keyboardFocus:editing?WlrKeyboardFocus.Exclusive:WlrKeyboardFocus.None
    mask:Region { item:desk.editing?canvas:empty }
    Settings {
        id:prefs
        location:"file://"+Theme.base+"/desktop.ini"
        property real cx:0.72
        property real cy:0.34
        property real nx:0.12
        property real ny:0.56
        property string note:"Kami, what are we building today?"
        property bool showClock:true
        property bool showNote:true
    }
    Item { id:empty; width:0; height:0 }
    Rectangle {
        id:canvas; anchors.fill:parent; color:desk.editing?"#55000000":"transparent"
        focus:desk.editing
        Keys.onEscapePressed:desk.editing=false
        property date now:new Date()
        Timer { interval:10000; repeat:true; running:true; onTriggered:canvas.now=new Date() }
        Rectangle {
            id:clockBox; visible:prefs.showClock
            width:310; height:184; radius:26; color:Theme.glass; border.color:Theme.border
            x:prefs.cx*Math.max(0,canvas.width-width); y:prefs.cy*Math.max(0,canvas.height-height-80)
            Column {
                anchors.centerIn:parent
                Text { text:Qt.formatDate(canvas.now,"dddd").toUpperCase(); font.letterSpacing:4; color:Theme.accent }
                Text { text:Qt.formatTime(canvas.now,"HH:mm"); color:Theme.fg; font.pixelSize:84; font.weight:Font.Light }
                Text { text:Qt.formatDate(canvas.now,"d MMMM yyyy"); color:Theme.muted; font.pixelSize:15 }
            }
            MouseArea {
                anchors.fill:parent; enabled:desk.editing; drag.target:clockBox
                drag.minimumX:0; drag.maximumX:canvas.width-clockBox.width; drag.minimumY:0; drag.maximumY:canvas.height-clockBox.height-80
                onReleased:{prefs.cx=clockBox.x/Math.max(1,drag.maximumX);prefs.cy=clockBox.y/Math.max(1,drag.maximumY)}
            }
        }
        Rectangle {
            id:noteBox; visible:prefs.showNote
            width:320; height:176; radius:20; color:Theme.glass; border.color:Theme.border
            x:prefs.nx*Math.max(0,canvas.width-width); y:prefs.ny*Math.max(0,canvas.height-height-80)
            Text { x:18;y:14;text:desk.editing?"⠿  DRAG HERE":"NOTE";font.letterSpacing:2;color:Theme.accent }
            MouseArea {
                width:parent.width;height:42; enabled:desk.editing;drag.target:noteBox
                drag.minimumX:0;drag.maximumX:canvas.width-noteBox.width;drag.minimumY:0;drag.maximumY:canvas.height-noteBox.height-80
                onReleased:{prefs.nx=noteBox.x/Math.max(1,drag.maximumX);prefs.ny=noteBox.y/Math.max(1,drag.maximumY)}
            }
            ScrollView {
                x:14;y:43;width:292;height:120;clip:true
                TextArea { text:prefs.note; onTextChanged:if(desk.editing)prefs.note=text; readOnly:!desk.editing; wrapMode:TextEdit.Wrap; font.pixelSize:19;color:Theme.fg;background:null;Keys.onEscapePressed:desk.editing=false }
            }
        }
        Rectangle {
            visible:desk.editing; anchors.horizontalCenter:parent.horizontalCenter;anchors.bottom:parent.bottom;anchors.bottomMargin:12
            width:tools.implicitWidth+30;height:58;radius:24;color:Theme.panel
            Row {
                id:tools;anchors.centerIn:parent;spacing:9
                Pill { label:"Clock";selected:prefs.showClock;onClicked:prefs.showClock=!prefs.showClock }
                Pill { label:"Message";selected:prefs.showNote;onClicked:prefs.showNote=!prefs.showNote }
                Pill { label:"Done";selected:true;onClicked:{prefs.sync();desk.editing=false} }
            }
        }
    }
}
