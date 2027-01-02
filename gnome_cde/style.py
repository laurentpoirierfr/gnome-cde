"""Gestionnaire de style : choisir une palette, le mode et le panneau."""

import threading
from pathlib import Path

import gi

gi.require_version("Adw", "1")
gi.require_version("Gtk", "4.0")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Pango", "1.0")
from gi.repository import Adw, Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango  # noqa: E402

from . import installer, palette, terminal, wallpaper  # noqa: E402
from .i18n import _  # noqa: E402
from .build import gtk4_preview, palettes  # noqa: E402

# Au-dessus du gtk.css de l'utilisateur, qui porte la palette déjà installée.
PREVIEW_PRIORITY = Gtk.STYLE_PROVIDER_PRIORITY_USER + 1


def thumbnail(c):
    """Miniature SVG d'un bureau : deux fenêtres et le panneau frontal."""
    def window(x, y, title, accent):
        return (
            f'<rect x="{x}" y="{y}" width="84" height="56" rx="5" fill="{c["window"]}" stroke="{c["border"]}"/>'
            f'<path d="M{x} {y + 14}v-9a5 5 0 0 1 5-5h74a5 5 0 0 1 5 5v9z" fill="{title}"/>'
            f'<rect x="{x + 8}" y="{y + 22}" width="44" height="4" rx="2" fill="{c["fg"]}"/>'
            f'<rect x="{x + 8}" y="{y + 30}" width="58" height="4" rx="2" fill="{c["dim"]}"/>'
            f'<rect x="{x + 8}" y="{y + 40}" width="26" height="10" rx="3" fill="{accent}"/>')
    keys = "".join(f'<rect x="{78 + i * 12}" y="107" width="10" height="7" rx="1.500" fill="{c[f"ws{i + 1}"]}"/>'
                   for i in range(4))
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="120" viewBox="0 0 200 120">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{c["wall_b"]}"/>'
        f'<stop offset="1" stop-color="{c["wall_a"]}"/></linearGradient></defs>'
        '<rect width="200" height="120" fill="url(#g)"/>'
        + window(18, 14, c["title_backdrop"], c["raised"]) + window(92, 32, c["title"], c["accent"]) +
        f'<path d="M36 120v-13a5 5 0 0 1 5-5h118a5 5 0 0 1 5 5v13z" fill="{c["panel"]}"/>{keys}</svg>')


def texture(svg, scale=2):
    stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(svg.encode()))
    return _texture(GdkPixbuf.Pixbuf.new_from_stream_at_scale(stream, 200 * scale, 120 * scale, True, None))


def _texture(pixbuf):
    return Gdk.MemoryTexture.new(
        pixbuf.get_width(), pixbuf.get_height(),
        Gdk.MemoryFormat.R8G8B8A8 if pixbuf.get_has_alpha() else Gdk.MemoryFormat.R8G8B8,
        pixbuf.read_pixel_bytes(), pixbuf.get_rowstride())


class StyleWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_("Style Manager"),
                         default_width=760, default_height=800)
        self._pictures = {}  # nom ou chemin de palette -> (couleurs, image)
        self._provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(self.get_display(), self._provider, PREVIEW_PRIORITY)

        self._font_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(self.get_display(), self._font_provider, PREVIEW_PRIORITY)

        installed = installer.current()
        self._selected = installed["palette"] or installer.PALETTE

        self._flow = Gtk.FlowBox(homogeneous=True, min_children_per_line=3, max_children_per_line=3,
                                 row_spacing=6, column_spacing=6, valign=Gtk.Align.START,
                                 selection_mode=Gtk.SelectionMode.SINGLE)
        for name, path in palettes().items():
            self._add_palette(name, name, path)
        if self._selected not in self._pictures:
            if Path(self._selected).is_file():
                self._add_palette(self._selected, Path(self._selected).stem, self._selected)
            else:
                self._selected = installer.PALETTE

        self._backdrops = Gtk.FlowBox(homogeneous=True, min_children_per_line=3, max_children_per_line=3,
                                      row_spacing=6, column_spacing=6, valign=Gtk.Align.START,
                                      selection_mode=Gtk.SelectionMode.SINGLE)
        self._backdrop_pictures = {
            key: self._add_choice(self._backdrops, key, label) for key, label in (
                ("gradient", _("Dither")), ("paver", _("Pavers")), ("lattice", _("Lattice")),
                ("weave", _("Basketwork")), ("drops", _("Water Drops")), (installer.OWN, _("My Picture")))}
        self._show_own_picture()

        self._mode = Adw.ToggleGroup(valign=Gtk.Align.CENTER)
        for name, label in (("light", _("Light")), ("dark", _("Dark"))):
            self._mode.add(Adw.Toggle(name=name, label=label))
        self._mode.set_active_name("dark" if installed["palette"] and installer.is_dark() else "light")
        self._panel = Adw.SwitchRow(title=_("Front Panel"), active=installed["panel"],
                                    subtitle=_("Launchers, workspaces and drawers, in place of Ubuntu Dock"))
        self._menu = Adw.SwitchRow(title=_("Workspace Menu"), active=installed["menu"],
                                   subtitle=_("Right-click the background for applications; hides desktop icons"))
        self._close_left = Adw.SwitchRow(title=_("Close Button on the Left"), active=installed["close_left"],
                                         subtitle=_("A raised bar, like CDE's menu button, but a click closes the window"))
        present = installer.installed_fonts()
        self._fonts = [installer.SYSTEM] + [f for f in installer.FONTS if f in present]
        if installed["font"] not in self._fonts and installed["font"] in present:
            self._fonts.append(installed["font"])  # posée en ligne de commande
        self._font = Adw.ComboRow(title=_("Font"), subtitle=_("Interface text; keeps your font size"),
                                  model=Gtk.StringList.new([_("System Font"), *self._fonts[1:]]))
        if installer.FONTS[0] not in present:
            self._font.set_subtitle(_("For IBM Plex Sans, install the fonts-ibm-plex package"))
        if installed["font"] in self._fonts:
            self._font.set_selected(self._fonts.index(installed["font"]))
        terminals = terminal.available()
        self._terminal = Adw.SwitchRow(title=_("Terminal Colors"), active=installed["terminal"],
                                       sensitive=bool(terminals) or installed["terminal"],
                                       subtitle=_("Palette colors on a dark background, in Ghostty and Ptyxis"))
        self._hover = Adw.SwitchRow(title=_("Activate Windows on Hover"), active=installed["hover_focus"],
                                    subtitle=_("The window under the pointer gets the keyboard, without a click"))
        self._raise = Adw.SwitchRow(title=_("Raise on Hover"), active=installed["auto_raise"],
                                    subtitle=_("After a short delay, the active window comes to the front"))
        self._delay = Adw.SpinRow.new_with_range(0, installer.MAX_DELAY, 100)
        self._delay.set_title(_("Delay Before Raising"))
        self._delay.set_subtitle(_("In milliseconds"))
        self._delay.set_value(installed["raise_delay"])
        for row in (self._hover, self._raise):
            row.connect("notify::active", self._sync_mouse)
        self._sync_mouse()
        self._apply = Gtk.Button(label=_("Apply"))
        self._apply.add_css_class("suggested-action")  # css_classes effacerait text-button
        self._build_layout()

        # Brancher après coup : rien ne doit réagir à l'état initial.
        self._flow.connect("selected-children-changed", self._on_selected)
        self._mode.connect("notify::active-name", lambda *_args: self._refresh())
        self._font.connect("notify::selected", self._show_font)
        self._apply.connect("clicked", lambda _button: self._run(self._do_apply))
        self._select(self._selected)
        self._backdrops.select_child(self._backdrop_pictures[installed["backdrop"]][1])
        self._refresh()

    def _show_own_picture(self):
        picture, child = self._backdrop_pictures[installer.OWN]
        try:
            path = Gio.File.new_for_uri(installer.own_picture()).get_path()
            image = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, 400, 240, True)
        except (GLib.Error, TypeError):  # aucune image, ou illisible : rien à garder
            child.set_visible(False)
            return
        picture.set_content_fit(Gtk.ContentFit.COVER)
        picture.set_paintable(_texture(image))

    @property
    def font(self):
        return self._fonts[self._font.get_selected()]

    def _show_font(self, *_args):
        """Essaie la police choisie dans cette fenêtre."""
        family = self.font
        if family == installer.SYSTEM:
            family = Pango.FontDescription.from_string(installer.system_font()).get_family() or "Sans"
        self._font_provider.load_from_string(f'window, popover {{ font-family: "{family}"; }}')

    def _sync_mouse(self, *_args):
        """Chaque réglage n'a de sens que si le précédent est actif."""
        hover = self._hover.get_active()
        self._raise.set_sensitive(hover)
        self._delay.set_sensitive(hover and self._raise.get_active())

    @property
    def dark(self):
        return self._mode.get_active_name() == "dark"

    def _build_layout(self):
        page = Adw.PreferencesPage()
        colors = Adw.PreferencesGroup(title=_("Palette"), description=_("This window previews the selected palette."))
        load = Gtk.Button(valign=Gtk.Align.CENTER, css_classes=["flat"],
                          child=Adw.ButtonContent(icon_name="document-open-symbolic", label=_("Open a .dp File")))
        load.connect("clicked", self._on_open)
        colors.set_header_suffix(load)
        colors.add(self._flow)
        desktop = Adw.PreferencesGroup(title=_("Desktop"))
        mode = Adw.ActionRow(title=_("Mode"))
        mode.add_suffix(self._mode)
        desktop.add(mode)
        desktop.add(self._panel)
        desktop.add(self._menu)
        desktop.add(self._close_left)
        desktop.add(self._font)
        desktop.add(self._terminal)
        page.add(desktop)

        mouse = Adw.PreferencesGroup(title=_("Mouse"))
        mouse.add(self._hover)
        mouse.add(self._raise)
        mouse.add(self._delay)
        backdrops = Adw.PreferencesGroup(title=_("Background"))
        backdrops.add(self._backdrops)
        page.add(mouse)
        page.add(colors)
        page.add(backdrops)

        menu = Gio.Menu()
        menu.append(_("Remove Theme…"), "win.remove")
        action = Gio.SimpleAction(name="remove")
        action.connect("activate", self._on_remove)
        self.add_action(action)

        header = Adw.HeaderBar()
        header.pack_start(self._apply)
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu,
                                       tooltip_text=_("Main Menu")))
        self._toasts = Adw.ToastOverlay(child=page)
        view = Adw.ToolbarView(content=self._toasts)
        view.add_top_bar(header)
        self.set_content(view)

    def _add_palette(self, key, label, path):
        colors = palette.load(path)
        self._pictures[key] = (colors, *self._add_choice(self._flow, key, label))

    def _add_choice(self, flow, key, label):
        """Ajoute une vignette légendée ; renvoie son image et sa case."""
        picture = Gtk.Picture(content_fit=Gtk.ContentFit.CONTAIN, can_shrink=True,
                              width_request=150, height_request=96, overflow=Gtk.Overflow.HIDDEN,
                              css_classes=["card"])
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6,
                      margin_top=6, margin_bottom=6, margin_start=6, margin_end=6)
        box.append(picture)
        box.append(Gtk.Label(label=label, ellipsize=3))
        child = Gtk.FlowBoxChild(child=box, name=key)
        child.update_property([Gtk.AccessibleProperty.LABEL], [label])
        flow.append(child)
        return picture, child

    def _select(self, key):
        self._flow.select_child(self._pictures[key][2])

    def _on_selected(self, flow):
        chosen = flow.get_selected_children()
        if chosen:
            self._selected = chosen[0].get_name()
            self._refresh()

    def _refresh(self):
        """Redessine les miniatures et habille la fenêtre de la palette choisie."""
        Adw.StyleManager.get_default().set_color_scheme(
            Adw.ColorScheme.FORCE_DARK if self.dark else Adw.ColorScheme.FORCE_LIGHT)
        for colors, picture, _child in self._pictures.values():
            picture.set_paintable(texture(thumbnail(palette.derive(colors, self.dark))))
        colors = palette.derive(self._pictures[self._selected][0], self.dark)
        for key in wallpaper.PATTERNS:
            # Un extrait, sinon les motifs seraient trop fins pour se voir.
            self._backdrop_pictures[key][0].set_paintable(texture(wallpaper.render(colors, key, 1200, 720)))
        self._provider.load_from_string(gtk4_preview(self._pictures[self._selected][0], self.dark))

    def _run(self, work):
        """Exécute `work` hors du fil graphique ; son texte finit en notification."""
        self._apply.set_sensitive(False)
        task = work()

        def done(message):
            self._apply.set_sensitive(True)
            self._toasts.add_toast(Adw.Toast(title=message, use_markup=False))
            return GLib.SOURCE_REMOVE

        def thread():
            try:
                message = task()
            except Exception as error:  # noqa: BLE001 - tout échec doit se voir
                message = _("Failed: {error}").format(error=getattr(error, "stderr", None) or error)
            GLib.idle_add(done, message)

        threading.Thread(target=thread, daemon=True).start()

    def _do_apply(self):
        choice = (self._selected, self._panel.get_active(), self.dark, self._close_left.get_active(),
                  self._hover.get_active(), self._raise.get_active(), self._menu.get_active(),
                  round(self._delay.get_value()),
                  self._backdrops.get_selected_children()[0].get_name(), self.font,
                  self._terminal.get_active())

        def task():
            if installer.apply(*choice):
                return _("Palette applied. Restart running applications.")
            return _("Palette installed. Log out and back in.")
        return task

    def _on_open(self, _button):
        files = Gtk.FileFilter(name=_("CDE Palettes"))
        files.add_pattern("*.dp")
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(files)
        Gtk.FileDialog(title=_("Open a Palette"), filters=filters).open(self, None, self._on_opened)

    def _on_opened(self, dialog, result):
        try:
            path = dialog.open_finish(result).get_path()
        except GLib.Error:  # annulé
            return
        try:
            if path not in self._pictures:
                self._add_palette(path, Path(path).stem, path)
        except (ValueError, OSError, UnicodeDecodeError) as error:
            self._toasts.add_toast(Adw.Toast(title=str(error), use_markup=False))
            return
        self._refresh()
        self._select(path)

    def _on_remove(self, *_args):
        dialog = Adw.AlertDialog(
            heading=_("Remove Theme?"),
            body=_("Your previous settings will be restored and this manager will leave the menu."))
        dialog.add_response("cancel", _("Cancel"))
        dialog.add_response("remove", _("Remove"))
        dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_close_response("cancel")
        dialog.connect("response::remove", lambda *_args: self._run(self._do_remove))
        dialog.present(self)

    def _do_remove(self):
        def task():
            installer.remove()
            return _("Theme removed. Log out and back in.")
        return task


def main():
    GLib.set_prgname(installer.APP_ID)
    app = Adw.Application(application_id=installer.APP_ID)
    app.connect("activate", lambda a: (a.get_active_window() or StyleWindow(a)).present())
    return app.run([])
