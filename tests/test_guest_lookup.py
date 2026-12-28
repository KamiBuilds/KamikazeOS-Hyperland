import pathlib
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'bin'))
import ssh_hosts, pve, power, prompt_ui


class GuestLookup(unittest.TestCase):
    guest=dict(kind='lxc',status='running',vmid=100,name='proxy')

    def test_retry(self):
        with patch.object(ssh_hosts,'get',side_effect=[[],[{'name':'eth0','inet':'192.0.2.5/24'}]]):
            self.assertEqual(ssh_hosts.discover({},self.guest),(['192.0.2.5'],'live'))

    def test_private_error(self):
        with patch.object(ssh_hosts,'get',side_effect=[ValueError('HTTP 403'),OSError('private')]):
            self.assertEqual(ssh_hosts.discover({},self.guest),([], 'interfaces: HTTP 403 · config: network error'))

    def test_static(self):
        with patch.object(ssh_hosts,'get',side_effect=[ValueError('HTTP 403'),{'net0':'name=eth0,ip=192.0.2.3/24'}]):
            self.assertEqual(ssh_hosts.discover({},self.guest),(['192.0.2.3'],'configured'))

    def test_cpu(self):
        for value in (0,0.0002,0.003,0.01):
            node=pve.summarize([dict(type='node',cpu=value)])['nodes'][0]
            self.assertAlmostEqual(node['cpu'],value*100)

    def test_port_in_menu(self):
        with patch.object(prompt_ui,'ask',side_effect=['100','/quit']), patch.object(power,'guest_login',return_value='kami@192.0.2.1:2345'), patch.object(power.ssh_privacy,'connect',return_value=0), patch('builtins.print') as output:
            power.ssh_menu()
            output.assert_any_call('  Connecting on port 2345…',flush=True)
