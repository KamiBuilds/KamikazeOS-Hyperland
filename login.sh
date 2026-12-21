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
if [[ $manager != sddm.service ]]; then
 echo "Keeping the current display manager. For Plasma Login Manager, choose the wallpaper in System Settings → Login Screen. Image: $PWD/config/wallpapers/2b.jpg"
 exit 0
fi
[[ ${1:-check} == check ]] && exit 0
if [[ $1 == preview ]];then
 tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT
 cp login/Afterglow/* config/wallpapers/2b.jpg "$tmp/"
 for g in sddm-greeter-qt6 sddm-greeter;do
   if command -v "$g" >/dev/null;then "$g" --test-mode --theme "$tmp";exit;fi
 done
 echo 'SDDM preview tool unavailable';exit 1
fi
[[ ! -e $dest && ! -e $conf ]] || { echo "Existing theme or override found. Stopping.";exit 1; }
read -rp 'Did the preview work? Apply to all users on next login? [y/N] ' ans
[[ $ans == y || $ans == Y ]] || exit 0
sudo install -d "$dest" /etc/sddm.conf.d
sudo install -m644 login/Afterglow/{Main.qml,metadata.desktop} config/wallpapers/2b.jpg "$dest/"
sudo touch "$dest/.kami-installed"
printf '[Theme]\nCurrent=kamikaze-afterglow\n' | sudo tee "$conf" >/dev/null
echo 'To restore the previous theme: bash login.sh remove'
