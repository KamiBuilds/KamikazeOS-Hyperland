pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
Singleton {
    id: t
    readonly property string base: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/kamikazeos"
    readonly property url iconFontUrl: "file://" + base.split("/").map(part => encodeURIComponent(part)).join("/") + "/kitty/fonts/DepartureMonoNerdFontMono-Regular.otf"
    property var palette: ({id:"midnight",label:"Midnight",accent:"#7ae0d8",bg:"#0b111c",panel:"#101a28",surface:"#1c2a3a",border:"#40596e",fg:"#dce8f4",muted:"#a8bbce",on:"#0b111c",available:[]})
    property color accent:palette.accent
    readonly property color bg:palette.bg
    property color panel:palette.panel
    property color surface:palette.surface
    property color border:palette.border
    property color fg:palette.fg
    property color muted:palette.muted
    property color onAccent:palette.on
    readonly property color glass:Qt.rgba(panel.r*0.88+accent.r*0.12,panel.g*0.88+accent.g*0.12,panel.b*0.88+accent.b*0.12,0.92)
    function refresh() { if (!load.running) load.running=true }
    Process {
        id:load
        command:["python3",t.base+"/bin/theme.py","state"]
        running:true
        stdout:StdioCollector { onStreamFinished: { try { t.palette=JSON.parse(text) } catch(e) {} } }
    }
    Timer { interval:1800; running:true; repeat:true; onTriggered:t.refresh() }
}
