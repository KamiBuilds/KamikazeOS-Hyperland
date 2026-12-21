import QtQuick
import "."
FocusScope {
    id:deck
    property var cards:[]
    property bool busy:false
    property string message:""
    readonly property real cardW:Math.min(width*0.36, height*1.23,600)
    readonly property real cardH:cardW*0.59
    readonly property var chosen:cards[strip.currentIndex]||null
    property string selectedPalette:""
    signal commit(string url,string key)
    signal dismiss()
    signal studio()
    focus:true
    function select(i) {
        if(cards.length && !busy) strip.currentIndex=(i+cards.length)%cards.length
    }
    function reset(rows) {
        cards=rows
        let i=Math.max(0,rows.findIndex(c=>c.active))
        strip.currentIndex=i
        strip.positionViewAtIndex(i,ListView.Center)
        selectedPalette=rows[i]?.palette||""
        forceActiveFocus()
    }
    function applyNow() {
        if(chosen && !busy && !strip.moving)commit(chosen.url,selectedPalette)
    }
    Keys.onLeftPressed:select(strip.currentIndex-1)
    Keys.onRightPressed:select(strip.currentIndex+1)
    Keys.onReturnPressed:applyNow()
    Keys.onEnterPressed:applyNow()
    Keys.onEscapePressed:if (!busy) dismiss()
    Rectangle { anchors.fill:parent; color:Qt.rgba(Theme.panel.r,Theme.panel.g,Theme.panel.b,0.84); border.color:Theme.border }
    Text {
        anchors.top:parent.top; anchors.topMargin:14; anchors.horizontalCenter:parent.horizontalCenter
        text:"WALLPAPERS     /     "+String(strip.currentIndex+1).padStart(2,"0")+"    OF    "+String(deck.cards.length).padStart(2,"0")
        font.pixelSize:12; font.bold:true; font.letterSpacing:2; color:Theme.accent
    }
    ListView {
        id:strip; y:42; width:parent.width; height:deck.cardH+10
        model:deck.cards; orientation:ListView.Horizontal; clip:true
        boundsBehavior:Flickable.StopAtBounds; interactive:!deck.busy
        preferredHighlightBegin:(width-deck.cardW*0.51)/2
        preferredHighlightEnd:preferredHighlightBegin+deck.cardW*0.51
        highlightRangeMode:ListView.StrictlyEnforceRange
        highlightMoveDuration:310; highlightMoveVelocity:-1
        snapMode:ListView.SnapOneItem
        cacheBuffer:Math.round(width*0.45)
        onCurrentIndexChanged:deck.selectedPalette=deck.cards[currentIndex]?.palette||""
        delegate:Item {
            id:slot
            required property int index
            required property var modelData
            width:deck.cardW*0.51; height:strip.height
            readonly property real dist:Math.abs(x+width/2-strip.contentX-strip.width/2)/width
            z:10-dist
            Rectangle {
                anchors.centerIn:parent; width:deck.cardW; height:deck.cardH; radius:18
                scale:Math.max(0.52,1-slot.dist*0.19)
                color:Theme.panel; border.width:2; border.color:slot.dist<0.45?Theme.accent:Theme.border
                Image {
                    anchors.fill:parent; anchors.margins:5; source:slot.modelData.url
                    asynchronous:true; sourceSize.width:960; fillMode:Image.PreserveAspectCrop
                    opacity:Math.max(0.24,1-slot.dist*0.32)
                }
                MouseArea {
                    anchors.fill:parent; cursorShape:Qt.PointingHandCursor
                    onClicked:if(slot.index===strip.currentIndex) deck.applyNow(); else deck.select(slot.index)
                }
            }
        }
        WheelHandler {
            acceptedDevices:PointerDevice.Mouse | PointerDevice.TouchPad
            onWheel:event=>{
                if(!cooldown.running) {
                    let delta=event.angleDelta.y||event.angleDelta.x
                    if(delta) {deck.select(strip.currentIndex+(delta>0?-1:1));cooldown.start()}
                }
                event.accepted=true
            }
        }
        Timer { id:cooldown; interval:150 }
    }
    Text {
        anchors.top:strip.bottom; anchors.topMargin:8; anchors.horizontalCenter:parent.horizontalCenter
        width:parent.width-32; elide:Text.ElideMiddle; horizontalAlignment:Text.AlignHCenter; textFormat:Text.PlainText
        text:deck.message||(deck.chosen?deck.chosen.name+(deck.chosen.active?"   ·   Current":""):"Loading…")
        font.pixelSize:17;font.bold:true;color:Theme.fg
    }
    Row {
        anchors.bottom:parent.bottom; anchors.bottomMargin:16; anchors.horizontalCenter:parent.horizontalCenter; spacing:9
        Pill { label:"‹"; onClicked:deck.select(strip.currentIndex-1) }
        Pill { label:"›"; onClicked:deck.select(strip.currentIndex+1) }
        Pill { label:"+ Import"; available:!deck.busy; onClicked:deck.studio() }
        Row {
            spacing:5; height:34
            Repeater {
                model:Theme.palette.available
                Rectangle {
                    required property var modelData
                    y:5;width:24;height:24;radius:12;color:modelData.accent
                    border.width:deck.selectedPalette===modelData.id?3:0; border.color:Theme.fg
                    MouseArea { anchors.fill:parent; cursorShape:Qt.PointingHandCursor; onClicked:deck.selectedPalette=modelData.id }
                }
            }
        }
        Pill { label:deck.busy?"Wait…":"Apply"; selected:true; available:!!deck.chosen&&!deck.busy; onClicked:deck.applyNow() }
        Pill { label:"×";available:!deck.busy;onClicked:deck.dismiss() }
    }
}
