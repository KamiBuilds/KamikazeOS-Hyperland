#!/usr/bin/env bash
set -Eeuo pipefail
src="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
state="${XDG_STATE_HOME:-$HOME/.local/state}/kamikazeos-install"
usage(){ echo "Usage: bash install.sh [--check | --install | --rollback | --configs-only]"; }
[[ $EUID != 0 ]] || { echo "Run as your normal desktop user, NOT sudo."; exit 1; }
mode="${1:---check}"
[[ $# -le 1 ]] || { usage; exit 1; }
case "$mode" in --check|--install|--rollback|--configs-only) ;; *) usage; exit 1;; esac
[[ "$cfg" == "$HOME/.config" ]] || { echo "Nonstandard XDG_CONFIG_HOME not supported by this installer."; exit 1; }
# This installer only changes the Hyprland configuration while outside Hyprland.
[[ -z "${HYPRLAND_INSTANCE_SIGNATURE:-}" || "$mode" == --check ]] || { echo "Switch to KDE or a TTY first."; exit 1; }
exists(){ [[ -e "$1" || -L "$1" ]]; }
paths=("kamikazeos" "hypr/hyprland.lua" "hypr/hyprland.conf")
if [[ "$mode" == --rollback ]]; then
  [[ -f "$state/active" ]] || { echo "No active KamikazeOS installation."; exit 1; }
  backup=$(cat "$state/active")
  [[ "$backup" == "$state"/backup.* && -d "$backup" ]] || { echo "Invalid backup record."; exit 1; }
  archive=$(mktemp -d "$state/removed.XXXXXXXX")
  for p in "${paths[@]}"; do
    mkdir -p "$archive/$(dirname "$p")" "$cfg/$(dirname "$p")"
    if exists "$cfg/$p"; then mv -- "$cfg/$p" "$archive/$p"; fi
    if exists "$backup/$p"; then mv -- "$backup/$p" "$cfg/$p"; fi
  done
  rm -- "$state/active"
  echo "Original configs restored. Your KamikazeOS edits are archived at $archive."
  echo "RPMs and COPR are intentionally retained. See README for optional package cleanup."
  exit
fi
[[ -r /etc/os-release ]] || exit 1
source /etc/os-release
[[ "${ID:-}" == fedora && "${VERSION_ID:-}" == 45 && "$(uname -m)" == x86_64 ]] || { echo "Expected Fedora 45 x86_64; detected ${PRETTY_NAME:-unknown} $(uname -m)."; exit 1; }
command -v dnf >/dev/null || { echo "DNF unavailable."; exit 1; }
echo "Fedora 45 x86_64 detected. KDE remains installed."
if command -v nvidia-smi >/dev/null; then timeout 5 nvidia-smi --query-gpu=name,driver_version --format=csv,noheader || true; fi
if [[ -r /sys/module/nvidia_drm/parameters/modeset ]]; then printf 'NVIDIA DRM modeset: '; cat /sys/module/nvidia_drm/parameters/modeset; fi
command -v mokutil >/dev/null && mokutil --sb-state || true
command -v lsusb >/dev/null && lsusb | grep -iE 'DisplayLink|17e9:' || true
systemctl is-active displaylink.service 2>/dev/null || true
if [[ "$mode" == --check ]]; then
  rpm -q hyprland quickshell kitty zsh playerctl pulseaudio-utils bluez || true
  echo "Run --install to install dependencies and configurations; --configs-only if all packages are already installed."
  exit
fi
[[ ! -e "$state/active" ]] || { echo "Already installed. Roll back before reinstalling."; exit 1; }
if [[ "$mode" == --install ]]; then
  echo "Hyprland requires the unofficial ashbuk/Hyprland-Fedora COPR (review https://github.com/AshBuk/Hyprland-Fedora)."
  echo "DNF transactions may add dependencies; review each transaction. No --allowerasing, no driver changes."
  read -r -p "Enable COPR and proceed? [y/N] " answer
  [[ "$answer" == y || "$answer" == Y ]] || exit 0
  sudo dnf copr enable ashbuk/Hyprland-Fedora
  sudo dnf install hyprland hyprlock hyprshutdown quickshell kitty zsh python3 dolphin rofi fuzzel swaybg mako grim slurp wl-clipboard brightnessctl btop duf fastfetch playerctl pulseaudio-utils bluez python3-gobject-base python3-pillow python3-tkinter python3-pyqt6 fontconfig nm-connection-editor openssh-clients qt6-qtdeclarative
