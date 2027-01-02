import argparse
import subprocess
import sys

from . import __version__, installer, wallpaper
from .build import ROOT, build, find_palette, palettes
from .i18n import _


def _list(_args):
    print("\n".join(palettes()))


def _build(args):
    print(build(find_palette(args.palette or installer.PALETTE), ROOT / "build"))


def _install(args):
    live = installer.apply(args.palette or installer.current()["palette"] or installer.PALETTE, args.panel,
                           dark=args.dark, close_left=args.close_left,
                           hover_focus=args.hover_focus, auto_raise=args.auto_raise, menu=args.menu,
                           raise_delay=args.raise_delay, backdrop=args.backdrop, font=args.font,
                           terminal=args.terminal)
    print(_("Palette applied. Restart running applications.") if live else
          _("Palette installed. Log out and back in."))


def _uninstall(_args):
    installer.remove()
    print(_("Theme removed, previous settings restored."))


def _style(_args):
    from .style import main as style  # GTK n'est chargé que pour la fenêtre
    return style()


def main():
    parser = argparse.ArgumentParser(prog="gnome-cde", description=_("A GNOME theme inspired by CDE."))
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(required=True)
    for name, run, text in (
        ("style", _style, _("open the style manager")),
        ("list", _list, _("list the palettes")),
        ("install", _install, _("install for the current user")),
        ("uninstall", _uninstall, _("remove the theme")),
        ("build", _build, _("generate build/")),
    ):
        command = sub.add_parser(name, help=text)
        command.set_defaults(run=run)
        if name in ("install", "build"):
            command.add_argument("palette", nargs="?",
                                 help=_("name or .dp file; the installed one by default, or else Delphinium"))
        if name == "install":
            command.add_argument("--panel", action=argparse.BooleanOptionalAction,
                                 help=_("add the front panel in place of Ubuntu Dock"))
            command.add_argument("--dark", action=argparse.BooleanOptionalAction,
                                 help=_("dark or light mode; light on a first install"))
            command.add_argument("--menu", action=argparse.BooleanOptionalAction,
                                 help=_("open the CDE menu by right-clicking the background, in place of desktop icons"))
            command.add_argument("--backdrop", choices=(*wallpaper.PATTERNS, installer.OWN),
                                 help=_("background pattern, or own to keep your picture"))
            command.add_argument("--font", metavar="NAME",
                                 help=_("installed interface font, or system to keep yours"))
            command.add_argument("--terminal", action=argparse.BooleanOptionalAction,
                                 help=_("palette colors in Ghostty and Ptyxis, on a dark background"))
            command.add_argument("--close-left", action=argparse.BooleanOptionalAction,
                                 help=_("close button on the left; keeps the last choice by default"))
            command.add_argument("--hover-focus", action=argparse.BooleanOptionalAction,
                                 help=_("activate the window under the pointer"))
            command.add_argument("--auto-raise", action=argparse.BooleanOptionalAction,
                                 help=_("raise the window activated by the pointer"))
            command.add_argument("--raise-delay", type=int, metavar="MS",
                                 help=_("delay before raising, in milliseconds"))
    args = parser.parse_args()
    try:
        return args.run(args)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(_("error: {error}").format(error=getattr(error, "stderr", None) or error), file=sys.stderr)
        return 1
