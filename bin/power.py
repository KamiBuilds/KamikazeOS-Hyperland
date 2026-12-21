#!/usr/bin/env python3
import json,re,sys,ssl,http.client,os,tempfile
import pve,subprocess
TARGETS=pve.FILE.with_name('ssh.json')
def target_id(g):return json.dumps(key(g))
def targets():
    try:return json.loads(TARGETS.read_text())
    except (ValueError,OSError):return {}
def valid(host):
    return bool(re.fullmatch(r'(?:[a-zA-Z0-9_][a-zA-Z0-9_.-]*@)?[a-zA-Z0-9][a-zA-Z0-9_.-]{0,252}',host))
def ssh_command(host):
    if not valid(host):raise ValueError()
    return ['ssh','-o','StrictHostKeyChecking=ask','--',host]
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
    import prompt_ui as ui
    args=sys.argv[1:]
    ui.header('PROXMOX   /   '+('POWER ACCESS' if args==['choose'] else 'GUEST'))
    c=pve.read()
    if 'error' in c:raise ValueError('Connect through Proxmox Setup first.')
    result=pve.check(c)
    if result['error']:raise ValueError(result['error'])
    guests=result['guests']
    if args==['choose']:
        selected=allowed()
        print('  Power controls    ·    ✓ enabled\n')
        for g in guests:
            print('  '+('✓' if key(g) in selected else ' ')+ '  '+ui.clean('{vmid}   {kind}   {name}   /   {node}'.format(**g)))
        print('\n  Enter the complete list of IDs, e.g. 101 103 105.')
        print('  Use none to clear. Press Enter to leave unchanged.')
        raw=ui.ask('Guest IDs')
        if not raw:return
        ids=set(raw.replace(',',' ').split()) if raw!='none' else set()
        if (not ids and raw!='none') or ids-{str(x['vmid']) for x in guests}:
            raise ValueError('Unknown guest ID. Nothing saved.')
        if c!=pve.read():raise ValueError('Settings changed.')
        store([key(g) for g in guests if str(g['vmid']) in ids])
        return 'Power access saved'
    if len(args) not in (1,6):raise ValueError('Choose a guest in the dashboard.')
    g=next((x for x in guests if str(x['vmid'])==args[0]),None)
    if not g or (len(args)==6 and args[1:5]!=[g['kind'],g['name'],g['node'],g['status']]):
        raise ValueError('Guest changed. Refresh the list and try again.')
    print('  '+ui.clean('{kind}  {vmid}  ·  {name}  /  {node}  ·  {status}'.format(**g))+'\n')
    op=args[5] if len(args)==6 else 'ssh'
    if op=='ssh':
        data=targets()
        ident=target_id(g)
        print('  SSH alias or user@host    ·    - to forget')
        print('  Enter accepts the target. Ctrl+C cancels.\n')
        host=ui.ask('SSH',data.get(ident,''))
        if not host:return
        if c!=pve.read():raise ValueError('Settings changed.')
        if host=='-':
            data.pop(ident,None)
            ui.write(TARGETS,data)
            return 'SSH target removed'
        if not valid(host):raise ValueError('Use an SSH alias or user@host. Set ports in ~/.ssh/config.')
        data[ident]=host
        ui.write(TARGETS,data)
        if g['status']!='running':return 'Target saved. Start the guest to connect.'
        print('  Connecting to '+host+'…\n',flush=True)
        status=subprocess.call(ssh_command(host))
        if status==255:raise ValueError('SSH failed. Check the message above.')
        return
    if key(g) not in allowed() or op not in actions(g):
        raise ValueError('Action unavailable. Check guest state and Manage power.')
    warnings={'start':'Start this guest','shutdown':'Request a graceful shutdown',
              'reboot':'Restart this guest and interrupt its services',
              'stop':'Force stop immediately. Unsaved data can be lost',
              'reset':'Hard reset immediately. Unsaved data can be lost'}
    print('  '+warnings[op]+'.')
    if ui.ask('Type '+op+' to confirm')!=op:return
    try:status=send(c,g,op)
    except Exception:raise ValueError('Check guest status and task history before retrying.') from None
    if status!=200:raise ValueError('Request rejected. HTTP '+str(status))
    return 'Request accepted. Check Proxmox Tasks for completion.'

if __name__=='__main__':
    import prompt_ui
    sys.exit(prompt_ui.run(main))
