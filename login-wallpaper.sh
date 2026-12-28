#!/usr/bin/env bash
# Run as the desktop user. Only fixed system paths are modified with sudo.
set -euo pipefail
(( UID != 0 )) || { echo "Run without sudo."; exit 1; }
manager=$(basename "$(readlink -f /etc/systemd/system/display-manager.service || true)" || true)
echo "Display manager: $manager"
shared="${XDG_CONFIG_HOME:-$HOME/.config}/kamikaze-shared"
dest="/usr/share/wallpapers/KamikazeOS-$UID.jpg"
theme=/usr/share/sddm/themes/kamikaze-afterglow
config=/etc/plasmalogin.conf
backup=/etc/kamikaze-login-"$UID".previous
group=(--file "$config" --group Greeter --group Wallpaper --group org.kde.image --group General --key Image)
case "$manager" in
  plasmalogin.service)
    command -v kreadconfig6 >/dev/null && command -v kwriteconfig6 >/dev/null || exit 1
    ;;
  sddm.service)
    [[ -f "$theme/.kami-installed" ]] && grep -qx Current=kamikaze-afterglow /etc/sddm.conf.d/99-kamikaze-afterglow.conf || {
      echo 'Only the Kamikaze Afterglow SDDM theme is supported. Existing theme unchanged.'; exit 1; }
    ;;
  *) echo 'Unsupported login manager. Desktop sync still works.'; exit 1;;
esac
export_picture() {
   python3 "$(dirname "$0")/bin/theme.py" "${1:-export-login}"
}
link_afterglow() {
   local current="$theme/2b.jpg" original="$theme/2b.original.jpg"
   if [[ -L $current ]]; then
     [[ $(readlink "$current") == "$dest" ]] || {
       echo 'Afterglow links to another wallpaper. Leaving it unchanged.'; return 1; }
     return 0
   fi
   [[ ! -L $original ]] || { echo 'Unexpected backup link. Stopping.'; return 1; }
   if [[ -f $current ]]; then
     if [[ -e $original ]]; then
       [[ -f $original ]] && cmp -s "$current" "$original" || {
         echo 'Different original and current Afterglow images. Keeping both.'; return 1; }
     else
       sudo cp -aT -- "$current" "$original"
     fi
   elif [[ -e $current || ! -f $original ]]; then
     echo 'Missing Afterglow image or backup. Run bash login.sh enable first.'; return 1
   fi
   # Only replace the greeter path once its backup and new link are ready.
   local staged="$theme/.kami-wallpaper-$UID-$"
   sudo ln -sT -- "$dest" "$staged"
   sudo mv -Tf -- "$staged" "$current"
   echo 'Linked Afterglow to the synced wallpaper.'
}

restore_plasma() {
   [[ -f "$backup" && ! -L "$backup" ]] || return 1
   if [[ $(kreadconfig6 "${group[@]}") == "file://$dest" ]];then
     old=$(sudo cat "$backup")
     if [[ -n "$old" ]];then sudo kwriteconfig6 "${group[@]}" "$old"
     else sudo kwriteconfig6 "${group[@]}" --delete;fi
   fi
   sudo rm -- "$backup"
}
case "${1:-check}" in
 check) echo "Use enable to publish the current and future carousel images before login, or disable to revert."; exit ;;
 match-lock)
   if [[ -f "$shared/login-enabled" ]]; then
     [[ -f "$dest" && ! -L "$dest" && -O "$dest" ]] || { echo 'Check existing sync setup first.'; exit 1; }
     tmp=$(mktemp)
     trap 'rm -f -- "$tmp"' EXIT
     export_picture export-lock >"$tmp"
     [[ -s "$tmp" ]] || exit 1
     if [[ $manager == sddm.service ]]; then
       link_afterglow
     else
       [[ $(kreadconfig6 "${group[@]}") == "file://$dest" ]] || { echo 'Plasma login wallpaper has changed.'; exit 1; }
     fi
     cat "$tmp" >"$dest"
     echo 'Login wallpaper refreshed. Carousel sync remains enabled.'
     exit 0
   fi
   ;&

 enable)
   [[ ! -e "$dest" && ! -L "$dest" && ! -e "$backup" ]] || { echo 'Already configured or conflicting file. Check before changing.'; exit 1; }
   if [[ "$manager" == plasmalogin.service ]];then
     plugin=$(kreadconfig6 --file "$config" --group Greeter --key WallpaperPluginId --default org.kde.image)
     [[ "$plugin" == org.kde.image ]] || { echo "Select Image in Login Screen settings first.";exit 1; }
     old=$(kreadconfig6 "${group[@]}")
     [[ "$old" != *KamikazeOS-*.jpg ]] || exit 1
   else
     [[ -f "$theme/2b.jpg" && ! -L "$theme/2b.jpg" && ! -e "$theme/2b.original.jpg" ]] || exit 1
   fi
   echo 'Every carousel selection including personal pictures will become publicly visible on this machine.'
   read -rp 'Enable login wallpaper sync for all users? [y/N] ' choice
   [[ "$choice" == y || "$choice" == Y ]] || exit 0
   tmp=$(mktemp)
   trap 'rm -f -- "$tmp"' EXIT
   if [[ $1 == match-lock ]]; then export_picture export-lock >"$tmp"; else export_picture >"$tmp"; fi
   [[ -s "$tmp" && -d /usr/share/wallpapers ]] || exit 1
   sudo install -m644 -o "$UID" -g root /dev/null "$dest"
   cat "$tmp" >"$dest"
   if [[ "$manager" == plasmalogin.service ]];then
     printf '%s\n' "$old" | sudo tee "$backup" >/dev/null
     sudo kwriteconfig6 "${group[@]}" "file://$dest"
   else
     link_afterglow
   fi
   mkdir -p "$shared"
   touch "$shared/login-enabled"
   echo "Enabled. Use bash login-wallpaper.sh disable before removing the theme." ;;
 disable)
   if [[ "$manager" == plasmalogin.service ]];then
     restore_plasma
   else
     [[ $(readlink "$theme/2b.jpg") == "$dest" && -f "$theme/2b.original.jpg" && ! -L "$theme/2b.original.jpg" ]] || exit 1
     # A previous Plasma sync can still reference the same shared JPEG.
     if [[ -e "$backup" ]]; then
       command -v kreadconfig6 >/dev/null && command -v kwriteconfig6 >/dev/null || exit 1
       restore_plasma
     fi
     sudo mv -T "$theme/2b.original.jpg" "$theme/2b.jpg"
   fi
   rm -f -- "$shared/login-enabled"
   sudo rm -f -- "$dest" ;;
 *) echo 'Use check, match-lock, enable or disable.'; exit 1;;
esac
