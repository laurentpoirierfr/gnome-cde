"""Pose et retire le thème pour l'utilisateur courant."""

import ast
import json
import time
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import i18n, terminal as terminals, wallpaper
from .build import MENU_UUID, PANEL_UUID, ROOT, THEME, UUID, build, find_palette
from .i18n import _
from .palette import load

IFACE = "org.gnome.desktop.interface"
BACKGROUND = "org.gnome.desktop.background"
# Apparence d'une première installation ; ensuite, chaque choix est conservé.
PALETTE = "Delphinium"
FIRST = {"backdrop": "paver", "panel": True, "close_left": False}
OWN = "own"  # fond choisi par l'utilisateur, que le thème laisse en place
SYSTEM = "system"  # police choisie par l'utilisateur, que le thème laisse en place
FONTS = ("IBM Plex Sans", "Inter", "Nimbus Sans")  # celles que propose le gestionnaire
WINDOWS = "org.gnome.desktop.wm.preferences"
SHELL = "org.gnome.shell"
MAX_DELAY = 10000  # borne du schéma GNOME, en millisecondes
# Extensions optionnelles : ce qu'elles remplacent, et la note prise dans l'état.
REPLACES = {
    PANEL_UUID: ("ubuntu-dock@ubuntu.com", "dock_disabled"),
    MENU_UUID: ("ding@rastersoft.com", "icons_disabled"),
}
APP_ID = "org.gnomecde.Style"
PROGRAM = ("gnome-cde", "gnome_cde", "palettes", "po", "templates", "extension", "panel", "menu")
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
        "menu": data / "gnome-shell/extensions" / MENU_UUID,
        "backgrounds": data / "backgrounds" / THEME,
        "app": data / "gnome-cde/app",
        "launcher": data / "applications" / f"{APP_ID}.desktop",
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


def _set_optional(state, uuid, enabled):
    """Active une extension à la place d'une autre, ou rend la place."""
    replaced, note = REPLACES[uuid]
    _list_toggle("enabled-extensions", uuid, enabled)
    if enabled:
        if _list_toggle("disabled-extensions", replaced, True):
            state[note] = True
    elif state.pop(note, False):
        _list_toggle("disabled-extensions", replaced, False)


def _replace_dir(source, target):
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(source, target, symlinks=True)


def _install_gtk4(source, target):
    """Pose gtk.css ; un fichier qui n'est pas de nous est mis de côté une fois."""
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = target.with_name("gtk.css.avant-gnome-cde")
    if target.is_symlink() or target.exists():
        if not (target.is_file() and target.read_text().startswith(MARK)):
            if backup.is_symlink() or backup.exists():
                raise ValueError(_("{path} already exists: move it before installing").format(path=backup))
            target.rename(backup)
    target.write_text(MARK + source.read_text())


def _localized(key, text):
    """Lignes d'un fichier .desktop : le texte source, puis chaque traduction."""
    lines = [f"{key}={text}\n"]
    lines += [f"{key}[{language}]={entries[text]}\n"
              for language, entries in i18n.catalogs().items() if text in entries]
    return "".join(lines)


def _install_program(paths):
    """Copie le programme, pour que l'entrée de menu survive au dépôt."""
    if ROOT != paths["app"].resolve():
        shutil.rmtree(paths["app"], ignore_errors=True)
        for name in PROGRAM:
            source, target = ROOT / name, paths["app"] / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir():
                shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(source, target)
    paths["launcher"].parent.mkdir(parents=True, exist_ok=True)
    paths["launcher"].write_text(
        "[Desktop Entry]\nType=Application\n"
        + _localized("Name", "Style Manager")
        + _localized("Comment", "Palette, light or dark mode, and front panel") +
        f'Exec="{paths["app"] / "gnome-cde"}" style\nIcon={APP_ID}\n'
        "Categories=Settings;DesktopSettings;\nKeywords=CDE;theme;thème;palette;colors;couleurs;\n")


