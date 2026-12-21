import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell.Io
import "."
Rectangle {
    id:editor
    color:"#aa060910"
    palette.window:Theme.panel
    palette.windowText:Theme.fg
    palette.button:Theme.surface
    palette.buttonText:Theme.fg
    palette.base:Theme.bg
    palette.text:Theme.fg
    palette.highlight:Theme.accent
    palette.highlightedText:Theme.onAccent
    signal message(string text)
    property bool shown:false
    property bool waiting:false
    property var frame:({})
    property string tool:"Pen"
    property string ink:Theme.accent.toString()
    property string error:""
    property bool naming:false
    property var points:[]
    property bool closing:false
    readonly property bool compact:width<950
    function start(mode) {
        if(worker.running || !["screen","screenshot"].includes(mode))return
        frame={}; error=""; naming=false; closing=false; waiting=true
        nameField.text=""; tool="Pen"; ink=Theme.accent.toString()
        modeBox.currentIndex=mode==="screen"?0:1
        worker.command=["python3","-B",Theme.base+"/bin/capture.py","overlay",mode]
        worker.running=true
    }
    function send(op,extra) {
        if(!worker.running||closing||(waiting&&op!=="cancel")||(canvasHit.pressed&&op!=="cancel"&&op!=="stroke"))return
        if(op==="cancel"){shown=false;closing=true}
        if(op==="retake"){shown=false;frame={};naming=false}
        error="";waiting=true
        worker.write(JSON.stringify(Object.assign({op:op},extra||{}))+"\n")
    }
    function receive(line) {
        if(closing || !line.trim())return
        const packet=JSON.parse(line)
        if(packet.done){closing=true;shown=false;message(packet.done);return}
        if(packet.error){error=packet.error;waiting=false;return}
        frame=packet;shown=true;waiting=false
        points=[]; sketch.requestPaint()
        Qt.callLater(()=>editor.forceActiveFocus())
    }
    Process {
        id:worker
        stdinEnabled:true
        stdout:SplitParser { onRead:line=>editor.receive(line) }
        onExited:(code,status)=>{
            editor.shown=false;editor.waiting=false;editor.frame={};editor.points=[]
            if(code!==0 && !editor.closing)editor.message("Capture failed")
        }
    }
    Keys.onPressed:event=>{
        let ctrl=event.modifiers & Qt.ControlModifier
        let shift=event.modifiers & Qt.ShiftModifier
        if(event.key===Qt.Key_Escape){
            if(naming){naming=false;editor.forceActiveFocus()}else send("cancel")
        }else if(ctrl && event.key===Qt.Key_N)send("retake",{mode:["screen","screenshot","window"][modeBox.currentIndex],delay:seconds.value})
        else if(ctrl && event.key===Qt.Key_Z)send(shift?"redo":"undo")
        else if(ctrl && event.key===Qt.Key_C)send("copy")
        else if(ctrl && event.key===Qt.Key_S){
            if(shift){naming=true;nameField.forceActiveFocus()}else send("save")
        }else if(ctrl && [Qt.Key_Return,Qt.Key_Enter].includes(event.key))send("both")
        else return
        event.accepted=true
    }
    Rectangle {
        anchors.centerIn:parent
        width:Math.min(1380,parent.width-30); height:Math.min(950,parent.height-36)
        color:Theme.glass; radius:22; border.color:Theme.border
        ColumnLayout {
            anchors.fill:parent; anchors.margins:16; spacing:10
            RowLayout {
                Text { text:"K /  CAPTURE"; color:Theme.accent; font.bold:true; font.letterSpacing:2 }
                Item { Layout.fillWidth:true }
                ComboBox { id:modeBox; model:["Full screen","Region","Active window"] }
                SpinBox { id:seconds; from:0;to:30;value:0 }
                Text { text:"s"; color:Theme.muted }
                Pill { label:"New"; available:!editor.waiting; onClicked:editor.send("retake",{mode:["screen","screenshot","window"][modeBox.currentIndex],delay:seconds.value}) }
                Pill { label:"×"; onClicked:editor.send("cancel") }
            }
            Rectangle {
                Layout.fillWidth:true; Layout.fillHeight:true; color:Theme.bg;radius:12
                Image {
                    id:photo; anchors.fill:parent; anchors.margins:6
                    source:editor.frame.url||""; cache:false; fillMode:Image.PreserveAspectFit
                }
                Canvas {
                    id:sketch; anchors.centerIn:parent; width:photo.paintedWidth;height:photo.paintedHeight
                    onPaint:{
                        const c=getContext("2d"), pts=editor.points
                        c.clearRect(0,0,width,height)
                        if(!pts.length)return
                        const scale=width/editor.frame.w, a=pts[0], b=pts[pts.length-1]
                        c.save(); c.scale(scale,scale);c.strokeStyle=editor.ink;c.fillStyle="#101014"
                        c.lineWidth=weight.value;c.lineJoin="round"
                        if(editor.tool==="Highlight"){c.globalAlpha=.38;c.lineWidth=Math.max(10,4*weight.value)}
                        if(editor.tool==="Redact")c.fillRect(a[0],a[1],b[0]-a[0],b[1]-a[1])
                        else if(["Box","Crop"].includes(editor.tool))c.strokeRect(a[0],a[1],b[0]-a[0],b[1]-a[1])
                        else{
                            c.beginPath();c.moveTo(a[0],a[1])
                            if(editor.tool==="Arrow")c.lineTo(b[0],b[1])
                            else for(let pt of pts)c.lineTo(pt[0],pt[1])
                            c.stroke()
                        }
                        c.restore()
                    }
                    MouseArea {
                        id:canvasHit;anchors.fill:parent;cursorShape:Qt.CrossCursor
                        enabled:!editor.waiting && photo.status===Image.Ready
                        function point(m){return [Math.floor(m.x*editor.frame.w/width),Math.floor(m.y*editor.frame.h/height)]}
                        onPressed:m=>{editor.forceActiveFocus();editor.points=[point(m)];sketch.requestPaint()}
                        onPositionChanged:m=>{if(pressed){editor.points.push(point(m));sketch.requestPaint()}}
                        onReleased:m=>{
                            editor.points.push(point(m))
                            editor.send("stroke",{tool:editor.tool,color:editor.ink,size:weight.value,points:editor.points})
                        }
                        onCanceled:{editor.points=[];sketch.requestPaint()}
                    }
                }
            }
            RowLayout {
                Layout.alignment:Qt.AlignHCenter; spacing:5
                Repeater {
                    model:["Pen","Highlight","Arrow","Box","Redact","Crop"]
                    Pill { required property string modelData; label:modelData; compact:true; selected:editor.tool===modelData; onClicked:editor.tool=modelData }
                }
                SpinBox { id:weight; from:1;to:48;value:5; Layout.preferredWidth:92 }
                Rectangle { width:20;height:20;radius:5;color:editor.ink }
                TextField {
                    id:hex; Layout.preferredWidth:84; text:editor.ink
                    validator:RegularExpressionValidator {regularExpression:/#[a-fA-F0-9]{6}/}
                    onTextEdited:if(acceptableInput)editor.ink=text
                }
                Pill { label:editor.compact?"↶":"↶ Undo"; compact:true; available:!!editor.frame.undo; onClicked:editor.send("undo") }
                Pill { label:editor.compact?"↷":"↷ Redo"; compact:true; available:!!editor.frame.redo; onClicked:editor.send("redo") }
            }
            RowLayout {
                Layout.fillWidth:true
                Repeater {
                    model:[Theme.accent.toString(),"#ff536b","#ffe555","#5be0ac","#71afff","#ffffff","#101014"]
                    Rectangle {
                        required property string modelData
                        implicitWidth:22;implicitHeight:22;radius:7;color:modelData;visible:!editor.naming
                        border.color:Theme.border
                        MouseArea { anchors.fill:parent;onClicked:{editor.ink=modelData;hex.text=modelData} }
                    }
                }
                TextField { id:nameField; visible:editor.naming; Layout.fillWidth:true; placeholderText:"Filename in Pictures/Screenshots"; onAccepted:editor.send("as",{name:text}) }
                Text { visible:!editor.naming; Layout.fillWidth:true; elide:Text.ElideRight; color:Theme.muted; text:editor.frame.w?editor.frame.w+" × "+editor.frame.h:"" }
                Pill { label:editor.naming?"Cancel":"Save as…"; onClicked:{editor.naming=!editor.naming;if(editor.naming)nameField.forceActiveFocus()} }
                Pill { label:"Save"; onClicked:editor.send(editor.naming?"as":"save",{name:nameField.text}) }
                Pill { label:"Copy image"; visible:!editor.naming; onClicked:editor.send("copy") }
                Pill { label:"Save + copy"; visible:!editor.naming; selected:true; onClicked:editor.send("both") }
            }
            Text { visible:!!editor.error; text:editor.error; color:Theme.accent }
        }
    }
}
