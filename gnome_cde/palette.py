"""Lecture des palettes CDE (.dp) et dérivation des couleurs du thème.

Une palette CDE tient en huit couleurs, chacune ayant un rôle. On en garde la
teinte, et on recalcule clarté et saturation pour un rendu actuel, en clair
comme en sombre.
"""

import re
from pathlib import Path

from .color import Color, contrast, readable, text_on
from .i18n import _

_LINE = re.compile(r"#([0-9a-fA-F]+)$")


def load(path):
    """Renvoie les huit couleurs d'un fichier .dp (#RRGGBB ou #RRRRGGGGBBBB)."""
    colors = []
    for line in Path(path).read_text().split():
        match = _LINE.match(line)
        if not match or len(match[1]) not in (6, 12):
            raise ValueError(_("{path}: invalid line {line!r}").format(path=path, line=line))
        digits, width = match[1], len(match[1]) // 3
        colors.append(
            Color.from_hex("#" + "".join(digits[i * width:i * width + 2] for i in range(3)))
        )
    if len(colors) != 8:
        raise ValueError(_("{path}: expected 8 colors, found {count}").format(path=path, count=len(colors)))
    return colors


def derive(colors, dark):
    """Table nom -> couleur hexadécimale, pour une variante."""
    active, inactive, ws1, _, ws2, backdrop, ws4, front = colors

    def surface(l, c=0.018):
        return front.with_(l=l, max_c=c)

    if dark:
        t = {
            "window": surface(0.255), "view": surface(0.215), "sidebar": surface(0.235),
            "card": surface(0.300), "popover": surface(0.310), "raised": surface(0.365),
            "raised_hover": surface(0.410), "border": surface(0.175),
            "panel": surface(0.290, 0.030), "panel_edge": surface(0.420, 0.030),
            "title": active.with_(l=0.465, max_c=0.085),
            "title_backdrop": inactive.with_(l=0.315, max_c=0.020),
            "accent": active.with_(l=0.755, max_c=0.120),
        }
    else:
        t = {
            "window": surface(0.915), "view": surface(0.975, 0.006), "sidebar": surface(0.885),
            "card": surface(0.955, 0.010), "popover": surface(0.950, 0.010), "raised": surface(0.860),
            "raised_hover": surface(0.830), "border": surface(0.700, 0.030),
            "panel": surface(0.800, 0.040), "panel_edge": surface(0.930, 0.020),
            "title": active.with_(l=0.775, max_c=0.110),
            "title_backdrop": inactive.with_(l=0.855, max_c=0.020),
            "accent": active.with_(l=0.540, max_c=0.120),
        }

    t["fg"] = text_on(t["window"])
    t["dim"] = readable(t["fg"].with_(l=0.72 if dark else 0.45),
                        [t["window"], t["popover"], t["card"]])
    t["panel_fg"] = text_on(t["panel"])
    t["title_fg"] = text_on(t["title"])
    t["title_backdrop_fg"] = readable(
        t["title_backdrop"].with_(l=0.72 if dark else 0.42), [t["title_backdrop"]])
    # Le fond d'accent doit porter du texte ; l'accent nu doit se lire sur les surfaces.
    t["accent_fg"] = text_on(t["accent"])
    t["accent"] = _hold_text(t["accent"], t["accent_fg"])
    t["accent_text"] = readable(t["accent"], [t["popover"], t["window"], t["sidebar"]])

    # Panneau frontal : creux, survol, témoin d'activité, touches d'espaces.
    t["panel_well"] = surface(t["panel"].l - 0.06, 0.035)
    t["panel_hover"] = surface(t["panel"].l + 0.08, 0.035)
    t["panel_mark"] = readable(t["accent"], [t["panel"], t["panel_hover"]], 3)
    for name, color in (("ws1", ws1), ("ws2", ws2), ("ws3", backdrop), ("ws4", ws4)):
        color = color.with_(l=0.70 if dark else 0.50, max_c=0.10)
        t[f"{name}_fg"] = text_on(color)
        t[name] = _hold_text(color, t[f"{name}_fg"])

    # Vue d'ensemble : toujours sombre, car le Shell y écrit en blanc dans les deux modes.
    t["overview"] = front.with_(l=0.20, max_c=0.045)
    t["overview_fg"] = text_on(t["overview"])
    t["overview_card"] = front.with_(l=0.285, max_c=0.035)

    t["frame_edge"] = t["title"].with_(l=t["title"].l * 0.5)

    # Icônes : mêmes teintes dans les deux modes, lisibles sur clair et sombre.
    t["icon_light"] = active.with_(l=0.82, max_c=0.100)
    t["icon"] = active.with_(l=0.72, max_c=0.120)
    t["icon_dark"] = active.with_(l=0.58, max_c=0.115)
    t["icon_deep"] = active.with_(l=0.48, max_c=0.105)
    t["icon_ink"] = active.with_(l=0.42, max_c=0.095)
    t["icon_metal_light"] = front.with_(l=0.85, max_c=0.025)
    t["icon_metal"] = front.with_(l=0.72, max_c=0.035)
    t["icon_metal_ink"] = front.with_(l=0.45, max_c=0.035)

    t["icon_alt"] = backdrop.with_(l=0.66, max_c=0.095)
    t["icon_alt_light"] = backdrop.with_(l=0.78, max_c=0.085)
    t["icon_screen"] = backdrop.with_(l=0.30, max_c=0.045)
    t["icon_paper"] = front.with_(l=0.975, max_c=0.006)
    t["icon_paper_dark"] = front.with_(l=0.89, max_c=0.014)
    t["cursor_ink"] = active.with_(l=0.27, max_c=0.060)
    t["cursor_paper"] = front.with_(l=0.985, max_c=0.004)
    t["cursor_accent"] = active.with_(l=0.62, max_c=0.130)

    t["wall_a"] = backdrop.with_(l=0.30 if dark else 0.72, max_c=0.055)
    t["wall_b"] = front.with_(l=0.20 if dark else 0.84, max_c=0.045)
    t["wall_line"] = backdrop.with_(l=0.15 if dark else 0.58, max_c=0.055)
    t["wall_glint"] = backdrop.with_(l=0.40 if dark else 0.90, max_c=0.045)

    out = {name: color.hex() for name, color in t.items()}
    # Biseau Motif ramené à un filet : lumière en haut, ombre en bas.
    out["light"] = "rgba(255,255,255,0.10)" if dark else "rgba(255,255,255,0.65)"
    out["shade"] = "rgba(0,0,0,0.35)" if dark else "rgba(0,0,0,0.18)"
    # Boutons de fenêtre : un vrai biseau Motif, sur quatre côtés.
    out["relief_light"] = "rgba(255,255,255,0.42)" if dark else "rgba(255,255,255,0.90)"
    out["relief_shade"] = "rgba(0,0,0,0.60)" if dark else "rgba(0,0,0,0.50)"
    return out


def _hold_text(background, ink, ratio=4.5):
    step = 0.01 if ink.l < background.l else -0.01
    while 0.05 < background.l < 0.95 and contrast(background, ink) < ratio:
        background = background.with_(l=background.l + step)
    return background
