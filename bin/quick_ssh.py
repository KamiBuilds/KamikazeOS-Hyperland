"""Start a Kitty SSH prompt and check that its child actually reached a terminal."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import time

BASE = Path(__file__).resolve().parents[1]

def report(message):
    print(message,file=sys.stderr,flush=True)
    # Only launcher status belongs here. Never log the destination or terminal input.
    folder=Path(os.environ.get("XDG_STATE_HOME") or Path.home()/".local/state")/"kamikazeos"
    try:
        folder.mkdir(parents=True,exist_ok=True)
        fd=os.open(folder/"ssh-launch.log",os.O_APPEND|os.O_CREAT|os.O_WRONLY|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"a") as log:
            print(time.strftime("%Y-%m-%d %H:%M:%S"),message,file=log)
    except OSError:pass

def palette():
    import theme, re
    try:t=theme.state()
    except (KeyError,ValueError,OSError):return []
    options=[]
    for field,key in [('background','bg'),('foreground','fg'),('cursor','accent'),
                      ('selection_background','surface'),('selection_foreground','fg'),
                      ('color6','accent'),('color14','accent'),('color8','muted')]:
        if re.fullmatch('#[a-fA-F0-9]{6}',t.get(key,'')):
            options.extend(['-o',field+'='+t[key]])
    return options


def launch(args):
    if args and (len(args)!=6 or args[-1]!='ssh' or not args[0].isdigit() or args[1] not in ('qemu','lxc')):
        raise ValueError('Invalid SSH guest')
    kitty=shutil.which('kitty')
    if not kitty:
        raise FileNotFoundError('Kitty is missing from PATH')
    with tempfile.TemporaryDirectory(prefix='kami-ssh-') as folder:
        ready=Path(folder)/'ready'
        # Retry with defaults only when the first Kitty exits before reaching the prompt.
        for config in (str(BASE/'kitty/kitty.conf'),'NONE'):
            env=dict(os.environ,KAMI_SSH_READY=str(ready))
            if config!='NONE':
                env['FONTCONFIG_FILE']=str(BASE/'kitty/fonts.conf')
            cmd=[kitty,'--class','kami-lab','--title','KamikazeOS / SSH','--config',config,
                 '-o','remember_window_size=no','-o','initial_window_width=78c',
                 '-o','initial_window_height=22c','-o','background_opacity=0.90',
                 sys.executable,'-B',str(BASE/'bin/power.py'),*(args or ['ssh'])]
            pos=cmd.index(sys.executable)
            cmd[pos:pos]=palette()
            child=subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                                   stderr=None,start_new_session=True)
            deadline=time.monotonic()+6
            while not ready.exists():
                if child.poll() is not None:break
                if time.monotonic()>=deadline:
                    report('SSH prompt did not report ready within six seconds.')
                    return 2
                time.sleep(.05)
            if ready.exists():
                report('SSH prompt started'+(' using Kitty defaults' if config=='NONE' else ''))
                return 0
            report('Kitty exited before opening SSH, status '+str(child.returncode))
    return 1

if __name__=='__main__':
    try:sys.exit(launch(sys.argv[1:]))
    except (OSError,ValueError) as exc:
        report('Cannot start SSH: '+str(exc))
        sys.exit(1)
