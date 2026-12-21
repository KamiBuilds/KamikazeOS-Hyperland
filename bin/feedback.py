"""Save top-bar drops to Pictures and show brief feedback."""
import io
import os
from pathlib import Path
import re
import subprocess
import sys
import urllib.parse
import theme


def toast(message):
    if theme.run(['quickshell','-p',str(theme.BASE/'shell/shell.qml'),'ipc','call','dashboard','notify',message]):
        theme.run(['notify-send','-t','2000','KamikazeOS',message])


def pictures():
    try:
        folder = Path(subprocess.check_output(['xdg-user-dir','PICTURES'], text=True, timeout=2).strip())
        if folder.is_absolute() and folder != Path.home():
            return folder
    except (OSError, subprocess.SubprocessError):
        pass
    return Path.home() / 'Pictures'


def save_picture(url):
    from PIL import Image
    from gallery import download, LIMIT
    parsed = urllib.parse.urlsplit(url)
    path = Path(urllib.parse.unquote(parsed.path))
    if parsed.scheme == 'file' and not parsed.netloc and path.is_absolute() and path.is_file():
        with path.open('rb') as src:
            data = src.read(LIMIT+1)
    elif parsed.scheme == 'https':
        data = download(url)
    else:
        raise ValueError('Unsupported image source')
    if len(data)>LIMIT:
        raise ValueError('Too large')
    extensions = {'JPEG':'jpg','PNG':'png','GIF':'gif','WEBP':'webp','AVIF':'avif','BMP':'bmp'}
    with Image.open(io.BytesIO(data)) as image:
        if image.format not in extensions or image.width*image.height>40000000:
            raise ValueError('Unsupported image')
        ext = extensions[image.format]
        image.verify()
    with Image.open(io.BytesIO(data)) as image:
        image.load()
    folder = pictures()
    folder.mkdir(parents=True,exist_ok=True)
    stem = re.sub(r'[^\w -]+','_',path.stem).strip(' _')[:50] or 'Image'
    for i in range(10000):
        dest = folder / (stem + (f' ({i})' if i else '') + '.' + ext)
        try:
            stream = dest.open('xb')
        except FileExistsError:
            continue
        try:
            with stream:
                stream.write(data)
        except OSError:
            dest.unlink(missing_ok=True)
            raise
        return dest
    raise FileExistsError('No free filename')


if __name__=='__main__':
    os.umask(0o077)
    try:
        saved = save_picture(sys.argv[1])
    except PermissionError:
        toast('Cannot write to Pictures')
        sys.exit(1)
    except Exception:
        toast('Couldn’t save · Drag the image itself')
        sys.exit(1)
    toast('Saved to '+saved.parent.name+'  ·  '+saved.name)