def _reload_shell(uuids):
    """Fait relire leurs styles aux extensions actives ; faux si l'une d'elles
    est encore inconnue du Shell, qui demande alors une reconnexion."""
    known = [uuid for uuid in uuids if not subprocess.run(
        ("gnome-extensions", "info", uuid), capture_output=True).returncode]
    # Le Shell traite ces demandes en différé : enchaîner sans attendre la fin
    # de la précédente lui ferait arrêter ou démarrer deux fois une extension.
    for action, state in (("disable", "INACTIVE"), ("enable", "ACTIVE")):
        for uuid in known:
            subprocess.run(("gnome-extensions", action, uuid), capture_output=True)
            _wait_state(uuid, state)
    return known == uuids


def _wait_state(uuid, state, timeout=3):
    """Attend qu'une extension ait atteint cet état, sans jamais bloquer."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        info = subprocess.run(("gnome-extensions", "info", uuid), capture_output=True,
                              text=True, env={**os.environ, "LC_ALL": "C"}).stdout
        if f"State: {state}" in info:
            return
        time.sleep(0.05)


def _read_state(paths):
    if paths["state"].exists():
        return json.loads(paths["state"].read_text())
    return {"settings": []}


def is_dark():
    return _run("gsettings", "get", IFACE, "color-scheme") == "'prefer-dark'"


def _shows_ours(paths):
    """Vrai si le bureau affiche un fond du thème, et non une image personnelle."""
    return any(paths["backgrounds"].as_uri() in _run("gsettings", "get", BACKGROUND, key)
               for key in ("picture-uri", "picture-uri-dark"))


def own_picture():
    """Adresse de l'image personnelle : celle affichée, ou notée avant le thème."""
    paths = _paths()
    key = "picture-uri-dark" if is_dark() else "picture-uri"
    value = _run("gsettings", "get", BACKGROUND, key)
    if _shows_ours(paths):
        noted = {(s, k): v for s, k, v in _read_state(paths)["settings"]}
        value = noted.get((BACKGROUND, key), "''")
    return ast.literal_eval(value)


def installed_fonts():
    """Familles de polices présentes sur la machine."""
    return {name for line in _run("fc-list", ":", "family").splitlines() for name in line.split(",")}


def _font(state):
    """Police posée par le thème, ou SYSTEM si l'utilisateur en a changé depuis."""
    family = state.get("font", SYSTEM)
    shown = ast.literal_eval(_run("gsettings", "get", IFACE, "font-name"))
    return family if shown.startswith(f"{family} ") else SYSTEM


def _noted_font(state):
    return next((v for s, k, v in state["settings"] if (s, k) == (IFACE, "font-name")), None)


def system_font():
    """Police de l'utilisateur, taille comprise : celle affichée, ou notée avant le thème."""
    state = _read_state(_paths())
    noted = _noted_font(state) if _font(state) != SYSTEM else None
    return ast.literal_eval(noted or _run("gsettings", "get", IFACE, "font-name"))


def current():
    """Choix installés ; palette None et apparence par défaut si le thème est absent."""
    paths = _paths()
    state = _read_state(paths)
    if not state.get("palette"):
        state = FIRST | state
    backdrop = state.get("backdrop", "gradient")
    if state.get("palette") and not _shows_ours(paths):
        backdrop = OWN
    return {"palette": state.get("palette"), "backdrop": backdrop, "panel": state.get("panel", False),
            "close_left": state.get("close_left", False), "menu": state.get("menu", False),
            "font": _font(state), "terminal": state.get("terminal", False),
            "hover_focus": _run("gsettings", "get", WINDOWS, "focus-mode") != "'click'",
            "auto_raise": _run("gsettings", "get", WINDOWS, "auto-raise") == "true",
            "raise_delay": int(_run("gsettings", "get", WINDOWS, "auto-raise-delay"))}


