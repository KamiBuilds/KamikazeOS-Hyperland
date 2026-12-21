#!/usr/bin/env bash
set -eu
src=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME=$tmp XDG_RUNTIME_DIR=$tmp XDG_STATE_HOME=$tmp XDG_CONFIG_HOME=$tmp
export PATH="$tmp:$PATH"
sed 's|^for agent in .*; do|for agent in /nonexistent; do|' "$src/bin/start-shell" >"$tmp/session"
for cmd in dbus-update-activation-environment python3 mako; do
  printf '#!/bin/sh\nexit 0\n' >"$tmp/$cmd"
done
printf '#!/bin/sh\n/bin/sleep .08\n' >"$tmp/sleep"
cat >"$tmp/hyprctl" <<'END'
#!/bin/sh
echo x >>"$HOME/polls"
test "$(wc -l <"$HOME/polls")" -lt 12
END
cat >"$tmp/quickshell" <<'END'
#!/bin/sh
echo "$*" >>"$HOME/starts"
if test -f "$HOME/recover" && test "$(wc -l <"$HOME/starts")" -gt 1; then
  exec /bin/sleep 15
fi
exit 1
END
chmod +x "$tmp/"*
unset HYPRLAND_INSTANCE_SIGNATURE
if bash "$tmp/session"; then exit 1; fi
test ! -e "$tmp/starts"
export HYPRLAND_INSTANCE_SIGNATURE=test
bash "$tmp/session" &
pid=$!
/bin/sleep .25
bash "$tmp/session"
wait "$pid"
test "$(wc -l <"$tmp/starts")" -eq 4
grep -q 'Recovery paused' "$tmp/kamikazeos/shell.log"
: >"$tmp/polls"
: >"$tmp/starts"
touch "$tmp/recover"
bash "$tmp/session"
test "$(wc -l <"$tmp/starts")" -eq 2
echo 'Session guard, duplicate launch, retry cap and recovery passed'
