#!/usr/bin/env python3
"""Local desktop controls; no shell eval. Explicitly limited control verbs."""
import json,re,subprocess,sys,concurrent.futures,shutil, math, os, pathlib
def run(args,t=2):
    try:
        p=subprocess.run(args,text=True,capture_output=True,timeout=t)
        return p.stdout.strip() if p.returncode==0 else ""
    except (OSError,subprocess.SubprocessError):return ""
def action(args):
    try:return subprocess.run(args,timeout=8).returncode
    except (OSError,subprocess.SubprocessError):return 1
def volume(v):
    n=float(v)
    if not math.isfinite(n): raise ValueError("Invalid volume")
    return str(max(0,min(100,round(n))))+"%"
def audio():
    try: sinks=json.loads(run(["pactl","-f","json","list","sinks"]))
    except ValueError:sinks=[]
    default=run(["pactl","get-default-sink"])
    out=[]
    for s in sinks:
        if not isinstance(s,dict):continue
        name=s.get("name","")
        if not name:continue
        channels=s.get("volume",{}); levels=[]
        for ch in channels.values():
            try:levels.append(float(ch["value_percent"].rstrip("%")))
            except (KeyError,ValueError,TypeError):pass
        ports=s.get("ports",[])
        if isinstance(ports,dict):ports=[{"name":k,**v} for k,v in ports.items() if isinstance(v,dict)]
        ports=[{"name":x.get("name",""),"label":x.get("description",x.get("name",""))} for x in ports if isinstance(x,dict) and x.get("name") and x.get("availability") not in ("not available","no")]
        active=s.get("active_port","")
        if isinstance(active,dict):active=active.get("name","")
        out.append({"ports":ports,"activePort":active,"name":name,"label":s.get("description",name),"volume":round(sum(levels)/len(levels)) if levels else 0,"muted":bool(s.get("mute",False)),"default":name==default})
    return out
def network():
    wifi=run(["nmcli","radio","wifi"])
    ssid=""
    # Active connection name rather than parsing escaped SSIDs.
    connections=run(["nmcli","-t","-f","TYPE,NAME","connection","show","--active"])
    for line in connections.splitlines():
        if line.startswith(("802-11-wireless:","wifi:")):ssid=line.split(":",1)[1];break
    bt=run(["bluetoothctl","show"])
    devices=run(["bluetoothctl","devices","Connected"])
    return {"wifi":wifi=="enabled","wifiAvailable":wifi in ("enabled","disabled"),"ssid":ssid,"bluetooth":"Powered: yes" in bt,"btAvailable":"Powered:" in bt,"devices":[x.split(" ",2)[-1] for x in devices.splitlines() if x.startswith("Device ")]}
def player():
    players=run(["playerctl","-l"]).splitlines()
    return next((x for x in players if x.lower().startswith("spotify")),next(iter(players),""))
def media():
    p=player()
    if not p:return {"available":False,"title":"Nothing playing","artist":"","art":"","playing":False,"volume":0,"position":0,"length":0,"player":""}
    def q(*a):return run(["playerctl","--player",p,*a])
    def num(x):
        try:return float(x)
        except (ValueError,TypeError):return 0
    # Metadata fields separated by ASCII unit separator in a single call.
    values=q("metadata","--format","{{title}}\x1f{{artist}}\x1f{{mpris:artUrl}}\x1f{{mpris:length}}").split("\x1f")
    values=(values+[""]*4)[:4]
    art=values[2] if values[2].startswith(("https://","file://")) else ""
    return {"available":True,"title":values[0] or "Unknown track","artist":values[1],"art":art,"playing":q("status")=="Playing","volume":round(num(q("volume"))*100),"position":num(q("position")),"length":num(values[3])/1e6,"player":p}
def state():
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        a=pool.submit(audio); n=pool.submit(network); m=pool.submit(media)
        runtime=os.environ.get("XDG_RUNTIME_DIR","")
        signature=os.environ.get("HYPRLAND_INSTANCE_SIGNATURE","")
        game=bool(runtime and signature and (pathlib.Path(runtime)/("kamikaze-game-"+signature)).is_file())
        return {"audio":a.result(),"network":n.result(),"media":m.result(),"gameMode":game}
def dispatch(args):
    if not args:return 1
    cmd=args[0]
    if cmd=="wifi" and len(args)==2 and args[1] in ("on","off"):return action(["nmcli","radio","wifi",args[1]])
    if cmd=="bluetooth" and len(args)==2 and args[1] in ("on","off"):return action(["bluetoothctl","power",args[1]])
    if cmd in ("sink-volume","sink-mute","sink-default","sink-port"):
        if len(args)<2:return 1
        sink=next((s for s in audio() if s["name"]==args[1]),None)
        if not sink:return 1
        name=args[1]
        if cmd=="sink-port" and len(args)==3 and args[2] in {p["name"] for p in sink["ports"]}:return action(["pactl","set-sink-port",name,args[2]])
        if cmd=="sink-volume" and len(args)==3:return action(["pactl","set-sink-volume",name,volume(args[2])])
        if cmd=="sink-mute" and len(args)==2:return action(["pactl","set-sink-mute",name,"toggle"])
        if cmd=="sink-default" and len(args)==2:return action(["pactl","set-default-sink",name])
    if cmd in ("play-pause","next","previous","media-volume","seek"):
        p=player()
        if not p:return 1
        prefix=["playerctl","--player",p]
        if cmd in ("play-pause","next","previous") and len(args)==1:return action(prefix+[cmd])
        if cmd=="media-volume" and len(args)==2:return action(prefix+["volume",str(int(volume(args[1])[:-1])/100)])
        if cmd=="seek" and len(args)==2:return action(prefix+["position",str(max(0,float(args[1])))])
    return 1
if __name__=="__main__":
    if len(sys.argv)==1 or sys.argv[1]=="state":print(json.dumps(state()))
    else:
        try:sys.exit(dispatch(sys.argv[1:]))
        except (ValueError,OverflowError):sys.exit(1)
