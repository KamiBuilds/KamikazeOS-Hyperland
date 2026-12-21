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
    import prompt_ui as ui
    ui.header('PROXMOX   /   CONNECTION')
    old=read()
    if 'error' in old and old['error']!='Setup':raise ValueError(old['error'])
    print('  Enter keeps a saved value. Ctrl+C cancels.\n')
    url=ui.ask('HTTPS server',old.get('url',''))
    try:endpoint(url)
    except ValueError:raise ValueError('Use https://hostname:8006 without a path.') from None
    token=ui.ask('Token ID  ·  user@realm!name',old.get('id',''))
    if '!' not in token or '@' not in token.split('!')[0]:
        raise ValueError('Use the full API token ID, such as kami@pve!desktop.')
    ca=ui.ask('CA file  ·  optional, - for system trust',old.get('ca',''))
    ca='' if ca=='-' else os.path.expanduser(ca)
    if old.get('secret'):print('  Leave the secret blank to reuse it for unchanged settings.')
    c=with_saved_secret(old,dict(url=url,id=token,ca=ca,secret=ui.secret()))
    if not c['secret']:raise ValueError('Enter the secret for this server, token and CA.')
    print('  Checking HTTPS and cluster access…',flush=True)
    result=check(c)
    if result['error']:raise ValueError(result['error'])
    if read()!=old:raise ValueError('Settings changed. Please reopen Setup.')
    if old.get('url')!=url or old.get('id')!=token:
        FILE.with_name('guests.json').unlink(missing_ok=True)
        FILE.with_name('ssh.json').unlink(missing_ok=True)
    ui.write(FILE,c)
    return 'Connected  ·  settings saved for both desktops'

if __name__=='__main__':
    if sys.argv[1:]==['setup']:
        import prompt_ui
        sys.exit(prompt_ui.run(setup))
    else:
        try:
            c=read();print(json.dumps(c if 'error' in c else dashboard(c)))
        except Exception:print(json.dumps({'error':'Check local settings'}))
