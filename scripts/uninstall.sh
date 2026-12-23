#!/usr/bin/env bash
# Removes the program and its icon. Your world in ~/CortexaData is left alone.
set -euo pipefail
HOME_DIR="${CORTEXA_HOME:-$HOME/Cortexa}"
[ -x "$HOME/.local/bin/cortexa" ] && "$HOME/.local/bin/cortexa" stop || true
[ -f "$HOME_DIR/pixi.lock" ] && [ ! -d "$HOME_DIR/.git" ] || { echo "$HOME_DIR does not look like an installed Cortexa. Nothing was removed."; exit 1; }
read -r -p "Remove the program in $HOME_DIR? Your world stays. (yes/no) " answer
[ "$answer" = yes ] || { echo "Nothing was removed."; exit 0; }
rm -rf "$HOME_DIR"
rm -f "$HOME/.local/bin/cortexa" "$HOME/.local/share/applications/cortexa.desktop" "$HOME/.local/share/icons/hicolor/scalable/apps/cortexa.svg"
echo "Removed. Your world is still in ${CORTEXA_DATA:-$HOME/CortexaData}."
