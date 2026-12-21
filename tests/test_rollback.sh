#!/usr/bin/env bash
set -euo pipefail
src="$(cd "$(dirname "$0")/.." && pwd)"
t="$(mktemp -d)"
trap 'rm -rf "$t"' EXIT
cp -a "$src" "$t/project"
mkdir -p "$t/home/.config/hypr" "$t/fake"
printf 'ID=fedora\nVERSION_ID=45\n' > "$t/os-release"
sed -i "s|/etc/os-release|$t/os-release|g" "$t/project/install.sh"
for cmd in dnf Hyprland quickshell kitty zsh rofi fuzzel swaybg mako grim slurp hyprlock hyprshutdown hyprctl playerctl pactl nmcli bluetoothctl ssh; do
  printf '#!/bin/sh\nexit 0\n' > "$t/fake/$cmd"
done
printf '#!/bin/sh\nprintf 0.55.4\n' > "$t/fake/rpm"
chmod +x "$t/fake/"*
export HOME="$t/home" XDG_CONFIG_HOME="$t/home/.config" XDG_STATE_HOME="$t/home/.local/state" PATH="$t/fake:$PATH"
unset HYPRLAND_INSTANCE_SIGNATURE
printf 'original legacy\n' > "$HOME/.config/hypr/hyprland.conf"
printf 'original kitty\n' > "$HOME/.config/kitty-test"
bash "$t/project/install.sh" --configs-only
test "$(grep -c 'curve="default"' "$HOME/.config/hypr/hyprland.lua")" = 2
test ! -e "$HOME/.config/hypr/hyprland.conf"
test -f "$HOME/.config/kamikazeos/shell/shell.qml"
bash "$t/project/install.sh" --rollback
grep -qx 'original legacy' "$HOME/.config/hypr/hyprland.conf"
grep -qx 'original kitty' "$HOME/.config/kitty-test"
test ! -e "$HOME/.config/hypr/hyprland.lua"
test ! -e "$HOME/.config/kamikazeos"
sed -i 's/0.55.4/0.57.2/' "$t/fake/rpm"
bash "$t/project/install.sh" --configs-only
for conf in "$HOME/.config/"{hypr,kamikazeos/hypr}/hyprland.lua; do
  test "$(grep -c '^hl[.]animation(.*bezier="default"' "$conf")" = 2
done
bash "$t/project/install.sh" --rollback
grep -qx 'original legacy' "$HOME/.config/hypr/hyprland.conf"
echo "Mock installation and rollback passed."
