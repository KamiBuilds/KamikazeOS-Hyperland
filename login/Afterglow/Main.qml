import QtQuick 2.15
import QtQuick.Controls 2.15
Rectangle {
    id:root
    width:1920; height:1080; color:"#10141e"
    Image { anchors.fill:parent; source:"2b.jpg"; fillMode:Image.PreserveAspectCrop }
    Rectangle { anchors.fill:parent; gradient:Gradient { orientation:Gradient.Horizontal; GradientStop { position:0; color:"#ba080e1a" } GradientStop { position:0.74; color:"#00080e1a" } } }
    property bool busy:false
    function submit(){
        if(busy || !user.text || sessions.currentIndex<0) return
        busy=true; error.text=""
        sddm.login(user.text,password.text,sessions.currentIndex)
        password.clear()
    }
    Connections {
        target:sddm
        function onLoginFailed(){root.busy=false;error.text="Sign-in failed. Try again.";password.forceActiveFocus()}
    }
    Rectangle {
        width:Math.min(420,parent.width-36);height:494
        x:Math.max(18,Math.min(parent.width*0.135,parent.width-width-18));anchors.verticalCenter:parent.verticalCenter
        radius:24;color:"#da111926";border.color:"#546479"
        Column {
            anchors.fill:parent;anchors.margins:36;spacing:15
            Text { text:"K A M I K A Z E   /   O S";color:"#aaceec";font.pixelSize:14;font.bold:true }
            Text { id:clock;text:Qt.formatTime(new Date(),"HH:mm");color:"#f1f5ff";font.pixelSize:66;font.weight:Font.Light
                Timer {interval:1000;repeat:true;running:true;onTriggered:clock.text=Qt.formatTime(new Date(),"HH:mm")}
            }
            Text { text:"Welcome back";color:"#c8d7e9";font.pixelSize:20 }
            TextField {
                id:user; width:parent.width;height:46; text:userModel.lastUser || "";placeholderText:"Username";color:"white";placeholderTextColor:"#bdccdc"; leftPadding:14
                background:Rectangle {radius:9;color:"#263243";border.color:user.activeFocus?"#addefa":"#435368"}
                onAccepted:password.forceActiveFocus()
            }
            TextField {
                id:password;width:parent.width;height:46;placeholderText:"Password";echoMode:TextInput.Password;color:"white";placeholderTextColor:"#bdccdc";leftPadding:14
                background:Rectangle {radius:9;color:"#263243";border.color:password.activeFocus?"#addefa":"#435368"}
                onAccepted:root.submit()
            }
            ComboBox {id:sessions;width:parent.width;height:42;model:sessionModel;textRole:"name";currentIndex:Math.max(0,sessionModel.lastIndex)}
            Button {
                width:parent.width;height:46;enabled:!root.busy && sessions.count>0
                contentItem:Text { text:root.busy?"Signing in…":"Sign in    →";horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter;color:"#142131";font.bold:true }
                background:Rectangle {radius:10;color:"#b9dafa"}
                onClicked:root.submit()
            }
            Text {id:error;color:"#ffb3bb";font.pixelSize:14}
        }
    }
    Component.onCompleted: { if(user.text)password.forceActiveFocus();else user.forceActiveFocus() }
}
