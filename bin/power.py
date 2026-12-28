#!/usr/bin/env python3
import json,re,sys,ssl,http.client,os
import pve,subprocess
import ssh_privacy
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
    return ['ssh','-o','StrictHostKeyChecking=ask','-o','ConnectTimeout=8',
            '-o','ConnectionAttempts=1']+opts+(['-p',port] if sep else [])+['--',host]

def connection_label(command):
    """Report only the port, including per-host OpenSSH overrides."""
    if '-p' in command:
        port=command[command.index('-p')+1]
    else:
        try:
            cfg=subprocess.run(['ssh','-G',*command[1:]],capture_output=True,
                               text=True,timeout=3)
            match=re.search(r'^port ([0-9]{1,5})$',cfg.stdout,re.M)
            port=match[1] if cfg.returncode==0 and match else None
        except (OSError,subprocess.TimeoutExpired,UnicodeError):
            port=None
    return 'Connecting'+(' on port '+port if port else '')+'…'

def actions(g):
    if g['status']=='stopped':return ['start']
    if g['status']!='running':return []
    return ['shutdown','reboot','stop']+(['reset'] if g['kind']=='qemu' else [])

def key(g):return [g['kind'],str(g['vmid']),g['name']]
def send(c,g,action):
    if c!=pve.read():raise ValueError()
    if g['kind'] not in ('qemu','lxc') or action not in actions(g):raise ValueError()
    if g['node'] in ('.','..') or not re.fullmatch('[a-zA-Z0-9._-]+',g['node']) or not str(g['vmid']).isdigit():raise ValueError()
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
        host=ui.hidden('SSH',default)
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
    print('  Connecting…\n',flush=True)
    status=ssh_privacy.connect(ssh_command(host))
    if status:raise ValueError('SSH exited with status '+str(status)+'. Check the message above.')

def unresolved_label(address, guest, username):
    """Only fall back for an unresolvable guest label, never a custom route."""
    import socket
    label=address.partition(':')[0]
    if not label or label.casefold()!=guest['name'].casefold():
        return False
    cmd=ssh_command(username+'@'+address)
    cfg=subprocess.run(['ssh','-G',*cmd[1:]],capture_output=True,text=True,timeout=5)
    if cfg.returncode:
        return False
    options=dict(line.split(' ',1) for line in cfg.stdout.splitlines() if ' ' in line)
    if options.get('hostname','').casefold()!=label.casefold():
        return False
    if any(options.get(k,'none')!='none' for k in ('proxycommand','proxyjump')):
        return False
    try:
        socket.getaddrinfo(label,None)
    except socket.gaierror as exc:
        return exc.errno==socket.EAI_NONAME
    return False


def guest_login(vmid):
    """Resolve the current guest, then let OpenSSH handle authentication."""
    import prompt_ui as ui
    import ssh_hosts
    c=pve.read()
    if 'error' in c:raise ValueError('Connect Proxmox in Setup first.')
    result=pve.check(c)
    guest=next((x for x in result.get('guests',[]) if str(x['vmid'])==vmid),None)
    if not guest:raise ValueError(result.get('error') or 'Unknown guest ID.')
    if guest['status']!='running':raise ValueError('Start this guest before connecting.')
    saved=targets().get(target_id(guest),'')
    user,_,address=saved.rpartition('@')
    print('  '+ui.clean(guest['name'])+' · '+guest['kind'].upper()+' '+vmid)
    username=ui.ask('Username (case-sensitive)') or user or ('kami' if guest['kind']=='lxc' else '')
    if not re.fullmatch('[a-zA-Z0-9_][a-zA-Z0-9_.-]*',username):
        raise ValueError('Enter the login name inside this guest.')
    try:
        fallback=unresolved_label(address,guest,username)
    except subprocess.TimeoutExpired:
        raise ValueError('SSH configuration lookup timed out.')
    if fallback:
        print('  Saved name does not resolve. Looking up the guest IP in Proxmox.')
    if not address or fallback:
        _,sep,port=address.partition(':')
        ips,_=ssh_hosts.discover(c,guest)
        if len(ips)==1:
            address=ips[0]+sep+port
        else:
            if ips:print('  Multiple addresses. Enter the trusted destination privately.')
            else:print('  No IP returned. Check the guest network in Proxmox.')
            address=ui.hidden('Guest host or IP[:port]')
            if not address:raise ValueError('No destination selected.')
            if ':' not in address:address+=sep+port
    if c!=pve.read():raise ValueError('Settings changed. Select the guest again.')
    if guest['kind']=='lxc' and username!='kamiops':
        try: override=TARGETS.with_name('lxc-port').read_text().strip()
        except FileNotFoundError: override=''
        if override and (':' not in address or address.endswith(':22')):
            if not re.fullmatch('[1-9][0-9]{0,4}',override) or int(override)>65535:
                raise ValueError('Invalid LXC port setting.')
            address=address.split(':')[0]+':'+override
    return username+'@'+address


