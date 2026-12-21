#!/usr/bin/env bash
# Shared, per-user Spotifyd player for the two KamikazeOS shells.
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID -ne 0 ]] || { echo 'Run as your regular desktop user.'; exit 1; }
umask 077
cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
base="$cfg/kamikaze-spotify"
unit=kami-spotifyd.service
service="$cfg/systemd/user/$unit"
binary="$base/player/bin/spotifyd"
config="$base/spotifyd.conf"
# Opt-in Hyprland placement for the official client. Match only our exact lines on undo.
placement='hl.window_rule({match={class="^([Ss]potify|com[.]spotify[.]Client)$"},workspace="special:kami-music silent"}) -- kami-cassette'
toggle='hl.bind("SUPER + SHIFT + M",hl.dsp.workspace.toggle_special("kami-music")) -- kami-cassette'
lua="$cfg/hypr/hyprland.lua"
music_workspace() {
    local mode=$1 backup
    if [[ $mode == official ]]; then
        [[ -f $lua && -n ${HYPRLAND_INSTANCE_SIGNATURE:-} ]] || { echo 'Run from Hyprland with a Lua config.'; return 1; }
        if ! command -v spotify >/dev/null && ! flatpak info com.spotify.Client >/dev/null 2>&1; then
            echo 'Install the Spotify desktop client first (native or Flatpak).'
            return 1
        fi
        if grep -Fqx "$placement" "$lua" && grep -Fqx "$toggle" "$lua"; then return 0; fi
        if grep -Eiq 'kami-cassette|SUPER[ ]*\+[ ]*SHIFT[ ]*\+[ ]*M"' "$lua"; then
            echo 'Check your custom Super+Shift+M binding or existing cassette rule before enabling.'
            return 1
        fi
    elif [[ ! -f $lua ]] || ! grep -Fqx -e "$placement" -e "$toggle" "$lua"; then
        return 0
    fi
    mkdir -p "$base"
    backup=$(mktemp "$base/hyprland.lua.XXXXXXXX")
    cp "$lua" "$backup"
    echo "Hyprland backup: $backup"
    if [[ $mode == official ]]; then
        printf '\n%s\n%s\n' "$placement" "$toggle" >> "$lua"
    else
        awk -v rule="$placement" -v key="$toggle" '$0!=rule && $0!=key' "$backup" > "$lua"
    fi
    if [[ -n ${HYPRLAND_INSTANCE_SIGNATURE:-} ]]; then
        if ! hyprctl reload >/dev/null || ! hyprctl configerrors > "$backup.errors" || grep -q '[^[:space:]]' "$backup.errors"; then
            cat "$backup.errors" 2>/dev/null || true
            cp "$backup" "$lua"
            hyprctl reload >/dev/null || true
            echo 'Could not load the workspace rule. Restored the previous config.'
            return 1
        fi
        rm -f "$backup.errors"
    fi
}
case ${1:-enable} in
  doctor|library) exec python3 -B bin/spotify.py "$1" ;;
  official|disable)
    music_workspace "$1"
    if [[ -e $service ]]; then systemctl --user disable --now "$unit"; fi
    rm -f "$base/background"
    echo "Desktop playback restored. Local authorizations retained."
    if [[ $1 == official ]]; then echo "Play a song from the cassette. Super+Shift+M shows or hides new Spotify windows."; fi
    exit ;;
  status)
    if [[ -f $base/background ]]; then echo "Background playback selected"; else echo "Desktop playback selected"; fi
    systemctl --user status "$unit" --no-pager -n 0
    exit ;;
  enable|login|source) ;;
  *) echo 'Usage: bash cassette.sh [enable|login|status|official|disable|source|doctor|library]'; exit 2 ;;
esac
[[ $cfg =~ ^/[a-zA-Z0-9._/-]+$ ]] || { echo 'Unsupported config path'; exit 1; }
mkdir -p "$base" "$cfg/systemd/user" "$base/auth"
chmod 700 "$base" "$base/auth"
if [[ -f $service ]] && ! grep -Fxq '# Managed by KamikazeOS cassette.sh' "$service"; then
    echo "Existing unmanaged service at $service. Leaving it unchanged."
    exit 1
fi
if [[ ! -x $binary ]]; then
    if [[ ${1:-} == source ]]; then
        sudo dnf install cargo rust gcc gcc-c++ make pkgconf-pkg-config dbus-devel pulseaudio-libs-devel openssl-devel alsa-lib-devel playerctl
        echo "Saving build output to $base/build.log"
        cargo install --locked --root "$base/player" --jobs 3 \
            --git https://github.com/Spotifyd/spotifyd.git --tag v0.4.2 \
            --no-default-features --features pulseaudio_backend,dbus_mpris spotifyd 2>&1 | tee "$base/build.log"
    else
        sudo dnf install alsa-lib pulseaudio-libs dbus-libs openssl-libs playerctl
        echo "Downloading and verifying the official Spotifyd v0.4.2 desktop build…"
        python3 -B bin/spotifyd_release.py "$binary"
    fi
fi
cat > "$config" <<CONFIG
[global]
device_name = "KamikazeOS · Laptop"
backend = "pulseaudio"
use_mpris = true
disable_discovery = true
no_audio_cache = true
cache_path = "$base/auth"
CONFIG
if [[ ! -s $base/auth/oauth/credentials.json || ${1:-} == login ]]; then
    echo 'Sign into the Premium account used by the cassette. Open the link printed by Spotifyd.'
    # Spotifyd 0.4.2 rejects top-level arguments before a subcommand.
    # Make the service config discoverable only for this authentication process.
    mkdir -p "$base/login-config/spotifyd"
    cp "$config" "$base/login-config/spotifyd/spotifyd.conf"
    XDG_CONFIG_HOME="$base/login-config" "$binary" authenticate
    if [[ ! -s $base/auth/oauth/credentials.json ]]; then
        echo 'Spotifyd did not save its login in the expected cache. Service setup paused.'
        exit 1
    fi
fi
cat > "$service" <<UNIT
# Managed by KamikazeOS cassette.sh
[Unit]
Description=KamikazeOS background Spotify player
After=pipewire-pulse.service
[Service]
ExecStart=$binary --no-daemon --config-path $config
Restart=on-failure
RestartSec=8
UMask=0077
NoNewPrivileges=yes
[Install]
WantedBy=default.target
UNIT
systemctl --user daemon-reload
systemctl --user enable "$unit"
systemctl --user restart "$unit"
for i in {1..30}; do
    pid=$(systemctl --user show -p MainPID --value "$unit")
    if [[ "$pid" =~ ^[1-9][0-9]*$ ]] && busctl --user --no-pager --no-legend list | awk -v n="rs.spotifyd.instance$pid" '$1==n {seen=1} END{exit !seen}'; then
        touch "$base/background"
        echo 'Spotifyd ready. Checking playlist access.'
        python3 -B bin/spotify.py authorize-playlists
        exit
    fi
    sleep 1
done
echo 'Spotifyd did not register its controls. Check bash cassette.sh status or retry bash cassette.sh login.'
exit 1
