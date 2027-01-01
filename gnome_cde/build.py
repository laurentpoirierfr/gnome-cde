"""Génère le thème complet dans un dossier à partir d'une palette."""

import json
import re
import shutil
from pathlib import Path

from . import cursors, i18n, icons, palette, wallpaper
from .i18n import _

ROOT = Path(__file__).resolve().parent.parent
UUID = "gnome-cde@theme"
PANEL_UUID = "gnome-cde-panel@theme"
MENU_UUID = "gnome-cde-menu@theme"
THEME = "gnome-cde"
_VAR = re.compile(r"\{\{(\w+)\}\}")


def palettes():
    return {p.stem: p for p in sorted((ROOT / "palettes").glob("*.dp"))}


def find_palette(name):
    """Nom d'une palette fournie, ou chemin vers un fichier .dp."""
    known = palettes()
    if name in known:
        return known[name]
    if Path(name).is_file():
        return Path(name)
    raise ValueError(_("unknown palette: {name} (available: {known})").format(name=name, known=", ".join(known)))


def fill(template, values):
    """Remplace {{nom}} ; un nom inconnu lève KeyError plutôt qu'un CSS cassé."""
    return _VAR.sub(lambda m: values[m[1]], template)


def outrank(css):
    """Ajoute le poids d'un identifiant à chaque sélecteur.

    Nos règles GTK 3 vivent dans la même feuille qu'Adwaita, dont les
    sélecteurs, très précis, l'emporteraient sinon.
    """
    def boost(match):
        selectors = (s.strip() for s in match[1].split(","))
        return ", ".join(re.sub(r"^[^\s:>]+", r"\g<0>:not(#_)", s) for s in selectors) + " {"
    return re.sub(r"^([^@\s{}/][^{}]*?)\s*\{", boost, css, flags=re.M)


def gtk4_preview(colors, dark):
    """CSS GTK 4 d'un seul mode, pour l'aperçu du gestionnaire de style."""
    return "\n".join((
        fill((ROOT / "templates/gtk4-vars.css").read_text(), palette.derive(colors, dark)),
        (ROOT / "templates/gtk4.css").read_text()))


def build(palette_path, out, backdrop="gradient"):
    out = Path(out)
    shutil.rmtree(out, ignore_errors=True)
    colors = palette.load(palette_path)
    light, dark = palette.derive(colors, False), palette.derive(colors, True)
    template = {n: (ROOT / "templates" / f"{n}.css").read_text()
                for n in ("gtk4-vars", "gtk4", "gtk3", "shell", "panel", "menu")}

    files = {
        "gtk-4.0/gtk.css": "\n".join((
            fill(template["gtk4-vars"], light),
            "@media (prefers-color-scheme: dark) {",
            fill(template["gtk4-vars"], dark),
            "}",
            template["gtk4"],
        )),
        f"themes/{THEME}/index.theme":
            f"[Desktop Entry]\nType=X-GNOME-Metatheme\nName={THEME}\n"
            f"[X-GNOME-Metatheme]\nGtkTheme={THEME}\n",
        "backgrounds/light.svg": wallpaper.render(light, backdrop),
        "backgrounds/dark.svg": wallpaper.render(dark, backdrop),
    }
    # GTK 3 : une application peut réclamer gtk-dark.css ; le thème « -dark »
    # sert au mode sombre du bureau, que GTK 3 ne suit pas de lui-même.
    base = '@import url("resource:///org/gtk/libgtk/theme/Adwaita/gtk-contained{}.css");\n'
    light_css = base.format("") + fill(outrank(template["gtk3"]), light)
    dark_css = base.format("-dark") + fill(outrank(template["gtk3"]), dark)
    files[f"themes/{THEME}/gtk-3.0/gtk.css"] = light_css
    files[f"themes/{THEME}/gtk-3.0/gtk-dark.css"] = dark_css
    files[f"themes/{THEME}-dark/gtk-3.0/gtk.css"] = dark_css
    files[f"themes/{THEME}-dark/index.theme"] = (
        files[f"themes/{THEME}/index.theme"].replace(THEME, f"{THEME}-dark"))
    for variant, values in (("light", light), ("dark", dark)):
        files[f"extension/stylesheet-{variant}.css"] = fill(template["shell"], values)
        files[f"panel/stylesheet-{variant}.css"] = fill(template["panel"], values)
        files[f"menu/stylesheet-{variant}.css"] = fill(template["menu"], values)

    files[f"icons/{THEME}/index.theme"] = icons.INDEX.format(name=THEME)
    for name, svg in icons.render(light).items():
        files[f"icons/{THEME}/{name}"] = svg

    for name, text in files.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    pointers = out / "icons" / THEME / "cursors"
    pointers.mkdir()
    for name, data in cursors.render(light).items():
        (pointers / name).write_bytes(data)
        for alias in cursors.ALIASES.get(name, "").split():
            (pointers / alias).symlink_to(name)
    for name in ("extension", "panel", "menu"):
        shutil.copytree(ROOT / name, out / name, dirs_exist_ok=True)
    shutil.copy2(ROOT / "panel/drawers.js", out / "menu")
    ours = sorted(name for _draw, names in icons.APPS for name in names.split())
    for name in ("panel", "menu"):
        (out / name / "icons.js").write_text(f"export const OURS = new Set({json.dumps(ours)});\n")
    for language, entries in i18n.catalogs().items():
        for name in ("panel", "menu"):
            target = out / name / "locale" / language / "LC_MESSAGES" / f"{i18n.DOMAIN}.mo"
            target.parent.mkdir(parents=True)
            target.write_bytes(i18n.compile_mo(entries))
    return out
