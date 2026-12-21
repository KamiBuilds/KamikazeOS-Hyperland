from pathlib import Path
import tempfile,unittest,sys,shutil
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import pve,power,theme
class Update(unittest.TestCase):
 def test_power_paths(self):
    c=dict(url='https://pve:8006',id='x',secret='fake')
    for kind in ('lxc','qemu'):
        for status in ('stopped','running','unknown'):
            g=dict(kind=kind,vmid=105,node='test',name='example',status=status)
            with patch.object(pve,'read',return_value=c),patch.object(power,'allowed',return_value=[power.key(g)]),patch.object(pve,'fetch',return_value={'guests':[g]}) as fetch,patch.object(power.http.client,'HTTPSConnection') as conn:
                for a in ('start','shutdown','stop','reboot','reset','destroy'):
                    if (status=='stopped' and a=='start') or (status=='running' and (a in ['shutdown','stop','reboot'] or (kind=='qemu' and a=='reset'))):
                        power.send(c,g,a)
                        self.assertEqual(conn.return_value.request.call_args.args,('POST',f'/api2/json/nodes/test/{kind}/105/status/{a}'))
                    else:self.assertRaises(ValueError,power.send,c,g,a)
                fetch.return_value={'guests':[dict(g,name='other')]}
                self.assertRaises(ValueError,power.send,c,g,'start' if status=='stopped' else 'stop')
 def test_target(self):
    for host in ('gitea','kami@192.0.2.11'):
        self.assertEqual(power.ssh_command(host)[-2:],['--',host])
    for host in ('-V','bad name','root@-foo','a;b','user@host:0','a:65536','a:22 -v',''):
        self.assertRaises(ValueError,power.ssh_command,host)
    self.assertEqual(power.ssh_command('user@host:2222')[-4:],['-p','2222','--','user@host'])
 def test_lock(self):
    with tempfile.TemporaryDirectory() as d:
        b=Path(d)/'rice';shutil.copytree(ROOT/'config',b)
        with patch.object(theme,'BASE',b):
            extra=b/'wallpapers/custom-123.jpg'
            shutil.copy(b/'wallpapers/2b.jpg',extra)
            for preset,override in [('2b',None),('melancholia',None),('yoru',None),('makima',extra)]:
                state=theme.apply(preset,override)
                expected=Path(state['path']).relative_to(b)
                self.assertIn('path = ~/.config/kamikazeos/'+str(expected)+'\n',(b/'hypr/hyprlock.conf').read_text())
