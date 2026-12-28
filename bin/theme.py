#!/usr/bin/env python3
"""Preset-driven desktop colors. Files are confined to the installed rice."""
import json, os, pathlib, re, subprocess, sys, tempfile
BASE=pathlib.Path(os.environ.get("XDG_CONFIG_HOME",str(pathlib.Path.home()/".config")))/"kamikazeos"
KEYS=("accent","bg","panel","surface","border","fg","muted","on")
def read_json(p,default):
    try:return json.loads(p.read_text())
    except (OSError,ValueError):return default
def atomic(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=p.parent)
    try:
        with os.fdopen(fd,"w") as f:f.write(data)
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def run(args):
    try: return subprocess.run(args,timeout=3,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode
    except (OSError,subprocess.SubprocessError):return 1
def presets():return read_json(BASE/"themes.json",{})
def image_for(theme):
    path=BASE/"wallpapers"/theme["wallpaper"]
    if path.is_file():return path.resolve()
    return BASE/"wallpaper.png"
def state():
    themes=presets(); active=read_json(BASE/"theme-state.json",{}).get("id","midnight")
    if active not in themes:active="midnight"
    chosen=themes[active]
    custom=read_json(BASE/"theme-state.json",{}).get("custom","")
    if custom=="../wallpaper.png":chosen={**chosen,"wallpaper":custom}
    elif custom and pathlib.Path(custom).name==custom and (BASE/"wallpapers"/custom).is_file():chosen={**chosen,"wallpaper":custom}
    return {"id":active,**chosen,"path":str(image_for(chosen)), "available":[{"id":k,"label":v["label"],"accent":v["accent"],"ready":(BASE/"wallpapers"/v["wallpaper"]).is_file()} for k,v in themes.items()]}
def shared_file():
    return BASE.parent/"kamikaze-shared"/"wallpaper.json"

def public_jpeg(image):
    from PIL import Image
    from io import BytesIO
    out=BytesIO()
    with Image.open(image) as picture:
        picture.convert("RGB").save(out,"JPEG",quality=94)
    return out.getvalue()

def share(active,image):
    # Only export a selection, never an arbitrary path or settings from the user's home.
    if BASE.name not in ("kamikazeos","kamikaze-plasma"):return
    if not image.is_file():return
    record={"id":active,"name":image.name,"source":BASE.name}
    atomic(shared_file(),json.dumps(record))
    if (shared_file().parent/"login-enabled").is_file():
        try:
            data=public_jpeg(image)
            dest=pathlib.Path("/usr/share/wallpapers")/f"KamikazeOS-{os.getuid()}.jpg"
            with os.fdopen(os.open(dest,os.O_WRONLY|os.O_NOFOLLOW),"wb") as stream:
                stream.write(data)
                stream.truncate()
        except (OSError,ValueError) as error:
            print("Login wallpaper unchanged:",error,file=sys.stderr)

def restore():
    record=read_json(shared_file(),{})
    current=state()
    if not record and BASE.name=="kamikaze-plasma":
        # Import the existing Hyprland selection on first upgrade, even before its next login.
        old=read_json(BASE.parent/"kamikazeos"/"theme-state.json",{})
        if old.get("id") in presets():
            name=old.get("custom") or presets()[old["id"]]["wallpaper"]
            record=dict(id=old["id"],name=pathlib.Path(name).name,source="kamikazeos")
    if isinstance(record,dict) and record.get("id") in presets() and record.get("source") in ("kamikazeos","kamikaze-plasma"):
        name=record.get("name","")
        if name=="wallpaper.png":
            target=BASE/name
        elif isinstance(name,str) and re.fullmatch(r"[-a-zA-Z0-9_]+[.]jpg",name):
            target=BASE/"wallpapers"/name
            if not target.exists() and name.startswith("custom-"):
                source=BASE.parent/record["source"]/"wallpapers"/name
                if source.is_file() and not source.is_symlink() and source.stat().st_size<=64*1024*1024:
                    with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as tmp:
                        tmp.write(source.read_bytes())
                    os.replace(tmp.name,target)
        else:
            target=None
        if target and target.is_file() and not target.is_symlink():
            return apply(record["id"],target,publish=False)
    if BASE.name=="kamikaze-plasma" and not (BASE/"theme-state.json").exists():
        return current
    return apply(current["id"],pathlib.Path(current["path"]),publish=False)

def apply(id,wall=None,publish=True):
    all_themes=presets()
    if id not in all_themes:raise ValueError("Unknown theme")
    t=all_themes[id]
    if not all(re.fullmatch(r"#[0-9a-fA-F]{6}",t[k]) for k in KEYS):raise ValueError("Invalid palette")
    # Keep the user's default Kitty config untouched; only modify the private theme.
    p=BASE/"kitty/kitty.conf"
    text=p.read_text()
    for k,v in {"background":t["bg"],"foreground":t["fg"],"selection_background":t["surface"],"selection_foreground":t["fg"],"cursor":t["accent"],"color0":t["panel"],"color4":t["accent"],"color6":t["accent"],"color7":t["fg"],"color8":t["muted"],"color12":t["accent"],"color14":t["accent"],"color15":t["fg"]}.items():
        text=re.sub(r"(?m)^"+k+r"\s+.*$",k+" "+v,text)
    atomic(p,text)
    def rgba(k):return t[k][1:]+"ff"
    f=BASE/"fuzzel.ini"; text=f.read_text()
    for k,v in {"background":t["panel"][1:]+"f5","text":rgba("fg"),"match":rgba("accent"),"selection":rgba("surface"),"selection-text":rgba("fg"),"selection-match":rgba("accent"),"border":rgba("accent")}.items():
        text=re.sub(r"(?m)^"+k+r"=.*$",k+"="+v,text)
    atomic(f,text)
    f=BASE/"mako.conf"; text=f.read_text()
    for k,v in {"background-color":t["panel"],"text-color":t["fg"],"border-color":t["accent"]}.items():text=re.sub(r"(?m)^"+k+r"=.*$",k+"="+v,text)
    atomic(f,text)
    f=BASE/"hypr/hyprlock.conf"; text=f.read_text()
    image=wall if wall and wall.is_file() else image_for(t)
    relative=image.resolve().relative_to(BASE.resolve())
    if not re.fullmatch(r"(wallpapers/[-a-zA-Z0-9_]+[.]jpg|wallpaper[.]png)",str(relative)):
        raise ValueError("Unexpected wallpaper path")
    text=re.sub(r"(?m)^( *path *= *).*$",lambda m:m.group(1)+"~/.config/kamikazeos/"+str(relative),text,count=1)
    for k,v in {"color":rgba("bg"),"outer_color":rgba("accent"),"inner_color":t["surface"][1:]+"cf","font_color":rgba("fg")}.items():
        if k=="color":
            # Wallpaper background and time label use distinct colors.
            text=re.sub(r"(?m)^(\s*color\s*=\s*)rgba\([0-9a-fA-F]+\)",lambda m:m.group(1)+"rgba("+rgba("bg")+")",text,count=1)
            text=re.sub(r"(?ms)(label\s*\{.*?\n\s*color\s*=\s*)rgba\([0-9a-fA-F]+\)",lambda m:m.group(1)+"rgba("+rgba("accent")+")",text,count=1)
        else:text=re.sub(r"(?m)^(\s*"+k+r"\s*=\s*)rgba\([0-9a-fA-F]+\)",lambda m:m.group(1)+"rgba("+v+")",text)
    atomic(f,text)
    atomic(BASE/"theme-state.json",json.dumps({"id":id,"custom":wall.name if wall and wall.parent==BASE/"wallpapers" else "../wallpaper.png" if wall else ""})+"\n")
    if image.name.startswith("custom-"):
        index=BASE/"carousel.json"
        prefs=read_json(index,{})
        prefs[image.name]=id
        atomic(index,json.dumps(prefs))
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        active="rgba("+rgba("accent")+")"; inactive="rgba("+rgba("border")+")"
        if (BASE/"config-format").read_text().strip()=="lua":
            run(["hyprctl","eval",f'hl.config({{general={{["col.active_border"]="{active}",["col.inactive_border"]="{inactive}"}}}})'])
        else:
            run(["hyprctl","--batch",f"keyword general:col.active_border {active}; keyword general:col.inactive_border {inactive}"])
        run(["makoctl","reload"])
    if publish:share(id,image)
    return state()
if __name__=="__main__":
    cmd=sys.argv[1] if len(sys.argv)>1 else "state"
    if cmd=="state":print(json.dumps(state()))
    elif cmd=="restore":print(json.dumps(restore()))
    elif cmd=="export-lock":
        # Use the actual installed Hyprlock selection even before the first carousel change.
        config=(BASE/"hypr/hyprlock.conf").read_text()
        match=re.search(r"(?m)^[ \t]*path[ \t]*=[ \t]*(.+)$",config)
        if not match:raise SystemExit("Missing Hyprlock wallpaper path")
        image=pathlib.Path(match[1].strip()).expanduser()
        if image.is_symlink() or not image.is_file():
            raise SystemExit("Choose an existing carousel wallpaper before syncing.")
        relative=image.resolve().relative_to(BASE.resolve())
        if not re.fullmatch(r"(wallpapers/[-a-zA-Z0-9_]+[.]jpg|wallpaper[.]png)",str(relative)):
            raise SystemExit("Unexpected lock wallpaper location")
        sys.stdout.buffer.write(public_jpeg(image))
    elif cmd=="export-login":
        record=read_json(shared_file(),{})
        source=record.get("source")
        if source not in ("kamikazeos","kamikaze-plasma"):raise SystemExit("Select a carousel wallpaper first.")
        name=record.get("name","")
        if name=="wallpaper.png":image=BASE.parent/source/name
        elif re.fullmatch(r"[-a-zA-Z0-9_]+[.]jpg",name):image=BASE.parent/source/"wallpapers"/name
        else:raise SystemExit("Invalid image")
        sys.stdout.buffer.write(public_jpeg(image))
    elif cmd=="seed":
        if not shared_file().exists() and (BASE/"theme-state.json").is_file():
            selected=state()
            share(selected["id"],pathlib.Path(selected["path"]))
    elif cmd=="apply" and len(sys.argv)==3:print(json.dumps(apply(sys.argv[2])))
    else:raise SystemExit("theme.py state | restore | apply ID")
