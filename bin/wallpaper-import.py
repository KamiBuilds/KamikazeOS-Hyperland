#!/usr/bin/env python3
"""Open exact source or import a locally downloaded file into a chosen preset."""
import json,os,pathlib,subprocess,sys,tempfile
BASE=pathlib.Path(os.environ.get("XDG_CONFIG_HOME",str(pathlib.Path.home()/".config")))/"kamikazeos"
sources=json.loads((BASE/"wallpapers/sources.json").read_text())
def main():
    if len(sys.argv)<3 or sys.argv[2] not in sources:raise SystemExit("wallpaper-import.py open ID | import ID /path/to/download")
    action,key=sys.argv[1:3]; s=sources[key]
    if action=="open":subprocess.run(["xdg-open",s["page"]],check=True);return
    if action!="import" or len(sys.argv)!=4:raise SystemExit("Expected import ID FILE")
    from PIL import Image,ImageOps
    src=pathlib.Path(sys.argv[3]).expanduser()
    dest=BASE/"wallpapers"/s["file"]
    with Image.open(src) as img:
        img=ImageOps.exif_transpose(img)
        if img.width<640 or img.height<360:raise SystemExit("Image too small for desktop use.")
        fd,tmp=tempfile.mkstemp(suffix=".jpg",dir=dest.parent); os.close(fd)
        try:
            img.convert("RGB").save(tmp,quality=95)
            os.replace(tmp,dest)
        finally:
            if os.path.exists(tmp):os.unlink(tmp)
    print("Wallpaper imported. Select its theme in Control center.")
if __name__=="__main__":main()
