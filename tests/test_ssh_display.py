import os
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'bin'))
import ssh_privacy, power, pve, prompt_ui, ssh_hosts

class PrivateSSH(unittest.TestCase):
    def test_display(self):
        for addr in [b'192.0.2.21',b'2001:db8::1',b'fe80::ab12:ef21']:
            for line in (b"kami@%s's password: ", b'Last login from %s', b'Connection to %s closed.'):
                self.assertNotIn(addr,ssh_privacy.mask(line%addr))
        self.assertEqual(ssh_privacy.mask(b'12:03:18 SHA256:abc123'),b'12:03:18 SHA256:abc123')
    def test_connection_options(self):
        import subprocess
        cmd=power.ssh_command('kami@192.0.2.1:47283')
        self.assertIn('ConnectTimeout=8',cmd)
        self.assertIn('ConnectionAttempts=1',cmd)
        self.assertIn('StrictHostKeyChecking=ask',cmd)
        self.assertEqual(power.connection_label(cmd),'Connecting on port 47283…')
        cfg=subprocess.CompletedProcess([],0,'hostname 192.0.2.1\nport 2222\n')
        with patch.object(subprocess,'run',return_value=cfg):
            self.assertEqual(power.connection_label(power.ssh_command('proxy')),'Connecting on port 2222…')
        with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('ssh',3)):
            self.assertEqual(power.connection_label(power.ssh_command('proxy')),'Connecting…')

    def test_port(self):
        guest=dict(name='proxy',kind='lxc',status='running',vmid=100)
        with tempfile.TemporaryDirectory() as d, patch.object(power,'TARGETS',pathlib.Path(d)/'ssh.json'), patch.object(pve,'read',return_value={}), patch.object(pve,'check',return_value=dict(guests=[guest])), patch.object(prompt_ui,'ask',return_value='kami'), patch.object(ssh_hosts,'discover',return_value=(['192.0.2.1'],'live')):
            self.assertEqual(power.guest_login('100'),'kami@192.0.2.1')
            (pathlib.Path(d)/'lxc-port').write_text('47283')
            self.assertEqual(power.guest_login('100'),'kami@192.0.2.1:47283')
            with patch.object(power,'targets',return_value={power.target_id(guest):'kami@192.0.2.1:2222'}):
                self.assertEqual(power.guest_login('100'),'kami@192.0.2.1:2222')
            guest['kind']='qemu'
            self.assertEqual(power.guest_login('100'),'kami@192.0.2.1')
if __name__=='__main__':unittest.main()
