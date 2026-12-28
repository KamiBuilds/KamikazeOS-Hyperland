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
control = dest.parent.parent/"bin/control"
before = 'exec hyprlock --config "$base/hypr/hyprlock.conf"'
after = 'exec bash "$base/hypr/lock-actions.sh" run'
if control.is_symlink() or not control.is_file():
    raise SystemExit("Missing installed lock shortcut.")
body = control.read_text()
if before not in body and after not in body:
    raise SystemExit("Custom lock shortcut found. Keeping your configuration.")
def replace_file(path, data, mode):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
        tmp.write(data)
        os.fchmod(tmp.fileno(), mode)
    os.replace(tmp.name, path)
replace_file(dest.parent/"lock-actions.sh", Path("config/hypr/lock-actions.sh").read_text(), 0o700)
if before in body:
    replace_file(control, body.replace(before, after, 1), control.stat().st_mode & 0o777)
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
