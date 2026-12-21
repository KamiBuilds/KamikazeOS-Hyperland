# Source personal aliases, history and keybindings once. Skip plain startup fetch calls.
export ZDOTDIR="$HOME"
fastfetch() { :; }
[[ -r "$HOME/.zshrc" ]] && source "$HOME/.zshrc"
unfunction fastfetch 2>/dev/null || true
function kamifetch {
    local sprite=""
    if (( $+commands[pokemon-colorscripts] )); then
        sprite="$(command pokemon-colorscripts -n arcanine --shiny --no-title 2>/dev/null)" || sprite=""
    elif [[ -x "$HOME/.local/bin/pokemon-colorscripts" ]]; then
        sprite="$("$HOME/.local/bin/pokemon-colorscripts" -n arcanine --shiny --no-title 2>/dev/null)" || sprite=""
    fi
    if [[ -z "$sprite" && -r "$KAMI_ROOT/kitty/arcanine-shiny.ansi" ]]; then
        sprite="$(<"$KAMI_ROOT/kitty/arcanine-shiny.ansi")"
    fi
    if [[ -n "$sprite" ]]; then
        local stats
        if stats="$(command fastfetch --config "$KAMI_ROOT/kitty/fetch.jsonc" --logo none --pipe false)"; then
            printf '%s\0%s' "$sprite" "$stats" | python3 "$KAMI_ROOT/bin/fetch-layout.py" "${COLUMNS:-80}" && return
        fi
    fi
    command fastfetch --config "$KAMI_ROOT/kitty/fetch.jsonc" --logo none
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
