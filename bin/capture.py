"""Private, in-memory screenshot editor for Hyprland."""
import io
import os
from pathlib import Path
import subprocess
import sys
import time
from PIL import Image, ImageDraw
import theme
from feedback import toast

def capture(region):
    args=['grim']
    if region:
        selection=subprocess.run(['slurp'],capture_output=True,text=True)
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
        if tool=='Box':
            draw.rectangle((min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])),outline=color,width=size)
        elif len(points)>1:
            draw.line(points,fill=color,width=size,joint='curve')
        else:
            x,y=a
            draw.ellipse((x-size//2,y-size//2,x+size//2,y+size//2),fill=color)
    return image

def export(image,save,copy):
    data=io.BytesIO()
    image.save(data,format='PNG')
    results=[]
    if save:
        folder=Path.home()/'Pictures'/'Screenshots'
        try:
            folder.mkdir(parents=True,exist_ok=True)
            with (folder/f'Kami-{time.time_ns()}.png').open('xb') as f:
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

def edit(original):
    from PyQt6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QPushButton,
                                QColorDialog,QSpinBox,QComboBox,QLabel)
    from PyQt6.QtGui import QColor,QImage,QPainter,QShortcut,QKeySequence
    from PyQt6.QtCore import Qt,QRect
    app=QApplication([sys.argv[0]])
    colors=theme.state()
    strokes=[]
    class Canvas(QWidget):
        ink=colors['accent']
        drawing=False
        def frame(self):
            scale=min(self.width()/original.width,self.height()/original.height)
            w,h=max(1,int(original.width*scale)),max(1,int(original.height*scale))
            return QRect((self.width()-w)//2,(self.height()-h)//2,w,h)
        def point(self,e):
            f=self.frame()
            return (min(original.width-1,max(0,int((e.position().x()-f.x())*original.width/f.width()))),
                    min(original.height-1,max(0,int((e.position().y()-f.y())*original.height/f.height()))))
        def mousePressEvent(self,e):
            if e.button()==Qt.MouseButton.LeftButton and self.frame().contains(e.pos()):
                self.drawing=True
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
        def paintEvent(self,e):
            image=render(original,strokes)
            data=image.tobytes()
            preview=QImage(data,image.width,image.height,image.width*3,QImage.Format.Format_RGB888)
            painter=QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawImage(self.frame(),preview)
            painter.end()
    win=QWidget()
    win.setWindowTitle('KamikazeOS  /  Capture')
    win.resize(1080,680)
    win.setStyleSheet("""
        QWidget {{background:{panel};color:{fg};font-size:14px}}
        QPushButton,QSpinBox,QComboBox {{background:{surface};padding:8px 12px;border:1px solid {border};border-radius:9px}}
        QPushButton:hover {{border-color:{accent}}}
        QPushButton#primary {{background:{accent};color:{on};font-weight:bold}}
        QLabel {{color:{accent};font-weight:bold}}
    """.format(**colors))
    layout=QVBoxLayout(win)
    layout.setContentsMargins(16,16,16,16)
    top=QHBoxLayout()
    layout.addLayout(top)
    top.addWidget(QLabel('CAPTURE'))
    top.addStretch()
    tools=QComboBox()
    tools.addItems(['Pen','Box'])
    top.addWidget(tools)
    weight=QSpinBox()
    weight.setRange(1,48)
    weight.setValue(5)
    weight.setSuffix(' px')
    top.addWidget(weight)
    canvas=Canvas()
    canvas.setCursor(Qt.CursorShape.CrossCursor)
    layout.addWidget(canvas,1)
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
    def undo():
        canvas.drawing=False
        if strokes:strokes.pop()
        canvas.update()
    swatch=button(top,'Color',choose)
    button(top,'Undo',undo,'Ctrl+Z')
    button(top,'Cancel',win.close,'Esc')
    bottom=QHBoxLayout()
    layout.addLayout(bottom)
    status=QLabel(f'{original.width} × {original.height}')
    bottom.addWidget(status)
    bottom.addStretch()
    def finish(save,copy):
        result=export(render(original,strokes),save,copy)
        if 'failed' in result:
            status.setText(result)
        else:
            win.close()
            toast(result)
    button(bottom,'Save',lambda:finish(True,False),'Ctrl+S')
    button(bottom,'Copy image',lambda:finish(False,True),'Ctrl+C')
    button(bottom,'Save + copy',lambda:finish(True,True),'Ctrl+Return').setObjectName('primary')
    win.show()
    app.exec()

if __name__=='__main__':
    os.umask(0o077)
    try:
        shot=capture(sys.argv[1:] == ['screenshot'])
        if shot is not None:edit(shot)
    except (OSError,subprocess.SubprocessError,ImportError):
        toast('Capture failed · Check grim, slurp and PyQt6')
        raise
