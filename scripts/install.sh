#!/usr/bin/env bash
# Installs or updates Cortexa for the present user. Safe to run again at any time.
#
# It touches three places only, all inside your home folder:
#   ~/Cortexa        the program (replaced when you update)
#   ~/CortexaData    everything you make, and the maps (never replaced)
#   ~/.local/share/applications/cortexa.desktop and ~/.local/bin/cortexa   the icon and the command
set -euo pipefail

say()  { printf '\n\033[1m%s\033[0m\n' "$*"; }
note() { printf '  %s\n' "$*"; }
stop() { printf '\n\033[1mStopped:\033[0m %s\n' "$*" >&2; exit 1; }

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HOME_DIR="${CORTEXA_HOME:-$HOME/Cortexa}"
DATA_DIR="${CORTEXA_DATA:-$HOME/CortexaData}"
PIXI_VERSION=0.87.0
PIXI_SHA256=@PIXI_SHA256@
NEED_NEW_MB=3300
NEED_UPDATE_MB=1500

[ "$(uname -s)" = Linux ] || stop "Cortexa runs in Linux. On a Chromebook, open the Terminal app and choose Linux."
[ "$(uname -m)" = x86_64 ] || stop "This computer has a $(uname -m) processor. Cortexa needs an Intel or AMD one (x86_64)."
[ "$(id -u)" -ne 0 ] || [ -n "${CORTEXA_ALLOW_ROOT:-}" ] || stop "Please run this without sudo."
[ -f "$HERE/pixi.lock" ] || stop "This folder is not a complete copy of Cortexa."
for tool in curl tar sha256sum; do command -v "$tool" >/dev/null || stop "The program '$tool' is missing. Run: sudo apt install -y curl tar coreutils"; done

say "1 of 5  Checking the room on the disk"
free_mb=$(df -Pm "$HOME" | awk 'NR==2 {print $4}')
if [ -x "$HOME_DIR/.pixi/envs/default/bin/python" ]; then need=$NEED_UPDATE_MB; else need=$NEED_NEW_MB; fi
note "$free_mb MB are free; about $need MB are used while installing."
[ "$free_mb" -ge "$need" ] || stop "There is not enough free space. Nothing was changed. On a Chromebook: Settings, Linux, Disk size."

if [ -f "$DATA_DIR/db/cortexa.sqlite" ]; then
  rm -rf "$DATA_DIR/db-before-update"
  mkdir -p "$DATA_DIR/db-before-update"
  if [ -x "$HOME/.local/bin/cortexa" ] && "$HOME/.local/bin/cortexa" version >/dev/null 2>&1; then
    note "Closing Cortexa if it is open, and keeping a safety copy of your world first."
    "$HOME/.local/bin/cortexa" stop || stop "Cortexa is still closing. Wait a minute and run this again. Nothing was changed."
    "$HOME/.local/bin/cortexa" backup || stop "The safety copy could not be made, so nothing was updated."
  else
    note "The program is missing or damaged, so it will be repaired. Your world is copied aside first."
  fi
  cp -p "$DATA_DIR"/db/cortexa.sqlite* "$DATA_DIR/db-before-update/" || stop "Your world could not be copied aside, so nothing was changed."
fi

# until the new version has proved itself, any failure puts the previous one back
go_back() {
  rm -rf "$HOME_DIR.new"
  [ -d "$HOME_DIR.old" ] || return 0
  note "Putting the previous version back."
  [ -d "$HOME_DIR/.pixi" ] && mv "$HOME_DIR/.pixi" "$HOME_DIR.old/.pixi"
  rm -rf "$HOME_DIR"
  mv "$HOME_DIR.old" "$HOME_DIR"
  if [ -f "$DATA_DIR/db-before-update/cortexa.sqlite" ]; then  # the new version may have changed its form
    "$HOME/.local/bin/cortexa" stop >/dev/null 2>&1 || true
    rm -f "$DATA_DIR"/db/cortexa.sqlite*
    mv "$DATA_DIR"/db-before-update/cortexa.sqlite* "$DATA_DIR/db/"
  fi
  "$HOME_DIR/.pixi/bin/pixi" install --manifest-path "$HOME_DIR/pixi.toml" --locked -e default >/dev/null 2>&1 || true
}
finished=
leave() {
  code=$?
  set +e  # the Terminal may be gone; nothing may stop the way back
  trap - EXIT
  trap '' INT HUP TERM
  if [ -z "$finished" ]; then
    go_back
    [ "$code" != 0 ] || code=1
  fi
  exit "$code"
}
trap leave EXIT
trap 'exit 130' INT HUP TERM

