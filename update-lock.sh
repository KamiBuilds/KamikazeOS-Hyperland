#!/usr/bin/env bash
# Update only Hyprlock. Preserve the active carousel path and palette.
set -euo pipefail
cd "$(dirname "$0")"
python3 - <<'PY'
import os, re, tempfile
from pathlib import Path
base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")
dest = base/"kamikazeos/hypr/hyprlock.conf"
if not dest.is_file() or dest.is_symlink():
    raise SystemExit("Expected an installed KamikazeOS Hyprlock configuration.")
old = dest.read_text()
new = Path("config/hypr/hyprlock.conf").read_text()
for key in ("path", "color", "outer_color", "inner_color", "font_color"):
    pattern = rf"(?m)^ *{key} *= *(.+)$"
    match = re.search(pattern, old)
    if not match:
        continue
    value = match[1]
    if key != "path" and not re.fullmatch(r"rgba\([0-9a-fA-F]{8}\)", value):
        continue
    if key == "inner_color":
        value = value[:-3] + "cf)"
    new = re.sub(pattern, lambda _: f"    {key} = {value}", new, count=1)
    if key == "outer_color":
        new = new.replace("color = rgba(7ae0d8ff)", "color = " + value, 1)
if new == old:
    raise SystemExit(0)
with tempfile.NamedTemporaryFile("w", dir=dest.parent, prefix="before-afterglow-", delete=False) as backup:
    backup.write(old)
print("Backup:", backup.name)
with tempfile.NamedTemporaryFile("w", dir=dest.parent, delete=False) as tmp:
    tmp.write(new)
os.replace(tmp.name, dest)
print("Updated. Press Super+L to lock.")
PY
