import unittest,sys,pathlib
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'bin'))
import vpn
class VPN(unittest.TestCase):
 def test_cisco(self):
    with patch.object(vpn,'cisco',return_value='/opt/cisco/secureclient/bin/vpn') as client,patch.object(vpn,'gateway',return_value='vpn.example.org'):
        self.assertEqual(vpn.command(['connect']),[client.return_value,'connect','vpn.example.org'])
        self.assertEqual(vpn.command(['disconnect']),[client.return_value,'disconnect'])
        self.assertFalse(vpn.valid('https://user:pass@example.org'))
        self.assertFalse(vpn.valid('bad;command'))
 def test_nm(self):
    a='1'*36;b='2'*36;c='3'*36
    with patch.object(vpn,'query',side_effect=lambda *args: a if '--active' in args else f'{a}:wireguard:Home\n{b}:vpn:Lab: Test\n{c}:wifi:Home'):
        self.assertEqual(vpn.command(['up',b])[-1],b)
        self.assertEqual(vpn.command(['down',a])[-1],a)
        self.assertRaises(ValueError,vpn.command,['down',c])
        self.assertRaises(ValueError,vpn.command,['up',a])
 def test_cisco_status(self):
    with patch.object(vpn,'cisco',return_value='/opt/cisco/secureclient/bin/vpn'),patch.object(vpn,'profiles',return_value={}),patch.object(vpn,'gateway',return_value=''),patch.object(vpn,'query') as query:
        for output,expected in [(' >> state: Connecting\n >> state: Connected','Connected'),('state: Disconnected','Disconnected'),('previous state: Connected','Unknown'),('','Unknown')]:
            query.return_value=output
            self.assertEqual(vpn.state()['status'],expected)
 def test_kitty_launch(self):
    with patch.object(vpn,'command',return_value=['vpn','disconnect']),patch.object(vpn.os,'execvp') as launch:
        vpn.main(['disconnect'])
        self.assertEqual(launch.call_args.args[1][-2:],['vpn','disconnect'])
        self.assertNotIn('--hold',launch.call_args.args[1])
