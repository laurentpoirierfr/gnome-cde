# GNOME CDE

[English](README.md) · **Français**

Un thème GNOME moderne inspiré de CDE/Motif : barres de titre colorées qui
désignent la fenêtre active, relief réduit à un filet, fonds d'écran tramés, et
les palettes CDE d'origine, en clair comme en sombre.

![Apparence par défaut : Delphinium, clair](docs/delphinium-clair.png)
![Crimson, sombre](docs/crimson-sombre.png)
![Panneau frontal](docs/panneau.png)
![Gestionnaire de style](docs/style.png)
![Broica, clair](docs/broica-clair.png)

Couvre GNOME Shell, Ubuntu Dock, GTK 4/libadwaita, GTK 3, les pointeurs de souris
et les icônes : dossiers, disques, boutons de fenêtre et applications GNOME
courantes, redessinées d'après celles de CDE. Les autres restent celles de Yaru ;
le panneau et le menu les teintent aux couleurs de la palette.

![Icônes](docs/icones.png)
![Pointeurs](docs/pointeurs.png)

**Projet jeune** : développé pour GNOME 50 (Ubuntu 26.04, Wayland) et essayé
sur une seule machine. Les versions antérieures de GNOME, les écrans multiples et les
fenêtres côte à côte ne sont pas testés.

Python 3 suffit à la ligne de commande. Le gestionnaire de style demande aussi
PyGObject, GTK 4 et libadwaita (`python3-gi`, `gir1.2-gtk-4.0` et
`gir1.2-adw-1` sous Ubuntu).

## Utilisation

```bash
git clone https://github.com/laurentpoirierfr/gnome-cde.git
cd gnome-cde

./gnome-cde style              # gestionnaire de style, ensuite aussi dans le menu
./gnome-cde list               # palettes fournies
./gnome-cde install            # apparence par défaut : Delphinium, clair, avec le panneau
./gnome-cde install Crimson --dark    # une autre palette, ou le chemin d'un fichier .dp
./gnome-cde install --no-panel        # garder Ubuntu Dock
./gnome-cde uninstall          # restaure les réglages d'avant l'installation
```

La première installation demande de fermer puis rouvrir la session. Ensuite, le
Shell change de palette à chaud ; seules les applications ouvertes sont à
relancer. Un `~/.config/gtk-4.0/gtk.css` existant est mis de côté puis remis en place à la désinstallation.

### Fenêtres

Cadre coloré avec encoches aux coins et boutons en relief, à droite : réduire,
agrandir, fermer. Un clic droit sur la barre de titre ouvre le menu de la fenêtre.
« Bouton fermer à gauche » dans le gestionnaire de style, ou `install --close-left`,
donne à fermer la place et la barre en relief du menu de fenêtre de CDE ; **un simple
clic dessus ferme la fenêtre**.

### Fond

Cinq motifs aux couleurs de la palette, redessinés d'après ceux de CDE : `paver`
(par défaut), `gradient`, `lattice`, `weave` et `drops`. Ils se choisissent dans le
gestionnaire de style ou par `install --backdrop weave`. « Mon image »
(`--backdrop own`) garde ton propre fond, et une image choisie ensuite dans les
paramètres de GNOME est respectée.

![Fonds](docs/fonds.png)

### Menu de l'espace de travail (optionnel)

Un clic droit sur le fond, comme sous CDE, donne les applications par catégorie,
l'exécution d'une commande, le gestionnaire de style, les réglages et la session.
Il s'active dans le gestionnaire de style ou par `install --menu`.

C'est normalement l'extension des icônes de bureau qui reçoit ces clics ; elle est
donc arrêtée tant que le menu est actif : **les icônes ne s'affichent plus sur le
bureau**, mais les fichiers restent dans le dossier Bureau. Désactiver le menu les
ramène.

