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
def main(args):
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
