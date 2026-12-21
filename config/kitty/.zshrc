# Source personal aliases, history and keybindings once. Skip plain startup fetch calls.
export ZDOTDIR="$HOME"
fastfetch() { :; }
[[ -r "$HOME/.zshrc" ]] && source "$HOME/.zshrc"
unfunction fastfetch 2>/dev/null || true
function kamifetch {
    local -a logoargs
    if (( COLUMNS >= 85 )); then
        logoargs=(--logo "$KAMI_ROOT/kitty/arcanine.png" --logo-type kitty-direct --pipe false --logo-width 26 --logo-height 13)
    else
        logoargs=(--logo none)
    fi
    command fastfetch --config "$KAMI_ROOT/kitty/fetch.jsonc" "${logoargs[@]}" || command fastfetch --logo none
}
function kamistats { python3 "$KAMI_ROOT/bin/metrics.py" fetch }
PROMPT='%F{cyan}╭─ %n%f %F{8}/%f %F{blue}%3~%f
%F{cyan}╰─%f %(?.%F{green}.%F{red})❯%f '
case "$KAMI_MODE" in
 terminal) kamifetch ;;
 fetch) kamistats ;;
 storage) duf ;;
 gpu) nvidia-smi ;;
esac
unset KAMI_MODE