def apply(palette, panel=None, dark=None, close_left=None,
          hover_focus=None, auto_raise=None, menu=None, raise_delay=None, backdrop=None,
          font=None, terminal=None):
    """Installe une palette. `dark` règle aussi le mode du bureau : None le garde,
    mais une première installation passe en clair. `panel` installe le panneau frontal.

    `close_left` place le bouton fermer à gauche, `hover_focus` active la
    fenêtre sous le pointeur et `auto_raise` la fait passer devant après
    `raise_delay` millisecondes. `menu` installe le menu du fond à la place des
    icônes de bureau. `backdrop` est un motif de fond, ou OWN pour garder
    l'image de l'utilisateur. `font` est une famille de police installée, ou
    SYSTEM pour garder celle de l'utilisateur. `terminal` donne les couleurs de
    la palette à Ghostty et Ptyxis. Pour tous ceux-là, None garde le choix en place.

    Renvoie vrai si le Shell a tout pris en compte sans reconnexion.
    """
    if raise_delay is not None and not 0 <= raise_delay <= MAX_DELAY:
        raise ValueError(_("the delay must be between 0 and {max} ms").format(max=MAX_DELAY))
    if backdrop is not None and backdrop not in (*wallpaper.PATTERNS, OWN):
        raise ValueError(_("unknown backdrop: {name}").format(name=backdrop))
    if font not in (None, SYSTEM) and font not in installed_fonts():
        raise ValueError(_("font not installed: {name}").format(name=font))
    paths = _paths()
    source = find_palette(palette)
    now = current()
    if dark is None and not now["palette"]:
        dark = False
    if panel is None:
        panel = now["panel"]
    if terminal is None:
        terminal = now["terminal"]
    old_font = now["font"]
    if font is None:
        font = old_font
    ours = _shows_ours(paths)
    if backdrop is None:
        backdrop = now["backdrop"]
    if close_left is None:
        close_left = now["close_left"]
    if menu is None:
        menu = now["menu"]
    with tempfile.TemporaryDirectory() as tmp:
        out = build(source, Path(tmp) / "gnome-cde", "gradient" if backdrop == OWN else backdrop)
        _install_gtk4(out / "gtk-4.0/gtk.css", paths["gtk4"])
        _replace_dir(out / "themes" / THEME, paths["theme"])
        _replace_dir(out / "themes" / f"{THEME}-dark", paths["theme_dark"])
        _replace_dir(out / "icons" / THEME, paths["icons"])
        _replace_dir(out / "extension", paths["extension"])
        _replace_dir(out / "panel", paths["panel"])
        _replace_dir(out / "menu", paths["menu"])
        _replace_dir(out / "backgrounds", paths["backgrounds"])
    _install_program(paths)

    wanted = {} if dark is None else {
        (IFACE, "color-scheme"): "prefer-dark" if dark else "default"}
    wanted |= {
        (IFACE, "gtk-theme"): THEME + ("-dark" if (is_dark() if dark is None else dark) else ""),
        (IFACE, "icon-theme"): THEME,
        (IFACE, "cursor-theme"): THEME,
        (WINDOWS, "button-layout"):
            "close:minimize,maximize" if close_left else ":minimize,maximize,close",
    }
    if hover_focus is not None:
        wanted[WINDOWS, "focus-mode"] = "sloppy" if hover_focus else "click"
    if auto_raise is not None:
        wanted[WINDOWS, "auto-raise"] = str(auto_raise).lower()
    if raise_delay is not None:
        wanted[WINDOWS, "auto-raise-delay"] = str(raise_delay)
    state = _read_state(paths)
    if not ours:  # l'image affichée est celle de l'utilisateur : oublier l'ancienne
        state["settings"] = [s for s in state["settings"] if s[0] != BACKGROUND]
    if backdrop != OWN:
        wanted |= {
            (BACKGROUND, "picture-uri"): (paths["backgrounds"] / "light.svg").as_uri(),
            (BACKGROUND, "picture-uri-dark"): (paths["backgrounds"] / "dark.svg").as_uri(),
            (BACKGROUND, "picture-options"): "zoom",
        }
    elif ours:
        wanted |= {(s, k): v for s, k, v in state["settings"] if s == BACKGROUND}
    noted = _noted_font(state)
    if old_font == SYSTEM or font == SYSTEM:  # la note ne sert que tant que notre police est posée
        state["settings"] = [s for s in state["settings"] if s[:2] != [IFACE, "font-name"]]
    if font != SYSTEM:
        size = ast.literal_eval(_run("gsettings", "get", IFACE, "font-name")).rpartition(" ")[2]
        wanted[IFACE, "font-name"] = f"{font} {size if size.replace('.', '').isdigit() else 11}"
    elif old_font != SYSTEM and noted:
        _run("gsettings", "set", IFACE, "font-name", noted)
    # Ne noter que les réglages pas encore connus : les autres sont déjà les nôtres.
    known = {(s, k) for s, k, _ in state["settings"]}
    state["settings"] += [[s, k, _run("gsettings", "get", s, k)]
                          for s, k in wanted if (s, k) not in known]
    _set_optional(state, PANEL_UUID, panel)
    _set_optional(state, MENU_UUID, menu)
    notes = state.setdefault("ptyxis", {})
    if terminal:
        terminals.install(load(source), notes, first=not now["terminal"])
    elif now["terminal"]:
        terminals.remove(notes)
    state |= {"palette": palette if source.parent == ROOT / "palettes" else str(source.resolve()),
              "panel": panel, "close_left": close_left, "menu": menu, "backdrop": backdrop, "font": font,
              "terminal": terminal}
    paths["state"].parent.mkdir(parents=True, exist_ok=True)
    paths["state"].write_text(json.dumps(state, indent=2) + "\n")

    # À nom égal, le Shell garderait les pointeurs de l'ancienne palette.
    _run("gsettings", "set", IFACE, "cursor-theme", "Adwaita")
    for (schema, key), value in wanted.items():
        _run("gsettings", "set", schema, key, value)
    _list_toggle("enabled-extensions", UUID, True)
    return _reload_shell([UUID] + [PANEL_UUID] * panel + [MENU_UUID] * menu)


