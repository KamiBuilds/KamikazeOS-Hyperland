#!/usr/bin/env python3
import json,re,sys,ssl,http.client,os,tempfile
import pve,subprocess,pathlib
TARGETS=pve.FILE.with_name('ssh.json')
def target_id(g):return json.dumps(key(g))
def targets():
    try:return json.loads(TARGETS.read_text())
    except (ValueError,OSError):return {}
def valid(host):
    return bool(re.fullmatch(r'(?:[a-zA-Z0-9_][a-zA-Z0-9_.-]*@)?[a-zA-Z0-9][a-zA-Z0-9_.-]{0,252}',host))
def ssh_command(host):
    if not valid(host):raise ValueError()
    return ['kitty','--config',str(pathlib.Path(__file__).resolve().parents[1]/'kitty/kitty.conf'),'ssh','-o','StrictHostKeyChecking=ask','--',host]
def actions(g):
    if g['status']=='stopped':return ['start']
    if g['status']!='running':return []
    return ['shutdown','reboot','stop']+(['reset'] if g['kind']=='qemu' else [])

ALLOW=pve.FILE.with_name('guests.json')
def key(g):return [g['kind'],str(g['vmid']),g['name']]
def allowed():
    try:return json.loads(ALLOW.read_text())
    except (ValueError,OSError):return []
def store(keys):
    with tempfile.NamedTemporaryFile(mode='w',dir=ALLOW.parent,delete=False) as f:json.dump(keys,f)
    os.replace(f.name,ALLOW)
def send(c,g,action):
    if c!=pve.read():raise ValueError()
    if key(g) not in allowed() or g['kind'] not in ('qemu','lxc') or action not in actions(g):raise ValueError()
    if not re.fullmatch('[a-zA-Z0-9._-]+',g['node']) or not str(g['vmid']).isdigit():raise ValueError()
    fresh=pve.fetch(c)
    if not any(key(x)==key(g) and x['node']==g['node'] and action in actions(x) for x in fresh.get('guests',[])):raise ValueError()
    host,port=pve.endpoint(c['url'])
    conn=http.client.HTTPSConnection(host,port,timeout=8,context=ssl.create_default_context(cafile=c.get('ca') or None))
    try:
        path="/api2/json/nodes/{node}/{kind}/{vmid}/status/".format(**g)+action
        conn.request('POST',path,body=b'',headers={'Authorization':'PVEAPIToken='+c['id']+'='+c['secret'],'Content-Type':'application/x-www-form-urlencoded'})
        r=conn.getresponse()
        return r.status
    finally:conn.close()
def main():
    import tkinter as tk
    from tkinter import ttk,messagebox
    w=tk.Tk();w.title('KamikazeOS  /  Proxmox');w.withdraw()
    w.bind('<Escape>',lambda e:w.destroy())
    ttk.Button(w,text='× Close',command=w.destroy).pack(anchor='e',padx=12,pady=8)
    c=pve.read()
    if 'error' in c:return messagebox.showinfo('Proxmox','Connect through Setup first.')
    result=pve.check(c)
    if result['error']:return messagebox.showerror('Proxmox',result['error'])
    guests=result['guests']
    if sys.argv[1:]==['choose']:
        w.deiconify()
        ttk.Label(w,text='Allow power actions on selected guests only',padding=12).pack()
        lb=tk.Listbox(w,selectmode='multiple',width=50,height=16,exportselection=False);lb.pack(padx=16)
        for i,g in enumerate(guests):
            lb.insert('end','{kind}   {vmid}   {name}   /   {node}'.format(**g))
            if key(g) in allowed():lb.selection_set(i)
        def save():
            if c!=pve.read():return w.destroy()
            store([key(guests[i]) for i in lb.curselection()]);w.destroy()
        ttk.Button(w,text='Save selection',command=save).pack(pady=12);w.mainloop();return
    g=next((x for x in guests if str(x['vmid'])==sys.argv[1]),None)
    if not g or key(g) not in allowed():return messagebox.showinfo('Proxmox','Select this guest in Manage guests first.')
    if len(sys.argv)>2 and sys.argv[2:6]!=[g['kind'],g['name'],g['node'],g['status']]:
        return messagebox.showerror('Proxmox','Guest changed. Refresh the list and try again.')
    w.deiconify()
    label='{kind}  {vmid}  ·  {name}  /  {node}'.format(**g)
    ttk.Label(w,text=label,padding=20).pack()
    def submit(action):
        msg={'start':'Start this guest?', 'shutdown':'Request a graceful shutdown?', 'reboot':'Restart this guest? Services will be interrupted.', 'stop':'Force stop immediately? Unsaved data can be lost. Prefer Shut down.', 'reset':'Hard reset immediately? Unsaved data can be lost.'}[action]
        if not messagebox.askyesno('Confirm '+action,label+'\n\n'+msg,default='no'):return
        try:
            status=send(c,g,action)
            if status==200:messagebox.showinfo('Proxmox','Task accepted. Check Proxmox Tasks for completion.')
            else:messagebox.showerror('Proxmox','Request rejected. HTTP '+str(status))
        except Exception:messagebox.showerror('Proxmox','Could not verify the request. Check guest status and task history before retrying.')
        w.destroy()
    op=sys.argv[6] if len(sys.argv)>6 else None
    if op in actions(g):
        w.withdraw()
        submit(op)
        return
    if op and op!='ssh':return messagebox.showerror('Proxmox','Action unavailable.')
    names={'start':'Start','shutdown':'Shut down','stop':'Force stop…','reboot':'Restart','reset':'Hard reset…'}
    for action in ([] if op else actions(g)):
        ttk.Button(w,text=names[action],command=lambda a=action:submit(a)).pack(fill='x',padx=24,pady=4)
    ttk.Separator(w).pack(fill='x',pady=12)
    ttk.Label(w,text='SSH alias or user@host').pack()
    dest=ttk.Entry(w,width=36);dest.pack(padx=20,pady=5)
    dest.insert(0,targets().get(target_id(g),''))
    def remember(connect=False):
        host=dest.get().strip()
        if (connect or host) and not valid(host):
            return messagebox.showerror('SSH','Use an SSH alias or user@host. Configure the port and key in ~/.ssh/config.')
        if c!=pve.read() or key(g) not in allowed():return w.destroy()
        data=targets()
        if host:data[target_id(g)]=host
        else:data.pop(target_id(g),None)
        with tempfile.NamedTemporaryFile(mode='w',dir=TARGETS.parent,delete=False) as f:json.dump(data,f)
        os.replace(f.name,TARGETS)
        if connect:
            try:subprocess.Popen(ssh_command(host),start_new_session=True)
            except OSError:return messagebox.showerror('SSH','Cannot launch Kitty.')
        w.destroy()
    ttk.Button(w,text='Save SSH target',command=remember).pack(pady=4)
    if g['status']=='running':
        ttk.Button(w,text='Open SSH in Kitty',command=lambda:remember(True)).pack(pady=4)
    ttk.Button(w,text='Cancel',command=w.destroy).pack(pady=12);w.mainloop()
if __name__=='__main__':main()
