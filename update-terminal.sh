#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
python3 - <<'PY'
import os, tempfile, shutil
from pathlib import Path
cfg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")
backup = Path(os.environ.get("XDG_STATE_HOME") or Path.home()/".local/state")/"kamikazeos"
backup.mkdir(parents=True, exist_ok=True)
source = Path("config/hypr/hyprland.lua").read_text()
marker = "-- Kami terminal drag:"
block = source[source.index(marker):source.index("-- End Kami terminal drag.") + len("-- End Kami terminal drag.")]
stock = {
    'hl.window_rule({match={class="^kami-terminal$"},float=true,center=true})',
    'windowrulev2 = float,class:^(kami-terminal)$',
    'windowrulev2 = center,class:^(kami-terminal)$',
}
mouse = 'hl.bind("SUPER + mouse:272", hl.dsp.window.drag(), { mouse = true })'
for folder in [cfg/"hypr", cfg/"kamikazeos/hypr"]:
    for ext in ["lua","conf"]:
        path = folder / ("hyprland." + ext)
        if not path.is_file() or path.is_symlink(): continue
        old = path.read_text()
        if not any(line.strip() in stock for line in old.splitlines()) and "kami-lab" not in old and "kamikazeos" not in old:
            continue
        out = []
        for line in old.splitlines():
            if line.strip() in stock: continue
            if line in ("bindm = SUPER, mouse:272, movewindow", "bindm = SUPER, mouse:273, resizewindow") and line in out: continue
            if line.strip() == mouse and marker not in old:
                out.append(block)
            out.append(line)
        new = "\n".join(out) + "\n"
        if new == old: continue
        with tempfile.NamedTemporaryFile(dir=backup,prefix="before-tiling-",suffix="."+ext,delete=False) as copy:
            shutil.copy2(path,copy.name)
        print(path,"backup:",copy.name)
        with tempfile.NamedTemporaryFile("w",dir=folder,delete=False) as tmp:
            tmp.write(new)
            os.fchmod(tmp.fileno(),path.stat().st_mode & 0o777)
        os.replace(tmp.name,path)
PY
