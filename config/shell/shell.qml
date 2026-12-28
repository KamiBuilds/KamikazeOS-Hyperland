import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland
import "."

Scope {
    id: root
    property string base: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/kamikazeos"
    property var metrics: ({cpu:0,ram:0,ramText:"Waiting",disks:[],interface:"Waiting",ip:"—",vpn:"—",rx:0,tx:0,battery:-1,temperature:null,host:"",kernel:""})
    property var services: []
    property string clock: Qt.formatDateTime(new Date(), "ddd dd MMM  ·  HH:mm")
    property bool opened: false
    property bool navigating:false
    onOpenedChanged:if(!opened)navigating=false
    property var dashboardScreen: null
    property string telemetry: "Connecting…"
    property int tab: 3
    onTabChanged: { if(navPane)navPane.cursor=null; feedback=""; if (scroll) scroll.contentY=0; if (tabAnimation) tabAnimation.restart() }
    property string feedback: ""
    property var desktop: ({audio:[],network:{wifi:false,wifiAvailable:false,ssid:"",bluetooth:false,btAvailable:false,devices:[]},media:{available:false,title:"Nothing playing",artist:"",art:"",playing:false,volume:0,position:0,length:0,player:""}})
    function control(args) {
        if (commandProc.running) { feedback="Wait for the current action"; return }
        feedback=""
        commandProc.command=["python3",base+"/bin/desktop.py"].concat(args)
        commandProc.running=true
    }
    Process {
        id:spotifyJob
        stdout:StdioCollector {
            onStreamFinished: {
                try { musicCard.receive(JSON.parse(text)) }
                catch(e) { musicCard.receive({message:"Spotify helper unavailable."}) }
            }
        }
    }
    Process {
        id:commandProc
        onExited: (exitCode,exitStatus)=> {
            if (exitCode!==0) root.feedback="Action failed or device/player is unavailable."
            if (!desktopProc.running) desktopProc.running=true
        }
    }
    Process {
        id:desktopProc
        command:["python3",root.base+"/bin/desktop.py","state"]
        running:true
        stdout:StdioCollector { onStreamFinished: { try { root.desktop=JSON.parse(text) } catch(e) {} } }
    }
    Timer { interval:2500; running:true; repeat:true; onTriggered:if (!desktopProc.running) desktopProc.running=true }
    function showTab(screen,t) {
        root.tab=t
        if (!root.opened || root.dashboardScreen!==screen) root.toggle(screen)
    }
    function action(args) { if(!["workspace","game"].includes(args[0]))root.opened=false; Quickshell.execDetached([base + "/bin/control"].concat(args)) }
    function toggle(screen) {
        if (opened && (!screen || dashboardScreen === screen)) opened = false
        else {
            dashboardScreen = screen || Quickshell.screens[0]
            opened = true
            if (tab===2 && !homelab.running) homelab.running = true
        }
    }
    function openWalls(target) {
        if(wallApply.running||wallIndex.running)return
        if(chooser.visible){chooser.visible=false;return}
        root.opened=false
        chooser.screen=target||Quickshell.screens[0]
        deck.message=""
        wallIndex.running=true
    }
    property string toastMessage:""
    Timer { id:expiry; interval:2000; onTriggered:root.toastMessage="" }
    PanelWindow {
        visible:root.toastMessage.length>0
        anchors { top:true; right:true }
        margins { top:60; right:14 }
        implicitHeight:56
        implicitWidth:Math.min(420,toastLabel.implicitWidth+64)
        color:"transparent"
        exclusionMode:ExclusionMode.Ignore
        WlrLayershell.namespace:"kami-feedback"
        WlrLayershell.layer:WlrLayer.Overlay
        mask:Region {}
        Rectangle {
            anchors.fill:parent; radius:16; color:Theme.glass; border.color:Theme.border
            Rectangle { x:14; y:14; width:4; height:28; radius:2; color:Theme.accent }
            Text {
                id:toastLabel; anchors.verticalCenter:parent.verticalCenter; x:32
                width:parent.width-48; elide:Text.ElideRight; textFormat:Text.PlainText
                text:root.toastMessage; font.pixelSize:14; font.weight:Font.DemiBold; color:Theme.fg
            }
        }
    }
    property var forecast:({})
    Process {
        id:weatherJob
        command:["timeout","12","python3",root.base+"/bin/weather.py"]
        stdout:StdioCollector {
            onStreamFinished:{
                try { root.forecast=JSON.parse(text) }
                catch(e) { root.forecast={error:"Forecast unavailable"} }
            }
        }
    }
    Timer { interval:900000; repeat:true; triggeredOnStart:true; running:root.opened&&root.tab===8; onTriggered:if(!weatherJob.running)weatherJob.running=true }
    IpcHandler {
        function capture(mode:string): void {
            root.opened=false
            chooser.visible=false
            grab.start(mode)
        }
        function notify(message:string): void { root.toastMessage=message; expiry.restart() }
        target:"dashboard"
        function toggle(): void { if(chooser.visible)chooser.visible=false;else root.toggle(null) }
        function navigate(): void {
            if(chooser.visible){chooser.visible=false;return}
            if(root.opened && root.navigating){root.opened=false;return}
            if(!root.opened)root.toggle(null)
            root.navigating=true
            Qt.callLater(()=>{if(root.navigating)navPane.forceActiveFocus()})
        }
        function walls(): void { root.openWalls(null) }
    }
    PanelWindow {
        id:shotPanel
        visible:grab.shown
        anchors { left:true;right:true;top:true;bottom:true }
        color:"transparent"
        exclusionMode:ExclusionMode.Ignore
        WlrLayershell.namespace:"kami-capture"
        WlrLayershell.layer:WlrLayer.Overlay
        WlrLayershell.keyboardFocus:visible?WlrKeyboardFocus.Exclusive:WlrKeyboardFocus.None
        CaptureOverlay {
            id:grab; anchors.fill:parent
            onMessage:text=>{root.toastMessage=text;expiry.restart()}
        }
    }
    Process {
        id:wallIndex
        command:["python3",root.base+"/bin/carousel.py","list"]
        stdout:StdioCollector {
            onStreamFinished:{
                try {
                    const rows=JSON.parse(text)
                    chooser.visible=true
                    Qt.callLater(()=>deck.reset(rows))
                } catch(e) {root.action(["studio"])}
            }
        }
    }
    Process {
        id:wallApply
        onExited:(code,status)=>{
            if(code===0){chooser.visible=false;Theme.refresh()}
            else deck.message="Image unavailable. Reopen or import another picture."
        }
    }
    PanelWindow {
        id:chooser
        visible:false
        anchors { left:true;right:true }
        color:"transparent"
        exclusionMode:ExclusionMode.Ignore
        WlrLayershell.namespace:"kami-carousel"
        WlrLayershell.layer:WlrLayer.Overlay
        WlrLayershell.keyboardFocus:visible?WlrKeyboardFocus.Exclusive:WlrKeyboardFocus.None
        implicitHeight:Math.min(screen?screen.height:720,Math.ceil(Math.min(600,(screen?screen.width:1280)*0.36)*0.59)+158)
        Carousel {
            id:deck
            anchors.fill:parent
            busy:wallApply.running
            onCommit:(url,key)=>{
                wallApply.command=["python3",root.base+"/bin/carousel.py","apply",url,key]
                wallApply.running=true
            }
            onDismiss:chooser.visible=false
            onStudio:{chooser.visible=false;root.action(["studio"])}
        }
    }
    Process {
        id: sample
        command: ["python3",root.base+"/bin/metrics.py","metrics"]
        running: true
        stdout: StdioCollector { onStreamFinished: { try { root.metrics = JSON.parse(text); root.telemetry = "Live telemetry" } catch(e) { root.telemetry = "Telemetry unavailable" } } }
    }
    Process {
        id:editServers
        command:[root.base+"/bin/kami-kitty","lab","metrics","edit"]
        onExited:if(!homelab.running)homelab.running=true
    }
    Process {
        id: homelab
        command: ["timeout","15","python3",root.base+"/bin/metrics.py","services"]
        stdout: StdioCollector { onStreamFinished: { try { root.services = JSON.parse(text) } catch(e) { root.services = [{name:"Monitor",health:"Error",status:"Check failed"}] } } }
    }
    Timer { interval: 2000; running: true; repeat: true; onTriggered: { if (!sample.running) sample.running=true; root.clock=Qt.formatDateTime(new Date(),"ddd dd MMM  ·  HH:mm") } }
    Timer { interval: 30000; running: root.opened && root.tab===2; repeat: true; onTriggered: if (!homelab.running) homelab.running=true }
    Variants {
        model: Quickshell.screens
        PanelWindow {
            id: bar
            required property var modelData
            screen: modelData
            anchors { top: true; left: true; right: true }
            implicitHeight: 36
            WlrLayershell.namespace:"kamikaze-bar"
            color: "transparent"
            // Overlay the desktop without resizing tiled windows on each reveal.
            exclusiveZone: 0
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            readonly property bool pinned: root.opened && root.dashboardScreen === bar.screen
            readonly property bool engaged: edge.hovered || imageDrop.containsDrag || pinned
            property bool revealed: false
            onEngagedChanged: {
                if (engaged) {
                    retract.stop()
                    revealed = true
                } else retract.restart()
            }
            Timer {
                id: retract
                interval: 430
                onTriggered: if (!bar.engaged) bar.revealed = false
            }
            // Only the top three pixels receive pointer input while hidden.
            mask: Region { width: bar.width; height: bar.revealed ? 36 : 3 }
            Item {
                anchors.fill: parent
                HoverHandler { id: edge }
            }
            Rail {
                width: parent.width
                height: 36
                y: bar.revealed ? 0 : -height
                Behavior on y { NumberAnimation { duration: 165; easing.type: Easing.OutCubic } }
                clock:root.clock
                battery:root.metrics.battery
                desktop:root.desktop
                opened:root.opened&&root.dashboardScreen===bar.screen
                onLaunch:root.action(["launcher"])
                onSwitchTo:n=>root.action(["workspace",String(n)])
                onMenu:root.toggle(bar.screen)
            }
            DropArea {
                id: imageDrop
                anchors.fill:parent
                function pictureUrl(drop) {
                    // A linked image may carry the post URL and the actual image source.
                    const html=drop.hasHtml ? String(drop.html) : ""
                    const img=html.match(/<img\b[^>]*?\ssrc\s*=\s*["'](https:\/\/[^"']+)["']/i)
                    if (img) return img[1].replace(/&amp;/gi,"&")
                    if (drop.hasUrls && drop.urls.length) return String(drop.urls[0])
                    return String(drop.text||"").trim().split(/\r?\n/)[0]
                }
                onDropped: drop=>{
                    const url=pictureUrl(drop)
                    if (url.length<=16384 && (/^https:\/\//i.test(url) || (drop.hasUrls && /^file:\/\//.test(url)))) {
                        Quickshell.execDetached(["python3",root.base+"/bin/feedback.py",url])
                        drop.accept(Qt.CopyAction)
                    } else {
                        root.toastMessage="Drag an image file or direct HTTPS image"
                        expiry.restart()
                    }
                }
                Rectangle { anchors.fill:parent; visible:parent.containsDrag; color:Theme.accent; radius:18
                    Text { anchors.centerIn:parent; text:"Drop to save to Pictures"; color:Theme.onAccent }
                }
            }
        }
    }
    PanelWindow {
        id: dashboard
        margins.top: 36
        // Looking at the dashboard must not redirect keystrokes away from the focused app.
        WlrLayershell.keyboardFocus:!visible ? WlrKeyboardFocus.None :
            root.navigating ? WlrKeyboardFocus.Exclusive :
            (musicCard.searching || quick.pinRequested || quick.wifiEditing) ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
        onVisibleChanged:{
            if(!visible){ musicCard.searching=false; navPane.cursor=null }
        }
        screen: root.dashboardScreen || Quickshell.screens[0]
        visible: root.opened
        anchors { right: true; top: true }
        implicitHeight:Math.min(screen?screen.height-72:700,Math.max(260,body.implicitHeight+180))
        implicitWidth: Math.min(480, screen ? screen.width : 480)
        WlrLayershell.namespace:"kamikaze-control"
        exclusiveZone: 0
        color: "transparent"
        Rectangle {
            id:navPane
            focus:true
            property var cursor:null
            function options() {
                let out=[]
                function visit(item) {
                    if(!item.visible || !item.enabled)return
                    if(item.keyChoice===true){out.push(item);return}
                    for(let child of item.children)visit(child)
                }
                visit(body)
                return out
            }
            function move(delta) {
                let rows=options(), idx=rows.indexOf(cursor)
                if(!rows.length)return
                if(idx<0)idx=delta>0?-1:rows.length
                cursor=rows[(idx+delta+rows.length)%rows.length]
                const y=cursor.mapToItem(body,0,0).y
                scroll.contentY=Math.max(0,Math.min(y,Math.max(scroll.contentY,y+cursor.height-scroll.height+5)))
            }
            function key(k) {
                if(k===Qt.Key_Escape){
                    if(root.navigating){root.navigating=false;cursor=null}
                    else root.opened=false
                    return true
                }
                if(k===Qt.Key_Up || k===Qt.Key_Down){
                    move(k===Qt.Key_Up?-1:1);return true
                }
                if(k===Qt.Key_Left || k===Qt.Key_Right){
                    const d=k===Qt.Key_Left?-1:1
                    if(cursor && cursor.visible && cursor.nudge)cursor.nudge(d)
                    else {
                        const order=strip.order
                        strip.pick(order[(order.indexOf(root.tab)+d+order.length)%order.length])
                    }
                    return true
                }
                if(k===Qt.Key_Return || k===Qt.Key_Enter || k===Qt.Key_Space){
                    if(!options().includes(cursor))move(1)
                    else if(cursor.activate)cursor.activate()
                    else cursor.clicked(null)
                    return true
                }
                return false
            }
            Keys.onPressed:event=>{event.accepted=key(event.key)}
            Rectangle {
                parent:navPane.cursor || navPane
                visible:!!navPane.cursor
                anchors.fill:parent; anchors.margins:-2
                border.width:2; border.color:Theme.accent; color:"transparent"; radius:10; z:100
            }
            anchors.fill: parent; anchors.margins: 8; radius: 22; color:Theme.glass; border.color:Theme.border
            Behavior on color { ColorAnimation { duration:480 } }
            ColumnLayout {
                anchors.fill: parent; anchors.margins: 18; spacing: 12
                SectionStrip {
                    id:strip
                    keyboardMode:root.navigating
                    Layout.fillWidth:true; current:root.tab
                    onCloseRequested:root.opened=false
                    onPick: page=>{
                        root.tab=page
                        if(page===4 && !pve.running)pve.running=true
                        if(page===2 && !homelab.running)homelab.running=true
                    }
                }
                Flickable {
                    id:scroll
                    Layout.fillHeight:true; Layout.fillWidth:true
                    contentHeight: body.implicitHeight; clip:true; boundsBehavior:Flickable.StopAtBounds
                    ColumnLayout {
                        id:body
                        width:parent.width; spacing:13
                        NumberAnimation { id:tabAnimation; target:body; property:"opacity"; from:0.25; to:1; duration:220; easing.type:Easing.OutCubic }
                        ColumnLayout {
                            visible:root.tab===8; Layout.fillWidth:true; spacing:12
                            Text {
                                Layout.fillWidth:true; elide:Text.ElideRight; textFormat:Text.PlainText
                                text:root.forecast.error || (root.forecast.city ? root.forecast.city+"    /    "+root.forecast.time : "Checking weather…")
                                color:Theme.fg; font.pixelSize:16
                            }
                            Rectangle {
                                visible:!!root.forecast.days; Layout.fillWidth:true; implicitHeight:132
                                radius:16; color:Theme.panel; border.color:Theme.border
                                Sky {
                                    anchors.right:parent.right; anchors.rightMargin:10; anchors.verticalCenter:parent.verticalCenter
                                    height:112; width:Math.min(171,parent.width*0.41)
                                    forecast:root.forecast; active:root.opened && root.tab===8
                                }
                                Column {
                                    x:16; anchors.verticalCenter:parent.verticalCenter; spacing:4
                                    Text { text:(root.forecast.temp??"–")+"°   "+(root.forecast.summary||""); font.pixelSize:18; font.bold:true; color:Theme.accent }
                                    Text { text:"Feels like "+(root.forecast.feels??"–")+" °C"+(root.forecast.temp<=2?"  ·  Cold":""); color:Theme.fg }
                                    Text { text:"Wind "+(root.forecast.wind??"–")+" km/h"; color:Theme.muted }
                                    Text { text:"Humidity "+(root.forecast.humidity??"–")+"%"; color:Theme.muted }
                                }
                            }
                            Repeater {
                                model:root.forecast.days||[]
                                RowLayout {
                                    required property var modelData
                                    Layout.fillWidth:true; spacing:14
                                    Text { Layout.preferredWidth:54; text:modelData.day; color:Theme.fg; font.bold:true }
                                    Text { Layout.fillWidth:true; elide:Text.ElideRight; text:modelData.summary; color:Theme.muted }
                                    Text { text:modelData.rain===null?"—":modelData.rain+"%"; color:Theme.accent }
                                    Text { Layout.preferredWidth:82; horizontalAlignment:Text.AlignRight; text:modelData.low+"°  /  "+modelData.high+"°"; color:Theme.fg }
                                }
                            }
                            RowLayout {
                                Text { Layout.fillWidth:true; text:"Open-Meteo   ·   Rain chance   /   Low & high"; color:Theme.muted; font.pixelSize:11 }
                                Pill { label:weatherJob.running?"Loading…":"Refresh"; available:!weatherJob.running; onClicked:weatherJob.running=true }
                            }
                        }
                        Lab {
                            visible:root.tab===4; Layout.fillWidth:true; info:root.cluster
                            busy:powerJob.running
                            feedback:root.powerMessage
                            onManage:guest=>{
                                if(guest.length===6 && ["start","shutdown","reboot","stop","reset"].includes(guest[5])){
                                    if(powerJob.running)return
                                    root.powerMessage=""
                                    powerJob.command=["python3","-B",root.base+"/bin/power.py","--dashboard"].concat(guest)
                                    powerJob.running=true
                                    return
                                }
                                root.opened=false
                                if(guest[guest.length-1]==="ssh"){
                                    if(sshLauncher.running)return
                                    sshLauncher.command=["python3","-B",root.base+"/bin/quick_ssh.py"].concat(guest.length===1?[]:guest)
                                    sshLauncher.running=true
                                    return
                                }
                            }
                            onRefresh:pve.running=true
                            onSetup:{root.opened=false;setupPve.running=true}
                        }
                        MusicCard {
                            id:musicCard
                            onFocusResult:{
                                const first=navPane.options().find(item=>item.musicResult===true)
                                if(!first)return
                                navPane.forceActiveFocus()
                                navPane.cursor=first
                                navPane.move(0)
                            }
                            onSearchingChanged:if(!searching && root.navigating)navPane.forceActiveFocus()
                            busy:spotifyJob.running
                            onVisibleChanged:if (!visible) searching=false
                            onRequest:(operation,value)=>{
                                if (spotifyJob.running) return
                                notice=operation==="shuffle"?"Updating shuffle…":operation==="playlists"?"Loading your playlists…":["play","playlist"].includes(operation)?"Sending to Spotify…":operation==="devices"?"Finding devices…":"Searching Spotify…"
                                spotifyJob.command=["python3",root.base+"/bin/spotify.py",operation,value].concat(["play","playlist","shuffle"].includes(operation) && musicCard.deviceId ? [musicCard.deviceId] : [])
                                spotifyJob.running=true
                            }
                            visible:root.tab===5; Layout.fillWidth:true; media:root.desktop.media; onCommand:args=>root.control(args) }
                        RowLayout {
                            visible:root.tab===3
                            Pill { label:"Study";onClicked:{root.opened=false;root.action(["study"])} }
                            Pill { label:"Files";onClicked:{root.opened=false;root.action(["files"])} }
                            Pill { label:"Capture";onClicked:{root.opened=false;root.action(["screenshot"])} }
                        }
                        Text { visible:root.tab===3; color:Theme.fg; text:"CPU "+root.metrics.cpu+"%    RAM "+root.metrics.ram+"%    "+(root.metrics.battery>=0?"BAT "+root.metrics.battery+"%    ":"")+(root.cluster.error?"PVE · "+root.cluster.error.slice(0,12):"PVE · "+root.cluster.running+" up") }
                        ToggleRow { visible:root.tab===3; Layout.fillWidth:true; title:"Game mode"; detail:"Reduce visual effects"; checked:!!root.desktop.gameMode; onToggle:root.action(["game"]) }
                        RowLayout {
                            visible:root.tab===3
                            Pill { label:"Terminal"; onClicked:root.action(["terminal"]) }
                            Pill { label:"Lock"; onClicked:{root.opened=false;root.action(["lock"])} }
                        }
                        QuickControls {
                            id:quick
                            onShowWifiForm:{
                                navPane.cursor=null
                                scroll.contentY=0
                            }
                            onWifiDone:if(root.navigating)navPane.forceActiveFocus()
                            visible:root.opened && [1,6,7].includes(root.tab); Layout.fillWidth:true; page:root.tab
                            desktopData:root.desktop; feedback:root.feedback
                            onCommand:args=>root.control(args)
                        }
                        ColumnLayout {
                            visible:root.tab===0; Layout.fillWidth:true; spacing:14
                            Text { text:"RESOURCES"; color:Theme.muted; font.pixelSize:11; font.letterSpacing:2 }
                            Meter { Layout.fillWidth:true; name:"Processor"; value:root.metrics.cpu; detail:root.metrics.temperature===null ? "" : root.metrics.temperature+" °C" }
                            Meter { Layout.fillWidth:true; name:"Memory"; value:root.metrics.ram; detail:root.metrics.ramText; accent:Theme.accent }
                            Meter { Layout.fillWidth:true; visible:root.metrics.battery>=0; name:"Battery"; value:root.metrics.battery; accent:"#f2ce91" }
                            Rectangle { Layout.fillWidth:true; height:1; color:Theme.border }
                            Text { text:"STORAGE"; color:Theme.muted; font.pixelSize:11; font.letterSpacing:2 }
                            Repeater {
                                model:root.metrics.disks
                                Meter { required property var modelData; Layout.fillWidth:true; name:modelData.name; value:modelData.pct; detail:modelData.used+" / "+modelData.total+" GiB"; accent:"#8de0b0" }
                            }
                            Text { Layout.fillWidth:true; wrapMode:Text.Wrap; text:root.metrics.kernel; color:Theme.muted; font.pixelSize:12 }
                            Pill { label:"Open terminal overview"; onClicked:root.action(["fetch"]) }
                            RowLayout {
                                Pill { label:"Disks"; onClicked:root.action(["storage"]) }
                                Pill { label:"Processes"; onClicked:root.action(["monitor"]) }
                                Pill { label:"NVIDIA"; onClicked:root.action(["gpu"]) }
                            }
                        }
                        ColumnLayout {
                            visible:root.tab===1; Layout.fillWidth:true; spacing:12
                            VpnPanel {
                                id:vpnCard
                                Layout.fillWidth:true;info:root.vpnData;metrics:root.metrics
                                onExecute:args=>{
                                    if(vpnJob.running)return
                                    vpnCard.notice=""
                                    if(["client","editor"].includes(args[0])){
                                        root.opened=false
                                        Quickshell.execDetached(["python3",root.base+"/bin/vpn.py"].concat(args))
                                        return
                                    }
                                    vpnCard.pending=({"setup":"Editing gateway","connect":"Connecting","disconnect":"Disconnecting"})[args[0]]||"Updating profile"
                                    root.opened=false
                                    vpnJob.command=(args[0]==="setup"?[root.base+"/bin/kami-kitty","lab","vpn"]:["python3",root.base+"/bin/vpn.py"]).concat(args)
                                    vpnJob.running=true
                                }
                            }
                        }
                        ColumnLayout {
                            visible:root.tab===2; Layout.fillWidth:true; spacing:9
                            Text { text:"HTTP STATUS   /   30 SEC"; color:Theme.muted; font.pixelSize:11; font.letterSpacing:2 }
                            Repeater {
                                model:root.services
                                Rectangle {
                                    required property var modelData
                                    Layout.fillWidth:true; height:56; radius:12; color:Theme.surface
                                    RowLayout {
                                        anchors.fill:parent; anchors.margins:11
                                        Rectangle { width:8; height:8; radius:4; color:modelData.health==="Up" ? "#8de0b0" : modelData.health==="Down" ? "#f18e9d" : modelData.health==="Off" ? Theme.muted : "#f2ce91" }
                                        Text { text:modelData.name; textFormat:Text.PlainText; color:Theme.fg; font.pixelSize:14; Layout.fillWidth:true; elide:Text.ElideRight }
                                        Text { text:modelData.health+" · "+modelData.status; color:Theme.muted; font.pixelSize:12 }
                                    }
                                }
                            }
                            Text { text:"Use a health URL for each server. Protected and redirect responses only confirm that the server replied."; Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.muted; font.pixelSize:12 }
                            RowLayout {
                                Pill { label:homelab.running ? "Checking…" : "Refresh"; onClicked:if (!homelab.running) homelab.running=true }
                                Pill { label:"Edit servers"; available:!editServers.running; onClicked:{root.opened=false;editServers.running=true} }
                            }
                        }
                    }
                }
            }
        }
    }
    Process {
        id:vpnJob
        onExited:(code,status)=>{
            vpnCard.pending=""
            vpnCard.notice=code===0?"":"Action failed or cancelled. Check your VPN client."
            if(!vpnRead.running)vpnRead.running=true
            vpnRefresh.restart()
        }
    }
    Timer {id:vpnRefresh;interval:1500;onTriggered:if(!vpnRead.running)vpnRead.running=true}
    property var vpnData:({})
    Process {
        id:vpnRead
        command:["python3",root.base+"/bin/vpn.py","state"]
        stdout:StdioCollector { onStreamFinished:{try{root.vpnData=JSON.parse(text)}catch(e){root.vpnData={status:"Unavailable"}}} }
    }
    Timer { interval:5000; triggeredOnStart:true; running:root.opened&&root.tab===1;repeat:true;onTriggered:if(!vpnRead.running)vpnRead.running=true }
    property var cluster:({error:"Checking…"})
    Process {
        id:pve
        command:["timeout","10","python3",root.base+"/bin/pve.py"]
        running:true
        stdout:StdioCollector { onStreamFinished:{try {root.cluster=JSON.parse(text)} catch(e){root.cluster={error:"Request timed out"}}} }
    }
    Timer { interval:30000; repeat:true; running:true; onTriggered:pve.running=true }
    Process {
        id:sshLauncher
        onExited:(code,status)=>{
            if(code!==0){
                root.toastMessage="SSH failed · Check ssh-launch.log"
                expiry.restart()
            }
        }
    }
    property string powerMessage:""
    Timer { id:powerRefresh; interval:2500; onTriggered:if(!pve.running)pve.running=true }
    Process {
        id:powerJob
        stdout:StdioCollector { onStreamFinished:root.powerMessage=text.trim() || "Check Proxmox Tasks before retrying." }
        onExited:{ if(!pve.running)pve.running=true; powerRefresh.restart() }
    }
    Process { id:setupPve; command:[root.base+"/bin/kami-kitty","lab","pve","setup"]; onExited:pve.running=true }
    Variants {
        model:Quickshell.screens
        PanelWindow {
            required property var modelData
            screen:modelData
            anchors { top:true; bottom:true; left:true; right:true }
            exclusionMode:ExclusionMode.Ignore
            WlrLayershell.layer:WlrLayer.Background
            WlrLayershell.namespace:"kami-wall"
            mask:Region {}
            color:Theme.bg
            Sweep {
                anchors.fill:parent
                wanted:Theme.palette.path ? "file://"+encodeURI(Theme.palette.path) : ""
                tint:Theme.accent
            }
        }
    }

}
