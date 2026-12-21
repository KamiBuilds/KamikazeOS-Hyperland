"""Search home and reveal matches in Dolphin without changing MIME associations."""
import os
from pathlib import Path
import subprocess
import sys


def target(path, open_file=False):
    item=Path(path).absolute()
    if item.is_dir():
        return ['dolphin',str(item)]
    if not open_file:
        return ['dolphin','--select',str(item)]
    if item.suffix.lower() in ('.pkt','.pka','.pkz'):
        return [str(Path(__file__).resolve().with_name('packettracer')),str(item)]
    return ['xdg-open',str(item)]


def main():
    from PyQt6.QtWidgets import QApplication,QWidget,QLineEdit,QListWidget,QVBoxLayout,QLabel,QHBoxLayout,QPushButton
    from PyQt6.QtCore import QProcess,QTimer
    import theme
    app=QApplication([])
    w=QWidget()
    w.setWindowTitle("KamikazeOS  /  Files")
    w.resize(780,480)
    w.setStyleSheet("""
        QWidget{{background:{panel};color:{fg};font-size:14px}}
        QLineEdit,QListWidget,QPushButton{{background:{surface};padding:10px;border:1px solid {border};border-radius:10px}}
        QListWidget::item{{padding:7px}}
        QListWidget::item:selected,QPushButton:hover{{background:{accent};color:{on}}}
    """.format(**theme.state()))
    box=QVBoxLayout(w)
    q=QLineEdit()
    q.setPlaceholderText("Search file and folder names in your home directory…")
    lst=QListWidget()
    status=QLabel("Hidden items are skipped. Enter shows the result in Dolphin.")
    for x in (q,lst,status):box.addWidget(x)
    row=QHBoxLayout()
    box.addLayout(row)
    row.addStretch()
    show=QPushButton('Show in Dolphin')
    open_button=QPushButton('Open file')
    row.addWidget(show)
    row.addWidget(open_button)
    proc=QProcess()
    timer=QTimer()
    timer.setSingleShot(True)

    def search():
        if proc.state()!=QProcess.ProcessState.NotRunning:
            proc.kill()
            proc.waitForFinished(500)
        lst.clear()
        if not q.text().strip():
            status.setText('Enter a filename')
            return
        status.setText('Searching…')
        proc.start('find',[str(Path.home()),'-name','.*','-prune','-o','-iname','*'+q.text().strip()+'*','-print0'])

    def finish(*_):
        names=os.fsdecode(bytes(proc.readAllStandardOutput())).split(chr(0))
        lst.addItems([s for s in names if s][:300])
        lst.setCurrentRow(0)
        status.setText('Showing up to 300 results  /  Enter to reveal in Dolphin' if lst.count() else 'No results')

    def launch(open_file=False):
        if not lst.currentItem() or timer.isActive():return
        try:subprocess.Popen(target(lst.currentItem().text(),open_file))
        except OSError:status.setText('Could not start the selected application.')

    timer.timeout.connect(search)
    proc.finished.connect(finish)
    q.textChanged.connect(lambda:timer.start(250))
    q.returnPressed.connect(launch)
    lst.itemActivated.connect(lambda _:launch())
    show.clicked.connect(lambda:launch())
    open_button.clicked.connect(lambda:launch(True))
    w.show()
    q.setFocus()
    app.exec()
    proc.kill()
    proc.waitForFinished(500)


if __name__=='__main__':main()
