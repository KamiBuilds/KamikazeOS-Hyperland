"""KamikazeOS Capture for Wayland."""
import io, math, json, tempfile
import os
from pathlib import Path
import subprocess
import sys
import time
from PIL import Image, ImageDraw
import theme
from feedback import toast

def capture(region):
    mode = 'screenshot' if region is True else 'screen' if region is False else region
    if theme.BASE.name=='kamikaze-plasma':
        flag={'screen':'-f','screenshot':'-r','window':'-a'}[mode]
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'capture.png'
            task=subprocess.run(['spectacle','-b','-n',flag,'-o',str(path)])
            if task.returncode or not path.is_file():
                if mode=='screenshot':return None
                raise OSError('Spectacle capture failed')
            with Image.open(path) as im:return im.convert('RGB')
    args=['grim']
    if mode=='window':
        win=json.loads(subprocess.check_output(['hyprctl','-j','activewindow'],timeout=3))
        if not win.get('at') or not win.get('size'):return None
        x,y=map(int,win['at'])
        w,h=map(int,win['size'])
        args.extend(['-g',f'{x},{y} {w}x{h}'])
    elif mode=='screenshot':
        # slurp reads optional preset rectangles until EOF. Never share the live overlay pipe.
        selection=subprocess.run(['slurp'],stdin=subprocess.DEVNULL,capture_output=True,text=True)
        if selection.returncode or not selection.stdout.strip():
            return None
        args.extend(['-g',selection.stdout.strip()])
    raw=subprocess.check_output([*args,'-'],timeout=20)
    return Image.open(io.BytesIO(raw)).convert('RGB')

