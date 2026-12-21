import QtQuick

// A tilted viewport slides over a stationary, counter-rotated image.
Item {
    id: scene
    property url wanted
    property color tint
    property real progress: 0
    readonly property real angle: GraphicsInfo.api===GraphicsInfo.Software ? 0 : 14
    property real span: Math.sqrt(width*width+height*height)+6
    function loadNext() {
        if (!wanted.toString() || sweep.running || wanted==back.source) return
        front.source=wanted
        if (front.status===Image.Ready && !sweep.running) begin()
    }
    function begin() {
        if (front.source!=wanted || sweep.running) return
        if (!back.source.toString()) back.source=front.source
        else if (back.source!=front.source) sweep.start()
    }
    onWantedChanged: Qt.callLater(loadNext)
    Component.onCompleted: Qt.callLater(loadNext)
    Image {
        id:back
        anchors.fill:parent
        fillMode: Image.PreserveAspectCrop
        sourceSize: Qt.size(scene.width,scene.height)
    }
    Item {
        anchors.centerIn:parent
        width:scene.span; height:width; rotation:scene.angle
        visible:scene.progress>0
        Item {
            width:parent.width*scene.progress; height:parent.height; clip:true
            Image {
                id:front
                asynchronous:true
                x:(scene.span-width)/2; y:(scene.span-height)/2
                width:scene.width; height:scene.height; rotation:-scene.angle
                fillMode:Image.PreserveAspectCrop
                sourceSize: Qt.size(scene.width,scene.height)
                onStatusChanged:if(status===Image.Ready) scene.begin()
            }
            Rectangle {
                anchors.right:parent.right; height:parent.height; width:72
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position:0; color:"transparent" }
                    GradientStop { position:1; color:scene.tint }
                }
                opacity:0.23
            }
            Rectangle { anchors.right:parent.right; width:2; height:parent.height; color:scene.tint }
        }
    }
    NumberAnimation {
        id:sweep; target:scene; property:"progress"; from:0; to:1
        duration:820; easing.type:Easing.InOutCubic
        onFinished:{
            back.source=front.source
            scene.progress=0
            Qt.callLater(scene.loadNext)
        }
    }
}
