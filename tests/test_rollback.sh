#!/usr/bin/env bash
set -euo pipefail
src="$(cd "$(dirname "$0")/.." && pwd)"
t="$(mktemp -d)"
trap 'rm -rf "$t"' EXIT
cp -a "$src" "$t/project"
mkdir -p "$t/home/.config/hypr" "$t/fake"
printf 'ID=fedora\nVERSION_ID=45\n' > "$t/os-release"
sed -i "s|/etc/os-release|$t/os-release|g" "$t/project/install.sh"
for cmd in dnf Hyprland quickshell kitty zsh fuzzel swaybg mako grim slurp hyprlock hyprshutdown hyprctl playerctl pactl nmcli bluetoothctl ssh; do
  printf '#!/bin/sh\nexit 0\n' > "$t/fake/$cmd"
done
printf '#!/bin/sh\nprintf 0.55.4\n' > "$t/fake/rpm"
chmod +x "$t/fake/"*
export HOME="$t/home" XDG_CONFIG_HOME="$t/home/.config" XDG_STATE_HOME="$t/home/.local/state" PATH="$t/fake:$PATH"
unset HYPRLAND_INSTANCE_SIGNATURE
printf 'original legacy\n' > "$HOME/.config/hypr/hyprland.conf"
printf 'original kitty\n' > "$HOME/.config/kitty-test"
bash "$t/project/install.sh" --configs-only
test -f "$HOME/.config/hypr/hyprland.lua"
test ! -e "$HOME/.config/hypr/hyprland.conf"
test -f "$HOME/.config/kamikazeos/shell/shell.qml"
bash "$t/project/install.sh" --rollback
grep -qx 'original legacy' "$HOME/.config/hypr/hyprland.conf"
grep -qx 'original kitty' "$HOME/.config/kitty-test"
test ! -e "$HOME/.config/hypr/hyprland.lua"
test ! -e "$HOME/.config/kamikazeos"
echo "Mock installation and rollback passed."
