"""Couleurs de la palette pour les terminaux Ghostty et Ptyxis.

Le fond est toujours très sombre, même quand le bureau est en clair : c'est là
que les couleurs des programmes se lisent le mieux.
"""

import ast
import os
import shutil
import subprocess
from pathlib import Path

from .color import Color, readable

NAME = "gnome-cde"
# Ajouté à la fin du fichier de Ghostty : le dernier « theme » l'emporte, mais une
# couleur que l'utilisateur a réglée lui-même reste prioritaire.
GHOSTTY_BLOCK = f"\n# Added by GNOME CDE, removed with it.\ntheme = {NAME}\n"
PTYXIS = "org.gnome.Ptyxis"
# Teintes habituelles des couleurs ANSI 1 à 6, que les programmes supposent.
HUES = (25, 145, 85, 250, 330, 200)


def colors(palette):
    """Couleurs d'un terminal, d'après celles d'un fichier .dp."""
    active, front = palette[0], palette[7]
    background = front.with_(l=0.155, max_c=0.020)

    def ink(hue, l, c):
        # Rapprochée de la teinte active, sans cesser d'être rouge, verte…
        pull = (active.h - hue + 180) % 360 - 180
        return readable(Color(l, c, (hue + max(-12, min(12, pull * 0.15))) % 360), [background])

    def grey(l):
        return readable(front.with_(l=l, max_c=0.015), [background])

    ansi = [front.with_(l=0.30, max_c=0.020), *(ink(h, 0.74, 0.125) for h in HUES), grey(0.84),
            grey(0.58), *(ink(h, 0.84, 0.105) for h in HUES), grey(0.97)]
    return {"background": background.hex(), "foreground": grey(0.93).hex(),
            "cursor": active.with_(l=0.82, max_c=0.100).hex(),
            "selection": active.with_(l=0.40, max_c=0.075).hex(),
            "ansi": [c.hex() for c in ansi]}


def ghostty_theme(c):
    return "".join(f"palette = {i}={value}\n" for i, value in enumerate(c["ansi"])) + (
        f"background = {c['background']}\nforeground = {c['foreground']}\n"
        f"cursor-color = {c['cursor']}\ncursor-text = {c['background']}\n"
        f"selection-background = {c['selection']}\nselection-foreground = {c['foreground']}\n"
        # Sinon la barre de titre suivrait le fond du terminal, et non le bureau.
        "window-theme = system\n")


def ptyxis_palette(c):
    body = (f"Background={c['background']}\nForeground={c['foreground']}\nCursor={c['cursor']}\n"
            + "".join(f"Color{i}={value}\n" for i, value in enumerate(c["ansi"])))
    return f"[Palette]\nName=GNOME CDE\n\n[Light]\n{body}\n[Dark]\n{body}"


def _config():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "ghostty"


def _files():
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    return {"ghostty": _config() / "themes" / NAME,
            "ptyxis": data / PTYXIS / "palettes" / f"{NAME}.palette"}


def _ghostty_config():
    """Fichier de réglages de Ghostty : le nouveau nom s'il existe, sinon l'ancien."""
    new = _config() / "config.ghostty"
    return new if new.exists() else _config() / "config"


def _gsettings(*arguments):
    return subprocess.run(("gsettings", *arguments), check=True, text=True, capture_output=True).stdout.strip()


def available():
    """Terminaux pris en charge et présents sur la machine."""
    found = ["Ghostty"] if shutil.which("ghostty") else []
    if shutil.which("ptyxis") and PTYXIS in _gsettings("list-schemas").split():
        found.append("Ptyxis")
    return found


def _profile(uuid):
    return f"{PTYXIS}.Profile:/org/gnome/Ptyxis/Profiles/{uuid}/"


def _reload_ghostty():
    """Recharge les fenêtres ouvertes, sans lancer Ghostty s'il ne tourne pas."""
    def call(destination, path, method, *arguments):
        return subprocess.run(("gdbus", "call", "--session", "--dest", destination, "--object-path", path,
                               "--method", method, *arguments), text=True, capture_output=True).stdout
    name = "com.mitchellh.ghostty"
    if "true" in call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus.NameHasOwner", name):
        call(name, "/com/mitchellh/ghostty", "org.gtk.Actions.Activate", "reload-config", "[]", "{}")


def install(palette, notes, first):
    """Écrit les couleurs et les fait choisir aux terminaux présents.

    `notes` garde la palette de chaque profil Ptyxis d'avant. Un terminal que
    l'utilisateur a réglé autrement depuis n'est pas repris, sauf si `first`.
    """
    found, files, c = available(), _files(), colors(palette)
    if "Ghostty" in found:
        files["ghostty"].parent.mkdir(parents=True, exist_ok=True)
        files["ghostty"].write_text(ghostty_theme(c))
        config = _ghostty_config()
        text = config.read_text() if config.exists() else ""
        if first and GHOSTTY_BLOCK not in text:
            config.write_text(text + GHOSTTY_BLOCK)
        _reload_ghostty()
    if "Ptyxis" in found:
        files["ptyxis"].parent.mkdir(parents=True, exist_ok=True)
        files["ptyxis"].write_text(ptyxis_palette(c))
        for uuid in ast.literal_eval(_gsettings("get", PTYXIS, "profile-uuids").removeprefix("@as ")):
            if uuid not in notes:
                notes[uuid] = _gsettings("get", _profile(uuid), "palette")
                _gsettings("set", _profile(uuid), "palette", NAME)


def remove(notes):
    """Rend aux terminaux leurs couleurs d'avant."""
    for uuid, value in notes.items():
        if PTYXIS in _gsettings("list-schemas").split() and \
                _gsettings("get", _profile(uuid), "palette") == f"'{NAME}'":
            _gsettings("set", _profile(uuid), "palette", value)
    notes.clear()
    for name in ("config.ghostty", "config"):
        config = _config() / name
        if config.is_file() and GHOSTTY_BLOCK in (text := config.read_text()):
            text = text.replace(GHOSTTY_BLOCK, "")
            if text or config.is_symlink():
                config.write_text(text)
            else:  # c'est nous qui l'avions créé
                config.unlink()
    for path in _files().values():
        path.unlink(missing_ok=True)
        for folder in (path.parent, path.parent.parent):
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
    _reload_ghostty()
