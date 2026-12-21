#!/usr/bin/env python3
import json,re,sys,ssl,http.client,os,tempfile
import pve,subprocess
TARGETS=pve.FILE.with_name('ssh.json')
def target_id(g):return json.dumps(key(g))
def targets():
    try:return json.loads(TARGETS.read_text())
    except (ValueError,OSError):return {}
def valid(host):
    host,sep,port=host.partition(':')
    if sep and (not re.fullmatch('[1-9][0-9]{0,4}',port) or int(port)>65535):return False
    return bool(re.fullmatch(r'(?:[a-zA-Z0-9_][a-zA-Z0-9_.-]*@)?[a-zA-Z0-9][a-zA-Z0-9_.-]{0,252}',host))
def ssh_command(host):
    if not valid(host):raise ValueError()
    host,sep,port=host.partition(':')
    identity=os.path.expanduser('~/.ssh/kami_lxc')
    opts=['-o','IdentitiesOnly=yes','-i',identity] if host.startswith('kamiops@') and os.path.isfile(identity) else []
    return ['ssh','-o','StrictHostKeyChecking=ask']+opts+(['-p',port] if sep else [])+['--',host]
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
def ssh_prompt(g=None):
    import prompt_ui as ui
    ui.header('QUICK SSH')
    if not sys.stdin.isatty() and os.environ.get('KAMI_SSH_READY'):
        raise ValueError('Kitty did not allocate a terminal.')
    if g:
        print('  '+ui.clean('{kind}  {vmid}  ·  {name}  /  {node}'.format(**g))+'\n')
    print('  Enter an SSH alias, hostname, IP or user@host[:port].')
    print('  Ctrl+C cancels.'+('  Enter reuses a saved address.  - forgets it.' if g else '')+'\n')
    if not g:print('  Saved Proxmox names and IDs work here too.\n')
    # No cluster request or power permission is needed to start OpenSSH.
    c=pve.read() if g else {}
    remember=g is not None and 'error' not in c
    ident=target_id(g) if remember else None
    default=targets().get(ident,'') if remember else ''
    marker=os.environ.pop('KAMI_SSH_READY','')
    if marker:
        os.environ.pop('FONTCONFIG_FILE',None)
        try:
            with open(marker,'x'):pass
        except FileNotFoundError:pass  # slow startup after launcher timeout
    while True:
        host=ui.ask('SSH',default)
        if host=='-' and remember:
            if c!=pve.read():raise ValueError('Settings changed.')
            data=targets()
            data.pop(ident,None)
            ui.write(TARGETS,data)
            return 'SSH target removed'
        if valid(host):break
        print('  Use an alias or user@host[:port].')
    if remember:
        if c!=pve.read():raise ValueError('Settings changed.')
        data=targets()
        data[ident]=host
        ui.write(TARGETS,data)
    if not g:
        import ssh_hosts
        host=ssh_hosts.resolve(host,targets())
        if not valid(host):raise ValueError('Invalid saved SSH destination.')
    if g and g['status']!='running':
        return 'Target saved. Start the guest to connect.' if remember else 'Guest is stopped.'
    print('  Connecting to '+host+'…\n',flush=True)
    status=subprocess.call(ssh_command(host))
    if status:raise ValueError('SSH exited with status '+str(status)+'. Check the message above.')

def main():
    import prompt_ui as ui
    args=sys.argv[1:]
    if args==['ssh']:return ssh_prompt()
    if len(args)==6 and args[-1]=='ssh':
        if not args[0].isdigit() or args[1] not in ('lxc','qemu'):raise ValueError('Invalid guest.')
        return ssh_prompt(dict(zip(('vmid','kind','name','node','status'),args[:5])))
    ui.header('PROXMOX   /   '+('POWER ACCESS' if args==['choose'] else 'GUEST'))
    c=pve.read()
    if 'error' in c:raise ValueError('Connect through Proxmox Setup first.')
    result=pve.check(c)
    if args[:1]==['sync'] and result.get('guests'):
        import ssh_hosts
        return ssh_hosts.sync(c,result['guests'],args[1:])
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
    if op=='ssh':return ssh_prompt(g)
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
