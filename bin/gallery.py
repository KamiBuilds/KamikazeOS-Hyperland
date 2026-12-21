#!/usr/bin/env python3
import os,sys,pathlib,tempfile,hashlib,subprocess,urllib.parse,ssl,http.client,ipaddress,socket,warnings
from PIL import Image,ImageOps
import theme
BASE=theme.BASE
LIMIT=32*1024*1024
# When a managed HTTPS proxy handles DNS, allow only these exact public origins.
PROXY_HOSTS={'images.wallpapersden.com','images.hdqwalls.com','4kwallpapers.com','www.pixiewall.com','backiee.com'}
def proxy_image(url,u):
    if (u.hostname not in PROXY_HOSTS or u.netloc not in (u.hostname,u.hostname+':443')
        or not (os.getenv('https_proxy') or os.getenv('HTTPS_PROXY')) or url!=u.geturl()
        or any(ord(ch)<33 for ch in url) or chr(92) in url):
        raise ValueError('Direct DNS unavailable')
    with tempfile.NamedTemporaryFile() as tmp:
        result=subprocess.run(['curl','-q','--proto','=https','--silent','--max-time','15',
            '--max-filesize',str(LIMIT),'--output',tmp.name,'--write-out','%{response_code} %{content_type}',
            '--url',url],capture_output=True,timeout=18,check=True)
        if not result.stdout.lower().startswith(b'200 image/'):raise ValueError()
        data=tmp.read(LIMIT+1)
        if len(data)>LIMIT:raise ValueError()
        return data
def download(url):
    u=urllib.parse.urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username!=None or u.port not in (None,443):raise ValueError()
    try:addr=socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)[0][4][0]
    except socket.gaierror:return proxy_image(url,u)
    if not ipaddress.ip_address(addr).is_global:raise ValueError()
    conn=http.client.HTTPSConnection(u.hostname,443,timeout=10,context=ssl.create_default_context())
    conn._create_connection=lambda *a,**kw:socket.create_connection((addr,443),timeout=10)
    try:
        conn.request('GET',urllib.parse.urlunsplit(('','',u.path or '/',u.query,'')))
        r=conn.getresponse()
        if r.status!=200 or not r.getheader('Content-Type','').lower().startswith('image/'):raise ValueError()
        return r.read(LIMIT+1)
    finally:conn.close()
def add(url):
    import io
    u=urllib.parse.urlsplit(url)
    if u.scheme=='file' and not u.netloc:
        with open(urllib.parse.unquote(u.path),'rb') as f:data=f.read(LIMIT+1)
    else:data=download(url)
    if len(data)>LIMIT:raise ValueError()
    p=BASE/'wallpapers'/('custom-'+hashlib.sha256(data).hexdigest()[:16]+'.jpg')
    with Image.open(io.BytesIO(data)) as im:
        if im.width*im.height>40000000:raise ValueError()
        image=ImageOps.exif_transpose(im).convert('RGB')
        with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:image.save(f,'JPEG',quality=95)
        os.replace(f.name,p)
    return p
def main():
    from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QListWidget,QListWidgetItem,QListView,QComboBox,QPushButton,QFileDialog,QLabel
    from PyQt6.QtCore import Qt,QSize,QUrl,QTimer
    from concurrent.futures import ThreadPoolExecutor
    from PyQt6.QtGui import QIcon
    class Gallery(QWidget):
        def dragEnterEvent(self,e):
            if e.mimeData().hasUrls() or e.mimeData().hasText():e.acceptProposedAction()
        def dropEvent(self,e):
            m=e.mimeData(); ingest(m.urls()[0].toString() if m.urls() else m.text().strip());e.acceptProposedAction()
    app=QApplication([]);w=Gallery();w.setWindowTitle('KamikazeOS   /   Wallpaper studio');w.resize(900,600);w.setAcceptDrops(True)
    w.setStyleSheet('QWidget{background:#121b26;color:#edf5ff;font-size:15px} QListWidget::item:selected,QPushButton,QComboBox{background:#285365;border-radius:10px;padding:12px} QListWidget{border:none} QLabel{padding:10px}')
    layout=QVBoxLayout(w);msg=QLabel('Drop an image or direct HTTPS image link here');layout.addWidget(msg)
    grid=QListWidget();grid.setViewMode(QListView.ViewMode.IconMode);grid.setResizeMode(QListView.ResizeMode.Adjust);grid.setIconSize(QSize(240,136));grid.setGridSize(QSize(270,180));grid.setAcceptDrops(False);layout.addWidget(grid)
    themes=theme.presets();combo=QComboBox()
    for k,t in themes.items():combo.addItem(t['label'],k)
    layout.addWidget(combo)
    def reload(selected=None):
        grid.clear()
        for p in [BASE/'wallpaper.png']+sorted((BASE/'wallpapers').glob('*.jpg')):
            k=next((k for k,t in themes.items() if (BASE/'wallpapers'/t['wallpaper']).resolve()==p.resolve()),None)
            item=QListWidgetItem(QIcon(str(p)),themes[k]['label'] if k else p.stem);item.setData(Qt.ItemDataRole.UserRole,str(p));grid.addItem(item)
            if p==selected:grid.setCurrentItem(item)
    def choose(item):
        if not item:return
        p=pathlib.Path(item.data(Qt.ItemDataRole.UserRole))
        for k,t in themes.items():
            if (BASE/'wallpapers'/t['wallpaper']).resolve()==p.resolve():combo.setCurrentIndex(combo.findData(k))
    grid.currentItemChanged.connect(lambda item,old:choose(item))
    pool=ThreadPoolExecutor(max_workers=1)
    pending=None
    timer=QTimer(w)
    def finish():
        nonlocal pending
        if not pending or not pending.done():return
        timer.stop()
        try:
            reload(pending.result());msg.setText('Saved locally. Choose a palette and apply.')
        except Exception:msg.setText('Import failed. Use a local file or a direct public HTTPS image under 32 MiB.')
        pending=None
        for button in w.findChildren(QPushButton):button.setEnabled(True)
    timer.timeout.connect(finish)
    def ingest(url):
        nonlocal pending
        if pending:return
        msg.setText('Downloading image…' if url.startswith('https:') else 'Importing image…')
        for button in w.findChildren(QPushButton):button.setEnabled(False)
        pending=pool.submit(add,url)
        timer.start(70)
    def browse():
        name=QFileDialog.getOpenFileName(w,'Choose wallpaper','','Images (*.jpg *.jpeg *.png *.webp)')[0]
        if name:ingest(QUrl.fromLocalFile(name).toString())
    def apply():
        if not grid.currentItem():msg.setText('Select a wallpaper first.');return
        p=pathlib.Path(grid.currentItem().data(Qt.ItemDataRole.UserRole))
        theme.apply(combo.currentData(),p);msg.setText('Wallpaper and palette applied.')
    for label,fn in [('Import picture…',browse),('Apply wallpaper and palette',apply)]:
        b=QPushButton(label);b.clicked.connect(fn);layout.addWidget(b)
    reload();w.show()
    if len(sys.argv)>1:ingest(sys.argv[1])
    app.exec()
if __name__=='__main__':main()
