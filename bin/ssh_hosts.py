"""Read-only guest address lookup and local Quick SSH address book."""
import concurrent.futures
import http.client
import ipaddress
import json
import re
import ssl

import prompt_ui as ui
import pve


def get(c, guest, route):
    node, kind, vmid = guest['node'], guest['kind'], str(guest['vmid'])
    if (not re.fullmatch(r'[A-Za-z0-9._-]+', node) or node in ('.','..')
            or kind not in ('lxc','qemu') or not vmid.isdigit()):
        raise ValueError('Invalid guest')
    host, port = pve.endpoint(c['url'])
    context = ssl.create_default_context(cafile=c.get('ca') or None)
    conn = http.client.HTTPSConnection(host, port, context=context, timeout=5)
    try:
        path = f'/api2/json/nodes/{node}/{kind}/{vmid}/{route}'
        conn.request('GET', path, headers={'Authorization':'PVEAPIToken='+c['id']+'='+c['secret']})
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError('HTTP '+str(response.status))
        return json.loads(response.read(1048576))['data']
    finally:
        conn.close()


def addresses(interfaces):
    found = set()
    for nic in interfaces:
        if re.match(r'^(lo$|docker|br-|veth|virbr|podman|cni)', nic.get('name','')):
            continue
        values = [nic.get('inet','')]
        values.extend(x.get('ip-address','') for x in nic.get('ip-addresses') or [])
        for raw in values:
            try:
                addr = ipaddress.IPv4Interface(str(raw)).ip
            except ValueError:
                continue
            if not (addr.is_loopback or addr.is_link_local or addr.is_multicast or
                    addr.is_reserved or addr.is_unspecified):
                found.add(str(addr))
    return sorted(found)


def discover(c, g):
    try:
        if g['kind']=='lxc':
            config=get(c,g,'config')
            nics=[]
            for key, value in config.items():
                if re.fullmatch('net[0-9]+',key):
                    parts=dict(pair.split('=',1) for pair in value.split(',') if '=' in pair)
                    nics.append(dict(name=parts.get('name',''),inet=parts.get('ip','')))
        else:
            config=get(c,g,'config')
            nics=[]
            for key,value in config.items():
                if re.fullmatch('ipconfig[0-9]+',key):
                    nics.extend(dict(inet=part[3:]) for part in value.split(',') if part.startswith('ip='))
        static=addresses(nics)
    except (OSError,ValueError,TypeError,AttributeError,KeyError,http.client.HTTPException):
        static=[]
    if g['status']!='running':
        return static,'configured' if static else 'offline'
    try:
        lxc=g['kind']=='lxc'
        data=get(c,g,'interfaces' if lxc else 'agent/network-get-interfaces')
        live=addresses(data if lxc else data['result'])
        if live:return live,'live'
    except (OSError,ValueError,TypeError,AttributeError,KeyError,http.client.HTTPException):
        pass
    return static,'configured' if static else 'enter address'


def resolve(value, saved):
    user,_,alias=value.rpartition('@')
    matches=[]
    for ident,target in saved.items():
        try:
            kind,vmid,name=json.loads(ident)
        except (ValueError,TypeError):
            continue
        if alias.casefold() in (str(vmid),str(name).casefold()):
            matches.append(target)
    if len(matches)>1:raise ValueError('Ambiguous guest. Use its unique VMID.')
    if not matches:return value
    return user+'@'+matches[0].split('@')[-1] if user else matches[0]


def sync(c, guests, ids=()):
    import power
    if any(not x.isdigit() for x in ids):raise ValueError('Use numeric guest IDs.')
    rows=sorted((g for g in guests if not ids or str(g['vmid']) in ids),key=lambda g:int(g['vmid']))
    if not rows:raise ValueError('No matching guests visible to this token.')
    missing=sorted(set(ids)-{str(g['vmid']) for g in rows})
    original=power.targets()
    ui.header('SSH   /   IMPORT GUESTS')
    print('  Reading addresses from Proxmox. No guest will be started.')
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(lambda g:discover(c,g),rows))
    users={}
    for kind,label in [('lxc','Container'),('qemu','VM')]:
        if any(g['kind']==kind for g in rows):
            user=ui.ask(label+' SSH username (blank = OpenSSH default)')
            if user and not power.valid(user+'@example'):raise ValueError('Invalid username.')
            users[kind]=user+'@' if user else ''
    suffix=''
    if 'lxc' in users:
        port=ui.ask('Container SSH port','22')
        if not power.valid('example:'+port):raise ValueError('Invalid port.')
        if port!='22':suffix=':'+port
    pending={}
    notes={}
    for g,(ips,source) in zip(rows,results):
        i=str(g['vmid'])
        saved=original.get(power.target_id(g))
        pending[i]=saved or (users[g['kind']]+ips[0]+(suffix if g['kind']=='lxc' else '') if len(ips)==1 else '')
        if len(ips)>1:source='choose '+' / '.join(ips)
        notes[i]=('saved' + (' · now '+' / '.join(ips) if ips and saved.split('@')[-1].split(':')[0] not in ips else '')) if saved else source
    while True:
        ui.header('SSH   /   REVIEW')
        for g in rows:
            i=str(g['vmid'])
            print(f"  {i:>4}  {ui.clean(g['name']):<17} {ui.clean(pending[i]) or '—':<24} {notes[i]}")
        if missing:print('  Not visible to this token: '+', '.join(missing))
        print('\n  Type an ID to edit its user@host[:port] or SSH alias.')
        print('  s saves filled rows. Ctrl+C cancels. Existing entries are kept.')
        choice=ui.ask('ID or s')
        if choice=='s':break
        if choice not in pending:continue
        value=ui.ask('Address (- to skip)',pending[choice])
        if value=='-':value=''
        if value and not power.valid(value):
            ui.ask('Invalid target. Press Enter to return')
            continue
        pending[choice]=value
        notes[choice]='edited' if value else 'skipped'
    if c!=pve.read() or power.targets()!=original:
        raise ValueError('Settings changed. Reopen SSH import.')
    selected={power.target_id(g):pending[str(g['vmid'])] for g in rows if pending[str(g['vmid'])]}
    if selected:ui.write(power.TARGETS,{**original,**selected})
    return f'{len(selected)} of {len(rows)+len(missing)} selected. Check server fingerprints on first login.'
