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
case ${1:-enable} in
  doctor|library) exec python3 -B bin/spotify.py "$1" ;;
  disable)
    if [[ -e $service ]]; then systemctl --user disable --now "$unit"; fi
    rm -f "$base/background"
    echo "Desktop playback restored. Local authorizations retained."
    exit ;;
  status)
    if [[ -f $base/background ]]; then echo "Background playback selected"; else echo "Desktop playback selected"; fi
    systemctl --user status "$unit" --no-pager -n 0
    exit ;;
  enable|login|source) ;;
  *) echo 'Usage: bash cassette.sh [enable|login|status|disable|source|doctor|library]'; exit 2 ;;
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