say "2 of 5  Putting the program in place"
if [ "$HERE" != "$HOME_DIR" ]; then
  rm -rf "$HOME_DIR.new"
  mkdir -p "$HOME_DIR.new"
  tar -C "$HERE" --exclude=./.pixi --exclude=./.git --exclude=./node_modules -cf - . | tar -C "$HOME_DIR.new" -xf -
  if [ -d "$HOME_DIR/.git" ]; then rm -rf "$HOME_DIR.new"; stop "$HOME_DIR holds a Git checkout. Move it elsewhere first."; fi
  if [ -d "$HOME_DIR" ]; then
    [ -f "$HOME_DIR/pixi.lock" ] || { rm -rf "$HOME_DIR.new"; stop "$HOME_DIR exists but is not Cortexa. Rename it and run this again."; }
    rm -rf "$HOME_DIR.old"
    mv "$HOME_DIR" "$HOME_DIR.old"
  fi
  mv "$HOME_DIR.new" "$HOME_DIR"
  [ -d "$HOME_DIR.old/.pixi" ] && mv "$HOME_DIR.old/.pixi" "$HOME_DIR/.pixi" || true
fi
# if the home folder is itself a Git project, these two must never end up in it
printf '*\n' > "$HOME_DIR/.gitignore"
mkdir -p "$DATA_DIR"
printf '*\n' > "$DATA_DIR/.gitignore"
note "Program: $HOME_DIR"
note "Your world: $DATA_DIR"

say "3 of 5  Fetching the building blocks (about 320 MB)"
PIXI="$HOME_DIR/.pixi/bin/pixi"
if [ ! -x "$PIXI" ] || [ "$("$PIXI" --version 2>/dev/null)" != "pixi $PIXI_VERSION" ]; then
  mkdir -p "$(dirname "$PIXI")"
  tmp="$(mktemp -d)"
  curl -fL --retry 5 --retry-delay 3 --progress-bar -o "$tmp/pixi.tar.gz" \
    "https://github.com/prefix-dev/pixi/releases/download/v$PIXI_VERSION/pixi-x86_64-unknown-linux-musl.tar.gz" || stop "The installer tool could not be fetched. Check the internet connection and run this again."
  echo "$PIXI_SHA256  $tmp/pixi.tar.gz" | sha256sum -c --quiet - || stop "The installer tool arrived damaged. Run this again."
  tar -C "$tmp" -xzf "$tmp/pixi.tar.gz" pixi
  install -m 755 "$tmp/pixi" "$PIXI"
  rm -rf "$tmp"
fi
export PIXI_HOME="$HOME_DIR/.pixi/home" PIXI_CACHE_DIR="$HOME_DIR/.pixi/cache"
for try in 1 2 3; do
  if "$PIXI" install --manifest-path "$HOME_DIR/pixi.toml" --locked -e default; then ok=1; break; fi
  note "The connection dropped; trying again ($try of 3)."; sleep 5
done
[ "${ok:-}" = 1 ] || stop "The building blocks could not be fetched. What did arrive is kept; run this again."
rm -rf "$HOME_DIR/.pixi/cache"   # the downloads are not needed once installed

say "4 of 5  Adding the icon"
mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications" "$HOME/.local/share/icons/hicolor/scalable/apps"
# written beside and then moved, so that a half-written command can never be started
cat > "$HOME/.local/bin/cortexa.new" <<EOF
#!/usr/bin/env bash
# Starts Cortexa. Other words: work, stop, backup, url, repeat FILE, selftest, install-data, version
export CORTEXA_DATA="\${CORTEXA_DATA:-$DATA_DIR}" PYTHONPATH="$HOME_DIR/backend" PYTHONNOUSERSITE=1
export PATH="$HOME_DIR/.pixi/envs/default/bin:\$PATH"
exec "$HOME_DIR/.pixi/envs/default/bin/python" -m cortexa.cli "\$@"
EOF
chmod 755 "$HOME/.local/bin/cortexa.new"
mv "$HOME/.local/bin/cortexa.new" "$HOME/.local/bin/cortexa"
cp "$HOME_DIR/apps/web/dist/icon.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/cortexa.svg"
cat > "$HOME/.local/share/applications/cortexa.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Cortexa
Comment=Earth, the Moon and Mars on 31 December 2026
Exec=$HOME/.local/bin/cortexa start
Icon=cortexa
Terminal=false
Categories=Education;Science;
EOF
command -v update-desktop-database >/dev/null && update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

if [ -f "$DATA_DIR/db-before-update/cortexa.sqlite" ]; then
  note "Looking for everything you made before this update."
  "$HOME/.local/bin/cortexa" work "$DATA_DIR/db-before-update/cortexa.sqlite" || stop "This version would not keep all of your work, so it was not installed. Your world is as it was."
fi

say "5 of 5  Fetching the maps, mountains and positions (about 1 GB, less when updating)"
if [ -z "${CORTEXA_SKIP_DATA:-}" ]; then
  "$HOME/.local/bin/cortexa" install-data
  if ! "$HOME/.local/bin/cortexa" selftest; then
    [ -d "$HOME_DIR.old" ] && stop "The new version did not pass its checks, so it was not kept."
    note "Some checks did not pass. Cortexa may still run; please keep the lines above."
  fi
else
  note "Skipped."
fi

rm -rf "$HOME_DIR.old" "$DATA_DIR/db-before-update"
finished=1
say "Cortexa is installed."
note "Open it from the launcher: look for Cortexa among the Linux apps."
note "Or type:  cortexa"
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) note "(Close the Terminal and open it again first, so that the word 'cortexa' is known.)";; esac
