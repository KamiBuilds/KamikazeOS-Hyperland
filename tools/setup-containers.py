#!/usr/bin/env python3
"""On the PVE node: python3 setup-containers.py [--apply] [100 101 ...]
Preview by default. Local running LXC only. Use on trusted LAN/VPN guests.
Installs and enables stock OpenSSH (may listen on every interface).
Does not edit SSH policy, grant sudo, start guests, or change existing passwords.
Use a different guest-only password for each CT. To disable a login, use
pct exec ID -- passwd -l kami (this only locks password authentication).
"""
import argparse
import getpass
import os
import re
import shutil
import subprocess
import sys
import warnings

PROBE = r"""
set -eu
. /etc/os-release
case "$ID" in
  debian|ubuntu) family=apt ;;
  fedora|rocky|almalinux|centos|rhel) family=dnf ;;
  alpine) family=apk ;;
  arch) family=pacman ;;
  *) echo unsupported; exit ;;
esac
if id kami >/dev/null 2>&1; then
  if [ -f /etc/kami-ssh-pending ] && [ "$(cat /etc/kami-ssh-pending)" = "$(id -u kami)" ] &&
     grep -Eq '^kami:!+:|^kami:\*:' /etc/shadow; then
    echo "$family resume"
  else
    echo existing
  fi
elif [ -e /home/kami ] || [ -L /home/kami ] || [ -e /etc/kami-ssh-pending ] ||
     grep -q '^kami:' /etc/group; then
  echo conflict
elif [ "$family" = apk ] && command -v rc-service >/dev/null; then
  echo "$family new"
elif [ "$family" != apk ] && [ -d /run/systemd/system ]; then
  echo "$family new"
else
  echo unsupported
fi
"""

PREPARE = r"""
set -eu
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
service=sshd
if [ "$1" = apt ]; then service=ssh; fi
if ! command -v sshd >/dev/null; then
  case "$1" in
    apt) export DEBIAN_FRONTEND=noninteractive
         apt-get update; apt-get install -y --no-install-recommends openssh-server ;;
    dnf) dnf -y install openssh-server ;;
    apk) apk add --no-cache openssh openssh-server ;;
    pacman) pacman -S --needed --noconfirm openssh ;;
    *) exit 1 ;;
  esac
fi
command -v chpasswd >/dev/null
ssh-keygen -A
mkdir -p /run/sshd
sshd -t
settings=$(sshd -T -C user=kami,host=localhost,addr=127.0.0.1)
echo "$settings" | grep -qx 'passwordauthentication yes' || {
  echo "Password login disabled. Existing policy preserved."; exit 1; }
echo "$settings" | grep -Eq '^authenticationmethods (any|password)$' || {
  echo "Custom authentication policy. Review manually."; exit 1; }
echo "$settings" | grep '^port '
if [ "$1" = apk ]; then
  rc-update add sshd default
  rc-service sshd status >/dev/null 2>&1 || rc-service sshd start
else
  systemctl enable --now "$service.service"
  systemctl is-active --quiet "$service.service"
fi
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
if [ "$2" = new ]; then
  if id kami >/dev/null 2>&1 || [ -e /home/kami ] || [ -L /home/kami ]; then exit 1; fi
  if [ "$1" = apk ]; then
    adduser -D -s /bin/sh kami
  else
    guest_shell=/bin/sh
    if [ -x /bin/bash ]; then guest_shell=/bin/bash; fi
    useradd -m -s "$guest_shell" -p '!' kami
  fi
  umask 077
  set -C
  id -u kami > /etc/kami-ssh-pending
fi
"""

SET_PASSWORD = r"""
set -eu
test "$(cat /etc/kami-ssh-pending)" = "$(id -u kami)"
test "$(id -u kami)" != 0
grep -Eq '^kami:!+:|^kami:\*:' /etc/shadow
chpasswd
rm -f /etc/kami-ssh-pending
"""

def pct(*args, **kw):
    return subprocess.run(['pct', *args], check=True, text=True, **kw)

def guest(ct, code, *args, **kw):
    return pct('exec', ct, '--', '/bin/sh', '-c', code, 'kami', *args, **kw)

def probe(ct):
    return guest(ct, PROBE, capture_output=True, timeout=30).stdout.strip()

def password(ct):
    while True:
        first = getpass.getpass(f'CT {ct} • new password for kami: ')
        if len(first) < 12 or any(c in first for c in ':\r\n\0'):
            print('Use at least 12 characters without colons or line breaks.')
        elif first == getpass.getpass('Repeat password: '):
            return first
        else:
            print('Passwords differ. Try again.')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('ids', nargs='*')
    args = parser.parse_args()
    if not shutil.which('pct') or os.geteuid():
        parser.error('Run as root on the Proxmox node.')
    if args.apply and not sys.stdin.isatty():
        parser.error('Use an interactive node console for passwords.')
    warnings.simplefilter('error', getpass.GetPassWarning)
    rows = {}
    for line in pct('list', capture_output=True).stdout.splitlines():
        fields = line.split()
        if len(fields) >= 2 and re.fullmatch(r'[1-9][0-9]{2,8}', fields[0]):
            rows[fields[0]] = fields[1]
    if set(args.ids) - rows.keys():
        parser.error('Unknown local container ID. Check pct list.')
    plan = {}
    failed = []
    for ct in dict.fromkeys(args.ids or rows):
        if rows[ct] != 'running':
            print(ct, 'skipped:', rows[ct])
            continue
        try:
            state = probe(ct)
            if re.fullmatch(r'(apt|dnf|apk|pacman) (new|resume)', state):
                plan[ct] = state
                print(ct, state, '• enable OpenSSH and set kami password')
            else:
                print(ct, 'skipped:', state if state in ('existing','conflict','unsupported') else 'unexpected response')
        except subprocess.SubprocessError:
            print(ct, 'probe failed')
            failed.append(ct)
    if not args.apply:
        print('Preview only. Use --apply to install on eligible containers.')
    elif plan:
        print('Stock SSH may listen on all interfaces. Restrict access to LAN/VPN first.')
        if input('Type YES to apply to the listed targets: ') != 'YES':
            return 1
        for ct, state in plan.items():
            print(f'\nCT {ct}', flush=True)
            try:
                if probe(ct) != state:
                    raise ValueError('Guest changed. Preview again.')
                guest(ct, PREPARE, *state.split(), stdin=subprocess.DEVNULL)
                guest(ct, SET_PASSWORD, input='kami:' + password(ct) + '\n')
                print(ct, 'configured. Verify the fingerprint on first login.')
            except (subprocess.SubprocessError, ValueError):
                print(ct, 'failed. Inspect the guest before retrying.')
                failed.append(ct)
    if failed:
        print('Failed:', *failed)
    return int(bool(failed))

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        sys.exit('Cancelled. Completed containers are unchanged.')
