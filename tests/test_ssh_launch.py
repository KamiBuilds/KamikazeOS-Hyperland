"""Exercise the launcher with a pseudo-terminal and a local stand-in for ssh."""
import os,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import pve,power

class Launch(unittest.TestCase):
    def test_guest_no_api(self):
        with patch.object(pve,'check',side_effect=AssertionError),patch.object(pve,'read',return_value={'error':'Setup'}),patch.object(sys,'argv',['power.py','101','lxc','gitea','lab','running','ssh']),patch('builtins.input',return_value='lab.test'),patch('builtins.print'),patch.object(power.subprocess,'call',return_value=0) as call:
            power.main()
            call.assert_called_once_with(['ssh','-o','StrictHostKeyChecking=ask','--','lab.test'])

    def test_kitty_prompt(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            env=dict(os.environ,PATH=d+':'+os.environ['PATH'],HOME=d,XDG_STATE_HOME=d)
            # Fake Kitty allocates a real PTY, only submitting input after seeing the prompt.
            kitty=base/'kitty'
            kitty.write_text("""#!/usr/bin/env python3
import os,pty,sys,select
from pathlib import Path
base=Path.home()
with (base/'configs').open('a') as f: print(sys.argv[sys.argv.index('--config')+1],file=f)
if os.getenv('SIM_FAIL') and 'NONE' not in sys.argv:sys.exit(1)
pos=sys.argv.index('-B')-1
pid,fd=pty.fork()
if pid==0:os.execv(sys.argv[pos],sys.argv[pos:])
data=b''
while '❯'.encode() not in data:
    if not select.select([fd],[],[],3)[0]:sys.exit(2)
    data+=os.read(fd,4096)
(base/'prompt').write_bytes(data)
os.write(fd,b'kami@guest.test'+bytes([10]))
if 'ssh'==sys.argv[-1] and 'SIM_FAIL' not in os.environ:
    data=b''
    while '❯'.encode() not in data:
        if not select.select([fd],[],[],3)[0]:sys.exit(3)
        data+=os.read(fd,4096)
    os.write(fd,bytes([3]))
    data=b''
    while 'Cleared'.encode() not in data:
        if not select.select([fd],[],[],3)[0]:sys.exit(4)
        data+=os.read(fd,4096)
    (base/'ctrl-ok').touch()
    os.write(fd,b'/quit'+bytes([10]))
os.waitpid(pid,0)
""")
            ssh=base/'ssh'
            ssh.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$HOME/target"\n')
            for tool in (ssh,kitty):tool.chmod(0o700)
            for args in ([],['101','lxc','gitea','node','running','ssh']):
                if args:env['SIM_FAIL']='1'
                result=subprocess.run([sys.executable,'-B',str(ROOT/'bin/quick_ssh.py'),*args],env=env,capture_output=True,timeout=10)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertIn('QUICK SSH',(base/'prompt').read_text())
                self.assertEqual((base/'target').read_text().splitlines(),['-o','StrictHostKeyChecking=ask','--','kami@guest.test'])
                (base/'target').unlink()
            self.assertTrue((base/'ctrl-ok').exists())
            self.assertNotIn('guest.test',(base/'kamikazeos/ssh-launch.log').read_text())
            self.assertEqual((base/'configs').read_text().splitlines()[-1],'NONE')
