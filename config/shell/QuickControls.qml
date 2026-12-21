import QtQuick
import QtQuick.Layouts
import "."
ColumnLayout {
    id:q
    property var desktopData:({audio:[],network:{wifi:false,wifiAvailable:false,ssid:"",bluetooth:false,btAvailable:false,devices:[]},media:{available:false,title:"Nothing playing",artist:"",art:"",playing:false,volume:0,position:0,length:0,player:""}})
    property string feedback:""
    signal command(var args)
    signal changeTheme(string id)
    signal getWallpaper(string id)
    spacing:12
    required property int page
    readonly property var net:desktopData.network
    ToggleRow {
        visible:q.page===1; Layout.fillWidth:true; title:"Wi-Fi"
        checked:q.net.wifi; available:q.net.wifiAvailable
        detail:available?(q.net.ssid||(checked?"Disconnected":"Off")):"No adapter"
        onToggle:q.command(["wifi",checked?"off":"on"])
    }
    ToggleRow {
        visible:q.page===7; Layout.fillWidth:true; title:"Bluetooth"
        checked:q.net.bluetooth; available:q.net.btAvailable
        detail:available?(q.net.devices.join(", ")||(checked?"No connected devices":"Off")):"No adapter"
        onToggle:q.command(["bluetooth",checked?"off":"on"])
    }
    ColumnLayout {
        visible:q.page===6; Layout.fillWidth:true; spacing:12
    Text { text:"AUDIO OUTPUTS"; color:Theme.muted; font.pixelSize:11; font.letterSpacing:1.4 }
    Text { visible:!q.desktopData.audio.length; text:"No audio outputs detected"; color:Theme.muted; font.pixelSize:12 }
    Repeater {
        model:q.desktopData.audio
        Rectangle {
            id:sink
            required property var modelData
            Layout.fillWidth:true; implicitHeight:sinkBody.implicitHeight+18; radius:14; color:Theme.surface
            ColumnLayout {
                id:sinkBody
                anchors.left:parent.left; anchors.right:parent.right; anchors.top:parent.top; anchors.margins:9; spacing:2
                RowLayout {
                    Layout.fillWidth:true
                    Text { text:sink.modelData.label; color:Theme.fg; Layout.fillWidth:true; elide:Text.ElideRight; font.pixelSize:12; font.weight:Font.DemiBold }
                    Pill { label:sink.modelData.default?"Default":"Use"; selected:sink.modelData.default; onClicked:q.command(["sink-default",sink.modelData.name]) }
                    Pill { label:sink.modelData.muted?"Muted":"Mute"; selected:sink.modelData.muted; onClicked:q.command(["sink-mute",sink.modelData.name]) }
                }
                RowLayout {
                    VolumeSlider { Layout.fillWidth:true; level:sink.modelData.volume; onAdjusted:v=>q.command(["sink-volume",sink.modelData.name,String(v)]) }
                    Text { text:sink.modelData.volume+"%"; color:Theme.fg; font.pixelSize:12 }
                }
                Flow {
                    Layout.fillWidth:true; visible:sink.modelData.ports.length>1; spacing:4
                    Repeater {
                        model:sink.modelData.ports
                        Pill {
                            required property var modelData
                            label:modelData.label.length>24?modelData.label.slice(0,22)+"…":modelData.label
                            selected:sink.modelData.activePort===modelData.name
                            onClicked:q.command(["sink-port",sink.modelData.name,modelData.name])
                        }
                    }
                }
            }
        }
    }
    }
    ColumnLayout {
        visible:q.page===8; Layout.fillWidth:true; spacing:10
    Text { text:"WALLPAPER & THEME"; color:Theme.muted; font.pixelSize:11; font.letterSpacing:1.4 }
    Text { text:"Get downloads the missing wallpaper in your browser. Until imported, its theme uses the default landscape."; color:Theme.muted; font.pixelSize:11; wrapMode:Text.Wrap; Layout.fillWidth:true; visible:Theme.palette.available.some(t=>!t.ready) }
    Repeater {
        model:Theme.palette.available
        RowLayout {
            required property var modelData
            Layout.fillWidth:true
            Rectangle { width:12; height:12; radius:6; color:modelData.accent; border.color:Theme.border }
            Text { text:modelData.label; color:Theme.fg; Layout.fillWidth:true; elide:Text.ElideRight; font.pixelSize:12 }
            Pill { label:modelData.id===Theme.palette.id?"Active":modelData.ready?"Apply":"Palette"; selected:modelData.id===Theme.palette.id; onClicked:q.changeTheme(modelData.id) }
            Pill { visible:!modelData.ready; label:"Get ↗"; onClicked:q.getWallpaper(modelData.id) }
        }
    }
    }
    Text { text:q.feedback; visible:text.length>0; color:Theme.muted; wrapMode:Text.Wrap; Layout.fillWidth:true; font.pixelSize:11 }
}
