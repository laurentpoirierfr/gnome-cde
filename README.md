# GNOME CDE

**English** · [Français](README.fr.md)

A modern GNOME theme inspired by CDE/Motif: coloured title bars that show which
window is active, bevels reduced to a hairline, dithered wallpapers, and the
original CDE palettes, in both light and dark.

![Default look: Delphinium, light](docs/delphinium-clair.png)
![Crimson, dark](docs/crimson-sombre.png)
![Front panel](docs/panneau.png)
![Style manager](docs/style.png)
![Broica, light](docs/broica-clair.png)

It covers GNOME Shell, Ubuntu Dock, GTK 4/libadwaita, GTK 3, mouse pointers and
icons: folders, drives, window buttons and the common GNOME applications, redrawn
from their CDE counterparts. All other icons come from Yaru;
the front panel and workspace menu tint them with the palette.

![Icons](docs/icones.png)
![Pointers](docs/pointeurs.png)

**Early days:** built for GNOME 50 (Ubuntu 26.04, Wayland) and tried on one
machine so far. Earlier GNOME versions, multi-monitor setups and tiled windows are
untested.

The command line only needs Python 3. The style manager also needs PyGObject,
GTK 4 and libadwaita (`python3-gi`, `gir1.2-gtk-4.0` and `gir1.2-adw-1` on
Ubuntu).

## Usage

```bash
git clone https://github.com/laurentpoirierfr/gnome-cde.git
cd gnome-cde

./gnome-cde style              # style manager, also in the app menu once installed
./gnome-cde list               # bundled palettes
./gnome-cde install            # default look: Delphinium, light, with the front panel
./gnome-cde install Crimson --dark    # another palette, or the path to a .dp file
./gnome-cde install --no-panel        # keep Ubuntu Dock
./gnome-cde uninstall          # restore the settings you had before installing
```

Log out and back in after the first install. From then on the Shell switches
palettes live, and only running applications need a restart. An existing
`~/.config/gtk-4.0/gtk.css` is set aside, then put back when you uninstall.

### Windows

Coloured frame with notched corners and bevelled buttons, on the right: minimize,
maximize, close. Right-click the title bar for the window menu. "Close Button on the
Left" in the style manager, or `install --close-left`, gives close the place and the
raised bar of CDE's window menu button; **a single click on it closes the window**.

### Background

Five patterns in the palette's colours, redrawn from the CDE backdrops: `paver`
(default), `gradient`, `lattice`, `weave` and `drops`. Pick one in the style manager or
with `install --backdrop weave`. "My Picture" (`--backdrop own`) keeps your own
wallpaper, and a picture you set later in GNOME Settings is left alone.

![Backgrounds](docs/fonds.png)

### Workspace menu (optional)

Right-click the background, as in CDE, to get your applications by category, the
run dialog, the style manager, settings and session actions. Enable it in the
style manager or with `install --menu`.

The desktop icons extension normally receives those clicks, so it is turned off
while the menu is enabled: **icons no longer show on the desktop**, though the
files stay in your Desktop folder. Disabling the menu brings them back.

![Workspace menu](docs/menu.png)

### Font

Your own font is kept by default. The style manager can switch to IBM Plex Sans,
Inter or Nimbus Sans if they are installed (on Ubuntu: `fonts-ibm-plex`,
`fonts-inter`, `fonts-urw-base35`), and `install --font "IBM Plex Sans"` accepts any
installed font. `--font system` brings yours back.

### Terminal (optional)

"Terminal Colors" in the style manager, or `install --terminal`, gives Ghostty and
Ptyxis sixteen colours matched to the palette, on a dark background even when the
desktop is light. Colours you set yourself in Ghostty's configuration still win. For
Ghostty, the theme adds two lines at the end of that file; `--no-terminal` or
`uninstall` removes them and gives Ptyxis profiles their previous palette back.

![Ghostty](docs/terminal.png)

### Mouse

Pointers take the palette's colours, hourglass included. As in CDE, windows can be
activated by moving the pointer over them, and optionally raised: see "Mouse" in
the style manager, or `install --hover-focus --auto-raise`. Both are off by default.
`--raise-delay 800` sets how long to wait before raising, in milliseconds.

### Front panel

It replaces Ubuntu Dock, which comes back with `uninstall` or with
`install --no-panel`. From left to right: clock (opens the calendar), your pinned
and running applications (those that do not fit go to a star drawer), lock, workspaces, log out, then one drawer
per application category. Right-click a launcher for the application menu,
middle-click for a new window. Drag a launcher to reorder your pinned applications, or
to pin a running one. Right-click a workspace button to name it; an empty name brings its
number back. Names live in GNOME's own `workspace-names` setting, by position. In the overview, it makes way for GNOME's own
dock.

### Limitations

Some Snap and Flatpak applications do not read these files. GTK 3 does not follow
light/dark changes live: run `install` again.

See the [changelog](CHANGELOG.md) for what each version brings.

## Development

| File | Role |
| --- | --- |
| `palettes/*.dp` | eight colours per palette, CDE format |
| `gnome_cde/palette.py` | derives every colour (OKLCH, 4.5:1 contrast) |
| `gnome_cde/installer.py` | installs and removes the theme |
| `gnome_cde/style.py` | style manager window |
| `templates/*.css` | Shell, GTK 4 and GTK 3 styles |
| `gnome_cde/wallpaper.py` | SVG wallpapers |
| `gnome_cde/icons.py` | SVG icons |
| `menu/` | workspace menu extension |
| `gnome_cde/cursors.py` | mouse pointers, drawn and rasterised |
| `extension/` | extension that loads the Shell style |
| `panel/` | front panel extension |
| `po/*.po` | translations (gettext) |

```bash
python3 -m unittest discover -s tests    # contrast of every palette, generation
tests/cycle.sh                           # install then uninstall, throwaway HOME
tools/preview.sh Crimson dark            # screenshots in shots/, isolated headless Shell
CDE_PANEL=1 tools/preview.sh             # same, with the front panel
CDE_SCENE=style tools/preview.sh         # live palette switch
```

### Translations

The interface follows the system language; English and French are included. To
add a language, copy `po/fr.po` to `po/<code>.po` and translate the `msgstr`
lines. No gettext tools are needed, and the tests check that nothing is missing.

## Origin and licence

GPL-3.0-or-later. Inspired by [netrunner01/cde](https://github.com/netrunner01/cde)
(Arthur Clark, after Jos van Riswick), which the files in `palettes/` come from.
The rest of the code is new.
