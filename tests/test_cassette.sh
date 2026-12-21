#!/usr/bin/env bash
# No network, system changes or credentials.
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp" XDG_CONFIG_HOME="$tmp/.config" PATH="$tmp:$PATH"
base="$XDG_CONFIG_HOME/kamikaze-spotify"
mkdir -p "$base/player/bin"
printf '#!/bin/sh\necho "$*" >> "$HOME/commands"\n' > "$tmp/systemctl"
echo 'if [ "$2" = show ]; then echo 321; fi' >> "$tmp/systemctl"
printf '#!/bin/sh\necho rs.spotifyd.instance321\n' > "$tmp/busctl"
printf '#!/bin/sh\necho "$*" >> "$HOME/commands"\n' > "$tmp/python3"
printf '#!/bin/sh\necho login >> "$HOME/commands"\ntouch "$HOME/login"\n' > "$base/player/bin/spotifyd"
chmod +x "$tmp"/{systemctl,busctl,python3} "$base/player/bin/spotifyd"
bash cassette.sh enable
[[ -f $base/background && -f $tmp/login ]]
grep -q 'authorize-playlists' "$tmp/commands"
grep -q 'use_mpris = true' "$base/spotifyd.conf"
grep -q 'disable_discovery = true' "$base/spotifyd.conf"
mkdir -p "$base/auth/oauth"
echo mock > "$base/auth/oauth/credentials.json"
bash cassette.sh enable
[[ $(grep -c ^login "$tmp/commands") == 1 ]]
bash cassette.sh disable
[[ ! -e $base/background && -s $base/auth/oauth/credentials.json ]]
grep -q 'disable --now kami-spotifyd.service' "$tmp/commands"
