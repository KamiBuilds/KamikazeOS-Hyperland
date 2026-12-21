#!/usr/bin/env python3
"""Read-only local telemetry; no external calls except explicitly configured probes."""
import concurrent.futures, json, os, pathlib, shutil, socket, subprocess, sys, time, urllib.error, urllib.request, urllib.parse
P = pathlib.Path
BASE = P(os.environ.get("XDG_CONFIG_HOME", str(P.home()/".config")))/"kamikazeos"
def read(path, default=""):
    try: return P(path).read_text().strip()
    except OSError: return default
def run(args, timeout=1.5):
    try: return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL, timeout=timeout).strip()
    except (OSError, subprocess.SubprocessError): return ""
def cpu():
    v=list(map(int,read("/proc/stat").splitlines()[0].split()[1:9]))
    return sum(v),v[3]+v[4]
def net():
    result={}
    for line in read("/proc/net/dev").splitlines()[2:]:
        name, _, data=line.partition(":")
        fields=data.split()
        if len(fields)>=9 and name.strip()!="lo": result[name.strip()]=(int(fields[0]),int(fields[8]))
    return result
def gib(n): return round(n/1024**3,1)
def percentage(a,b): return round(100*a/b) if b else 0
def collect():
    c1=cpu(); n1=net(); t=time.monotonic(); time.sleep(.25); c2=cpu(); n2=net(); dt=time.monotonic()-t
    mem={x.split(":")[0]:int(x.split()[1])*1024 for x in read("/proc/meminfo").splitlines() if len(x.split())>=2}
    total=mem.get("MemTotal",0); used=total-mem.get("MemAvailable",total)
    routes=run(["ip","-j","route","show","default"])
    try: iface=json.loads(routes)[0]["dev"]
    except (ValueError, KeyError, IndexError, TypeError): iface=""
    a=n1.get(iface,(0,0)); b=n2.get(iface,a)
    address=run(["ip","-brief","address","show","dev",iface]) if iface else ""
    ip=address.split()[2] if len(address.split())>2 else "No IPv4/IPv6"
    active=run(["nmcli","-t","-f","TYPE","connection","show","--active"])
    tunnel=[x for x in n2 if x.startswith(("tun","tap","wg","cscotun","vpn"))]
    vpn="Detected" if tunnel or any(x in active.splitlines() for x in ("vpn","wireguard")) else "Not detected"
    disks=[]
    for path in ["/",str(P.home())]:
        try:
            d=shutil.disk_usage(path); disks.append(dict(name="System" if path=="/" else "Home",path=path,used=gib(d.used),total=gib(d.total),pct=percentage(d.used,d.total)))
        except OSError: pass
    battery=next(iter(P("/sys/class/power_supply").glob("BAT*")),None)
    cap=read(battery/"capacity") if battery else ""
    temps=[]
    for h in P("/sys/class/hwmon").glob("hwmon*"):
        if read(h/"name") in ("coretemp","k10temp"):
            for f in h.glob("temp*_input"):
                val=read(f)
                if val.isdigit(): temps.append(int(val)/1000)
    # Avoid polling nvidia-smi continuously: it can wake the discrete GPU.
    return dict(cpu=percentage((c2[0]-c1[0])-(c2[1]-c1[1]),c2[0]-c1[0]),ram=percentage(used,total),ramText=f"{gib(used)} / {gib(total)} GiB",disks=disks,interface=iface or "Offline",ip=ip,vpn=vpn,rx=round(max(0,b[0]-a[0])/dt/1024,1),tx=round(max(0,b[1]-a[1])/dt/1024,1),battery=int(cap) if cap.isdigit() else -1,temperature=round(max(temps)) if temps else None,host=socket.gethostname(),kernel=os.uname().release)
def valid_url(value):
    try:
        p=urllib.parse.urlsplit(value)
        return bool(p.scheme in ('http','https') and p.hostname and p.username is None and
                    p.password is None and (p.port is None or p.port > 0) and
                    not any(ch.isspace() for ch in value))
    except ValueError:
        return False

