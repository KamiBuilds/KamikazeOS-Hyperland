import os,json,sys,tempfile,subprocess,select,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import pve,power,prompt_ui

class QuickTerminal(unittest.TestCase):
    def test_region_pipe(self):
        # Like slurp, this selector waits for EOF before reading any pointer input.
        # Quickshell keeps the editor stdin open for the entire editing session.
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d)
            Image.new('RGB',(42,28)).save(tmp/'sample.png')
            for name,script in [('slurp','cat >/dev/null; echo "21,15 42x28"'),
                                ('grim','test "$1" = -g && test "$2" = "21,15 42x28" && cat "$XDG_RUNTIME_DIR/sample.png"')]:
                tool=tmp/name
                tool.write_text('#!/bin/sh\n'+script+'\n')
                tool.chmod(0o700)
            env=dict(os.environ,XDG_RUNTIME_DIR=d,PATH=d+':'+os.environ['PATH'])
            with subprocess.Popen([sys.executable,'-B',str(ROOT/'bin/capture.py'),'overlay','screenshot'],
                                  env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
                try:
                    for command in [dict(op='retake',mode='screenshot',delay=0),dict(op='cancel')]:
                        self.assertTrue(select.select([proc.stdout],[],[],4)[0],'selector hung on stdin')
                        frame=json.loads(proc.stdout.readline())
                        self.assertEqual((frame['w'],frame['h']),(42,28))
                        proc.stdin.write(json.dumps(command)+'\n')
                        proc.stdin.flush()
                    self.assertEqual(proc.wait(timeout=3),0)
                    self.assertFalse(list(tmp.glob('kami-grab-*')))
                finally:
                    proc.stdin.close()
                    if proc.poll() is None:proc.kill()

    def test_ssh_reuse(self):
        guest=dict(kind='lxc',name='example',vmid=109,node='lab',status='running')
        with tempfile.TemporaryDirectory() as d,patch.object(power,'TARGETS',Path(d)/'ssh.json'),patch.object(pve,'read',return_value={}),patch.object(pve,'check',return_value=dict(error='',guests=[guest])),patch.object(sys,'argv',['power.py','109','lxc','example','lab','running','ssh']),patch('builtins.input',side_effect=['kami@guest','','-']),patch('builtins.print'),patch.object(power.subprocess,'call',return_value=0) as ssh:
            for _ in range(3):power.main()
            self.assertEqual(ssh.call_count,2)
            ssh.assert_called_with(['ssh','-o','StrictHostKeyChecking=ask','--','kami@guest'])
            self.assertEqual(power.targets(),{})
            self.assertEqual(power.TARGETS.stat().st_mode & 0o777,0o600)

    def test_setup(self):
        with tempfile.TemporaryDirectory() as d,patch.object(pve,'FILE',Path(d)/'access.json'),patch.object(pve,'check',return_value=dict(error='')),patch('builtins.input',side_effect=['https://pve:8006','kami@pve!api','','','','']),patch('builtins.print') as output,patch.object(prompt_ui,'secret',side_effect=['private-test-value','']):
            pve.setup()
            pve.setup()
            self.assertEqual(pve.read()['secret'],'private-test-value')
            self.assertNotIn('private-test-value',str(output.call_args_list))
            self.assertEqual(pve.FILE.stat().st_mode & 0o777,0o600)

    def test_power_cancel(self):
        guest=dict(kind='lxc',name='example',vmid=109,node='lab',status='running')
        with patch.object(pve,'read',return_value={}),patch.object(pve,'check',return_value=dict(error='',guests=[guest])),patch.object(sys,'argv',['power.py','109','lxc','example','lab','running','stop']),patch('builtins.input',return_value=''),patch('builtins.print'),patch.object(power,'allowed',return_value=[power.key(guest)]),patch.object(power,'send') as send:
            power.main()
            send.assert_not_called()
