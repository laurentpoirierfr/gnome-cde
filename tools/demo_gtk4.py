"""Fenêtre libadwaita montrant les composants courants."""
import gi

gi.require_version("Adw", "1")
from gi.repository import Adw, Gtk  # noqa: E402


def sidebar():
    box = Gtk.ListBox(css_classes=["navigation-sidebar"])
    for icon, text in (("folder-symbolic", "Dossiers"), ("mail-unread-symbolic", "Courrier"),
                       ("x-office-calendar-symbolic", "Agenda"), ("applications-graphics-symbolic", "Style")):
        row = Gtk.Box(spacing=10, margin_top=6, margin_bottom=6)
        row.append(Gtk.Image(icon_name=icon))
        row.append(Gtk.Label(label=text))
        box.append(row)
    view = Adw.ToolbarView(content=box)
    view.add_top_bar(Adw.HeaderBar(title_widget=Adw.WindowTitle(title="GNOME CDE")))
    return Adw.NavigationPage(title="GNOME CDE", child=view)


def content():
    page = Adw.PreferencesPage()
    group = Adw.PreferencesGroup(title="Apparence", description="Réglages du gestionnaire de style")
    group.add(Adw.SwitchRow(title="Relief des boutons", subtitle="Filet clair en haut, ombre en bas", active=True))
    group.add(Adw.SwitchRow(title="Animations"))
    group.add(Adw.EntryRow(title="Nom de la palette", text="Broica"))
    group.add(Adw.SpinRow(title="Espaces de travail",
                          adjustment=Gtk.Adjustment(value=4, lower=1, upper=9, step_increment=1)))
    group.add(Adw.ComboRow(title="Variante", model=Gtk.StringList.new(["Sombre", "Claire"])))
    page.add(group)

    controls = Adw.PreferencesGroup(title="Commandes")
    column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    buttons = Gtk.Box(spacing=8)
    for text, classes in (("Annuler", []), ("Appliquer", ["suggested-action"]),
                          ("Supprimer", ["destructive-action"]), ("À plat", ["flat"])):
        buttons.append(Gtk.Button(label=text, css_classes=["text-button", *classes]))
    buttons.append(Gtk.Button(label="Inactif", sensitive=False))
    column.append(buttons)
    checks = Gtk.Box(spacing=14)
    first = Gtk.CheckButton(label="Cochée", active=True)
    radio = Gtk.CheckButton(label="Choix A", active=True)
    other = Gtk.CheckButton(label="Choix B", group=radio)
    for widget in (first, Gtk.CheckButton(label="Libre"), radio, other):
        checks.append(widget)
    column.append(checks)
    scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
    scale.set_value(62)
    column.append(scale)
    column.append(Gtk.ProgressBar(fraction=0.45))
    controls.add(column)
    page.add(controls)

    view = Adw.ToolbarView(content=page)
    header = Adw.HeaderBar(title_widget=Adw.WindowTitle(title="Gestionnaire de style"))
    header.pack_start(Gtk.Button(icon_name="list-add-symbolic"))
    header.pack_start(Gtk.Button(label="Ouvrir"))
    header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic"))
    view.add_top_bar(header)
    return Adw.NavigationPage(title="Gestionnaire de style", child=view)


def activate(app):
    split = Adw.NavigationSplitView(sidebar=sidebar(), content=content(), min_sidebar_width=190, max_sidebar_width=200)
    Adw.ApplicationWindow(application=app, default_width=860, default_height=720, content=split,
                          title="Gestionnaire de style").present()


app = Adw.Application(application_id="org.example.CdeDemo4")
app.connect("activate", activate)
app.run()
