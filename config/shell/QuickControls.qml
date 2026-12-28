import QtQuick
import QtQuick.Layouts
import Quickshell.Io
import "."
ColumnLayout {
    id:q
    property var desktopData:({audio:[],network:{wifi:false,wifiAvailable:false,ssid:"",bluetooth:false,btAvailable:false,devices:[]},media:{available:false,title:"Nothing playing",artist:"",art:"",playing:false,volume:0,position:0,length:0,player:""}})
    property string feedback:""
    readonly property var mix:desktopData.audio.concat(desktopData.streams||[])
    signal command(var args)
    spacing:12
    required property int page
    readonly property bool pinRequested:bt.active && (bt.info.prompt==="key" || bt.info.prompt==="pin")
    readonly property var net:desktopData.network
    ToggleRow {
        visible:q.page===1; Layout.fillWidth:true; title:"Wi-Fi"
        checked:q.net.wifi; available:q.net.wifiAvailable
        separateSwitch:checked
        onDetails:networks.expanded=!networks.expanded
        detail:available?(q.net.ssid||(checked?"Disconnected":"Off")):"No adapter"
        onToggle:q.command(["wifi",checked?"off":"on"])
    }
    readonly property bool wifiEditing: networks.needsKey
    signal showWifiForm()
    signal wifiDone()
    WifiPicker {
        id:networks
        visible:q.page===1 && q.net.wifi && q.net.wifiAvailable
        Layout.fillWidth:true
        onRevealForm:q.showWifiForm()
        onFinishedEditing:q.wifiDone()
    }
    ToggleRow {
        visible:q.page===7; Layout.fillWidth:true; title:"Bluetooth"
        checked:q.net.bluetooth; available:q.net.btAvailable
        detail:available?(q.net.devices.join(", ")||(checked?"No connected devices":"Off")):"No adapter"
        onToggle:q.command(["bluetooth",checked?"off":"on"])
    }
    ColumnLayout {
        id:bt
        visible:q.page===7 && q.net.bluetooth
        Layout.fillWidth:true; spacing:9
        property bool expanded:false
        property bool active:visible && expanded
        property var info:({})
        property string forgetting:""
        readonly property string busy:info.busy||""
        readonly property var target:(info.rows||[]).find(d=>d.path===info.target)
        function send(op,d,value) {
            if(blue.running)blue.write(JSON.stringify({op:op,path:d?.path,address:d?.address,value:value})+"\n")
        }
        function receive(data) {
            const first=info.rows===undefined
            if(data.prompt!==info.prompt)pin.text=""
            info=data
            if(first && active && !data.scanning)send("scan")
            if((info.prompt==="key" || info.prompt==="pin") && !pin.activeFocus)
                Qt.callLater(()=>{if(pin.visible)pin.forceActiveFocus()})
        }
        onActiveChanged:{
            forgetting=""
            info={}
            blue.running=active
        }
        onVisibleChanged:if(!visible)expanded=false
        Process {
            id:blue
            command:["/usr/bin/python3","-B",Theme.base+"/bin/blue.py"]
            stdinEnabled:true
            stdout:SplitParser {
                onRead:line=>{if(bt.active && line.trim())bt.receive(JSON.parse(line))}
            }
            onExited:if(bt.active)bt.info={notice:"Bluetooth helper stopped. Check python3-gobject-base and reopen Devices."}
        }
        Rectangle {
            Layout.fillWidth:true; implicitHeight:48; radius:14
            color:expander.containsMouse?Theme.border:Theme.surface
            RowLayout {
                anchors.fill:parent; anchors.leftMargin:16; anchors.rightMargin:16
                Text { text:"Devices"; color:Theme.fg; font.bold:true; Layout.fillWidth:true }
                Text { text:bt.expanded?(bt.info.scanning?"Scanning…":String((bt.info.rows||[]).length)+" found"):"Choose a device"; color:Theme.accent; font.pixelSize:12 }
                Text { text:"⌄"; color:Theme.accent; font.pixelSize:19; rotation:bt.expanded?180:0
                    Behavior on rotation { NumberAnimation { duration:160 } }
                }
            }
            MouseArea { id:expander; property bool keyChoice:true; anchors.fill:parent; hoverEnabled:true; cursorShape:Qt.PointingHandCursor; onClicked:bt.expanded=!bt.expanded }
        }
        ColumnLayout {
            visible:bt.expanded; Layout.fillWidth:true; spacing:9
            Rectangle {
                visible:!!bt.info.scanning; Layout.fillWidth:true; implicitHeight:3; radius:2; clip:true; color:Theme.border
                Rectangle {
                    width:parent.width*0.32; height:3; radius:2; color:Theme.accent
                    NumberAnimation on x { from:-120; to:440; duration:1350; loops:Animation.Infinite; running:bt.active && !!bt.info.scanning }
                }
            }
            RowLayout {
                Layout.fillWidth:true
                Text {
                    Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.muted; font.pixelSize:12
                    text:bt.busy ? ({pair:"Pairing",connect:"Connecting",disconnect:"Disconnecting",forget:"Removing"}[bt.busy]+" · "+(bt.target?.name||"device")) :
                        bt.info.notice || (bt.info.scanning?"Put your device in pairing mode.":"Select a device or scan again.")
                    textFormat:Text.PlainText
                }
                Pill {
                    visible:!bt.busy || bt.busy==="pair"; available:!!bt.info.rows
                    label:bt.busy==="pair"?"Cancel":bt.info.scanning?"Stop":"Scan"
                    onClicked:bt.send(bt.busy==="pair"?"cancel":bt.info.scanning?"stop":"scan")
                }
            }
            ColumnLayout {
                visible:!!bt.info.prompt; Layout.fillWidth:true
                Text {
                    Layout.fillWidth:true; wrapMode:Text.Wrap; textFormat:Text.PlainText; color:Theme.accent; font.bold:true
                    text:bt.info.prompt==="display"?"Type "+bt.info.code+" on the device, then press Enter":
                        bt.info.prompt==="confirm"?(bt.info.code?"Does "+bt.info.code+" match the device?":"Allow this pairing?"):"Enter the device PIN"
                }
                RowLayout {
                    visible:bt.info.prompt!=="display"
                    Rectangle {
                        visible:bt.info.prompt==="key"||bt.info.prompt==="pin"
                        Layout.fillWidth:true; implicitHeight:36; radius:8; color:Theme.surface; border.color:Theme.accent
                        TextInput {
                            id:pin; anchors.fill:parent; anchors.margins:8; color:Theme.fg
                            maximumLength:bt.info.prompt==="key"?6:16
                            validator:RegularExpressionValidator { regularExpression:bt.info.prompt==="key"?/[0-9]{1,6}/:/[ -~]{1,16}/ }
                            onAccepted:bt.send("answer",null,text)
                            Keys.onEscapePressed:bt.send("cancel")
                            onVisibleChanged:if(!visible && activeFocus)q.forceActiveFocus()
                        }
                    }
                    Pill { label:"Confirm"; selected:true; available:bt.info.prompt==="confirm"||pin.acceptableInput; onClicked:bt.send("answer",null,bt.info.prompt==="confirm"?"yes":pin.text) }
                    Pill { label:"Decline"; onClicked:bt.send("cancel") }
                }
            }
            Repeater {
                model:bt.info.rows || []
                Rectangle {
                    required property var modelData
                    id:device
                    readonly property bool removing:bt.forgetting===modelData.path
                    Layout.fillWidth:true; implicitHeight:62; radius:14; color:Theme.surface
                    border.color:modelData.connected?Theme.accent:"transparent"
                    RowLayout {
                        anchors.fill:parent; anchors.margins:11; spacing:7
                        Rectangle { width:7; height:7; radius:4; color:modelData.connected?Theme.accent:Theme.muted }
                        ColumnLayout {
                            Layout.fillWidth:true; spacing:3
                            Text { text:device.removing?"Forget "+modelData.name+"?":modelData.name; textFormat:Text.PlainText; color:Theme.fg; font.bold:true; Layout.fillWidth:true; elide:Text.ElideRight }
                            Text {
                                text:(modelData.connected?"Connected":modelData.paired?"Paired":"Nearby")+" · "+modelData.address.slice(-5)+(modelData.battery>=0?" · "+modelData.battery+"%":"")
                                color:modelData.connected?Theme.accent:Theme.muted; font.pixelSize:11; Layout.fillWidth:true; elide:Text.ElideRight
                            }
                        }
                        Pill {
                            available:!bt.busy; selected:!modelData.connected && !device.removing
                            label:device.removing?"Forget":modelData.connected?"Disconnect":modelData.paired?"Connect":"Pair"
                            onClicked:{
                                bt.send(device.removing?"forget":modelData.connected?"disconnect":modelData.paired?"connect":"pair",modelData)
                                bt.forgetting=""
                            }
                        }
                        Pill { visible:modelData.paired; available:!bt.busy; label:device.removing?"Cancel":"×"; onClicked:bt.forgetting=device.removing?"":modelData.path }
                    }
                }
            }
        }
    }
    ColumnLayout {
        visible:q.page===6; Layout.fillWidth:true; spacing:12
    Text { text:"DEVICES"; color:Theme.muted; font.pixelSize:11; font.letterSpacing:1.4 }
    Text { visible:!q.desktopData.audio.length; text:"No audio outputs detected"; color:Theme.muted; font.pixelSize:12 }
    Repeater {
        model:q.page===6 ? q.mix.length : 0
        ColumnLayout {
            required property int index
            Layout.fillWidth:true; spacing:8
            Text { visible:parent.index===q.desktopData.audio.length; text:"APPLICATIONS"; color:Theme.muted; font.pixelSize:11; font.letterSpacing:1.4 }
            Rectangle {
                id:sink
                readonly property var modelData:q.mix[parent.index]||{ports:[],volume:0,label:"",name:""}
                readonly property bool app:modelData.serial!==undefined
                function mute(){q.command(app?["stream-mute",modelData.name,modelData.serial]:["sink-mute",modelData.name])}
                Layout.fillWidth:true; implicitHeight:sinkBody.implicitHeight+18; radius:14; color:Theme.surface
                ColumnLayout {
                    id:sinkBody
                    anchors.left:parent.left; anchors.right:parent.right; anchors.top:parent.top; anchors.margins:9; spacing:2
                    RowLayout {
                        Layout.fillWidth:true
                        Text { text:sink.modelData.label; textFormat:Text.PlainText; color:Theme.fg; Layout.fillWidth:true; elide:Text.ElideRight; font.pixelSize:12; font.weight:Font.DemiBold }
                        Pill { visible:!sink.app; label:sink.modelData.default?"Default":"Use"; selected:!!sink.modelData.default; onClicked:q.command(["sink-default",sink.modelData.name]) }
                    }
                    Text {
                        visible:sink.app && !!text; Layout.fillWidth:true; elide:Text.ElideRight
                        textFormat:Text.PlainText; color:Theme.muted; font.pixelSize:11
                        text:sink.app ? (sink.modelData.paused?"Paused   ·   ":"")+(sink.modelData.title||"Stream "+sink.modelData.name) : ""
                    }
                    RowLayout {
                        Rectangle {
                            implicitWidth:36; implicitHeight:36; radius:10
                            color:sink.modelData.muted ? Theme.accent : soundHit.containsMouse ? Theme.border : Theme.panel
                            Accessible.role:Accessible.Button
                            Accessible.name:(sink.modelData.muted?"Unmute ":"Mute ")+sink.modelData.label
                            Accessible.onPressAction:sink.mute()
                            FontLoader { id:audioFont; source:Theme.iconFontUrl }
                            Text {
                                anchors.centerIn:parent; font.family:audioFont.name; font.pixelSize:24
                                color:sink.modelData.muted?Theme.onAccent:Theme.accent
                                text:String.fromCharCode(sink.modelData.muted?0xf026:sink.modelData.volume>45?0xf028:0xf027)
                            }
                            MouseArea {
                                id:soundHit; property bool keyChoice:true; anchors.fill:parent
                                hoverEnabled:true; cursorShape:Qt.PointingHandCursor
                                onClicked:sink.mute()
                            }
                        }
                        VolumeSlider { Layout.fillWidth:true; targetKey:sink.modelData.name+"/"+(sink.modelData.serial||""); level:sink.modelData.volume; available:!sink.app||!!sink.modelData.writable
                            onAdjusted:v=>q.command(sink.app?["stream-volume",sink.modelData.name,sink.modelData.serial,String(v)]:["sink-volume",sink.modelData.name,String(v)]) }
                        Text { text:sink.modelData.volume+"%"; color:Theme.fg; font.pixelSize:12 }
                    }
                    Flow {
                        Layout.fillWidth:true; visible:!sink.app && sink.modelData.ports.length>1; spacing:4
                        Repeater {
                            model:sink.modelData.ports||[]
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
    Text { visible:!(q.desktopData.streams||[]).length; text:"Applications appear here when they play audio."; color:Theme.muted; font.pixelSize:12; wrapMode:Text.Wrap; Layout.fillWidth:true }
    }
    Text { text:q.feedback; visible:text.length>0; color:Theme.muted; wrapMode:Text.Wrap; Layout.fillWidth:true; font.pixelSize:11 }
}
