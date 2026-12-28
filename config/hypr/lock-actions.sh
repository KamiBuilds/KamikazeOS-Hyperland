#!/usr/bin/env bash
# Use a private, per-lock request directory. Never execute commands from its contents.
set -eu
action=${1:-}
if [[ $action == run ]]; then
    config="$(dirname "$0")/hyprlock.conf"
    state=$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/kami-lock.XXXXXXXX") || exec hyprlock --config "$config"
    trap 'rm -rf -- "$state"' EXIT
    KAMI_LOCK_STATE="$state" hyprlock --config "$config"
    [[ -f $state/request ]] || exit 0
    read -r action < "$state/request"
    case "$action" in
      logout|poweroff) ;;
      *) exit 0 ;;
    esac
    # The lock screen can only nominate an action. Require a separate confirmation.
    python3 - "$action" <<'PY'
import sys
import subprocess
from PyQt6.QtWidgets import QApplication, QMessageBox
app = QApplication([])
logout = sys.argv[1] == "logout"
title = "Log out" if logout else "Shut down"
box = QMessageBox()
box.setWindowTitle("Afterglow")
box.setText("Log out of Hyprland?" if logout else "Shut down this computer?")
box.setInformativeText("Open apps will close. Save your work first.")
box.setStyleSheet("""
QMessageBox { background: #141d2a; }
QLabel { color: #eef4fa; padding: 6px; }
QPushButton { background: #2a394b; color: white; border-radius: 12px; padding: 9px 20px; }
QPushButton:focus, QPushButton:hover { background: #ffbc8f; color: #141d2a; }
""")
cancel = box.addButton(QMessageBox.StandardButton.Cancel)
confirm = box.addButton(title, QMessageBox.ButtonRole.AcceptRole)
box.setDefaultButton(cancel)
box.setEscapeButton(cancel)
box.exec()
if box.clickedButton() is confirm:
    result = subprocess.run(["hyprshutdown"] if logout else ["systemctl", "poweroff"])
    if result.returncode:
        QMessageBox.warning(None, title, "The session manager declined this request.")
PY
    exit 0
fi
state=${KAMI_LOCK_STATE:-}
[[ -n $state && -d $state ]] || exit 0
case "$action" in
    status)
        if [[ -f $state/request ]]; then
            case $(cat "$state/request") in
                logout) echo 'Unlock to confirm logout · Click again to cancel' ;;
                poweroff) echo 'Unlock to confirm shutdown · Click again to cancel' ;;
                unavailable) echo 'User switching unavailable · Unlock to log out' ;;
            esac
        fi ;;
    switch)
        rm -f -- "$state/request"
        seat=${XDG_SEAT_PATH:-/org/freedesktop/DisplayManager/Seat0}
        busctl --system --timeout=8s call org.freedesktop.DisplayManager "$seat" \
            org.freedesktop.DisplayManager.Seat SwitchToGreeter ||
            echo unavailable > "$state/request" ;;
    logout|poweroff)
        if [[ -f $state/request && $(cat "$state/request") == "$action" ]]; then
            rm -f -- "$state/request"
        else
            echo "$action" > "$state/request"
        fi ;;
esac
