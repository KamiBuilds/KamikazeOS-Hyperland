#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
export HOME="$temp" PATH="$temp:$PATH" LOG="$temp/log"
export XDG_CONFIG_HOME="$HOME/.config"
mkdir -p "$HOME/.config/kamikazeos"
cp -r bin "$HOME/.config/kamikazeos/"
echo lua > "$HOME/.config/kamikazeos/config-format"
for x in hyprctl firefox packettracer grim slurp wl-copy satty fsearch;do
cat > "$temp/$x" <<'MOCK'
#!/bin/bash
echo "$(basename "$0") $*" >> "$LOG"
case "$(basename "$0")" in
hyprctl) echo '{"id":5}';;
slurp) echo '20,25 300x200';;
grim) touch "${!#}";;
esac
MOCK
chmod +x "$temp/$x"
done
bin/control study
bin/control screenshot
bin/control screen
bin/control files
grep -q 'firefox --new-window' "$LOG"
grep -q packettracer "$LOG"
grep -q fsearch "$LOG"
[[ $(grep -c '^satty ' "$LOG") == 2 ]]
if bin/control workspace 6; then exit 1;fi
echo 'Mock rail shortcuts passed'
