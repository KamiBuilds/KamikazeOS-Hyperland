import QtQuick
import QtQuick.Layouts
import "."
ColumnLayout {
    id:lab
    required property var info
    property string expanded:""
    signal refresh()
    signal setup()
    spacing:12
    RowLayout {
        Text { text:"Cluster"; color:Theme.fg; font.pixelSize:18; font.bold:true; Layout.fillWidth:true }
        Pill { label:"Quick SSH"; selected:true; onClicked:lab.manage(["ssh"]) }
        Pill { label:"Setup"; onClicked:lab.setup() }
        Pill { label:"Refresh"; onClicked:lab.refresh() }
    }
    Text { Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.muted; text:lab.info.error==="Setup"?"Connect a Proxmox API token for monitoring and optional guest power controls. SSH uses your own guest login.":lab.info.error||("Updated "+lab.info.time+"   ·   "+lab.info.running+" guests running") }
    RowLayout {
        visible:!lab.info.error || (lab.info.guests||[]).length>0
        Pill { label:"Import SSH"; selected:true; onClicked:lab.manage(["sync"]) }
        Pill { label:"Manage power"; onClicked:lab.manage(["choose"]) }

    }
    signal manage(var guest)
    Repeater {
        model:lab.info.nodes||[]
        ColumnLayout {
            required property var modelData
            Layout.fillWidth:true
            Text { text:modelData.name+"   ·   "+modelData.status+"   ·   "+modelData.uptime+" h uptime"; color:Theme.fg; font.bold:true; textFormat:Text.PlainText }
            Meter { name:"CPU"; value:modelData.cpu||0; visible:modelData.cpu!==null; Layout.fillWidth:true }
            Meter { name:"RAM"; value:modelData.ram||0; visible:modelData.ram!==null; Layout.fillWidth:true }
        }
    }
    Repeater {
        model:lab.info.storage||[]
        Meter { required property var modelData; Layout.fillWidth:true; name:modelData.node+" / "+modelData.name; value:modelData.disk||0; visible:modelData.disk!==null }
    }
    Repeater {
        model:lab.info.guests||[]
        Rectangle {
            required property var modelData
            id:card
            property bool open:lab.expanded===String(modelData.vmid)
            property bool powerEnabled:!!modelData.powerEnabled
            property bool up:modelData.status==="running"
            function request(op) {
                lab.manage([String(modelData.vmid),modelData.kind,modelData.name,modelData.node,modelData.status,op])
            }
            Layout.fillWidth:true; implicitHeight:open?58+buttons.implicitHeight+12:58
            clip:true; radius:16; color:Theme.surface
            border.color:open?Theme.accent:"transparent"
            Behavior on implicitHeight { NumberAnimation { duration:190; easing.type:Easing.OutCubic } }
            MouseArea { property bool keyChoice:true;  width:parent.width; height:58; cursorShape:Qt.PointingHandCursor; onClicked:lab.expanded=card.open?"":String(card.modelData.vmid) }
            Text { anchors.right:parent.right; anchors.rightMargin:16; y:14; text:"⌄"; rotation:card.open?180:0; color:Theme.accent; font.pixelSize:19 }
            Flow {
                id:buttons; x:12; y:58; width:parent.width-24; spacing:6; visible:card.open
                Text { visible:!card.powerEnabled; height:34; verticalAlignment:Text.AlignVCenter; color:Theme.muted; text:"Power disabled" }
                Pill { visible:card.powerEnabled && card.modelData.status==="stopped"; label:"Start"; selected:true; onClicked:card.request("start") }
                Pill { visible:card.powerEnabled && card.up; label:"Restart"; onClicked:card.request("reboot") }
                Pill { visible:card.powerEnabled && card.up; label:"Shut down"; onClicked:card.request("shutdown") }
                Pill { label:card.up?"SSH ↗":"SSH settings"; selected:card.up; onClicked:card.request("ssh") }
                Pill { visible:card.powerEnabled && card.up; label:"Force stop…"; onClicked:card.request("stop") }
                Pill { visible:card.powerEnabled && card.up && card.modelData.kind==="qemu"; label:"Hard reset…"; onClicked:card.request("reset") }
            }
            Column {
                x:12; y:10; width:parent.width-48; spacing:4
                Text { width:parent.width; elide:Text.ElideRight; color:Theme.fg; textFormat:Text.PlainText; text:(modelData.kind==="qemu"?"VM":"LXC")+" "+modelData.vmid+"   "+modelData.name }
                Text { color:Theme.accent; text:modelData.status+"    ·    "+modelData.node+(modelData.status==="running"?"    CPU "+(modelData.cpu??"—")+"%    RAM "+(modelData.ram??"—")+"%":"") }
            }
        }
    }
}
