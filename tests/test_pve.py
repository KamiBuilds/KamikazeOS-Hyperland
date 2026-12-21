import sys,pathlib,unittest,ssl
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'bin'))
import pve
class Test(unittest.TestCase):
 def test_summary(self):
    d=pve.summarize([dict(type='node',node='pve',status='online',cpu=.13,mem=3,maxmem=4),dict(type='lxc',status='running'),dict(type='qemu',status='stopped'),dict(type='storage',disk=5,maxdisk=10)])
    self.assertEqual((d['online'],d['running'],d['nodes'][0]['ram'],d['storage'][0]['disk']),(1,1,75,50))
 def test_tls(self):
    for url in ['http://host','https://foo@host','https://host/path']:
        self.assertRaises(ValueError,pve.endpoint,url)
 def test_failed(self):
    with patch.object(pve,'fetch',side_effect=ssl.SSLCertVerificationError()):self.assertIn('CA',pve.check({})['error'])
 def test_get(self):
    with patch.object(pve.http.client,'HTTPSConnection') as conn:
        r=conn.return_value.getresponse.return_value;r.status=401
        result=pve.fetch(dict(url='https://pve:8006',id='x',secret='test'))
        self.assertIn('401',result['error']);self.assertEqual(conn.return_value.request.call_args.args,('GET','/api2/json/cluster/resources'))
if __name__=='__main__':unittest.main()
