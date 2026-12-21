"""Local wallpaper index. Only copy a personal original when it is applied."""
import json,sys,pathlib,urllib.parse,os
from PIL import Image
import gallery,theme
def collection():
    return pathlib.Path.home()/'Wallpapers'
def items():
    base=theme.BASE
    presets=theme.presets()
    known={(base/'wallpapers'/v['wallpaper']).resolve():k for k,v in presets.items()}
    active=theme.state()
    saved=theme.read_json(base/'carousel.json',{})
    cards=[]
    seen=set()
    def insert(p,label,palette,current):
        if p in seen:return
        seen.add(p)
        cards.append(dict(url=p.as_uri(),name=label,palette=palette,active=current))
    current=pathlib.Path(active['path'])
    for p,k in known.items():
        if p.is_file():insert(p,presets[k]["label"],active["id"] if current==p else k,current==p)
    mapped=set()
    for folder in dict.fromkeys([collection(),pathlib.Path("/Wallpapers")]):
        if not folder.is_dir() or not os.access(folder,os.R_OK|os.X_OK):continue
        for p in sorted(folder.iterdir(),key=lambda x:x.name.casefold()):
            if p.suffix.lower() not in ('.png','.jpg','.jpeg','.webp') or p.is_symlink() or not p.is_file():continue
            try:
                if p.stat().st_size>gallery.LIMIT:continue
                with Image.open(p) as im:
                    if im.width*im.height>40000000 or im.format not in ('JPEG','WEBP','PNG'):continue
            except (OSError,ValueError,Image.DecompressionBombError):continue
            copy=saved.get(p.as_uri(),{}).get('copy')
            if copy:mapped.add(copy)
            insert(p,p.stem,saved.get(copy,active['id']),current.name==copy)
    for p in sorted((base/'wallpapers').glob('custom-*.jpg')):
        if p.name not in mapped and p.is_file() and not p.is_symlink():
            insert(p,'Import · '+p.stem[7:13],saved.get(p.name,active['id']),p==current)
    return cards
def apply(url,k):
    if k not in theme.presets():raise ValueError()
    if not any(row['url']==url for row in items()):raise ValueError()
    p=pathlib.Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path))
    f=theme.BASE/'carousel.json'
    saved=theme.read_json(f,{})
    if p.parent in (collection(),pathlib.Path("/Wallpapers")):
        p=gallery.add(url)
        saved[url]={'copy':p.name}
    if p.name.startswith('custom-'):saved[p.name]=k
    theme.apply(k,p)
    theme.atomic(f,json.dumps(saved))
if __name__=='__main__':
    if sys.argv[1:]==['list']:print(json.dumps(items()))
    elif len(sys.argv)==4 and sys.argv[1]=='apply':apply(*sys.argv[2:])
    else:raise SystemExit(2)