def ssh_menu():
    import prompt_ui as ui
    import ssh_hosts
    ui.header('QUICK SSH')
    if not sys.stdin.isatty() and os.environ.get('KAMI_SSH_READY'):
        raise ValueError('Kitty did not allocate a terminal.')
    marker=os.environ.pop('KAMI_SSH_READY','')
    if marker:
        os.environ.pop('FONTCONFIG_FILE',None)
        try:
            with open(marker,'x'):pass
        except FileNotFoundError:pass
    print('  Guest ID or saved name · /host for private address entry')
    print('  /import   import guests     /edit ID   change destination')
    print('  Ctrl+C    clear prompt      /quit      close Kitty')
    while True:
        try:
            value=ui.ask('Guest ID')
            if value=='/host':value=ui.hidden('SSH destination')
            if not value:continue
            if value in ('/quit','exit','quit'):return
            if value=='/import':
                print(main(['sync']))
                continue
            edit=re.fullmatch(r'/edit ([0-9]+)',value)
            if edit:
                print(main(['sync',edit[1]]))
                continue
            if not valid(value):raise ValueError('Use a guest number, name or user@host[:port].')
            host=guest_login(value) if value.isdigit() else ssh_hosts.resolve(value,targets())
            if host.split('@')[-1].split(':')[0].isdigit():
                raise ValueError('Enter a saved guest ID or a complete address.')
            command=ssh_command(host)
            print('  Connecting…',flush=True)
            status=ssh_privacy.connect(command)
            print('  Disconnected.' if not status else '  SSH exited with status '+str(status))
        except KeyboardInterrupt:
            print('\n  Cleared. Use /quit to close.')
        except EOFError:return
        except (ValueError,OSError) as exc:print('  '+ui.clean(str(exc))[:180])


def dashboard_power(args):
    if len(args)!=6:raise ValueError('Invalid action.')
    vmid,kind,name,node,status,action=args
    g=dict(vmid=vmid,kind=kind,name=name,node=node,status=status)
    c=pve.read()
    if 'error' in c or action not in actions(g):
        raise ValueError('Check Proxmox setup and guest state.')
    try:code=send(c,g,action)
    except ValueError:raise ValueError('Guest or status changed. Refresh before retrying.') from None
    except (OSError,http.client.HTTPException):
        raise ValueError('No response. Check Proxmox Tasks before retrying.') from None
    if code==403:raise ValueError('Permission denied. Check VM.PowerMgmt for the user and token.')
    if code!=200:raise ValueError('Proxmox rejected the request (HTTP '+str(code)+').')
    return 'Guest '+vmid+' · '+action+' requested. Check Tasks for completion.'


def main(args=None):
    import prompt_ui as ui
    if args is None:args=sys.argv[1:]
    if args==['ssh']:return ssh_menu()
    if len(args)==6 and args[-1]=='ssh':
        if not args[0].isdigit() or args[1] not in ('lxc','qemu'):raise ValueError('Invalid guest.')
        return ssh_prompt(dict(zip(('vmid','kind','name','node','status'),args[:5])))
    ui.header('PROXMOX   /   GUEST')
    c=pve.read()
    if 'error' in c:raise ValueError('Connect through Proxmox Setup first.')
    result=pve.check(c)
    if args[:1]==['sync'] and result.get('guests'):
        import ssh_hosts
        return ssh_hosts.sync(c,result['guests'],args[1:])
    if result['error']:raise ValueError(result['error'])
    guests=result['guests']
    if len(args) not in (1,6):raise ValueError('Choose a guest in the dashboard.')
    g=next((x for x in guests if str(x['vmid'])==args[0]),None)
    if not g or (len(args)==6 and args[1:5]!=[g['kind'],g['name'],g['node'],g['status']]):
        raise ValueError('Guest changed. Refresh the list and try again.')
    print('  '+ui.clean('{kind}  {vmid}  ·  {name}  /  {node}  ·  {status}'.format(**g))+'\n')
    op=args[5] if len(args)==6 else 'ssh'
    if op=='ssh':return ssh_prompt(g)
    if op not in actions(g):
        raise ValueError('Action unavailable. Check guest state.')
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
    if sys.argv[1:2]==['--dashboard']:
        try:print(dashboard_power(sys.argv[2:]))
        except (ValueError,OSError) as exc:
            print(str(exc) or 'Refresh and try again.')
            sys.exit(1)
    else:sys.exit(prompt_ui.run(main))
