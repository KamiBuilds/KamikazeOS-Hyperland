#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
base="${XDG_CONFIG_HOME:-$HOME/.config}/kamikazeos"
state="${XDG_STATE_HOME:-$HOME/.local/state}/kamikazeos"
[[ -d "$base/shell" && -d "$base/bin" && -d "$base/kitty" ]] || { echo "Install the desktop first."; exit 1; }
mkdir -p "$state"
backup=$(mktemp -d "$state/before-cleanup.XXXXXXXX")
echo "Backup: $backup"
for file in rofi.rasi bin/load-titlebars bin/{blue,wifi,metrics,pve,power,fetch-layout,weather,feedback,capture,spotify,theme,desktop,prompt_ui,quick_ssh,ssh_hosts,ssh_privacy,vpn}.py bin/kami-kitty bin/control bin/find-files.py bin/study bin/packettracer kitty/.zshrc shell/qmldir shell/{CaptureOverlay,Rail,Theme,MusicCard,VpnPanel,VolumeSlider,Pill,ToggleRow,WifiPicker,Sky,Lab,Meter,Desktop,SectionStrip,QuickControls,shell}.qml; do
    mkdir -p "$backup/$(dirname "$file")"
    if [[ -e "$base/$file" ]]; then cp -a "$base/$file" "$backup/$file"; fi
    src=config/$file
    if [[ "$file" == bin/* ]]; then src=$file; fi
    install -m "$(stat -c %a "$src")" "$src" "$base/$file"
done
bash update-lock.sh
python3 "$base/bin/theme.py" seed
# Migrate only the previous default without replacing the live palette.
if grep -qx 'confirm_os_window_close 1' "$base/kitty/kitty.conf"; then
    cp -a "$base/kitty/kitty.conf" "$backup/kitty/kitty.conf"
    sed -i 's/^confirm_os_window_close 1$/confirm_os_window_close 0/' "$base/kitty/kitty.conf"
fi
cp -a "$base/services.json" "$backup/"
python3 - "$base/services.json" <<'PY'
import sys,json,pathlib,tempfile,os
p=pathlib.Path(sys.argv[1])
rows=json.loads(p.read_text())
assert isinstance(rows,list)
kept=[r for r in rows if str(r.get("name","")).strip().casefold()!="pterodactyl"]
if kept!=rows:
    with tempfile.NamedTemporaryFile(mode="w",dir=p.parent,delete=False) as f:
        json.dump(kept,f,indent=2)
    os.replace(f.name,p)
PY
cfg="$HOME/.config/hypr"
for ext in lua conf; do
    file="$cfg/hyprland.$ext"
    [[ -f "$file" ]] || continue
    cp -a "$file" "$backup/"
    if [[ "$ext" == lua ]] && ! grep -Fq 'kami-lab' "$file"; then
        printf '\n' >> "$file"
        grep -F 'kami-lab' config/hypr/hyprland.lua >> "$file"
    fi
    for token in mouse:272 mouse:273 load-titlebars; do
        if ! grep -Fq "$token" "$file" && grep -Fq "$token" "config/hypr/hyprland.$ext"; then
            printf '\n' >> "$file"
            grep -F "$token" "config/hypr/hyprland.$ext" >> "$file"
        fi
    done
    # Only migrate the stock shortcut, preserving custom command lines.
    sed -i -e '/^exec("SUPER + D",control[.][.]" dashboard")$/s/ dashboard/ navigate/' \
           -e '/^bind = SUPER, D, exec, [$]ctl dashboard$/s/ dashboard/ navigate/' "$file"
    if ! grep -qi 'Super_L' "$file"; then
        printf '\n' >> "$file"
        grep 'Super_L' "config/hypr/hyprland.$ext" >> "$file"
    fi
    if ! grep -q 'no_update_news' "$file"; then
        if [[ "$ext" == lua ]]; then
            printf '\nhl.config({ecosystem={no_update_news=true}})\n' >> "$file"
        else
            printf '\necosystem {\n    no_update_news = true\n}\n' >> "$file"
        fi
    fi
done
bash update-terminal.sh
bash arcanine.sh || echo 'Sprite unavailable. Retry bash arcanine.sh later.'
echo "Updated. Log out and back in to reload all components."
