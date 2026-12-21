import os,sys,subprocess
from PyQt6.QtWidgets import QApplication,QWidget,QLineEdit,QListWidget,QVBoxLayout,QLabel
from PyQt6.QtCore import QProcess,QTimer
app=QApplication([]);w=QWidget();w.setWindowTitle("KamikazeOS  /  Files");w.resize(780,480)
w.setStyleSheet("QWidget{background:#121b26;color:#edf5ff;font-size:15px} QLineEdit,QListWidget{padding:10px;border:1px solid #536576;border-radius:8px} QListWidget::item{padding:6px} QListWidget::item:selected{background:#285365}")
box=QVBoxLayout(w);q=QLineEdit();q.setPlaceholderText("Search file and folder names in your home directory…");lst=QListWidget();status=QLabel("Hidden directories are skipped. Enter opens the selected item.")
for x in (q,lst,status):box.addWidget(x)
proc=QProcess();timer=QTimer();timer.setSingleShot(True)
def search():
    if proc.state()!=QProcess.ProcessState.NotRunning:proc.kill();proc.waitForFinished(500)
    lst.clear()
    if not q.text().strip():return
    status.setText("Searching…")
    proc.start("find",[os.path.expanduser("~"),"-name",".*","-prune","-o","-iname","*"+q.text().strip()+"*","-print0"])
def finish(*_):
    names=os.fsdecode(bytes(proc.readAllStandardOutput())).split(chr(0))
    lst.addItems([s for s in names if s][:300]);lst.setCurrentRow(0);status.setText("Showing up to 300 results  /  Enter to open")
def launch():
    if lst.currentItem():subprocess.Popen(["xdg-open",lst.currentItem().text()])
timer.timeout.connect(search);proc.finished.connect(finish);q.textChanged.connect(lambda:timer.start(250));q.returnPressed.connect(launch);lst.itemActivated.connect(lambda _:launch())
w.show();q.setFocus();app.exec();proc.kill();proc.waitForFinished(500)
