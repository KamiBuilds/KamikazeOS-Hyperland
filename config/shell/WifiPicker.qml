import QtQuick
import QtQuick.Layouts
import Quickshell.Io
import "."

ColumnLayout {
    id: wifi
    spacing: 7
    property bool expanded: false
    property var rows: []
    property var selected: null
    property string notice: ""
    property string pending: ""
    readonly property bool needsKey: !!selected && !selected.saved && ["WPA","WPA2","WPA3"].includes(selected.sec)
    signal revealForm()
    signal finishedEditing()

    function clearForm() {
        secret.clear()
        selected = null
        finishedEditing()
    }
    function run(op) {
        if (job.running || pending) return
        if (op === "join" && (!selected || (needsKey && !secret.text))) return
        pending = op
        notice = op === "join" ? "Connecting…" : "Scanning…"
        job.running = true
    }
    function choose(row) {
        if (job.running || row.active) return
        secret.clear()
        notice = ""
        if (!row.saved && ["Enterprise","Other"].includes(row.sec)) {
            selected = null
            notice = "A saved network profile is required for this security type."
            revealForm()
            return
        }
        selected = row
        revealForm()
        if (needsKey) Qt.callLater(()=>{ if (wifi.needsKey) secret.forceActiveFocus() })
    }
    onVisibleChanged: if (!visible) expanded = false
    onExpandedChanged: {
        clearForm()
        if (expanded) run("scan")
        else { rows = []; notice = "" }
    }
    Process {
        id: job
        command: ["/usr/bin/python3", "-B", Theme.base + "/bin/wifi.py"]
        stdinEnabled: true
        onStarted: {
            const op = wifi.pending
            job.write(JSON.stringify({op:op, row:wifi.selected, password:op==="join"?secret.text:""})+"\n")
            wifi.clearForm()
        }
        stdout: StdioCollector {
            onStreamFinished: {
                if (!wifi.expanded) return
                try {
                    const reply = JSON.parse(text)
                    wifi.rows = reply.rows
                    wifi.notice = reply.notice || (reply.rows.length ? "" : "No networks found. Try Refresh.")
                } catch(e) { wifi.notice = "Couldn’t load networks. Try Refresh." }
            }
        }
        onExited:code=>{
            wifi.pending = ""
            if (code !== 0 && wifi.expanded) wifi.notice = "Wi-Fi helper unavailable."
        }
    }
    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 48
        radius: 14
        color: toggle.containsMouse ? Theme.border : Theme.surface
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 16; anchors.rightMargin: 16
            Text { text:"Networks"; font.bold:true; color:Theme.fg; Layout.fillWidth:true }
            Text { text:wifi.expanded ? (job.running ? "Working…" : wifi.rows.length+" nearby") : "Choose Wi-Fi"; font.pixelSize:12; color:Theme.accent }
            Text { text:"⌄"; font.pixelSize:19; color:Theme.accent; rotation:wifi.expanded?180:0
                Behavior on rotation { NumberAnimation { duration:160 } }
            }
        }
        MouseArea {
            id:toggle; anchors.fill:parent; property bool keyChoice:true
            hoverEnabled:true; cursorShape:Qt.PointingHandCursor
            onClicked:wifi.expanded=!wifi.expanded
        }
    }
    ColumnLayout {
        visible:wifi.expanded
        Layout.fillWidth:true; spacing:6
        RowLayout {
            Layout.fillWidth:true
            Text { text:wifi.notice || "Available networks"; color:Theme.muted; Layout.fillWidth:true; wrapMode:Text.Wrap; font.pixelSize:12 }
            Pill { label:"Refresh"; available:!job.running; onClicked:wifi.run("scan") }
        }
        ColumnLayout {
            visible:!!wifi.selected; Layout.fillWidth:true
            Text {
                Layout.fillWidth:true; elide:Text.ElideRight; textFormat:Text.PlainText
                text:"Join "+(wifi.selected?.name || ""); font.bold:true; color:Theme.fg
            }
            Rectangle {
                visible:wifi.needsKey; Layout.fillWidth:true; implicitHeight:40; radius:10
                color:Theme.bg; border.color:secret.activeFocus?Theme.accent:Theme.border
                TextInput {
                    id:secret
                    anchors.fill:parent; anchors.leftMargin:12; anchors.rightMargin:12
                    verticalAlignment:TextInput.AlignVCenter
                    color:Theme.fg; clip:true; echoMode:TextInput.Password
                    inputMethodHints:Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                    onAccepted:wifi.run("join")
                    Keys.onEscapePressed:wifi.clearForm()
                    Text { anchors.verticalCenter:parent.verticalCenter; text:"Wi-Fi password"; color:Theme.muted; visible:!secret.text.length }
                }
            }
            RowLayout {
                Layout.fillWidth:true
                Text {
                    Layout.fillWidth:true; color:Theme.muted; font.pixelSize:12
                    text:wifi.selected?.saved ? "Saved profile" : wifi.selected?.sec || ""
                }
                Pill { label:"Cancel"; onClicked:wifi.clearForm() }
                Pill { label:"Connect"; selected:true; available:!job.running && (!wifi.needsKey || secret.text.length>0); onClicked:wifi.run("join") }
            }
        }
        Repeater {
            model:wifi.rows
            Rectangle {
                id:entry
                required property var modelData
                Layout.fillWidth:true; implicitHeight:49; radius:12
                color:hit.containsMouse ? Theme.border : Theme.surface
                border.color:modelData.active ? Theme.accent : "transparent"
                RowLayout {
                    anchors.fill:parent; anchors.leftMargin:13; anchors.rightMargin:13; spacing:12
                    Row {
                        spacing:2; Layout.alignment:Qt.AlignVCenter
                        Repeater {
                            model:4
                            Rectangle {
                                required property int index
                                width:4; height:5+index*4; y:17-height; radius:2
                                color:entry.modelData.strength>index*25 ? Theme.accent : Theme.border
                            }
                        }
                    }
                    Column {
                        Layout.fillWidth:true; spacing:2
                        Text { width:parent.width; elide:Text.ElideRight; textFormat:Text.PlainText; text:entry.modelData.name; color:Theme.fg; font.bold:true }
                        Text { text:entry.modelData.sec+"   ·   "+entry.modelData.strength+"%"; font.pixelSize:11; color:Theme.muted }
                    }
                    Text { text:entry.modelData.active?"Connected":entry.modelData.saved?"Saved":"›"; color:Theme.accent; font.pixelSize:12 }
                }
                MouseArea {
                    id:hit; anchors.fill:parent; property bool keyChoice:true
                    enabled:!job.running && !entry.modelData.active
                    hoverEnabled:true; cursorShape:Qt.PointingHandCursor
                    onClicked:wifi.choose(entry.modelData)
                }
            }
        }
    }
}
