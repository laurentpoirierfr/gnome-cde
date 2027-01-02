#!/usr/bin/env bash
# Installe deux fois puis désinstalle, dans un HOME jetable : tout doit revenir
# à l'état de départ, y compris un gtk.css personnel.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
home=$(mktemp -d)
. "$root/tools/cleanup.sh"
trap cleanup EXIT
mkdir -p "$home/.config/gtk-4.0"
mkdir -m 700 "$home/run"
echo '/* perso */' > "$home/.config/gtk-4.0/gtk.css"
env -u XDG_CONFIG_HOME -u XDG_DATA_HOME -u XDG_CACHE_HOME HOME="$home" XDG_RUNTIME_DIR="$home/run" \
    ROOT="$root" dbus-run-session -- bash -euc '
    state() {
        gsettings list-recursively org.gnome.desktop.interface
        gsettings list-recursively org.gnome.desktop.background
        gsettings list-recursively org.gnome.desktop.wm.preferences
        gsettings get org.gnome.shell enabled-extensions
        gsettings get org.gnome.shell disabled-extensions
        cat "$HOME/.config/gtk-4.0/gtk.css"
    }
    gsettings set org.gnome.shell enabled-extensions "[\"autre@exemple\"]"
    before=$(state)
    # Première installation : l apparence par défaut, puis des choix conservés.
    gsettings set org.gnome.desktop.interface color-scheme prefer-dark
    before=$(state)
    "$ROOT/gnome-cde" install
    python3 -c "import sys; sys.path.insert(0, \"$ROOT\"); from gnome_cde import installer as i; c = i.current(); assert (c[\"palette\"], c[\"backdrop\"], c[\"panel\"], c[\"close_left\"], c[\"menu\"], i.is_dark()) == (\"Delphinium\", \"paver\", True, False, False, False), c"
    "$ROOT/gnome-cde" install Broica --no-panel --dark --backdrop gradient
    "$ROOT/gnome-cde" install
    [[ "$(cat "$HOME/.local/share/gnome-cde/state.json")" == *Broica* ]]
    [[ "$(gsettings get org.gnome.desktop.interface color-scheme)" == *prefer-dark* ]]
    "$ROOT/gnome-cde" install Crimson --panel
    [[ "$(gsettings get org.gnome.shell enabled-extensions)" == *gnome-cde-panel@theme* ]]
    [[ "$(gsettings get org.gnome.shell disabled-extensions)" == *ubuntu-dock@ubuntu.com* ]]
    "$ROOT/gnome-cde" install Crimson
    [[ "$(gsettings get org.gnome.shell disabled-extensions)" == *ubuntu-dock@ubuntu.com* ]]
    "$ROOT/gnome-cde" install Crimson --no-panel
    [[ "$(gsettings get org.gnome.shell disabled-extensions)" != *ubuntu-dock@ubuntu.com* ]]
    [ "$(gsettings get org.gnome.shell enabled-extensions)" = "['\''autre@exemple'\'', '\''gnome-cde@theme'\'']" ]
    [ "$(state)" != "$before" ]
    "$ROOT/gnome-cde" install Crimson --panel
    desktop-file-validate "$HOME/.local/share/applications/org.gnomecde.Style.desktop"
    # La copie installée se suffit, et sait changer le mode puis tout retirer.
    app="$HOME/.local/share/gnome-cde/app"
    (cd "$app" && python3 -c "from gnome_cde import installer as i; i.apply(\"Alpine\", True, True); assert i.current() == dict(palette=\"Alpine\", backdrop=\"gradient\", panel=True, close_left=False, hover_focus=False, auto_raise=False, raise_delay=500, menu=False, font=\"system\", terminal=False) and i.is_dark()")
    cp "$ROOT/palettes/Golden.dp" "$HOME/perso.dp"
    layout() { gsettings get org.gnome.desktop.wm.preferences button-layout; }
    [[ "$(layout)" == *,close* ]]
    "$app/gnome-cde" install "$HOME/perso.dp" --close-left
    "$app/gnome-cde" install "$HOME/perso.dp"
    [[ "$(layout)" == *close:* ]]
    "$app/gnome-cde" install "$HOME/perso.dp" --no-close-left
    "$app/gnome-cde" install "$HOME/perso.dp" --hover-focus --auto-raise --raise-delay 800
    ! "$app/gnome-cde" install "$HOME/perso.dp" --raise-delay 10001 || exit 1
    [[ "$(gsettings get org.gnome.desktop.wm.preferences focus-mode)" == *sloppy* ]]
    "$app/gnome-cde" install "$HOME/perso.dp"   # les choix sont conservés
    [[ "$(gsettings get org.gnome.desktop.wm.preferences focus-mode)" == *sloppy* ]]
    [ "$(gsettings get org.gnome.desktop.wm.preferences auto-raise-delay)" = 800 ]
    [ -L "$HOME/.local/share/icons/gnome-cde/cursors/left_ptr" ]
    [[ "$(layout)" == *,close* ]]
    disabled() { gsettings get org.gnome.shell disabled-extensions; }
    "$app/gnome-cde" install Broica --menu
    "$app/gnome-cde" install Broica
    [[ "$(disabled)" == *ding@rastersoft.com* ]]
    "$app/gnome-cde" install Broica --no-menu
    [[ "$(disabled)" != *ding@rastersoft.com* ]]
    "$app/gnome-cde" install Broica --menu
    # Fond : le motif tient, une image choisie ensuite est respectée, et own la ramène.
    picture() { gsettings get org.gnome.desktop.background picture-uri; }
    "$app/gnome-cde" install Broica --backdrop paver
    cp "$HOME/.local/share/backgrounds/gnome-cde/light.svg" "$HOME/pave.svg"
    "$app/gnome-cde" install Broica
    cmp "$HOME/pave.svg" "$HOME/.local/share/backgrounds/gnome-cde/light.svg"
    original=$(echo "$before" | sed -n "s/^org.gnome.desktop.background picture-uri //p")
    "$app/gnome-cde" install Broica --backdrop own
    [ "$(picture)" = "$original" ]
    gsettings set org.gnome.desktop.background picture-uri "file:///moi.jpg"
    gsettings set org.gnome.desktop.background picture-uri-dark "file:///moi.jpg"
    "$app/gnome-cde" install Crimson
    [[ "$(picture)" == *moi.jpg* ]]
    "$app/gnome-cde" install Crimson --backdrop drops
    [[ "$(picture)" == *gnome-cde/light.svg* ]]
    "$app/gnome-cde" install Crimson --backdrop own
    [[ "$(picture)" == *moi.jpg* ]]
    gsettings set org.gnome.desktop.background picture-uri "$original"
    gsettings set org.gnome.desktop.background picture-uri-dark "$(echo "$before" | sed -n "s/^org.gnome.desktop.background picture-uri-dark //p")"
    # Une image choisie pendant que le thème est posé survit à la désinstallation.
    "$app/gnome-cde" install Crimson --backdrop weave
    gsettings set org.gnome.desktop.background picture-uri "file:///choisie.jpg"
    gsettings set org.gnome.desktop.background picture-uri-dark "file:///choisie.jpg"
    gsettings set org.gnome.desktop.background picture-options centered
    "$ROOT/gnome-cde" uninstall
    [[ "$(picture)" == *choisie.jpg* ]]
    [[ "$(gsettings get org.gnome.desktop.background picture-options)" == *centered* ]]
    for key in picture-uri picture-uri-dark picture-options; do
        gsettings set org.gnome.desktop.background $key "$(echo "$before" | sed -n "s/^org.gnome.desktop.background $key //p")"
    done
    "$ROOT/gnome-cde" install Crimson --backdrop weave
    # Terminal : couleurs posées, réglages personnels et choix ultérieurs respectés.
    if command -v ghostty ptyxis > /dev/null; then
        mkdir -p "$HOME/.config/ghostty"
        printf "theme = Dracula\nbackground = #000000" > "$HOME/.config/ghostty/config.ghostty"
        cp "$HOME/.config/ghostty/config.ghostty" "$HOME/ghostty.avant"
        gsettings set org.gnome.Ptyxis profile-uuids "[\"aa\", \"bb\"]"
        ptyxis() { gsettings "$1" "org.gnome.Ptyxis.Profile:/org/gnome/Ptyxis/Profiles/$2/" palette ${3:-}; }
        ptyxis set aa Dracula
        "$app/gnome-cde" install Crimson --terminal
        "$app/gnome-cde" install Broica
        [ "$(grep -c gnome-cde "$HOME/.config/ghostty/config.ghostty")" = 1 ]
        ghostty +validate-config
        ghostty +show-config | grep -qx "background = #000000"
        ghostty +show-config | grep -qx "theme = gnome-cde"
        [[ "$(ptyxis get aa)" == *gnome-cde* ]]
        ptyxis set bb Nord
        "$app/gnome-cde" install Crimson
        [[ "$(ptyxis get bb)" == *Nord* ]]
        "$app/gnome-cde" install Crimson --no-terminal
        cmp "$HOME/ghostty.avant" "$HOME/.config/ghostty/config.ghostty"
        [[ "$(ptyxis get aa)" == *Dracula* && "$(ptyxis get bb)" == *Nord* ]]
        rm "$HOME/.config/ghostty/config.ghostty"
        "$app/gnome-cde" install Crimson --terminal   # retiré par la désinstallation
    fi
    # Police : la taille tient, un choix fait ailleurs est respecté, et system la ramène.
    font() { gsettings get org.gnome.desktop.interface font-name; }
    setfont() { gsettings set org.gnome.desktop.interface font-name "$1"; }
    first=$(font)
    family=$(fc-list : family | grep -v , | sort | head -1)
    ! "$app/gnome-cde" install Crimson --font "Police Absente" || exit 1
    setfont "Perso 13"
    "$app/gnome-cde" install Crimson --font "$family"
    "$app/gnome-cde" install Crimson
    [ "$(font)" = "'\''$family 13'\''" ]
    "$app/gnome-cde" install Crimson --font system
    [ "$(font)" = "'\''Perso 13'\''" ]
    "$app/gnome-cde" install Crimson --font "$family"
    setfont "Autre 12"
    "$app/gnome-cde" install Crimson
    [ "$(font)" = "'\''Autre 12'\''" ]
    setfont "$first"
    "$app/gnome-cde" install Crimson --font "$family"
    "$app/gnome-cde" uninstall
    diff <(echo "$before") <(state)
    [ -z "$(find "$HOME/.local/share" "$HOME/.config" -iname "*gnome*cde*")" ]
'
echo "cycle OK"