![Menu de l'espace de travail](docs/menu.png)

### Police

Ta police est conservée par défaut. Le gestionnaire de style peut passer à IBM Plex
Sans, Inter ou Nimbus Sans si elles sont installées (sous Ubuntu : `fonts-ibm-plex`,
`fonts-inter`, `fonts-urw-base35`), et `install --font "IBM Plex Sans"` accepte toute
police installée. `--font system` ramène la tienne.

### Terminal (optionnel)

« Couleurs du terminal » dans le gestionnaire de style, ou `install --terminal`, donne
à Ghostty et Ptyxis seize couleurs accordées à la palette, sur un fond sombre même
quand le bureau est en clair. Les couleurs que tu règles toi-même dans la configuration
de Ghostty restent prioritaires. Pour Ghostty, le thème ajoute deux lignes à la fin de
ce fichier ; `--no-terminal` ou `uninstall` les retire, et rend aux profils Ptyxis leur
palette d'avant.

![Ghostty](docs/terminal.png)

### Souris

Les pointeurs prennent les couleurs de la palette, sablier compris. Comme sous
CDE, le survol peut activer les fenêtres, et au besoin les faire passer devant :
groupe « Souris » du gestionnaire de style, ou `install --hover-focus
--auto-raise`. Les deux sont désactivés par défaut. `--raise-delay 800` règle
l'attente avant de passer devant, en millisecondes.

### Panneau frontal

Il prend la place d'Ubuntu Dock, que `uninstall` ou `install --no-panel`
rétablit. De gauche à droite : horloge (ouvre le calendrier), applications épinglées
et ouvertes (un tiroir « étoile » reçoit celles qui ne tiennent pas), verrouillage, espaces de travail,
déconnexion, puis un tiroir par catégorie d'applications. Clic droit sur un
lanceur : menu de l'application ; clic du milieu : nouvelle fenêtre. Fais glisser un
lanceur pour réordonner les applications épinglées, ou pour en épingler une ouverte.
Clic droit sur un espace de travail pour le nommer ; un nom vide ramène son numéro. Les
noms vont dans le réglage `workspace-names` de GNOME, selon la position de l'espace. Dans la vue
d'ensemble, il laisse la place au dock de GNOME.

### Limites

Les applications Snap et Flatpak ne lisent pas toutes ces fichiers, et
GTK 3 ne suit pas le passage clair/sombre à chaud (relancer `install`).

Le [journal des changements](CHANGELOG.md) (en anglais) détaille chaque version.

## Développement

| Fichier | Rôle |
| --- | --- |
| `palettes/*.dp` | huit couleurs par palette, format CDE |
| `gnome_cde/palette.py` | dérive toutes les couleurs (OKLCH, contraste 4,5:1) |
| `gnome_cde/installer.py` | pose et retrait du thème |
| `gnome_cde/style.py` | fenêtre du gestionnaire de style |
| `templates/*.css` | styles du Shell, de GTK 4 et de GTK 3 |
| `gnome_cde/wallpaper.py` | fonds d'écran SVG |
| `gnome_cde/icons.py` | icônes SVG |
| `menu/` | extension du menu de l'espace de travail |
| `gnome_cde/cursors.py` | pointeurs de souris, dessinés et rastérisés |
| `extension/` | extension qui charge le style du Shell |
| `panel/` | extension du panneau frontal |
| `po/*.po` | traductions (gettext) |

```bash
python3 -m unittest discover -s tests    # contraste de chaque palette, génération
tests/cycle.sh                           # installation puis désinstallation, HOME jetable
tools/preview.sh Crimson dark            # captures dans shots/, Shell isolé sans écran
CDE_PANEL=1 tools/preview.sh             # idem avec le panneau frontal
CDE_SCENE=style tools/preview.sh         # changement de palette à chaud
```

### Traductions

L'interface suit la langue du système ; l'anglais et le français sont fournis.
Pour ajouter une langue, copie `po/fr.po` en `po/<code>.po` et traduis les lignes
`msgstr`. Aucun outil gettext n'est requis, et les tests vérifient qu'il ne
manque rien.

## Origine et licence

GPL-3.0-or-later. Inspiré de [netrunner01/cde](https://github.com/netrunner01/cde)
(Arthur Clark, d'après Jos van Riswick), d'où viennent les fichiers de
`palettes/`. Le reste du code est nouveau.
