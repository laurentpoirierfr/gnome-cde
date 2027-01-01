"""Pilote le gestionnaire de style : choisit Delphinium en clair, boutons à droite, puis applique."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gnome_cde import style  # noqa: E402
from gi.repository import GLib  # noqa: E402

present = style.StyleWindow.present


def scenario(window):
    if height := os.environ.get("CDE_HEIGHT"):  # fenêtre assez haute pour tout montrer
        window.set_default_size(760, int(height))
    present(window)

    def choose():
        window._select("Delphinium")
        window._mode.set_active_name("light")
        window._close_left.set_active(False)
        window._backdrops.select_child(window._backdrop_pictures["paver"][1])
        if font := os.environ.get("CDE_CHOOSE_FONT"):
            window._font.set_selected(window._fonts.index(font))
        window._delay.set_value(window._delay.get_value() + 100)

    GLib.timeout_add(4000, choose)
    GLib.timeout_add(6000, lambda: window._apply.emit("clicked"))


if __name__ == "__main__":  # relu par les processus de calcul des pointeurs
    style.StyleWindow.present = scenario
    style.main()
