# GNOME CDE

Un thème GNOME moderne inspiré de CDE/Motif : barres de titre colorées qui
désignent la fenêtre active, relief réduit à un filet, fonds d'écran tramés, et
les palettes CDE d'origine, en clair comme en sombre.

![Crimson, sombre](docs/crimson-sombre.png)
![Panneau frontal](docs/panneau.png)
![Broica, clair](docs/broica-clair.png)

Testé sous GNOME 50 (Ubuntu 26.04, Wayland). Couvre GNOME Shell, Ubuntu Dock,
GTK 4/libadwaita, GTK 3, et les icônes de dossiers, de disques et de boutons de fenêtre (les autres
restent celles de Yaru). Python 3 suffit, sans dépendance.

## Utilisation

```bash
./gnome-cde list               # palettes fournies
./gnome-cde install Crimson    # ou le chemin d'un fichier .dp
./gnome-cde install Crimson --panel   # avec le panneau frontal
./gnome-cde uninstall          # restaure les réglages d'avant l'installation
```

Ferme puis rouvre la session après l'installation. Un `~/.config/gtk-4.0/gtk.css`
existant est mis de côté puis remis en place à la désinstallation.

### Panneau frontal (optionnel)

Il prend la place d'Ubuntu Dock, que `uninstall` ou un `install` sans `--panel`
rétablit. De gauche à droite : horloge (ouvre le calendrier), six premiers
favoris et applications ouvertes, verrouillage, espaces de travail,
déconnexion, puis un tiroir par catégorie d'applications. Clic droit sur un
lanceur : menu de l'application ; clic du milieu : nouvelle fenêtre. Dans la vue
d'ensemble, il laisse la place au dock de GNOME.

Limites : les applications Snap et Flatpak ne lisent pas toutes ces fichiers, et
GTK 3 ne suit pas le passage clair/sombre à chaud (relancer `install`).

## Développement

| Fichier | Rôle |
| --- | --- |
| `palettes/*.dp` | huit couleurs par palette, format CDE |
| `gnome_cde/palette.py` | dérive toutes les couleurs (OKLCH, contraste 4,5:1) |
| `templates/*.css` | styles du Shell, de GTK 4 et de GTK 3 |
| `gnome_cde/wallpaper.py` | fonds d'écran SVG |
| `gnome_cde/icons.py` | icônes SVG |
| `extension/` | extension qui charge le style du Shell |
| `panel/` | extension du panneau frontal |

```bash
python3 -m unittest discover -s tests    # contraste de chaque palette, génération
tests/cycle.sh                           # installation puis désinstallation, HOME jetable
tools/preview.sh Crimson dark            # captures dans shots/, Shell isolé sans écran
CDE_PANEL=1 tools/preview.sh             # idem avec le panneau frontal
```

## Origine et licence

GPL-3.0-or-later. Inspiré de [netrunner01/cde](https://github.com/netrunner01/cde)
(Arthur Clark, d'après Jos van Riswick), d'où viennent les fichiers de
`palettes/`. Le reste du code est nouveau.
