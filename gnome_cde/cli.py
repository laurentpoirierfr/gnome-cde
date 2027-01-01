import argparse
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .build import PANEL_UUID, ROOT, THEME, UUID, build, find_palette, palettes

IFACE = "org.gnome.desktop.interface"
BACKGROUND = "org.gnome.desktop.background"
SHELL = "org.gnome.shell"
DOCK_UUID = "ubuntu-dock@ubuntu.com"
MARK = "/* gnome-cde */\n"


def _paths():
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return {
        "gtk4": config / "gtk-4.0/gtk.css",
        "theme": data / "themes" / THEME,
        "theme_dark": data / "themes" / f"{THEME}-dark",
        "icons": data / "icons" / THEME,
        "extension": data / "gnome-shell/extensions" / UUID,
        "panel": data / "gnome-shell/extensions" / PANEL_UUID,
        "backgrounds": data / "backgrounds" / THEME,
        "state": data / "gnome-cde/state.json",
    }


def _run(*command):
    return subprocess.run(command, check=True, text=True, capture_output=True).stdout.strip()


def _list_toggle(key, uuid, present):
    """Ajoute ou retire une extension d'une liste de réglages ; dit si ça change.

    On écrit les réglages plutôt que d'appeler `gnome-extensions enable` : le
    Shell en cours ne découvre une nouvelle extension qu'à la reconnexion.
    """
    current = ast.literal_eval(_run("gsettings", "get", SHELL, key).removeprefix("@as "))
    if (uuid in current) == present:
        return False
    wanted = [*current, uuid] if present else [u for u in current if u != uuid]
    _run("gsettings", "set", SHELL, key, str(wanted))
    return True


def _set_panel(state, enabled):
    """Le panneau frontal prend la place d'Ubuntu Dock, et la lui rend."""
    _list_toggle("enabled-extensions", PANEL_UUID, enabled)
    if enabled:
        if _list_toggle("disabled-extensions", DOCK_UUID, True):
            state["dock_disabled"] = True
    elif state.pop("dock_disabled", False):
        _list_toggle("disabled-extensions", DOCK_UUID, False)


def _replace_dir(source, target):
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(source, target)


def _install_gtk4(source, target):
    """Pose gtk.css ; un fichier qui n'est pas de nous est mis de côté une fois."""
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = target.with_name("gtk.css.avant-gnome-cde")
    if target.is_symlink() or target.exists():
        if not (target.is_file() and target.read_text().startswith(MARK)):
            if backup.is_symlink() or backup.exists():
                raise ValueError(f"{backup} existe déjà : à déplacer avant d'installer")
            target.rename(backup)
    target.write_text(MARK + source.read_text())


def _wanted_settings(paths):
    dark = _run("gsettings", "get", IFACE, "color-scheme") == "'prefer-dark'"
    return {
        (IFACE, "gtk-theme"): THEME + ("-dark" if dark else ""),
        (IFACE, "icon-theme"): THEME,
        (BACKGROUND, "picture-uri"): (paths["backgrounds"] / "light.svg").as_uri(),
        (BACKGROUND, "picture-uri-dark"): (paths["backgrounds"] / "dark.svg").as_uri(),
        (BACKGROUND, "picture-options"): "zoom",
    }


def install(args):
    paths = _paths()
    with tempfile.TemporaryDirectory() as tmp:
        out = build(find_palette(args.palette), Path(tmp) / "gnome-cde")
        _install_gtk4(out / "gtk-4.0/gtk.css", paths["gtk4"])
        _replace_dir(out / "themes" / THEME, paths["theme"])
        _replace_dir(out / "themes" / f"{THEME}-dark", paths["theme_dark"])
        _replace_dir(out / "icons" / THEME, paths["icons"])
        _replace_dir(out / "extension", paths["extension"])
        _replace_dir(out / "panel", paths["panel"])
        _replace_dir(out / "backgrounds", paths["backgrounds"])

    wanted = _wanted_settings(paths)
    state = json.loads(paths["state"].read_text()) if paths["state"].exists() else {"settings": []}
    # Ne noter que les réglages pas encore connus : les autres sont déjà les nôtres.
    known = {(s, k) for s, k, _ in state["settings"]}
    state["settings"] += [[s, k, _run("gsettings", "get", s, k)]
                          for s, k in wanted if (s, k) not in known]
    _set_panel(state, args.panel)
    paths["state"].parent.mkdir(parents=True, exist_ok=True)
    paths["state"].write_text(json.dumps(state, indent=2) + "\n")
    for (schema, key), value in wanted.items():
        _run("gsettings", "set", schema, key, value)

    _list_toggle("enabled-extensions", UUID, True)
    print(f"Palette {args.palette} installée. Ferme puis rouvre ta session "
          "pour l'appliquer partout.")


def uninstall(_args):
    paths = _paths()
    _list_toggle("enabled-extensions", UUID, False)
    if paths["state"].exists():
        state = json.loads(paths["state"].read_text())
        _set_panel(state, False)
        for schema, key, value in state["settings"]:
            _run("gsettings", "set", schema, key, value)
        shutil.rmtree(paths["state"].parent)
    gtk4 = paths["gtk4"]
    if gtk4.is_file() and gtk4.read_text().startswith(MARK):
        gtk4.unlink()
        backup = gtk4.with_name("gtk.css.avant-gnome-cde")
        if backup.is_symlink() or backup.exists():
            backup.rename(gtk4)
    for name in ("theme", "theme_dark", "icons", "extension", "panel", "backgrounds"):
        shutil.rmtree(paths[name], ignore_errors=True)
    print("Thème retiré, réglages d'origine restaurés.")


def main():
    parser = argparse.ArgumentParser(prog="gnome-cde", description="Thème GNOME inspiré de CDE.")
    sub = parser.add_subparsers(required=True)
    sub.add_parser("list", help="liste les palettes").set_defaults(
        run=lambda _: print("\n".join(palettes())))
    for name, run, text in (
        ("build", lambda a: print(build(find_palette(a.palette), ROOT / "build")), "génère build/"),
        ("install", install, "installe pour l'utilisateur courant"),
    ):
        command = sub.add_parser(name, help=text)
        command.add_argument("palette", nargs="?", default="Broica", help="nom ou fichier .dp")
        command.set_defaults(run=run)
        if name == "install":
            command.add_argument("--panel", action="store_true",
                                 help="ajoute le panneau frontal à la place d'Ubuntu Dock")
    sub.add_parser("uninstall", help="retire le thème").set_defaults(run=uninstall)
    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, subprocess.CalledProcessError) as error:
        print(f"erreur : {getattr(error, 'stderr', None) or error}", file=sys.stderr)
        return 1
    return 0
