#!/usr/bin/env bash
# Cache only the ANSI artwork from pokemon-colorscripts. Never execute downloaded files.
set -eu
dest="${XDG_CONFIG_HOME:-$HOME/.config}/kamikazeos/kitty"
if command -v pokemon-colorscripts >/dev/null || [[ -x "$HOME/.local/bin/pokemon-colorscripts" ]]; then
  echo "Using installed pokemon-colorscripts."
  exit 0
fi
[[ -d "$dest" ]] || exit 1
[[ ! -s "$dest/arcanine-shiny.ansi" ]] || exit 0
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
git clone --depth 1 --quiet https://gitlab.com/phoneybadger/pokemon-colorscripts.git "$temp/art"
python3 - "$temp/art/colorscripts/small/shiny" "$dest" <<'PY'
import os,pathlib,re,sys,tempfile
src,dst=map(pathlib.Path,sys.argv[1:])
files=[p for p in src.iterdir() if p.stem.lower()=='arcanine' and not p.is_symlink()]
if len(files)!=1:raise SystemExit('Arcanine sprite missing. Install pokemon-colorscripts.')
text=files[0].read_text()
if not 0<len(text)<200000:raise SystemExit('Unexpected sprite size')
text=text.replace(r'\033[','\x1b[').replace(r'\e[','\x1b[').replace(r'\x1b[','\x1b[')
plain=re.sub(r'\x1b\[[0-9;:]*m','',text)
if not plain.strip() or any(not (c.isprintable() or c=='\n') for c in plain):
    raise SystemExit('Unsupported sprite format.')
with tempfile.NamedTemporaryFile(mode='w',dir=dst,delete=False) as f:
    f.write(text.rstrip('\n')+'\x1b[0m\n')
os.replace(f.name,dst/'arcanine-shiny.ansi')
PY
