import QtQuick
import QtQuick.Layouts
import "."
Rectangle {
    id:card
    property var media:({available:false,title:"Nothing playing",artist:"",art:"",playing:false,volume:0,position:0,length:0,player:""})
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
                Text { text:card.media.artist||"Open Spotify to play music"; color:Theme.muted; font.pixelSize:12; Layout.fillWidth:true; elide:Text.ElideRight }
            }
        }
        Tape { Layout.fillWidth:true; playing:card.media.playing; title:card.media.title }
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
