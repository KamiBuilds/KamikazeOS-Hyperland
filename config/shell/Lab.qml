import QtQuick
import QtQuick.Layouts
import "."
ColumnLayout {
    id:lab
    required property var info
    property string expanded:""
    property bool busy:false
    property string feedback:""
    signal refresh()
    signal setup()
    spacing:12
    RowLayout {
        Text { text:"Cluster"; color:Theme.fg; font.pixelSize:18; font.bold:true; Layout.fillWidth:true }
        Pill { label:"SSH"; selected:true; onClicked:lab.manage(["ssh"]) }
        Pill { label:"Setup"; onClicked:lab.setup() }
        Pill { label:"Refresh"; onClicked:lab.refresh() }
    }
    Text { Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.muted; text:lab.info.error==="Setup"?"Connect a Proxmox API token for monitoring and optional guest power controls. SSH uses your own guest login.":lab.info.error||("Updated "+lab.info.time+"   ·   "+lab.info.running+" guests running") }
    RowLayout {
        visible:!lab.info.error || (lab.info.guests||[]).length>0
        Pill { label:"Manage power"; available:!lab.busy; onClicked:lab.manage(["choose"]) }
        Text { Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.muted; text:"Choose allowed guest IDs once." }
    }
    Text { visible:lab.busy || lab.feedback.length>0; Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.accent; textFormat:Text.PlainText; text:lab.busy?"Sending request…":lab.feedback }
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
            property string pending:""
            property bool advanced:false
            readonly property string verb:pending==="start"?"Start":pending==="shutdown"?"Shut down":"Restart"
            onOpenChanged:{ pending=""; advanced=false }
            onVisibleChanged:if(!visible)pending=""
            function confirmAction() {
                if (!pending || lab.busy || !powerEnabled) return
                const op=pending
                pending=""
                lab.manage([String(modelData.vmid),modelData.kind,modelData.name,modelData.node,modelData.status,op])
            }
            Layout.fillWidth:true; implicitHeight:open?58+buttons.implicitHeight+12:58
            clip:true; radius:16; color:Theme.surface
            border.color:open?Theme.accent:"transparent"
            Behavior on implicitHeight { NumberAnimation { duration:190; easing.type:Easing.OutCubic } }
            MouseArea { property bool keyChoice:true; width:parent.width; height:58; cursorShape:Qt.PointingHandCursor; onClicked:lab.expanded=card.open?"":String(card.modelData.vmid) }
            Text { anchors.right:parent.right; anchors.rightMargin:16; y:14; text:"⌄"; rotation:card.open?180:0; color:Theme.accent; font.pixelSize:19 }
            Flow {
                id:buttons; x:12; y:58; width:parent.width-24; spacing:6; visible:card.open
                Pill { visible:!card.powerEnabled; label:"Enable power in Manage power"; available:!lab.busy; onClicked:lab.manage(["choose"]) }
                Pill { visible:card.powerEnabled && !card.pending && card.modelData.status==="stopped"; label:"Start"; selected:true; available:!lab.busy; onClicked:card.pending="start" }
                Pill { visible:card.powerEnabled && !card.pending && card.up; label:"Restart"; selected:true; available:!lab.busy; onClicked:card.pending="reboot" }
                Pill { visible:card.powerEnabled && !card.pending && card.up; label:"Shut down"; available:!lab.busy; onClicked:card.pending="shutdown" }
                Pill { visible:card.powerEnabled && !card.pending && card.up; label:"More"; available:!lab.busy; onClicked:card.advanced=!card.advanced }
                Repeater {
                    model:card.advanced && card.open && card.up && card.powerEnabled && !card.pending ? (card.modelData.kind==="qemu"?["stop","reset"]:["stop"]) : []
                    Pill {
                        required property string modelData
                        label:modelData==="stop"?"Force stop…":"Hard reset…"
                        available:!lab.busy
                        onClicked:lab.manage([String(card.modelData.vmid),card.modelData.kind,card.modelData.name,card.modelData.node,card.modelData.status,modelData])
                    }
                }
                Text { visible:card.powerEnabled && !card.up && card.modelData.status!=="stopped"; color:Theme.muted; text:"Waiting for guest status" }
                Text { visible:!!card.pending; width:buttons.width; wrapMode:Text.Wrap; color:Theme.fg; textFormat:Text.PlainText; text:card.verb+" "+card.modelData.vmid+" · "+card.modelData.name+"?"+(card.up?" Services will be interrupted.":"") }
                Pill { visible:!!card.pending; label:"Cancel"; onClicked:card.pending="" }
                Pill { visible:!!card.pending; label:"Confirm "+card.verb.toLowerCase(); selected:true; available:!lab.busy; onClicked:card.confirmAction() }
            }
            Column {
                x:12; y:10; width:parent.width-48; spacing:4
                Text { width:parent.width; elide:Text.ElideRight; color:Theme.fg; textFormat:Text.PlainText; text:(modelData.kind==="qemu"?"VM":"LXC")+" "+modelData.vmid+"   "+modelData.name }
                Text { color:Theme.accent; text:modelData.status+"    ·    "+modelData.node+(modelData.status==="running"?"    CPU "+(modelData.cpu??"—")+"%    RAM "+(modelData.ram??"—")+"%":"") }
            }
        }
    }
}