fi
for cmd in Hyprland quickshell kitty zsh python3 rofi fuzzel swaybg mako grim slurp hyprlock hyprshutdown hyprctl playerctl pactl nmcli bluetoothctl ssh; do
  command -v "$cmd" >/dev/null || { echo "Missing dependency: $cmd"; exit 1; }
done
ver="$(rpm -q --qf '%{VERSION}' hyprland)"
[[ "$ver" =~ ^0\.([0-9]+) ]] || { echo "Unknown Hyprland version: $ver"; exit 1; }
minor="${BASH_REMATCH[1]}"
if ((minor>=55)); then format=lua; chosen=hyprland.lua; elif ((minor>=50)); then format=legacy; chosen=hyprland.conf; else echo "Unsupported Hyprland $ver"; exit 1; fi
echo "Hyprland $ver: using $format configuration."
mkdir -p "$state" "$cfg/hypr"
[[ ! -L "$cfg/hypr" ]] || { echo "Refusing symlinked hypr directory."; exit 1; }
backup=$(mktemp -d "$state/backup.XXXXXXXX")
stage=$(mktemp -d "$cfg/.kami-stage.XXXXXXXX")
moved=()
installed=()
recover(){
  rc=$?
  trap - EXIT
  if ((rc!=0)); then
    echo "Install failed; restoring configs."
    for p in "${installed[@]}"; do if exists "$cfg/$p"; then mv "$cfg/$p" "$stage/failed-$(basename "$p")"; fi; done
    for p in "${moved[@]}"; do mv "$backup/$p" "$cfg/$p"; done
    echo "Recovery workspace: $stage"
  else rm -rf -- "$stage"; fi
  exit "$rc"
}
trap recover EXIT
mkdir -p "$stage/kamikazeos"
cp -a "$src/config/." "$stage/kamikazeos/"
cp -a "$src/bin" "$stage/kamikazeos/"
chmod +x "$stage/kamikazeos/bin/"{control,start-shell,wallpaper-loop,study,packettracer,kami-kitty}
printf '%s\n' "$format" > "$stage/kamikazeos/config-format"
for p in "${paths[@]}"; do
  if exists "$cfg/$p"; then mkdir -p "$backup/$(dirname "$p")"; mv "$cfg/$p" "$backup/$p"; moved+=("$p"); fi
done
mv "$stage/kamikazeos" "$cfg/kamikazeos"; installed+=("kamikazeos")
cp "$src/config/hypr/$chosen" "$cfg/hypr/$chosen"; installed+=("hypr/$chosen")
# Hyprland 0.55 and 0.56 use the earlier animation key.
if [[ "$format" == lua ]] && ((minor<57)); then
  sed -i '/^hl[.]animation(/s/bezier="default"/curve="default"/' "$cfg/hypr/$chosen" "$cfg/kamikazeos/hypr/$chosen"
fi
# Hyprland 0.53 introduced new named/inline legacy layer rules.
if [[ "$format" == legacy ]] && ((minor>=53)); then
  sed -i '/^layerrule = /d' "$cfg/hypr/$chosen"
  cat >> "$cfg/hypr/$chosen" <<'RULES'
layerrule = match:namespace kamikaze-bar, blur on, ignore_alpha 0.15
layerrule = match:namespace kamikaze-control, blur on, ignore_alpha 0.15
layerrule = match:namespace kami-carousel, blur on, ignore_alpha 0.15
RULES
fi
printf '%s\n' "$backup" > "$state/active"
mkdir -p "$HOME/Wallpapers" || echo "Could not create ~/Wallpapers. Wallpaper Studio still works."
echo "Installed. Log out of KDE, choose Hyprland in your login manager, and log in."
echo "Super+Enter: terminal | Super+D: dashboard | Super+Shift+E: logout"
echo "Rollback from KDE: bash $src/install.sh --rollback"