def remove():
    """Retire tout et remet les réglages notés par la première installation."""
    paths = _paths()
    _list_toggle("enabled-extensions", UUID, False)
    if paths["state"].exists():
        state = _read_state(paths)
        for uuid in REPLACES:
            _set_optional(state, uuid, False)
        if state.get("terminal"):
            terminals.remove(state["ptyxis"])
        # Police ou image changées depuis par l'utilisateur : ne pas y toucher.
        kept = {(IFACE, "font-name")} if _font(state) == SYSTEM else set()
        ours = paths["backgrounds"].as_uri()
        kept |= {(BACKGROUND, key) for key in ("picture-uri", "picture-uri-dark")
                 if ours not in _run("gsettings", "get", BACKGROUND, key)}
        if not _shows_ours(paths):
            kept.add((BACKGROUND, "picture-options"))
        for schema, key, value in state["settings"]:
            if (schema, key) in kept:
                continue
            _run("gsettings", "set", schema, key, value)
    gtk4 = paths["gtk4"]
    if gtk4.is_file() and gtk4.read_text().startswith(MARK):
        gtk4.unlink()
        backup = gtk4.with_name("gtk.css.avant-gnome-cde")
        if backup.is_symlink() or backup.exists():
            backup.rename(gtk4)
    for name in ("theme", "theme_dark", "icons", "extension", "panel", "menu", "backgrounds", "app"):
        shutil.rmtree(paths[name], ignore_errors=True)
    paths["launcher"].unlink(missing_ok=True)
    shutil.rmtree(paths["state"].parent, ignore_errors=True)