def probe(item):
    import http.client, ssl
    name=str(item.get('name','Service'))
    url=str(item.get('url','')).strip()
    def row(health,status):
        return dict(name=name,health=health,status=status)
    if not item.get('enabled') or not url:
        return row('Off','Not configured')
    if not valid_url(url):
        return row('Invalid URL','Unreachable')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    try:
        for method in ('HEAD','GET'):
            req=urllib.request.Request(url,method=method,headers={'User-Agent':'KamikazeOS-monitor/2'})
            try:
                with opener.open(req,timeout=3) as response:
                    code=response.status
            except urllib.error.HTTPError as error:
                code=error.code
                error.close()
            if code not in (405,501): break
    except (OSError,ValueError,urllib.error.URLError,http.client.HTTPException) as error:
        cause=getattr(error,'reason',error)
        if isinstance(cause,ssl.SSLError):return row('TLS error','Check certificate')
        if isinstance(cause,socket.gaierror):return row('Down','DNS failed')
        if isinstance(cause,TimeoutError):return row('Down','Timeout')
        return row('Down','Unreachable')
    health=('Up' if 200<=code<300 else 'Redirect' if 300<=code<400 else
            'Protected' if code in (401,403) else 'Down' if code>=500 else 'Check URL')
    return row(health,'HTTP '+str(code))

def entries():
    items=json.loads((BASE/'services.json').read_text())
    if not isinstance(items,list) or not all(isinstance(x,dict) for x in items):
        raise ValueError('Expected a list of endpoints')
    return [x for x in items if str(x.get('name','')).strip().casefold()!='pterodactyl']

def services():
    try: items=entries()
    except (OSError,ValueError):return [dict(name='services.json',health='Error',status='Check file')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        return list(pool.map(probe,items[:12]))

def edit():
    import prompt_ui as ui
    items=entries()
    original=list(items)
    while True:
        ui.header('HOMELAB   /   HTTP SERVERS')
        for n,item in enumerate(items[:12],1):
            flag='✓' if item.get('enabled') else '·'
            print(f'  {n:2}  {flag}  '+ui.clean(item.get('name',''))+'    '+ui.clean(item.get('url','')))
        print('\n  Enter a number to edit, + to add or s to save.')
        print('  Ctrl+C cancels all edits.\n')
        choice=ui.ask('Server')
        if choice=='s':
            if entries()!=original:raise ValueError('Server list changed. Reopen to edit.')
            ui.write(BASE/'services.json',items)
            return 'Server list saved'
        if choice=='+' and len(items)<12:i=len(items)
        elif choice.isdigit() and 1<=int(choice)<=min(12,len(items)):i=int(choice)-1
        else:continue
        old=items[i] if i<len(items) else {}
        name=ui.ask('Name  ·  - to remove',old.get('name',''))
        if name=='-':
            if old:items.pop(i)
            continue
        url=ui.ask('URL',old.get('url',''))
        enabled=ui.ask('Enable checks? y/n','y' if old.get('enabled',True) else 'n').lower()
        if not name or enabled not in ('y','n') or ((url or enabled=='y') and not valid_url(url)):
            ui.ask('Invalid entry. Use a full HTTP(S) URL without credentials. Enter to retry')
            continue
        items[i:i+1]=[dict(old,name=name,url=url,enabled=enabled=='y')]

def fetch():
    d=collect(); width=42
    print("\033[38;2;122;224;216m╭"+"─"*width+"╮")
    print("│ K A M I K A Z E   /   S Y S T E M"+ " "*(width-35)+"│")
    print("├"+"─"*width+"┤\033[0m")
    for k,v in [("Host",d["host"]),("Kernel",d["kernel"]),("Network",d["interface"]),("Address",d["ip"]),("VPN",d["vpn"])]:
        print(f"  {k:<10}{v}")
    def bar(label,n,detail):
        n=max(0,min(100,n)); print(f"  {label:<8} \033[38;2;122;224;216m"+"━"*(n//5)+"\033[38;2;55;70;90m"+"━"*(20-n//5)+f"\033[0m {n:>3}%  {detail}")
    bar("CPU",d["cpu"],"")
    bar("RAM",d["ram"],d["ramText"])
    for x in d["disks"]: bar(x["name"],x["pct"],f'{x["used"]} / {x["total"]} GiB')
    if d["battery"]>=0: bar("Battery",d["battery"],"")
    print(f'  Traffic  ↓ {d["rx"]}  ↑ {d["tx"]} KiB/s')
    print("\033[38;2;122;224;216m╰"+"─"*width+"╯\033[0m")
if __name__=="__main__":
    mode=sys.argv[1] if len(sys.argv)>1 else "metrics"
    if mode=="edit":
        import prompt_ui
        sys.exit(prompt_ui.run(edit))
    elif mode=="fetch": fetch()
    else: print(json.dumps(services() if mode=="services" else collect()))
