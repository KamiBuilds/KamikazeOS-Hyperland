import sys, tempfile, unittest, subprocess, os
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import ssh_hosts as hosts, power

class ImportSSH(unittest.TestCase):
    def test_import(self):
        c={'url':'https://example.test'}
        ct=dict(kind='lxc',vmid=200,name='demo',status='stopped')
        vm=dict(kind='qemu',vmid=201,name='dev',status='running')
        def get(c,g,path):
            return {'config':{'net0':'name=eth0,ip=192.0.2.2/24'},
                    'agent/network-get-interfaces':{'result':[{'name':'eth0','ip-addresses':[{'ip-address':'192.0.2.3'}]}]}}[path]
        with tempfile.TemporaryDirectory() as d,patch.object(power,'TARGETS',Path(d)/'targets'),patch.object(hosts,'get',get),patch.object(hosts.pve,'read',return_value=c),patch.object(hosts.ui,'ask',side_effect=['kamiops','demo','32000','s']),patch('builtins.print'):
            hosts.sync(c,[ct,vm])
            saved=power.targets()
            self.assertEqual(hosts.resolve('200',saved),'kamiops@192.0.2.2:32000')
            self.assertEqual(hosts.resolve('demo',saved),'kamiops@192.0.2.2:32000')
            self.assertEqual(hosts.resolve('dev',saved),'demo@192.0.2.3')
            self.assertEqual(hosts.resolve('example',saved),'example')
            self.assertEqual(hosts.addresses([dict(name='docker0',inet='172.17.0.1'),dict(inet='127.0.0.1')]),[])
    def test_node(self):
        with tempfile.TemporaryDirectory() as d:
            pct=Path(d)/'pct'
            pct.write_text("""#!/bin/bash
case "$1:$2" in
status:200) echo 'status: running';;
status:201) echo 'status: stopped';;
exec:200) echo "$@" >> "$HOME/log"; bash -n;;
*) exit 42;;
esac
""")
            pct.chmod(0o700)
            env=dict(os.environ,HOME=d,PATH=d+':'+os.environ['PATH'])
            args=['bash',str(ROOT/'tools/lxc-node.sh'),'abc','200','201']
            for _ in range(2):
                out=subprocess.check_output(args,env=env,text=True)
                self.assertIn('Skipped',out)
            log=(Path(d)/'log').read_text().splitlines()
            self.assertEqual(len(log),2)
            self.assertEqual(log[0],log[1])
            self.assertRegex(log[0],r'^exec 200 -- /bin/bash -s -- [2-5][0-9]{4} abc$')
            self.assertNotEqual(subprocess.run(args+['bad'],env=env).returncode,0)
