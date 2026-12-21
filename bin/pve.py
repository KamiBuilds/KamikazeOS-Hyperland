#!/usr/bin/env python3
import json,ssl,http.client,os,pathlib,tempfile,urllib.parse,sys,datetime
FILE=pathlib.Path.home()/'.config/kamikaze-pve/access.json'
def endpoint(url):
    u=urllib.parse.urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username!=None or u.password!=None or u.path not in ('','/') or u.query or u.fragment: raise ValueError()
    return u.hostname,u.port or 443
def summarize(rows):
    nodes=[];guests=[];storage=[]
    def pct(a,b):return round(100*(a or 0)/b,1) if b else None
    for r in rows:
        kind=r.get('type')
        if kind not in ('node','qemu','lxc','storage'):continue
        d=dict(name=r.get('name') or r.get('storage') or r.get('node','?'),node=r.get('node',''),status=r.get('status','unknown'),kind=kind,vmid=r.get('vmid',''),cpu=pct(r.get('cpu'),1) if r.get('cpu')!=None else None,ram=pct(r.get('mem'),r.get('maxmem')),disk=pct(r.get('disk'),r.get('maxdisk')),uptime=int((r.get('uptime') or 0)/3600))
        (nodes if kind=='node' else storage if kind=='storage' else guests).append(d)
    return dict(nodes=nodes,guests=guests,storage=storage,online=sum(x['status']=='online' for x in nodes),running=sum(x['status']=='running' for x in guests),time=datetime.datetime.now().strftime('%H:%M:%S'),error='' if nodes else 'No visible nodes. Check audit permissions.')
def dashboard(c):
    result=check(c)
    try:
        selected=json.loads(FILE.with_name("guests.json").read_text())
    except (OSError,ValueError):
        selected=[]
    for g in result.get('guests',[]):
        g['powerEnabled']=[g['kind'],str(g['vmid']),g['name']] in selected
    return result

def fetch(c):
    host,port=endpoint(c['url'])
    ctx=ssl.create_default_context(cafile=c.get('ca') or None)
    conn=http.client.HTTPSConnection(host,port,timeout=5,context=ctx)
    try:
        conn.request('GET','/api2/json/cluster/resources',headers={'Authorization':'PVEAPIToken='+c['id']+'='+c['secret']})
        r=conn.getresponse()
        if r.status!=200:return {'error':'HTTP '+str(r.status)+' · Check endpoint and token permissions'}
        return summarize(json.loads(r.read(4194304))['data'])
    finally:conn.close()
def read():
    if not FILE.exists():return {'error':'Setup'}
    if FILE.stat().st_mode & 0o077:return {'error':'Restrict access.json permissions to 600'}
    return json.loads(FILE.read_text())
def check(c):
    try:return fetch(c)
    except ssl.SSLCertVerificationError:return {'error':'Check the CA and certificate hostname'}
    except Exception:return {'error':'Cannot reach Proxmox or read its response'}
def with_saved_secret(old,values):
    # A blank entry can only reuse a token for the exact same server, identity and trust settings.
    if not values.get("secret") and all(old.get(f,"")==values.get(f,"") for f in ("url","id","ca")):
        return dict(values,secret=old.get("secret",""))
    return values

def setup():
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    w=tk.Tk();w.title('KamikazeOS  /  Proxmox')
    w.bind('<Escape>',lambda e:w.destroy())
    ttk.Button(w,text='× Close',command=w.destroy).pack(anchor='e',padx=12,pady=8)
    f=ttk.Frame(w,padding=24);f.pack()
    old=read();fields={}
    hint_secret='Leave blank to keep saved secret for unchanged server, ID and CA' if old.get('secret') else 'Stored locally with owner-only permissions'
    for i,(k,label,hint) in enumerate([('url','HTTPS server','https://pve.example.net:8006'),('id','Token ID','kami@pve!desktop'),('secret','Token secret',hint_secret),('ca','Optional CA certificate','Leave blank for system trust')]):
        ttk.Label(f,text=label).grid(row=i*3,column=0,sticky='w')
        e=ttk.Entry(f,width=48,show='*' if k=='secret' else '');e.grid(row=i*3+1,column=0);fields[k]=e
        if k!='secret':e.insert(0,old.get(k,''))
        ttk.Label(f,text=hint).grid(row=i*3+2,column=0,sticky='w',pady=(0,12))
    def browse():
        p=filedialog.askopenfilename()
        if p:fields['ca'].delete(0,'end');fields['ca'].insert(0,p)
    def save():
        c=with_saved_secret(old,{k:e.get().strip() for k,e in fields.items()})
        if not c['secret'] or '!' not in c['id']:return messagebox.showerror('Setup','Enter the full token ID and secret.')
        result=check(c)
        if result['error']:return messagebox.showerror('Connection test',result['error'])
        FILE.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w',dir=FILE.parent,delete=False) as tmp:json.dump(c,tmp)
        if old.get('url')!=c['url'] or old.get('id')!=c['id']:
            FILE.with_name("guests.json").unlink(missing_ok=True)
            FILE.with_name("ssh.json").unlink(missing_ok=True)
        os.replace(tmp.name,FILE);w.destroy()
    ttk.Button(f,text='Choose CA file',command=browse).grid(row=10,column=1)
    ttk.Button(f,text='Test and save',command=save).grid(row=13,column=0)
    w.mainloop()
if __name__=='__main__':
    if sys.argv[1:]==['setup']:setup()
    else:
        try:
            c=read();print(json.dumps(c if 'error' in c else dashboard(c)))
        except Exception:print(json.dumps({'error':'Check local settings'}))
