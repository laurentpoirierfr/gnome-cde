#!/usr/bin/env bash
# Photographie le thème dans un GNOME Shell isolé et sans écran.
# Usage : [CDE_INSTALL="options de plus"] [CDE_SCENE=style|souris|menu|applis|terminal|glisser|espaces] [CDE_PANEL=1] [CDE_SIZE=1600x900] tools/preview.sh [palette] [dark|light] [dossier de sortie]
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
palette=${1:-Delphinium}
variant=${2:-light}
mkdir -p "${3:-$root/shots}"
shots=$(cd "${3:-$root/shots}" && pwd)

home=$(mktemp -d)
. "$root/tools/cleanup.sh"
trap cleanup EXIT
mkdir -p "$home/.local/share/gnome-shell/extensions" "$home/Desktop"/{Dossier,Projets}
mkdir -m 700 "$home/run"
[ -z "${CDE_FONT_DIR:-}" ] || cp -r "$CDE_FONT_DIR" "$home/.local/share/fonts"
cp -r "$root/tools/shots@gnome-cde" "$home/.local/share/gnome-shell/extensions/"

# Tout est redirigé vers le HOME jetable : la session en cours n'est pas touchée.
env -u WAYLAND_DISPLAY -u DISPLAY -u XDG_CONFIG_HOME -u XDG_DATA_HOME \
    -u XDG_CACHE_HOME -u XDG_STATE_HOME -u GNOME_SETUP_DISPLAY \
    HOME="$home" XDG_RUNTIME_DIR="$home/run" GNOME_CDE="$root/gnome-cde" \
    CDE_SHOTS="$shots" CDE_TOOLS="$root/tools" CDE_PALETTE="$palette" CDE_VARIANT="$variant" \
    timeout 90 dbus-run-session -- bash -ec '
        gsettings set org.gnome.Ptyxis profile-uuids "[\"cde\"]" 2>/dev/null || true
        gsettings set org.gnome.desktop.interface color-scheme "prefer-$CDE_VARIANT"
        "$GNOME_CDE" install "$CDE_PALETTE" $([ "$CDE_VARIANT" = dark ] && echo --dark) \
            $([ -n "${CDE_PANEL:-}" ] || echo --no-panel) ${CDE_INSTALL:-}
        enabled=$(gsettings get org.gnome.shell enabled-extensions)
        gsettings set org.gnome.shell enabled-extensions "${enabled%]}, \"shots@gnome-cde\"]"
        [ -z "${CDE_FAVORITES:-}" ] || gsettings set org.gnome.shell favorite-apps "$CDE_FAVORITES"
        [ -z "${CDE_FONT:-}" ] || gsettings set org.gnome.desktop.interface font-name "$CDE_FONT"
        if [ "${CDE_SCENE:-}" = espaces ]; then
            gsettings set org.gnome.mutter dynamic-workspaces false
            gsettings set org.gnome.desktop.wm.preferences num-workspaces 4
        fi
        gsettings set org.gnome.shell welcome-dialog-last-shown-version 999
        exec gnome-shell --headless --no-x11 --mode="${CDE_MODE:-ubuntu}" --virtual-monitor "${CDE_SIZE:-1600x900}"
    ' > "$shots/journal.log" 2>&1 || { tail -30 "$shots/journal.log"; exit 1; }
ls "$shots"/*.png
