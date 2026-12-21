#!/usr/bin/env bash
# Run as the regular user on the laptop.
set -euo pipefail
cd "$(dirname "$0")"
umask 077
(( $# )) || { echo 'Pass the numeric container IDs as arguments.'; exit 2; }
for id in "$@"; do [[ $id =~ ^[1-9][0-9]{2,8}$ ]] || exit 2; done
read -rp 'Proxmox node (IP or DNS name, no https or :8006): ' node
[[ $node =~ ^[A-Za-z0-9][A-Za-z0-9.-]*$ ]] || exit 2
key="$HOME/.ssh/kami_lxc"
mkdir -p "$HOME/.ssh"
if [[ ! -e $key && ! -e $key.pub ]]; then
    ssh-keygen -t ed25519 -f "$key" -C kami-lxc
fi
[[ -f $key && -f $key.pub ]] || { echo "Incomplete key pair at $key"; exit 1; }
ssh-keygen -lf "$key.pub"
read -r alg pub _ < "$key.pub"
[[ $alg == ssh-ed25519 && $pub =~ ^[a-zA-Z0-9+/=]+$ ]] || exit 2
echo "Node $node · containers $* · new login kamiops · separate SSH service"
read -rp 'Type setup to proceed: ' answer
[[ $answer == setup ]] || exit 1
ssh -T -o StrictHostKeyChecking=ask -- "root@$node" "bash -s -- $pub $*" < lxc-node.sh
