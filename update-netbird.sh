#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base="${XDG_CONFIG_HOME:-$HOME/.config}/kamikazeos"
state="${XDG_STATE_HOME:-$HOME/.local/state}/kamikazeos"
[[ -f "$base/bin/vpn.py" && -f "$base/shell/VpnPanel.qml" ]] || {
    echo 'Install KamikazeOS Hyprland first.' >&2
    exit 1
}
mkdir -p "$state"
backup=$(mktemp -d "$state/before-netbird.XXXXXXXX")
cp -a "$base/bin/vpn.py" "$base/shell/VpnPanel.qml" "$backup/"
echo "Backup: $backup"
install -m 755 bin/vpn.py "$base/bin/vpn.py"
install -m 644 config/shell/VpnPanel.qml "$base/shell/VpnPanel.qml"
python3 -B "$base/bin/vpn.py" netbird status
