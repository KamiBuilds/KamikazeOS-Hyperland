import json
import sys
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'bin'))
import vpn


def reply(data):
    return subprocess.CompletedProcess([], 0, json.dumps(data), '')


class NetBirdTests(unittest.TestCase):
    def test_states(self):
        for phase, status, action in [
            ('Idle','Disconnected','up'), ('NeedsLogin','Sign in required','up'),
            ('SessionExpired','Sign in required','up'), ('LoginFailed','Sign in required','up'),
            ('Connecting','Connecting','down'), ('Connected','Connected','down')]:
            with patch.object(vpn.subprocess,'run',return_value=reply({'daemonStatus':phase})):
                value = vpn.nb_status('netbird')
                self.assertEqual((value['status'],value['action']), (status,action))

    def test_route_is_on_netbird(self):
        devices = json.dumps([dict(ifname='wt0',addr_info=[dict(local='100.64.0.5')])])
        for dev, label in [('wt0','Route installed'),('wlan0','Route missing')]:
            with patch.object(vpn,'query',side_effect=[devices,json.dumps([dict(dst=vpn.HOMELAB,dev=dev)])]):
                self.assertEqual(vpn.homelab_route('100.64.0.5'),label)

    def test_no_cli(self):
        with patch.object(vpn.shutil,'which',return_value=None):
            self.assertEqual(vpn.netbird('status')['status'],'Not installed')

    def test_fixed_actions(self):
        with patch.object(vpn.shutil,'which',return_value='/usr/bin/netbird'):
            for op in ('up','down'):
                with patch.object(vpn.subprocess,'run',side_effect=[
                        subprocess.CompletedProcess([],0,b'',b''),reply({'daemonStatus':'Idle'})]) as run:
                    vpn.netbird(op)
                    self.assertEqual([c.args[0] for c in run.call_args_list],
                                     [['/usr/bin/netbird',op],['/usr/bin/netbird','status','--json']])
            with self.assertRaises(ValueError): vpn.netbird('logout')

    def test_failure_is_private(self):
        with patch.object(vpn.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'','permission denied SECRET')):
            result = vpn.nb_status('netbird')
            self.assertEqual(result['action'],'')
            self.assertNotIn('SECRET',json.dumps(result))
        with patch.object(vpn.subprocess,'run',side_effect=subprocess.TimeoutExpired([],4)):
            self.assertEqual(vpn.nb_status('netbird')['status'],'Unavailable')
