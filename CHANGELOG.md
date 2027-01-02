# Changelog

## Unreleased

- Named workspaces: right-click a workspace button in the front panel to name it.
- The overview is dark again in light mode: application names were white on a light
  background.
- Text fields in the Shell take the palette's colours instead of Ubuntu's orange.
- Drag launchers in the front panel to reorder pinned applications, or to pin a running
  one.
- New "Terminal Colors" setting, and `install --terminal`: palette colours on a dark
  background in Ghostty and Ptyxis. Open Ghostty windows change along with the desktop.
- Window frames no longer cover the application's own background: Ptyxis palettes show
  again, and so does the file list background in Files.

## 0.1.5

- Window buttons redrawn after CDE: bevelled slabs carrying a small raised square
  (minimize) or a large one (maximize). Maximize stays pressed while the window is
  maximized.
- The close button no longer turns red, and first installs put it on the right. On the
  left, as an option, it carries the raised bar of CDE's window menu button.
- New default look for first installs: Delphinium in light mode, pavers and front
  panel. Existing installations keep their choices.
- `install` without a palette keeps the installed one, and the front panel is now
  remembered like every other choice: use `--no-panel` to remove it. New `--dark` and
  `--no-dark` options.
- Uninstalling no longer replaces a wallpaper you chose after installing the theme.

## 0.1.4

- The front panel shows every pinned application, in order, as long as they fit on
  the screen. It used to stop at six.
- New "Font" setting in the style manager, and `install --font`: IBM Plex Sans, Inter
  or Nimbus Sans when installed. Your own font stays the default.
- Slightly smaller, more compact menus.

## 0.1.3

- Text buttons, and every button in title bars, are now as tall as the window
  buttons.
- Slimmer title bars.
- In the front panel and workspace menu, icons the theme does not redraw are tinted
  with the palette.

## 0.1.2

- Smaller text buttons in GTK 3 and GTK 4 applications. Icon-only buttons keep their
  size.

## 0.1.1

First version tried on a real session (Ubuntu 26.04, GNOME 50, Wayland).

- Style manager and `--raise-delay`: set the delay before a hovered window is raised.
- Four new backgrounds redrawn from the CDE backdrops, and an option to keep your
  own picture. A picture set in GNOME Settings is no longer replaced.
- Smaller window titles.
- New icons for Rhythmbox and, in the front panel and workspace menu, the Ubuntu
  App Center.

## 0.1.0

First release. Built for GNOME 50 (Ubuntu 26.04, Wayland) and tested so far only
in an isolated Shell, not yet in everyday use. GNOME 48 and 49 are untested.

- **Theme**: GNOME Shell, Ubuntu Dock, GTK 4/libadwaita and GTK 3, in light and
  dark, derived from eight original CDE palettes or any `.dp` file, with text
  contrast of at least 4.5:1.
- **Windows**: coloured Motif-style frame with notched corners, close button on
  the left (optional).
- **Icons, pointers and wallpapers** generated in the palette's colours,
  including modern redraws of the CDE application icons and an animated hourglass.
- **Style manager**: a window to pick a palette and every option below.
- **Front panel** (optional): launchers, workspaces and application drawers, in
  place of Ubuntu Dock.
- **Workspace menu** (optional): right-click the background for applications.
  Desktop icons are hidden while it is enabled.
- **Mouse** (optional): activate, and raise, the window under the pointer.
- **Clean removal**: `uninstall` restores the previous settings.
- English and French.

Known limitations: some Snap and Flatpak applications ignore the theme, and GTK 3
applications need a new `install` after switching between light and dark.
Multi-monitor setups and tiled windows are untested.
