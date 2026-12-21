"""The shell owns the two-second timer, independent of notification settings."""
import subprocess
import sys
import theme

def toast(message):
    if theme.run(['quickshell','-p',str(theme.BASE/'shell/shell.qml'),'ipc','call','dashboard','notify',message]):
        theme.run(['notify-send','-t','2000','KamikazeOS',message])

if __name__=='__main__':
    import gallery
    try:
        gallery.add(sys.argv[1])
    except Exception:
        toast('Import failed · Use a picture or direct HTTPS image')
        sys.exit(1)
    toast('Wallpaper saved  ·  Open the carousel')