def render(original, strokes):
    image=original.copy()
    draw=ImageDraw.Draw(image)
    for tool,color,size,points in strokes:
        a,b=points[0],points[-1]
        box=(min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]))
        if tool=='Highlight':
            layer=Image.new('RGBA',image.size,(0,0,0,0))
            marker=ImageDraw.Draw(layer)
            marker.line(points if len(points)>1 else [a,a],fill=color+'60',width=max(10,4*size),joint='curve')
            image.paste(layer,mask=layer.getchannel('A'))
        elif tool=='Crop':
            if box[2]>box[0] and box[3]>box[1]:
                image=image.crop((box[0],box[1],box[2]+1,box[3]+1))
                draw=ImageDraw.Draw(image)
        elif tool=='Redact':
            draw.rectangle(box,fill='#101014')
        elif tool=='Arrow':
            angle=math.atan2(b[1]-a[1],b[0]-a[0])
            head=max(12,4*size)
            draw.line((a,b),fill=color,width=size)
            draw.polygon([b]+[(b[0]-head*math.cos(angle+d),b[1]-head*math.sin(angle+d)) for d in (-0.5,0.5)],fill=color)
        elif tool=='Box':
            draw.rectangle((min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])),outline=color,width=size)
        elif len(points)>1:
            draw.line(points,fill=color,width=size,joint='curve')
        else:
            x,y=a
            draw.ellipse((x-size//2,y-size//2,x+size//2,y+size//2),fill=color)
    return image

def export(image,save,copy,destination=None):
    data=io.BytesIO()
    image.save(data,format='PNG')
    results=[]
    if save:
        folder=destination.parent if destination else Path.home()/'Pictures'/'Screenshots'
        try:
            folder.mkdir(parents=True,exist_ok=True)
            with (destination or folder/f'Kami-{time.time_ns()}.png').open('xb') as f:
                f.write(data.getvalue())
            results.append('Saved')
        except OSError:
            results.append('Save failed')
    if copy:
        try:
            subprocess.run(['wl-copy','--type','image/png'],input=data.getvalue(),check=True,timeout=6)
            results.append('Copied as image')
        except (OSError,subprocess.SubprocessError):
            results.append('Copy failed')
    return '  ·  '.join(results)

def overlay(mode):
    # A single private editing session. Only explicit exports leave the runtime directory.
    def send(**data):
        print(json.dumps(data),flush=True)
    time.sleep(.25)
    original=capture(mode)
    if original is None:return
    current=original
    history=[]
    redo=[]
    with tempfile.TemporaryDirectory(prefix="kami-grab-",dir=os.environ.get("XDG_RUNTIME_DIR")) as folder:
        def preview():
            nonlocal revision
            path=Path(folder)/f"{revision%2}.png"
            revision+=1
            current.save(path,compress_level=1)
            send(url=path.as_uri(),w=current.width,h=current.height,undo=bool(history),redo=bool(redo))
        revision=0
        preview()
        for line in sys.stdin:
            msg=json.loads(line)
            op=msg["op"]
            if op=="cancel":return
            if op=="retake":
                time.sleep(.3+max(0,min(30,int(msg["delay"]))))
                shot=capture(msg["mode"])
                if shot is not None:
                    current=original=shot
                    history.clear()
                    redo.clear()
            elif op=="stroke":
                points=[(max(0,min(current.width-1,int(x))),max(0,min(current.height-1,int(y)))) for x,y in msg["points"]]
                stroke=(msg["tool"],msg["color"],max(1,min(48,int(msg["size"]))),points)
                current=render(current,[stroke])
                history.append(stroke)
                redo.clear()
            elif op=="undo" and history:
                redo.append(history.pop())
                current=render(original,history)
            elif op=="redo" and redo:
                history.append(redo.pop())
                current=render(current,[history[-1]])
            elif op in ("save","copy","both","as"):
                dest=None
                if op=="as":
                    name=msg.get("name","").strip()
                    if not name or Path(name).name!=name or name in (".",".."):
                        send(error="Enter a PNG filename without folders.")
                        continue
                    dest=Path.home()/"Pictures"/"Screenshots"/(name if name.lower().endswith(".png") else name+".png")
                result=export(current,op!="copy",op in ("copy","both"),dest)
                if "failed" in result:
                    send(error=result+" · Check filename or clipboard")
                    continue
                send(done=result)
                return
            preview()

def edit(original):
    from PyQt6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QPushButton,
                                QColorDialog,QFileDialog,QMessageBox,QSpinBox,QComboBox,QLabel)
    from PyQt6.QtGui import QColor,QImage,QPainter,QShortcut,QKeySequence
    from PyQt6.QtCore import Qt,QRect,QTimer
    app=QApplication([sys.argv[0]])
    colors=theme.state()
    strokes=[]
    undone=[]
    current=original
    class Canvas(QWidget):
        ink=colors['accent']
        drawing=False
        def frame(self):
            scale=min(self.width()/current.width,self.height()/current.height)
            w,h=max(1,int(current.width*scale)),max(1,int(current.height*scale))
            return QRect((self.width()-w)//2,(self.height()-h)//2,w,h)
        def point(self,e):
            f=self.frame()
            return (min(current.width-1,max(0,int((e.position().x()-f.x())*current.width/f.width()))),
                    min(current.height-1,max(0,int((e.position().y()-f.y())*current.height/f.height()))))
        def mousePressEvent(self,e):
            if e.button()==Qt.MouseButton.LeftButton and self.frame().contains(e.pos()):
                self.drawing=True
                undone.clear()
                strokes.append((tools.currentText(),self.ink,weight.value(),[self.point(e)]))
                self.update()
        def mouseMoveEvent(self,e):
            if self.drawing:
                strokes[-1][-1].append(self.point(e))
                self.update()
        def mouseReleaseEvent(self,e):
            if self.drawing:
                if self.point(e)!=strokes[-1][-1][-1]:self.mouseMoveEvent(e)
                self.drawing=False
                rebuild()
        def paintEvent(self,e):
            image=current
            if self.drawing:
                tool,color,size,points=strokes[-1]
                image=render(current,[('Box' if tool=='Crop' else tool,color,size,points)])
            data=image.tobytes()
            preview=QImage(data,image.width,image.height,image.width*3,QImage.Format.Format_RGB888)
            painter=QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(self.frame(),preview)
            painter.end()
    win=QWidget()
    win.setWindowTitle('KamikazeOS  /  Capture')
    win.resize(1120,760)
    win.setStyleSheet("""
        QWidget {{background:{panel};color:{fg};font-size:14px}}
        QPushButton,QSpinBox,QComboBox {{background:{surface};padding:8px 12px;border:1px solid {border};border-radius:9px}}
        QPushButton:hover {{border-color:{accent};color:{accent}}}
        QPushButton:checked {{background:{accent};color:{on}}}
        QWidget#tools {{background:{surface};border:1px solid {border};border-radius:16px}}
        QWidget#tools QPushButton {{padding:7px 8px;border-color:transparent}}
        QWidget#tools QPushButton:hover {{border-color:{accent}}}
        QWidget#tools QPushButton:checked {{background:{accent};color:{on}}}
        QWidget#preview {{background:{bg};border-radius:14px}}
        QPushButton#primary {{background:{accent};color:{on};font-weight:bold}}
        QLabel {{color:{accent};font-weight:bold}}
    """.format(**colors))
    layout=QVBoxLayout(win)
    layout.setContentsMargins(14,12,14,12)
    layout.setSpacing(10)
    top=QHBoxLayout()
    layout.addLayout(top)
    top.addWidget(QLabel('K /   CAPTURE'))
    top.addStretch()
    modes=QComboBox()
    modes.addItems(['Full screen','Region','Active window'])
    modes.setCurrentIndex({'screen':0,'screenshot':1,'window':2}.get(sys.argv[-1],0))
    top.addWidget(modes)
    delay=QSpinBox()
    delay.setRange(0,30)
    delay.setSuffix(' s')
    top.addWidget(delay)
    tools=QComboBox(win)
    tools.hide()
    tools.addItems(['Pen','Highlight','Arrow','Box','Redact','Crop'])
    weight=QSpinBox()
    weight.setRange(1,48)
    weight.setValue(5)
    weight.setSuffix(' px')

    canvas=Canvas()
    canvas.setCursor(Qt.CursorShape.CrossCursor)
    canvas.setObjectName('preview')
    layout.addWidget(canvas,1)
    toolbar=QWidget()
    toolbar.setObjectName('tools')
    bar=QHBoxLayout(toolbar)
    bar.setContentsMargins(9,7,9,7)
    bar.setSpacing(5)
    layout.addWidget(toolbar,0,Qt.AlignmentFlag.AlignHCenter)
    def button(row,label,fn,key=None):
        b=QPushButton(label)
        row.addWidget(b)
        b.clicked.connect(lambda:fn())
        if key:QShortcut(QKeySequence(key),win).activated.connect(fn)
        return b
    def choose():
        color=QColorDialog.getColor(QColor(canvas.ink),win)
        if color.isValid():
            canvas.ink=color.name()
            swatch.setStyleSheet('border:2px solid '+canvas.ink)
    def rebuild():
        nonlocal current
        current=render(original,strokes)
        status.setText(f'{current.width} × {current.height}   ·   PNG')
        canvas.update()
    def undo():
        canvas.drawing=False
        if strokes:undone.append(strokes.pop())
        rebuild()
    def redo():
        if not canvas.drawing and undone:strokes.append(undone.pop())
        rebuild()
    def retake():
        if strokes and QMessageBox.question(win,'New capture','Discard these edits?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        win.hide()
        QTimer.singleShot(450+delay.value()*1000,take)
    def take():
        nonlocal original
        try:
            shot=capture(['screen','screenshot','window'][modes.currentIndex()])
            if shot is not None:
                original=shot
                strokes.clear()
                undone.clear()
                rebuild()
        except (OSError,ValueError,subprocess.SubprocessError):
            status.setText('Capture failed')
        finally:win.show()
    button(top,'＋ New capture',retake,'Ctrl+N')
    button(top,'×',win.close,'Esc')
    choices=[]
    def select(i):
        tools.setCurrentIndex(i)
        for j,btn in enumerate(choices):btn.setChecked(i==j)
    for i,icon in enumerate(['✎','▥','↗','□','▰','⌗']):
        btn=button(bar,icon+'  '+tools.itemText(i),lambda i=i:select(i))
        btn.setToolTip(tools.itemText(i))
        btn.setCheckable(True)
        choices.append(btn)
    select(0)
    bar.addSpacing(6)
    bar.addWidget(weight)
    swatch=button(bar,'Color',choose)
    bar.addSpacing(6)
    button(bar,'↶ Undo',undo,'Ctrl+Z')
    button(bar,'↷ Redo',redo,'Ctrl+Shift+Z')
    from PyQt6.QtCore import QEvent, QObject
    class ResizeTools(QObject):
        def eventFilter(self,obj,event):
            if event.type()==QEvent.Type.Resize:
                for i,btn in enumerate(choices):
                    symbol=['✎','▥','↗','□','▰','⌗'][i]
                    btn.setText(symbol if win.width()<935 else symbol+'  '+tools.itemText(i))
            return False
    resizeTools=ResizeTools()
    win.installEventFilter(resizeTools)
    swatch.setStyleSheet('border:2px solid '+canvas.ink)
    bottom=QHBoxLayout()
    layout.addLayout(bottom)
    status=QLabel(f'{current.width} × {current.height}')
    bottom.addWidget(status)
    bottom.addStretch()
    def finish(save,copy,ask=False):
        destination=None
        if ask:
            name=QFileDialog.getSaveFileName(win,'Save a new PNG',str(Path.home()/'Pictures'/'Capture.png'),'PNG (*.png)')[0]
            if not name:return
            destination=Path(name if name.lower().endswith('.png') else name+'.png')
            if destination.exists():
                status.setText('Choose an unused filename')
                return
        result=export(current,save,copy,destination)
        if 'failed' in result:
            status.setText(result)
        else:
            win.close()
            toast(result)
    button(bottom,'Save as…',lambda:finish(True,False,True),'Ctrl+Shift+S')
    button(bottom,'Save',lambda:finish(True,False),'Ctrl+S')
    button(bottom,'Copy image',lambda:finish(False,True),'Ctrl+C')
    button(bottom,'Save + copy',lambda:finish(True,True),'Ctrl+Return').setObjectName('primary')
    win.show()
    app.exec()

if __name__=='__main__':
    os.umask(0o077)
    try:
        if sys.argv[1]=="overlay":
            overlay(sys.argv[2])
            sys.exit(0)
        shot=capture(sys.argv[1])
        if shot is not None:edit(shot)
    except (OSError,subprocess.SubprocessError,ImportError):
        toast('Capture failed · Check capture tools and PyQt6')
        raise
