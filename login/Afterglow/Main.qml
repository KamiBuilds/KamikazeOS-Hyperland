import QtQuick 2.15
import QtQuick.Controls.Basic

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#15212b"
    property bool busy: false
    property date now: new Date()
    property var editor: password
    readonly property real unit: Math.min(1.25, Math.max(0.75, height / 1000))
    readonly property color accent: "#ffbc8f"
    Timer { interval: 1000; repeat: true; running: true; onTriggered: root.now = new Date() }

    function submit() {
        if (busy || !user.text.trim() || sessions.currentIndex < 0) return
        busy = true
        error.text = ""
        reveal.checked = false
        keys.active = false
        sddm.login(user.text.trim(), password.text, sessions.currentIndex)
        password.clear()
    }
    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            error.text = "Sign-in failed. Try again."
            password.forceActiveFocus()
        }
    }
    Component.onCompleted: (user.text ? password : user).forceActiveFocus()

    Image { anchors.fill: parent; source: "2b.jpg"; fillMode: Image.PreserveAspectCrop }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: "#aa091521" }
            GradientStop { position: 0.24; color: "#98091420" }
            GradientStop { position: 0.68; color: "#00091420" }
        }
    }
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.4; color: "transparent" }
            GradientStop { position: 1; color: "#99060f18" }
        }
    }

    component LabelText: Text {
        color: "#f6f9fc"
        font.pixelSize: Math.round(14 * root.unit)
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignHCenter
        elide: Text.ElideRight
    }
    component Field: TextField {
        width: form.width
        height: 42 * root.unit
        color: "white"
        placeholderTextColor: "#c5d0da"
        horizontalAlignment: TextInput.AlignHCenter
        leftPadding: height
        rightPadding: height
        font.pixelSize: 16 * root.unit
        readOnly: root.busy
        onActiveFocusChanged: if (activeFocus) root.editor = this
        background: Rectangle {
            radius: height / 2
            color: "#55111a23"
            border.width: parent.activeFocus ? 2 : 1
            border.color: parent.activeFocus ? root.accent : "#b2d8e2eb"
        }
        Canvas {
            x: 14 * root.unit
            anchors.verticalCenter: parent.verticalCenter
            width: 18 * root.unit
            height: width
            onPaint: {
                var c = getContext("2d")
                c.reset()
                c.scale(width/20,height/20)
                c.strokeStyle = "white"
                c.lineWidth = 1.5
                c.beginPath()
                if (parent === user) {
                    c.arc(10,6,3.4,0,Math.PI*2)
                    c.moveTo(3,18)
                    c.bezierCurveTo(3,9,17,9,17,18)
                } else {
                    c.rect(4,9,12,9)
                    c.arc(10,9,4,Math.PI,2*Math.PI)
                }
                c.stroke()
            }
        }
    }
    component Power: Button {
        required property string kind
        width: 86 * root.unit
        height: 70 * root.unit
        padding: 2
        background: Item {}
        contentItem: Item {
            Rectangle {
                anchors.horizontalCenter: parent.horizontalCenter
                width: 38 * root.unit
                height: width
                radius: width/2
                color: parent.parent.hovered ? "#44ffffff" : "#19000000"
                border.color: parent.parent.visualFocus ? root.accent : "#c2dae6ef"
                Canvas {
                    anchors.fill: parent
                    onPaint: {
                        var c = getContext("2d")
                        c.reset()
                        c.scale(width/38,height/38)
                        c.strokeStyle = "white"
                        c.lineWidth = 1.6
                        c.lineCap = "round"
                        c.beginPath()
                        var action = parent.parent.parent.kind
                        if (action === "sleep") {
                            c.moveTo(16,12); c.lineTo(16,26)
                            c.moveTo(22,12); c.lineTo(22,26)
                        } else if (action === "restart") {
                            c.arc(19,19,9,-0.45,5.25)
                            c.lineTo(22,6); c.moveTo(24,11); c.lineTo(19,13)
                        } else {
                            c.arc(19,20,8,-0.98,4.12)
                            c.moveTo(19,9); c.lineTo(19,19)
                        }
                        c.stroke()
                    }
                }
            }
            LabelText { anchors.bottom: parent.bottom; width: parent.width; text: parent.parent.text; font.pixelSize: 12 * root.unit }
        }
    }

    Item {
        id: form
        width: Math.min(root.width - 36, 364 * root.unit)
        x: Math.max(18, root.width * 0.18 - width/2)
        height: root.height - (keys.item ? keys.item.height : 0)
        Column {
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.max(4, form.height * 0.245 - height/2)
            visible: !keys.active && form.height > 490
            LabelText { anchors.horizontalCenter: parent.horizontalCenter; text: "Welcome!"; font.pixelSize: 49 * root.unit; font.weight: Font.Light }
            LabelText { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatTime(root.now,"HH:mm"); font.pixelSize: 44 * root.unit; font.weight: Font.Light }
            LabelText { anchors.horizontalCenter: parent.horizontalCenter; text: Qt.formatDate(root.now,"dddd, MMMM d, yyyy") }
        }
        Column {
            id: fields
            width: parent.width
            y: Math.max(4, Math.min(form.height * (keys.active ? 0.22 : 0.455), form.height - height - (controls.visible ? controls.height + 28 : 10)))
            Field { id: user; text: userModel.lastUser || ""; placeholderText: "Username"; onAccepted: password.forceActiveFocus() }
            Item { width: 1; height: 14 * root.unit }
            Field {
                id: password
                placeholderText: "Password"
                echoMode: reveal.checked ? TextInput.Normal : TextInput.Password
                onAccepted: root.submit()
            }
            CheckBox {
                id: reveal
                height: 34 * root.unit
                text: "Show password"
                indicator: Rectangle {
                    width: 13 * root.unit; height: width; radius: 3
                    anchors.verticalCenter: parent.verticalCenter
                    color: reveal.checked ? root.accent : "#35000000"
                    border.color: reveal.visualFocus ? root.accent : "white"
                    LabelText { anchors.centerIn: parent; text: reveal.checked ? "✓" : ""; color: "#172230" }
                }
                contentItem: LabelText { text: reveal.text; leftPadding: 18 * root.unit; font.pixelSize: 13 * root.unit }
            }
            LabelText { id: error; width: parent.width; height: Math.max(23, Math.min( 60 * root.unit, form.height * 0.067 )); color: "#ffd1b6" }
            Button {
                id: login
                width: parent.width; height: 40 * root.unit
                enabled: !root.busy && user.text.trim().length && sessions.currentIndex >= 0
                text: root.busy ? "Signing in…" : "Login"
                background: Rectangle {
                    radius: height / 2
                    color: login.down ? "#88ffffff" : login.hovered ? "#60ffffff" : "#38ffffff"
                    border.color: login.visualFocus ? root.accent : "#36ffffff"
                }
                contentItem: LabelText { text: login.text; font.pixelSize: 16 * root.unit }
                onClicked: root.submit()
            }
            ComboBox {
                id: sessions
                width: parent.width; height: 34 * root.unit
                model: sessionModel
                textRole: "name"
                currentIndex: count ? Math.max(0, Math.min(count-1, sessionModel.lastIndex)) : -1
                background: Rectangle { radius: 8; color: sessions.visualFocus || sessions.hovered ? "#44000000" : "transparent" }
                indicator: Item {}
                contentItem: LabelText {
                    horizontalAlignment: Text.AlignLeft
                    text: sessions.count ? "Session:  " + sessions.displayText + "  ▾" : "No sessions available"
                }
                popup: Popup {
                    y: -height
                    width: sessions.width
                    height: Math.min(200, list.contentHeight+12, form.height*0.52)
                    padding: 6
                    background: Rectangle { color: "#f21a2733"; radius: 12; border.color: "#66ffffff" }
                    contentItem: ListView {
                        id: list
                        clip: true
                        model: sessions.delegateModel
                        currentIndex: sessions.highlightedIndex
                    }
                }
                delegate: ItemDelegate {
                    width: sessions.width-12
                    text: model.name
                    contentItem: LabelText { text: parent.text; horizontalAlignment: Text.AlignLeft }
                    background: Rectangle { radius: 7; color: sessions.highlightedIndex === index ? "#526377" : "transparent" }
                }
            }
        }
        Column {
            id: controls
            visible: !keys.active
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 12 * root.unit
            spacing: Math.min(32, form.height * 0.025)
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                Power { text: "Suspend"; kind: "sleep"; visible: sddm.canSuspend; onClicked: sddm.suspend() }
                Power { text: "Reboot"; kind: "restart"; visible: sddm.canReboot; onClicked: sddm.reboot() }
                Power { text: "Shutdown"; kind: "off"; visible: sddm.canPowerOff; onClicked: sddm.powerOff() }
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Virtual keyboard"
                background: Item {}
                contentItem: LabelText { text: parent.text; font.underline: parent.hovered || parent.visualFocus }
                onClicked: keys.active = true
            }
        }
    }
    component KeyCap: Button {
        focusPolicy: Qt.NoFocus
        contentItem: LabelText { text: parent.text }
        background: Rectangle { anchors.fill: parent; anchors.margins: 2; radius: 7; color: parent.down ? "#805d49" : parent.hovered ? "#495c70" : "#304052" }
    }
    Loader {
        id: keys
        active: false
        anchors.bottom: parent.bottom
        width: root.width
        sourceComponent: Rectangle {
            color: "#ef121f2b"
            height: Math.min(280, root.height*0.4)
            property bool shifted: false
            id: board
            Column {
                anchors.centerIn: parent
                Repeater {
                    model: board.shifted ? ["~!@#$%^&*()_+", "QWERTYUIOP{}|", "ASDFGHJKL:\"", "ZXCVBNM<>?"] :
                        ["\x601234567890-=", "qwertyuiop[]\\", "asdfghjkl;'", "zxcvbnm,./"]
                    Row {
                        anchors.horizontalCenter: parent.horizontalCenter
                        Repeater {
                            model: modelData.split("")
                            KeyCap {
                                width: Math.min(58, root.width/13)
                                height: board.height/5
                                text: modelData
                                onClicked: board.typeKey(text)
                            }
                        }
                    }
                }
                Row {
                    anchors.horizontalCenter: parent.horizontalCenter
                    Repeater {
                        model: ["Shift", "Space", "Backspace", "Close"]
                        Button {
                            width: Math.min(160, root.width/4); height: board.height/5
                            text: modelData
                            onClicked: {
                                if (index === 0) board.shifted = !board.shifted
                                if (index === 1) board.typeKey(" ")
                                if (index === 2) board.typeKey("")
                                if (index === 3) keys.active = false
                            }
                        }
                    }
                }
            }
            function typeKey(key) {
                var f = root.editor
                if (root.busy) return
                f.forceActiveFocus()
                if (f.selectedText.length) f.remove(f.selectionStart, f.selectionEnd)
                else if (!key && f.cursorPosition) f.remove(f.cursorPosition-1, f.cursorPosition)
                if (key) f.insert(f.cursorPosition, key)
            }
        }
    }
}
