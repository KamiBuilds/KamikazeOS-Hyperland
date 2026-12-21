import sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import power,pve,quick_ssh,theme

class LabPanel(unittest.TestCase):
    def test_dashboard(self):
        args=['101','lxc','demo','node','running','shutdown']
        with patch.object(pve,'read',return_value={}),patch.object(power,'send',return_value=200) as send:
            self.assertIn('requested',power.dashboard_power(args))
            send.return_value=403
            with self.assertRaisesRegex(ValueError,'VM.PowerMgmt'):power.dashboard_power(args)
            with self.assertRaises(ValueError):power.dashboard_power(args[:-1]+['reset'])
            self.assertEqual(send.call_count,2)

    def test_id_and_return(self):
        entries={power.target_id(dict(vmid=101,kind='lxc',name='demo')):'user@lab.test:33122'}
        guest=dict(vmid=101,kind='lxc',name='demo',status='running')
        with patch.object(pve,'read',return_value={}),patch.object(pve,'check',return_value={'guests':[guest]}),patch.object(power,'targets',return_value=entries),patch.object(power.subprocess,'Popen') as launch,patch('builtins.input',side_effect=['101','kami',KeyboardInterrupt,'demo','/quit']),patch('builtins.print'):
            launch.return_value.__enter__.return_value.wait.side_effect=[KeyboardInterrupt,255,0]
            power.ssh_menu()
            self.assertEqual(launch.call_count,2)
            self.assertEqual(launch.call_args_list[0].args[0][-1],'kami@lab.test')
            self.assertEqual(launch.call_args.args[0][-4:],['-p','33122','--','user@lab.test'])

    def test_missing_id_is_not_ip(self):
        with patch.object(power,'targets',return_value={}),patch.object(pve,'read',return_value={'error':'Setup'}),patch.object(power.subprocess,'Popen') as launch,patch('builtins.input',side_effect=['123','exit']),patch('builtins.print'):
            power.ssh_menu()
            launch.assert_not_called()

    def test_guest_login(self):
        guest=dict(vmid=102,kind='lxc',name='demo',status='running')
        with patch.object(pve,'read',return_value={}),patch.object(pve,'check',return_value={'guests':[guest]}),patch.object(power,'targets',return_value={}),patch('ssh_hosts.discover',return_value=(['192.0.2.4'],'live')) as look,patch('builtins.input',side_effect=['kami','guest','demo.test:25000']) as ask,patch('builtins.print'):
            self.assertEqual(power.guest_login('102'),'kami@192.0.2.4')
            self.assertIn('Username',ask.call_args.args[0])
            self.assertEqual(ask.call_count,1)
            look.return_value=([],'unknown')
            self.assertEqual(power.guest_login('102'),'guest@demo.test:25000')
            guest['status']='stopped'
            with self.assertRaises(ValueError):power.guest_login('102')
            self.assertEqual(ask.call_count,3)

    def test_palette(self):
        with patch.object(theme,'BASE',ROOT/'config'):
            for name in ('cobalt','yoru','makima'):
                colors=theme.presets()[name]
                with patch.object(theme,'state',return_value=colors):
                    options=quick_ssh.palette()
                    self.assertIn('color14='+colors['accent'],options)
                    self.assertIn('background='+colors['bg'],options)
