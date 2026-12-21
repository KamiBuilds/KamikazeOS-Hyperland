import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "."
Item {
    id:root
    property string targetKey:""
    onTargetKeyChanged:delay.stop()
    property bool keyChoice:available
    function nudge(direction) {
        pending=Math.min(maximum,Math.max(0,(delay.running?pending:level)+direction*5))
        delay.restart()
    }
    function activate(){nudge(1)}
    property real level:0
    property real maximum:100
    property real pending:0
    property bool available:true
    signal adjusted(real value)
    implicitHeight:30
    Slider {
        id:slider
        anchors.fill:parent
        from:0; to:Math.max(1,root.maximum); stepSize:1
        enabled:root.available
        value:root.level
        onMoved: { root.pending=value; delay.restart() }
        background:Rectangle {
            x:slider.leftPadding; y:slider.topPadding+slider.availableHeight/2-height/2
            width:slider.availableWidth; height:7; radius:4; color:Theme.border
            Rectangle { width:slider.visualPosition*parent.width; height:parent.height; radius:4; color:Theme.accent }
        }
        handle:Rectangle {
            x:slider.leftPadding+slider.visualPosition*(slider.availableWidth-width)
            y:slider.topPadding+slider.availableHeight/2-height/2
            implicitWidth:17; implicitHeight:17; radius:9; color:Theme.accent
            border.color:Theme.panel; border.width:2
        }
    }
    Timer { id:delay; interval:200; onTriggered:root.adjusted(root.pending) }
}
