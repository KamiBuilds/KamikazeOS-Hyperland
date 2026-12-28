"""Desktop VPN actions. Authentication stays with the installed client."""
import json,os,pathlib,re,shutil,subprocess,sys
BASE=pathlib.Path(__file__).resolve().parents[1]
SERVER=pathlib.Path.home()/'.config/kamikaze-vpn/gateway'
def cisco(name):
    for folder in ('secureclient','anyconnect'):
        p=pathlib.Path('/opt/cisco')/folder/'bin'/name
        if p.is_file() and os.access(p,os.X_OK):return str(p)
    return ''
def query(*args):
    try:
        r=subprocess.run(args,capture_output=True,text=True,timeout=3,env=dict(os.environ,LC_ALL='C'))
        return r.stdout if r.returncode==0 else ''
    except (OSError,subprocess.SubprocessError):return ''
def profiles():
    rows={}
    active=set(query('nmcli','-g','UUID','connection','show','--active').splitlines())
    for line in query('nmcli','-t','--escape','no','-f','UUID,TYPE,NAME','connection','show').splitlines():
        bits=line.split(':',2)
        if len(bits)!=3:continue
        uid,kind,name=bits
        if kind in ('vpn','wireguard') and re.fullmatch(r'[0-9a-fA-F-]{36}',uid):
            rows[uid]=dict(uid=uid,name=name,kind=kind,up=uid in active)
    return rows
def valid(s):
    return bool(re.fullmatch(r'(?:https://)?[a-zA-Z0-9][a-zA-Z0-9.-]*(?::[0-9]{1,5})?(?:/[a-zA-Z0-9._/-]*)?',s))
def gateway():
    try:s=SERVER.read_text().strip()
    except OSError:return ''
    return s if valid(s) else ''
def state():
    cli=cisco('vpn')
    statuses=re.findall(r'(?im)^\s*(?:>+\s*)?state:\s*([a-z]+)',query(cli,'state') if cli else '')
    return dict(cli=bool(cli),gui=bool(cisco('vpnui')),server=gateway(),status=statuses[-1].capitalize() if statuses else ('Unknown' if cli else 'Use client'),profiles=list(profiles().values()),editor=bool(shutil.which('nm-connection-editor')))
def configure():
    import prompt_ui as ui
    ui.header('CISCO   /   VPN GATEWAY')
    print('  Trusted hostname or HTTPS address only. Use - to forget.')
    host=ui.ask('Gateway',gateway())
    if not host:return ''
    if host=='-':SERVER.unlink(missing_ok=True);return ''
    if not valid(host):raise ValueError('Use a hostname or HTTPS address without credentials.')
    SERVER.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    SERVER.write_text(host);SERVER.chmod(0o600)
    return host
def command(args):
    if args in (['connect'],['disconnect']):
        cli=cisco('vpn')
        if not cli:raise ValueError()
        if args==['disconnect']:return [cli,'disconnect']
        host=gateway() or configure()
        return [cli,'connect',host] if host else []
    if len(args)==2 and args[0] in ('up','down'):
        row=profiles().get(args[1])
        if row and row['up']==(args[0]=='down'):
            return ['nmcli','--ask','connection',args[0],'uuid',row['uid']]
    raise ValueError()
HOMELAB = '192.168.2.0/24'


def homelab_route(peer_ip):
    """Check the local routing table without probing a host or exposing peer data."""
    try:
        devices = json.loads(query('ip', '-j', '-4', 'address', 'show'))
        routes = json.loads(query('ip', '-j', '-4', 'route', 'show', 'table', 'all'))
        devices = {d['ifname'] for d in devices
                   if any(a.get('local') == peer_ip for a in d.get('addr_info', []))}
        if not devices:
            return 'Route unknown'
        if any(r.get('dst') == HOMELAB and r.get('dev') in devices for r in routes):
            return 'Route installed'
        return 'Route missing'
    except (ValueError, KeyError, TypeError, AttributeError):
        return 'Route unknown'


def nb_result(status, action='', notice='', route=''):
    return dict(status=status, action=action, notice=notice, route=route, network=HOMELAB)


def nb_status(cli):
    try:
        result = subprocess.run([cli, 'status', '--json'], timeout=4, capture_output=True,
                                stdin=subprocess.DEVNULL, text=True, errors='replace')
        if 'permission denied' in result.stderr.lower():
            return nb_result('Access denied', notice='Check local NetBird service permissions.')
        data = json.loads(result.stdout)
        phase = str(data.get('daemonStatus') or data.get('daemonState') or '').lower()
        if phase in ('needslogin', 'loginfailed', 'sessionexpired'):
            return nb_result('Sign in required', 'up', 'Continue in your browser.')
        if phase in ('idle', 'disconnected', 'down'):
            return nb_result('Disconnected', 'up')
        if phase in ('connecting', 'reconnecting'):
            return nb_result('Connecting', 'down')
        peer = str(data.get('netbirdIp') or '').split('/')[0]
        if phase == 'connected' or (not phase and peer and (data.get('management') or {}).get('connected') is True):
            return nb_result('Connected', 'down', route=homelab_route(peer) if peer else 'Route unknown')
        if not phase and not peer and (data.get('management') or {}).get('connected') is False:
            return nb_result('Disconnected', 'up')
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        pass
    return nb_result('Unavailable', notice='Check the NetBird service with netbird status.')


def netbird(op):
    cli = shutil.which('netbird')
    if not cli:
        return nb_result('Not installed', notice='Install the NetBird client on this laptop.')
    message = ''
    if op in ('up', 'down'):
        try:
            # The daemon owns the profile and opens SSO if required. Never log its output.
            result = subprocess.run([cli, op], stdin=subprocess.DEVNULL, capture_output=True,
                                    timeout=100 if op == 'up' else 12)
            if result.returncode:
                message = 'Run netbird '+op+' in Kitty to check access or sign in.'
        except (OSError, subprocess.SubprocessError):
            message = 'Request timed out or failed. Check netbird status.'
    elif op != 'status':
        raise ValueError('Invalid NetBird action')
    current = nb_status(cli)
    if message:
        current['notice'] = message
    return current


def main(args):
    if len(args)==2 and args[0]=='netbird':
        print(json.dumps(netbird(args[1])))
        return
    if args==['state']:print(json.dumps(state()));return
    if args==['setup']:
        import prompt_ui
        return prompt_ui.run(lambda:'Gateway saved' if configure() else None)
    if args==['client'] and cisco('vpnui'):os.execl(cisco('vpnui'),'vpnui')
    if args==['editor'] and shutil.which('nm-connection-editor'):os.execlp('nm-connection-editor','nm-connection-editor')
    cmd=command(args)
    if cmd:
        os.execvp('kitty',['kitty','--config',str(BASE/'kitty/kitty.conf'),*cmd])
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
