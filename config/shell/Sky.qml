import QtQuick
import "."

// A tinted landscape with a time-of-day sky and weather in the foreground.
Canvas {
    id:sky
    required property var forecast
    required property bool active
    property real phase:0
    property color accent:Theme.accent
    property color ground:Theme.panel
    onForecastChanged:requestPaint()
    onAccentChanged:requestPaint()
    onGroundChanged:requestPaint()
    onVisibleChanged:if(visible)requestPaint()
    Timer {
        running:sky.active && sky.visible
        repeat:true; interval:66
        onTriggered:{ sky.phase=(sky.phase+1)%1200; sky.requestPaint() }
    }
    onPaint:{
        if(!available || !forecast || width<=0 || height<=0)return
        const c=getContext("2d"), t=phase, w=width, h=height
        const night=forecast.night, condition=forecast.summary
        const sunny=condition==="Clear" || condition==="Mostly clear"
        const snow=condition==="Snow", storm=condition==="Thunderstorms"
        const rain=storm || ["Rain","Drizzle","Showers","Freezing rain"].includes(condition)
        const cold=forecast.temp<=2 || snow || condition==="Freezing rain"
        c.clearRect(0,0,w,h)
        c.save()
        c.scale(w/180,h/126)
        function circle(x,y,r,color) {
            c.beginPath(); c.arc(x,y,r,0,Math.PI*2); c.fillStyle=color; c.fill()
        }
        function line(x,y,x2,y2,color,size) {
            c.beginPath();c.moveTo(x,y);c.lineTo(x2,y2)
            c.strokeStyle=color;c.lineWidth=size;c.stroke()
        }
        function cloud(x,y,s,color) {
            c.save();c.translate(x,y);c.scale(s,s)
            circle(-23,0,13,color);circle(-4,-9,22,color)
            circle(16,-4,16,color);circle(28,2,11,color)
            c.fillStyle=color;c.fillRect(-23,-2,51,15);c.restore()
        }
        const shade=c.createLinearGradient(0,0,0,126)
        shade.addColorStop(0,night?"#122042":storm?"#363553":cold?"#5488ab":sunny?"#469ad4":"#506886")
        shade.addColorStop(1,night?"#735684":cold?"#e2f5ff":sunny?"#ffdb98":"#acc7dc")
        c.fillStyle=shade;c.fillRect(0,0,180,126)
        if(night) {
            for(let i=0;i<18;i++)circle((i*71)%180,(i*31)%73,0.9,"#dbe9ff")
        }
        if(sunny || condition==="Partly cloudy") {
            const x=114,y=43+Math.sin(t*Math.PI/150)*2
            for(let r=38;r>18;r-=5)circle(x,y,r,"rgba(255,235,167,0.09)")
            circle(x,y,18,night?"#eaf6ff":"#ffdf76")
            if(night)circle(x+7,y-5,16,"#30365b")
            else for(let j=0;j<10;j++){
                const a=j*Math.PI/5+t*Math.PI/600
                line(x+24*Math.cos(a),y+24*Math.sin(a),x+29*Math.cos(a),y+29*Math.sin(a),"#fff5b4",2)
            }
        }
        if(!sunny || condition==="Mostly clear"){
            cloud(66+8*Math.sin(t*Math.PI/150),39,0.65,night?"#7886a7":"#99b1c9")
            cloud(121+9*Math.cos(t*Math.PI/200),55,1,storm?"#758198":night?"#adb5ce":"#e6eff9")
        }
        for(let i=0;i<2;i++){
            c.fillStyle=i===0?"#536a83":ground.toString()
            c.beginPath();c.moveTo(0,126)
            for(let x=0;x<=180;x+=3)c.lineTo(x,96+i*16+8*Math.sin(x/20+i*4)+3*Math.cos(x/10))
            c.lineTo(180,126);c.closePath();c.fill()
        }
        if(cold){
            c.fillStyle="#effbff";c.beginPath();c.moveTo(98,86);c.lineTo(125,52);c.lineTo(154,90)
            c.lineTo(132,75);c.lineTo(125,84);c.lineTo(117,74);c.fill()
        }
        if(condition==="Fog")for(let j=0;j<4;j++){
            const start=64+14*Math.sin(t*Math.PI/100+j)
            line(start,55+10*j,start+84,55+10*j,"#c6daea",3)
        }
        if(rain || snow)for(let k=0;k<(condition==="Drizzle"?10:23);k++){
            const y=(k*23+t*(snow?0.5:2.5))%60, x=67+(k*71+13*k*k)%112-y/5
            if(snow)circle(x+4*Math.sin(t*Math.PI/60+k),62+y,1.8,"#fff")
            else line(x,63+y,x-2,70+y,"#a3dfff",1.6)
        }
        if(storm){
            c.beginPath();c.moveTo(118,56);c.lineTo(101,83);c.lineTo(115,81)
            c.lineTo(105,103);c.lineTo(132,73);c.lineTo(118,74);c.lineTo(130,56)
            c.fillStyle="#ffe396";c.fill()
        }
        const fade=c.createLinearGradient(0,0,75,0)
        fade.addColorStop(0,ground.toString());fade.addColorStop(1,"rgba(0,0,0,0)")
        c.fillStyle=fade;c.fillRect(0,0,75,126)
        c.restore()
    }
}
