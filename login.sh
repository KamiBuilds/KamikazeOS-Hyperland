#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
manager=$(basename "$(readlink -f /etc/systemd/system/display-manager.service || true)" || true)
dest=/usr/share/sddm/themes/kamikaze-afterglow
conf=/etc/sddm.conf.d/99-kamikaze-afterglow.conf
echo "Display manager: ${manager:-unknown}"
case "${1:-check}" in
 remove)
   [[ ! -e "$dest/2b.original.jpg" ]] || { echo "First run bash login-wallpaper.sh disable";exit 1; }
   if [[ -f $conf ]] && grep -qx 'Current=kamikaze-afterglow' "$conf"; then sudo rm -- "$conf"; fi
   if [[ -f "$dest/.kami-installed" ]]; then sudo rm -f -- "$dest"/{.kami-installed,Main.qml,metadata.desktop,2b.jpg};sudo rmdir "$dest";fi
   exit ;;
 check|preview|enable) ;;
 *) echo 'Usage: bash login.sh [check|preview|enable|remove]';exit 1;;
esac
[[ ${1:-check} == check ]] && exit 0
image=${LOGIN_WALLPAPER:-config/wallpapers/2b.jpg}
if [[ -f $dest/.kami-installed && -z ${LOGIN_WALLPAPER:-} ]]; then image=$dest/2b.jpg; fi
[[ -f $image && -r $image ]] || { echo "Unreadable wallpaper: $image"; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp login/Afterglow/{Main.qml,metadata.desktop} "$tmp/"
cp -- "$image" "$tmp/2b.jpg"
if [[ $(file -b --mime-type "$tmp/2b.jpg") != image/jpeg ]]; then
  echo 'Choose a JPEG for LOGIN_WALLPAPER.'; exit 1
fi
if [[ $1 == preview ]]; then
  for g in sddm-greeter-qt6 sddm-greeter; do
    if command -v "$g" >/dev/null; then "$g" --test-mode --theme "$tmp"; exit; fi
  done
  echo 'SDDM preview tool unavailable'; exit 1
fi
if [[ $manager != sddm.service ]]; then
  echo 'This theme needs Qt 6 SDDM. Keeping your existing login manager.'
  exit 1
fi
if [[ -e $dest || -e $conf ]]; then
  [[ -f $dest/.kami-installed && -f $conf ]] && grep -qx 'Current=kamikaze-afterglow' "$conf" || {
    echo 'Found an unmanaged theme or override. Stopping.'; exit 1
  }
  if [[ -L $dest/2b.jpg && -n ${LOGIN_WALLPAPER:-} ]]; then
    echo 'Run bash login-wallpaper.sh disable before choosing a fixed image.'; exit 1
  fi
fi
read -rp 'Did the preview work? Apply to all users on next login? [y/N] ' ans
[[ $ans == y || $ans == Y ]] || exit 0
sudo install -d "$dest" /etc/sddm.conf.d
sudo install -m644 "$tmp"/{Main.qml,metadata.desktop} "$dest/"
if [[ ! -L $dest/2b.jpg ]]; then sudo install -m644 "$tmp/2b.jpg" "$dest/"; fi
sudo touch "$dest/.kami-installed"
if [[ ! -e $conf ]]; then
  printf '[Theme]\nCurrent=kamikaze-afterglow\n' | sudo tee "$conf" >/dev/null
fi
echo 'To restore the previous theme: bash login.sh remove'
