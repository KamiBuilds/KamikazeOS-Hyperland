#!/usr/bin/env bash
set -eu
for package in satty swappy; do
  if command -v "$package" >/dev/null; then break; fi
  if dnf repoquery --available --queryformat "%{name}" "$package" | grep -Fxq "$package"; then
    sudo dnf install "$package"; break
  fi
done
if ! command -v fsearch >/dev/null && command -v flatpak >/dev/null && flatpak remotes --columns=name | grep -Fxq flathub; then
  flatpak install flathub io.github.cboxdoerfer.FSearch
fi
