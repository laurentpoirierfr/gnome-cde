import argparse
import subprocess
import sys

from . import installer
from .build import ROOT, build, find_palette, palettes


def _list(_args):
    print("\n".join(palettes()))


def _build(args):
    print(build(find_palette(args.palette), ROOT / "build"))


def _install(args):
    live = installer.apply(args.palette, args.panel, close_left=args.close_left)
    print(f"Palette {args.palette} installée. " + (
        "Relance les applications ouvertes pour les voir changer." if live else
        "Ferme puis rouvre ta session pour l'appliquer partout."))


def _uninstall(_args):
    installer.remove()
    print("Thème retiré, réglages d'origine restaurés.")


def _style(_args):
    from .style import main as style  # GTK n'est chargé que pour la fenêtre
    return style()


def main():
    parser = argparse.ArgumentParser(prog="gnome-cde", description="Thème GNOME inspiré de CDE.")
    sub = parser.add_subparsers(required=True)
    for name, run, text in (
        ("style", _style, "ouvre le gestionnaire de style"),
        ("list", _list, "liste les palettes"),
        ("install", _install, "installe pour l'utilisateur courant"),
        ("uninstall", _uninstall, "retire le thème"),
        ("build", _build, "génère build/"),
    ):
        command = sub.add_parser(name, help=text)
        command.set_defaults(run=run)
        if name in ("install", "build"):
            command.add_argument("palette", nargs="?", default="Broica", help="nom ou fichier .dp")
        if name == "install":
            command.add_argument("--panel", action="store_true",
                                 help="ajoute le panneau frontal à la place d'Ubuntu Dock")
            command.add_argument("--close-left", action=argparse.BooleanOptionalAction,
                                 help="bouton fermer à gauche ; par défaut, garde le dernier choix")
    args = parser.parse_args()
    try:
        return args.run(args)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"erreur : {getattr(error, 'stderr', None) or error}", file=sys.stderr)
        return 1
