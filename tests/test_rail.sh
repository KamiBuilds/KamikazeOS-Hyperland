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
for x in quickshell hyprctl firefox packettracer grim slurp wl-copy python3;do
cat > "$temp/$x" <<'MOCK'
#!/bin/bash
echo "$(basename "$0") $*" >> "$LOG"
case "$(basename "$0")" in
quickshell) exit "${QS_FAIL:-0}";;
hyprctl) echo '{"id":5}';;
python3) if [[ $1 == -c ]];then exec /usr/bin/python3 "$@";fi;;
slurp) echo '20,25 300x200';;
grim) touch "${!#}";;
esac
MOCK
chmod +x "$temp/$x"
done
bin/control study
bin/control screenshot
bin/control screen
grep -q 'ipc call dashboard capture screenshot' "$LOG"
grep -q 'ipc call dashboard capture screen' "$LOG"
if grep -q 'capture.py' "$LOG";then exit 1;fi
QS_FAIL=1 bin/control screenshot
QS_FAIL=1 bin/control screen
bin/control files
grep -q 'firefox --new-window' "$LOG"
grep -q packettracer "$LOG"
grep -q '^python3 .*find-files.py$' "$LOG"
grep -q '^python3 .*capture.py screenshot$' "$LOG"
grep -q '^python3 .*capture.py screen$' "$LOG"
if bin/control workspace 6; then exit 1;fi
echo 'Mock rail shortcuts passed'
