import QtQuick
import QtQuick.Layouts
import "."
Rectangle {
    id:card
    property var media:({available:false,title:"Nothing playing",artist:"",art:"",playing:false,volume:0,position:0,length:0,player:""})
    property bool searching:false
    property bool busy:false
    property bool libraryMode:false
    property var library:[]
    property bool loaded:false
    property int page:0
    readonly property var filtered:library.filter(row=>row.name.toLowerCase().includes(query.text.trim().toLowerCase()))
    readonly property var results:libraryMode ? filtered.slice(page*8,page*8+8) : matches
    function browse() {
        page=0
        if (!loaded && !busy) request("playlists","")
        else if (loaded && filtered.length) focusResult()
    }
    property bool remoteShuffle:false
    readonly property bool shuffled:deviceId ? remoteShuffle : !!media.shuffle
    function openSearch(wantLibrary) {
        if (busy) return
        if (libraryMode!==wantLibrary) {
            matches=[]; outputs=[]; notice=""; query.text=""
        }
        libraryMode=wantLibrary
        searching=true
        if (wantLibrary && !loaded) browse()
        Qt.callLater(()=>{ if (card.searching) query.forceActiveFocus() })
    }
    property var matches:[]
    property var outputs:[]
    property string deviceId:""
    property string deviceName:""
    function chooseOutput(key,name) {
        remoteShuffle=false
        deviceId=key
        deviceName=name
        outputs=[]
        notice=""
    }
    property string notice:""
    signal request(string operation, string value)
    signal focusResult()
    onSearchingChanged: {
        if (searching) Qt.callLater(()=>{ if (card.searching) query.forceActiveFocus() })
        else { libraryMode=false; loaded=false; library=[]; page=0; query.focus=false; query.text=""; matches=[]; chooseOutput("","") }
    }
    function lookup() {
        if (busy || (!libraryMode && !query.text.trim())) return
        matches=[]
        outputs=[]
        if (libraryMode) browse()
        else request("search",query.text.trim())
    }
    function receive(response) {
        if (response.shuffle!==undefined && deviceId) remoteShuffle=response.shuffle
        if (!searching) { notice=response.message||""; return }
        if (response.sent) { searching=false; return }
        if (response.remote) { notice="Sent to "+deviceName+". Controls below stay local."; return }
        if (response.devices) outputs=response.devices
        if (response.tracks) {
            if (libraryMode) { library=response.tracks; loaded=true; page=0 }
            else matches=response.tracks
        }
        notice=response.message||""
    }
    signal command(var args)
    implicitHeight:music.implicitHeight+24
    radius:20
    color:Theme.glass
    border.color:Theme.border
    function stamp(s) { let n=Math.max(0,Math.floor(s||0)); return Math.floor(n/60)+":"+String(n%60).padStart(2,"0") }
    ColumnLayout {
        id:music
        anchors.left:parent.left; anchors.right:parent.right; anchors.top:parent.top; anchors.margins:12; spacing:8
        RowLayout {
            Layout.fillWidth:true; spacing:12
            Rectangle {
                Layout.preferredWidth:72; Layout.preferredHeight:72; radius:12; color:Theme.surface
                Text { anchors.centerIn:parent; text:"♫"; font.pixelSize:30; color:Theme.accent; visible:art.status!==Image.Ready }
                Image { id:art; anchors.fill:parent; anchors.margins:4; source:card.media.art||""; fillMode:Image.PreserveAspectFit; asynchronous:true; cache:true }
            }
            ColumnLayout {
                Layout.fillWidth:true; spacing:3
                Text { text:card.media.player.toLowerCase().startsWith("spotify")?"SPOTIFY":"NOW PLAYING"; color:Theme.accent; font.pixelSize:11; font.weight:Font.Bold; font.letterSpacing:1.5 }
                Text { text:card.media.title; color:Theme.fg; font.pixelSize:16; font.weight:Font.Bold; Layout.fillWidth:true; elide:Text.ElideRight }
                Text { text:card.media.artist||"Click the cassette to pick a song"; color:Theme.muted; font.pixelSize:12; Layout.fillWidth:true; elide:Text.ElideRight }
            }
        }
        Tape {
            Layout.fillWidth:true; playing:card.media.playing; title:card.media.title
            border.color:hot.containsMouse ? Theme.accent : Theme.border
            Text { x:14; anchors.bottom:parent.bottom; anchors.bottomMargin:12; color:Theme.accent; font.pixelSize:11; text:card.searching && !card.libraryMode?"×  Close":"⌕  Search songs" }
            MouseArea {
                id:hot
                property bool keyChoice:true
                anchors.fill:parent; hoverEnabled:true; cursorShape:Qt.PointingHandCursor
                onClicked: { if(card.searching && !card.libraryMode)card.searching=false; else card.openSearch(false) }
                // Keyboard activation must never toggle an open search closed.
                function activate() {
                    if (!card.searching || card.libraryMode) card.openSearch(false)
                    else { query.forceActiveFocus(); card.lookup() }
                }
            }
        }
        RowLayout {
            Layout.fillWidth:true; spacing:6
            Pill { label:"♫  Playlists"; selected:card.libraryMode; available:!card.busy; onClicked:card.openSearch(true) }
            Item { Layout.fillWidth:true }
            Pill {
                label:card.shuffled?"Shuffle on":"Shuffle off"; selected:card.shuffled
                available:!card.busy && (!!card.deviceId || card.media.player.toLowerCase().startsWith("spotify"))
                onClicked:card.request("shuffle",card.shuffled?"off":"on")
            }
        }
        Text { visible:!card.searching && !!text; Layout.fillWidth:true; wrapMode:Text.Wrap; color:Theme.muted; text:card.notice; font.pixelSize:12 }
        ColumnLayout {
            visible:card.searching; Layout.fillWidth:true; spacing:6
            RowLayout {
                Layout.fillWidth:true
                Rectangle {
                    Layout.fillWidth:true; implicitHeight:36; radius:9; color:Theme.surface
                    border.color:query.activeFocus?Theme.accent:Theme.border
                    Text { anchors.left:parent.left; anchors.leftMargin:10; anchors.verticalCenter:parent.verticalCenter; visible:!query.text; text:card.libraryMode?"Filter your playlists":"Song, artist or Spotify link"; color:Theme.muted; font.pixelSize:13 }
                    TextInput {
                        id:query; anchors.fill:parent; anchors.leftMargin:10; anchors.rightMargin:10
                        verticalAlignment:TextInput.AlignVCenter; clip:true; color:Theme.fg; font.pixelSize:13
                        maximumLength:200; selectionColor:Theme.accent; selectedTextColor:Theme.onAccent
                        selectByMouse:true; readOnly:card.busy && !card.libraryMode
                        onTextChanged:card.page=0
                        // Consume both Enter keys before the dashboard can activate the tape again.
                        Keys.priority:Keys.BeforeItem
                        Keys.onPressed:event=>{
                            if (event.key===Qt.Key_Return || event.key===Qt.Key_Enter) {
                                event.accepted=true
                                if (!event.isAutoRepeat) card.lookup()
                            }
                        }
                        Keys.onEscapePressed:card.searching=false
                        Keys.onDownPressed:{
                            if (card.results.length && !card.outputs.length) card.focusResult()
                            else parent.forceActiveFocus()
                        }
                    }
                }
                Pill { label:card.busy?"…":card.libraryMode && card.loaded?"Select":"Search"; selected:true; available:!card.busy && (card.libraryMode || !!query.text.trim()); onClicked:card.lookup() }
                Pill { label:"×"; onClicked:card.searching=false }
            }
            RowLayout {
                Layout.fillWidth:true
                Pill { label:"Laptop"; selected:!card.deviceId; available:!card.busy; onClicked:card.chooseOutput("","") }
                Pill { label:card.outputs.length?"Close":"Connect"; selected:!!card.deviceId; available:!card.busy
                    onClicked: { if(card.outputs.length)card.outputs=[]; else card.request("devices","") } }
                Text { Layout.fillWidth:true; text:card.deviceName||(card.media.background?"Spotifyd · background":"Start app on play"); textFormat:Text.PlainText
                    color:Theme.muted; font.pixelSize:12; elide:Text.ElideRight }
            }
            Repeater {
                model:card.outputs
                Rectangle {
                    required property var modelData
                    Layout.fillWidth:true; implicitHeight:35; radius:9; color:deviceHit.containsMouse?Theme.surface:Theme.panel
                    Text { anchors.fill:parent; anchors.leftMargin:12; verticalAlignment:Text.AlignVCenter
                        text:"♫   "+modelData.name; textFormat:Text.PlainText; color:Theme.fg; elide:Text.ElideRight }
                    MouseArea { id:deviceHit; property bool keyChoice:true; anchors.fill:parent; hoverEnabled:true
                        enabled:!card.busy; cursorShape:Qt.PointingHandCursor
                        onClicked:card.chooseOutput(modelData.id,modelData.name) }
                }
            }
            RowLayout {
                visible:card.libraryMode && card.loaded && !card.outputs.length
                Layout.fillWidth:true
                Text { Layout.fillWidth:true; color:Theme.muted; font.pixelSize:12
                    text:card.filtered.length?(card.page*8+1)+"–"+Math.min(card.page*8+8,card.filtered.length)+" of "+card.filtered.length:"No matching playlists" }
                Pill { visible:card.filtered.length>8; label:"Back"; available:card.page>0; onClicked:card.page-- }
                Pill { visible:card.filtered.length>8; label:"Next"; available:(card.page+1)*8<card.filtered.length; onClicked:card.page++ }
            }
            Text { text:card.notice; visible:!!text; Layout.fillWidth:true; color:Theme.muted; font.pixelSize:12; wrapMode:Text.Wrap; textFormat:Text.PlainText }
            Repeater {
                model:card.outputs.length?[]:card.results
                Rectangle {
                    required property var modelData
                    Layout.fillWidth:true; implicitHeight:43; radius:8; color:hit.containsMouse?Theme.surface:Theme.panel
                    Text { x:10; anchors.verticalCenter:parent.verticalCenter; text:"▶"; color:Theme.accent }
                    Column {
                        x:36; width:parent.width-46; anchors.verticalCenter:parent.verticalCenter
                        Text { width:parent.width; text:modelData.name; textFormat:Text.PlainText; color:Theme.fg; font.pixelSize:13; font.bold:true; elide:Text.ElideRight }
                        Text { width:parent.width; text:modelData.artist; textFormat:Text.PlainText; color:Theme.muted; font.pixelSize:11; elide:Text.ElideRight }
                    }
                    MouseArea { property bool keyChoice:true;  id:hit; property bool musicResult:true; anchors.fill:parent; enabled:!card.busy; hoverEnabled:true; cursorShape:Qt.PointingHandCursor; onClicked:card.request(modelData.playlist?"playlist":"play",modelData.id) }
                }
            }
        }
        Text { visible:!!card.deviceId; text:"LAPTOP CONTROLS"; color:Theme.muted; font.pixelSize:11; font.letterSpacing:1 }
        VolumeSlider { Layout.fillWidth:true; level:card.media.position; maximum:card.media.length||1; available:card.media.available&&card.media.length>0; onAdjusted: v=>card.command(["seek",String(v)]) }
        RowLayout {
            Text { text:card.stamp(card.media.position); color:Theme.muted; font.pixelSize:11 }
            Item { Layout.fillWidth:true }
            Pill { label:"◀◀"; available:card.media.available; onClicked:card.command(["previous"]) }
            Pill { label:card.media.playing?"Ⅱ":"▶"; selected:true; available:card.media.available; onClicked:card.command(["play-pause"]) }
            Pill { label:"▶▶"; available:card.media.available; onClicked:card.command(["next"]) }
            Item { Layout.fillWidth:true }
            Text { text:card.stamp(card.media.length); color:Theme.muted; font.pixelSize:11 }
        }
        RowLayout {
            Text { text:"Player volume"; color:Theme.muted; font.pixelSize:12 }
            VolumeSlider { Layout.fillWidth:true; level:card.media.volume; available:card.media.available; onAdjusted:v=>card.command(["media-volume",String(v)]) }
            Text { text:card.media.volume+"%"; color:Theme.fg; font.pixelSize:12 }
        }
    }
}
