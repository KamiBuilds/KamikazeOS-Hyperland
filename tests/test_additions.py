import sys,pathlib,tempfile,unittest,shutil
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import gallery,theme,power,pve
class Extra(unittest.TestCase):
 def test_import(self):
    with tempfile.TemporaryDirectory() as d:
        b=pathlib.Path(d)/'rice';shutil.copytree(ROOT/'config',b)
        with patch.object(theme,'BASE',b),patch.object(gallery,'BASE',b):
            dest=gallery.add((b/'wallpaper.png').as_uri())
            self.assertEqual(theme.apply('yoru',dest)['path'],str(dest))
 def test_private(self):
    self.assertRaises(ValueError,gallery.download,'https://127.0.0.1/test')
 def test_power(self):
    c=dict(url='https://pve:8006',id='x',secret='fake')
    g=dict(kind='lxc',vmid=102,name='test',node='pve',status='running')
    with patch.object(pve,'read',return_value=c),patch.object(power,'allowed',return_value=[]) as allow,patch.object(pve,'fetch',return_value={'guests':[g]}),patch.object(power.http.client,'HTTPSConnection') as conn:
        self.assertRaises(ValueError,power.send,c,g,'reboot')
        allow.return_value=[power.key(g)]
        self.assertRaises(ValueError,power.send,c,g,'reset')
        conn.assert_not_called()
        power.send(c,g,'reboot')
        self.assertEqual(conn.return_value.request.call_args.args,('POST','/api2/json/nodes/pve/lxc/102/status/reboot'))
        g['kind']='qemu';allow.return_value=[power.key(g)]
        power.send(c,g,'reset')
        self.assertEqual(conn.return_value.request.call_args.args,('POST','/api2/json/nodes/pve/qemu/102/status/reset'))
