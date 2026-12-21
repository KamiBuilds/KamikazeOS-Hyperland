#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
dir="${XDG_STATE_HOME:-$HOME/.local/state}/kamikazeos"
if [[ ${1:-} == --disable ]]; then
    rm -f "$dir/hyprbars"
    hyprpm disable hyprbars
    exit
fi
command -v hyprpm >/dev/null || { echo "Missing hyprpm. Check dnf provides '*/hyprpm' for your Hyprland build."; exit 1; }
hyprctl version >/dev/null
hyprpm update
if ! hyprpm list | grep -qw hyprbars; then
    hyprpm add https://github.com/hyprwm/hyprland-plugins
fi
hyprpm enable hyprbars
mkdir -p "$dir"
touch "$dir/hyprbars"
bin/load-titlebars
hyprctl plugin list | grep -i hyprbars
