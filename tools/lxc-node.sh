#!/usr/bin/env bash
# Runs on Proxmox via setup-lxc.sh. First argument is just the public key payload.
set -euo pipefail
umask 077
pub=$1
shift
[[ $pub =~ ^[a-zA-Z0-9+/=]+$ && $# -gt 0 ]] || exit 2
command -v pct >/dev/null
for id in "$@"; do [[ $id =~ ^[1-9][0-9]{2,8}$ ]] || exit 2; done
portfile="$HOME/.kami-lxc-port"
if [[ ! -e $portfile ]]; then
    ( set -C; shuf -i 20000-59999 -n1 > "$portfile" )
fi
read -r port < "$portfile"
[[ $port =~ ^[2-5][0-9]{4}$ ]] || exit 2
echo "SSH account kamiops · port $port"
failed=0
for id in "$@"; do
    echo "CT $id"
    if [[ $(pct status "$id") != 'status: running' ]]; then
        echo '  Skipped (stopped, unavailable or not a container)'
        continue
    fi
    if pct exec "$id" -- /bin/bash -s -- "$port" "$pub" <<'GUEST'
set -euo pipefail
port=$1
dir=/etc/kami-lxc-ssh
unit=/etc/systemd/system/kami-lxc-ssh.service
[[ -d /run/systemd/system && -x /usr/sbin/sshd ]] || { echo 'Needs systemd and openssh-server'; exit 1; }
[[ -f /etc/debian_version ]] || { echo 'Requires Debian or Ubuntu'; exit 1; }
key="ssh-ed25519 $2"
ssh-keygen -lf /dev/stdin <<<"$key"
if [[ -f $dir/managed ]]; then
    [[ $(cat "$dir/authorized_keys") == "$key" && $(cat "$dir/managed") == "$port" ]] || { echo 'Key or port mismatch. Review existing service.'; exit 1; }
else
    if getent passwd kamiops || getent group kamiops || [[ -e /home/kamiops || -e $dir || -e $unit ]]; then
        echo 'Existing account or files. Skipping.'
        exit 1
    fi
    listeners=$(ss -H -ltn "sport = :$port")
    [[ -z $listeners ]] || { echo 'Port in use'; exit 1; }
    install -d -m 755 "$dir"
    printf '%s\n' "$key" > "$dir/authorized_keys"
    chmod 644 "$dir/authorized_keys"
    cat > "$dir/sshd_config" <<CFG
Port $port
AddressFamily inet
PidFile /run/kami-lxc-sshd.pid
UsePAM yes
AllowUsers kamiops
PermitRootLogin no
AuthenticationMethods publickey
PubkeyAuthentication yes
AuthorizedKeysFile $dir/authorized_keys
PasswordAuthentication no
KbdInteractiveAuthentication no
DisableForwarding yes
PermitUserEnvironment no
Subsystem sftp internal-sftp
CFG
    mkdir -p /run/sshd
    /usr/sbin/sshd -t -f "$dir/sshd_config" || { rm -f "$dir/authorized_keys" "$dir/sshd_config"; rmdir "$dir"; exit 1; }
    useradd --create-home --user-group --shell /bin/bash kamiops
    cat > "$unit" <<UNIT
[Unit]
Description=KamikazeOS container SSH
After=network.target
[Service]
ExecStartPre=/usr/bin/mkdir -p /run/sshd
ExecStart=/usr/sbin/sshd -D -e -f $dir/sshd_config
Restart=on-failure
RestartSec=10
[Install]
WantedBy=multi-user.target
UNIT
    echo "$port" > "$dir/managed"
fi
systemctl daemon-reload
systemctl enable --now kami-lxc-ssh.service
sleep 1
systemctl is-active --quiet kami-lxc-ssh.service
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
echo "  kamiops@$(hostname -I | awk '{print $1}'):$port"
GUEST
    then echo '  Ready'
    else echo "  Failed CT $id. Check the message above."; failed=1; fi
done
echo "Import SSH · container user kamiops · port $port"
exit "$failed"
