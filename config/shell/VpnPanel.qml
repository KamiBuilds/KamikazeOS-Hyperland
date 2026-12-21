import QtQuick
import QtQuick.Layouts
import "."
ColumnLayout {
    id:v
    property var info:({})
    property var metrics:({})
    property string pending:""
    property string notice:""
    property bool expanded:false
    property bool options:false
    readonly property bool connected:info.status==="Connected"
    readonly property bool waiting:pending!==""||["Connecting","Disconnecting","Reconnecting"].includes(info.status)
    readonly property color ink:waiting?"#f6cf92":connected?"#80e5bc":Theme.accent
    readonly property var profiles:info.profiles||[]
    readonly property int count:profiles.filter(p=>p.up).length
    signal execute(var args)
    spacing:12
    FontLoader { id:icons; source:Theme.iconFontUrl }
    Rectangle {
        Layout.fillWidth:true; implicitHeight:inner.implicitHeight+36
        color:Theme.surface; border.color:v.connected?v.ink:Theme.border; radius:23
        Canvas {
            anchors.fill:parent; anchors.margins:4; opacity:0.21
            property color ink:v.ink
            onInkChanged:requestPaint()
            onWidthChanged:requestPaint()
            onHeightChanged:requestPaint()
            onPaint:{
                const c=getContext("2d")
                c.clearRect(0,0,width,height)
                c.strokeStyle=ink;c.lineWidth=0.85
                for(let n=0;n<16;n++){
                    c.beginPath()
                    c.moveTo(width*0.36+n*3,height-1)
                    c.bezierCurveTo(width*0.66,height*0.62+n*2,width*0.75,height*0.65-n*4,width-1,36+n*5)
                    c.stroke()
                }
            }
        }
        ColumnLayout {
            id:inner;anchors.left:parent.left;anchors.right:parent.right;anchors.top:parent.top;anchors.margins:18;spacing:13
            RowLayout {
                spacing:13
                Rectangle {
                    width:48;height:48;radius:16;color:Theme.panel
                    Text {anchors.centerIn:parent;font.family:icons.name;font.pixelSize:35;color:v.ink;text:v.connected?"\uf023":"\uf132"}
                }
                ColumnLayout {
                    spacing:4;Layout.fillWidth:true
                    Text {text:"Cisco Secure Client";color:Theme.fg;font.bold:true;font.pixelSize:18}
                    Text {text:v.info.server||"No gateway saved"; textFormat:Text.PlainText;elide:Text.ElideMiddle;Layout.fillWidth:true;color:Theme.muted;font.pixelSize:12}
                }
                Rectangle {
                    implicitWidth:36;implicitHeight:36;radius:12;color:gear.containsMouse||v.options?Theme.border:Theme.panel
                    Text {anchors.centerIn:parent;font.family:icons.name;font.pixelSize:24;text:"\uf013";color:Theme.fg}
                    MouseArea { property bool keyChoice:true; id:gear;anchors.fill:parent;cursorShape:Qt.PointingHandCursor;hoverEnabled:true;onClicked:v.options=!v.options}
                }
            }
            RowLayout {
                spacing:8
                Rectangle {
                    id:pulse; width:8;height:8;radius:4;color:v.ink
                    SequentialAnimation on opacity {
                        running:v.waiting;loops:Animation.Infinite
                        NumberAnimation {from:1;to:0.32;duration:550}
                        NumberAnimation {from:0.32;to:1;duration:550}
                        onStopped:pulse.opacity=1
                    }
                }
                Text { text:v.pending||v.info.status||"Checking…"; color:v.ink; font.pixelSize:13; font.weight:Font.DemiBold }
            }
            Rectangle {
                Layout.fillWidth:true;implicitHeight:44;radius:14
                color:v.connected?Theme.panel:v.ink
                opacity:!action.enabled?0.65:action.pressed?0.68:action.containsMouse?0.9:1
                Behavior on color {ColorAnimation{duration:280}}
                Text {
                    anchors.centerIn:parent; font.pixelSize:14;font.bold:true
                    color:v.connected?v.ink:Theme.onAccent
                    text:v.waiting?"Please wait…":v.info.cli?(v.connected?"Disconnect":v.info.server?"Connect":"Set up gateway"):v.info.gui?"Open Cisco":"Client unavailable"
                }
                MouseArea { property bool keyChoice:true;
                    id:action;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor
                    enabled:!v.waiting&&(!!v.info.cli||!!v.info.gui)
                    onClicked:v.execute([!v.info.cli?"client":v.connected?"disconnect":v.info.server?"connect":"setup"])
                }
            }
            RowLayout {
                visible:v.options
                Pill {visible:!!v.info.cli;label:"Gateway";onClicked:v.execute(["setup"])}
                Pill {visible:!!v.info.gui;label:"Cisco app ↗";onClicked:v.execute(["client"])}
                Pill {visible:!!v.info.cli&&v.info.status==="Unknown";label:"Disconnect";onClicked:v.execute(["disconnect"])}
                Text {visible:!v.info.cli&&!v.info.gui;text:"Check your Cisco installation.";color:Theme.fg}
            }
            Text {visible:!!v.notice; text:v.notice; Layout.fillWidth:true; wrapMode:Text.Wrap;color:Theme.fg;font.pixelSize:12}
        }
    }
    Rectangle {
        Layout.fillWidth:true;implicitHeight:60;radius:18;color:other.containsMouse?Theme.border:Theme.surface
        RowLayout {
            anchors.fill:parent;anchors.margins:16;spacing:13
            Text {font.family:icons.name;font.pixelSize:24;color:Theme.accent;text:"\uf084"}
            Text {text:"Other VPNs";font.pixelSize:15;font.bold:true;color:Theme.fg;Layout.fillWidth:true}
            Text {text:v.count?v.count+" active":v.profiles.length+" saved";font.pixelSize:12;color:Theme.muted}
            Text {text:"⌄";font.pixelSize:18;color:Theme.accent;rotation:v.expanded?180:0;Behavior on rotation {NumberAnimation{duration:175}}}
        }
        MouseArea { property bool keyChoice:true; id:other;anchors.fill:parent;cursorShape:Qt.PointingHandCursor;hoverEnabled:true;onClicked:v.expanded=!v.expanded}
    }
    ColumnLayout {
        visible:v.expanded;Layout.fillWidth:true;spacing:7
        Repeater {
            model:v.profiles
            ToggleRow {
                required property var modelData
                Layout.fillWidth:true; title:modelData.name; checked:modelData.up
                detail:(modelData.kind==="wireguard"?"WireGuard":"NetworkManager")+"  ·  "+(checked?"Connected":"Disconnected")
                onToggle:v.execute([checked?"down":"up",modelData.uid])
            }
        }
        Pill {visible:!!v.info.editor;label:"+ Add profile";onClicked:v.execute(["editor"])}
        Text {visible:!v.info.editor&&!v.profiles.length;text:"Add a VPN in NetworkManager.";color:Theme.muted}
    }
    Rectangle {
        Layout.fillWidth:true; implicitHeight:92;radius:18;color:Theme.panel;border.color:Theme.border
        ColumnLayout {
            anchors.fill:parent;anchors.margins:15;spacing:9
            RowLayout {
                Text {text:v.metrics.interface||"Default route";color:Theme.fg;font.bold:true;Layout.fillWidth:true;elide:Text.ElideRight}
                Text {text:v.metrics.ip||"—";font.pixelSize:12;color:Theme.muted;Layout.maximumWidth:215;elide:Text.ElideMiddle}
            }
            RowLayout {
                Text {text:"↓  "+v.metrics.rx+" KiB/s";font.pixelSize:17;color:Theme.accent;Layout.fillWidth:true}
                Text {text:"↑  "+v.metrics.tx+" KiB/s";font.pixelSize:17;color:Theme.accent}
            }
        }
    }
}
