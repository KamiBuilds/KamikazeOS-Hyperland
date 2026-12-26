#!/bin/bash
# Run only from the Proxmox node console. No changes to the node's SSH daemon.
set -eu
mode=${1:-prepare}
case "$mode" in prepare|finish|rollback) ;; *) echo "Use prepare, finish or rollback"; exit 2;; esac
shift || true
command -v pct >/dev/null
[[ $EUID == 0 ]] || exit 1
rows=$(pct list)
echo "$rows"
if (($# == 0)); then
    mapfile -t ids < <(awk '$1 ~ /^[0-9]+$/ {print $1}' <<<"$rows")
else
    ids=("$@")
fi
for id in "${ids[@]}"; do [[ $id =~ ^[1-9][0-9]{2,8}$ ]] || exit 2; done
echo "Mode: $mode • TCP 47283 • local containers only"
if [[ $mode == finish ]]; then
    echo "Only continue after testing port 47283 from your laptop on all selected guests."
fi
read -rp "Type $mode to continue: " answer </dev/tty
[[ $answer == "$mode" ]] || exit 1
failed=0
for id in "${ids[@]}"; do
    echo "CT $id"
    if [[ $(pct status "$id") != 'status: running' ]]; then
        echo 'Skipped: stopped or unavailable. Rerun after starting.'
        continue
    fi
    if ! pct exec "$id" -- /bin/bash -s -- "$mode" <<'GUEST'
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
mode=$1
. /etc/os-release
case "$ID" in debian|ubuntu) ;; *) echo "Unsupported: $ID"; exit 1;; esac
command -v ss >/dev/null
file=/etc/ssh/sshd_config.d/00-kami-port.conf
port=47283
dual=$'Port 22\nPort 47283'
single='Port 47283'
previous=''
[[ ! -L $file ]] || exit 1
if [[ -e $file ]]; then
    previous=$(cat "$file")
    [[ $previous == "$dual" || $previous == "$single" ]] || { echo 'Unmanaged file. Skipping.'; exit 1; }
fi
if [[ $mode == rollback && -z $previous ]]; then echo 'Nothing to roll back'; exit 0; fi
if [[ $mode != rollback ]]; then
    id kami >/dev/null || { echo 'Set up kami first'; exit 1; }
fi
socket=0
if systemctl is-active --quiet ssh.socket; then socket=1
elif ! systemctl is-active --quiet ssh.service; then echo 'SSH inactive'; exit 1; fi
mkdir -p /run/sshd
sshd -t
ports(){ sshd -T | awk '$1=="port"{print $2}' | sort -n | xargs; }
listen(){ ss -H -ltn "sport = :$1" | grep . >/dev/null; }
apply(){
    systemctl daemon-reload || return 1
    if ((socket)); then
        systemctl stop ssh.service || return 1
        systemctl restart ssh.socket || return 1
    fi
    systemctl restart ssh.service || return 1
    systemctl is-active --quiet ssh.service
}
write_config(){
    if [[ -z $1 ]]; then rm -f -- "$file"
    else printf '%s\n' "$1" >"$file"; fi
}
case "$mode" in
    prepare)
        if [[ $previous == "$single" ]]; then echo 'Already migrated'; exit 0; fi
        if [[ -z $previous ]]; then
            [[ $(ports) == 22 ]] && listen 22 || { echo 'Nonstandard SSH setup'; exit 1; }
            if listen "$port"; then echo 'Port in use'; exit 1; fi
        fi
        next=$dual; expected="22 $port" ;;
    finish)
        [[ -n $previous ]] && listen "$port" || { echo 'Prepare first'; exit 1; }
        next=$single; expected=$port ;;
    rollback) next=''; expected=22 ;;
esac
restore(){
    trap - EXIT
    echo 'Change failed. Restoring previous configuration.'
    write_config "$previous"
    sshd -t && apply || echo 'Check SSH in the container console.'
}
trap restore EXIT
write_config "$next"
sshd -t
[[ $(ports) == "$expected" ]] || { echo 'Conflicting Port or Include configuration'; exit 1; }
apply
for p in $expected; do listen "$p" || { echo "No listener on $p"; exit 1; }; done
if [[ $mode == finish ]] && listen 22; then echo '22 still listening'; exit 1; fi
trap - EXIT
echo "OK: $expected"
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub || true
GUEST
    then echo "Review CT $id"; failed=1; fi
done
exit "$failed"
