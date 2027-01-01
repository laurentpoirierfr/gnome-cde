"""Fenêtre GTK 3 montrant les composants courants."""
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

window = Gtk.Window(title="Application GTK 3", default_width=440, default_height=520)
header = Gtk.HeaderBar(title="Application GTK 3", show_close_button=True)
header.pack_start(Gtk.Button(label="Ouvrir"))
header.pack_end(Gtk.Button.new_from_icon_name("open-menu-symbolic", Gtk.IconSize.BUTTON))
window.set_titlebar(header)
window.connect("destroy", Gtk.main_quit)
book = Gtk.Notebook()
box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, margin=18)
row = Gtk.Box(spacing=8)
apply = Gtk.Button(label="Appliquer")
apply.get_style_context().add_class("suggested-action")
for widget in (Gtk.Button(label="Annuler"), apply, Gtk.Button(label="Inactif", sensitive=False)):
    row.add(widget)
box.add(row)
box.add(Gtk.Entry(text="Champ de texte"))
toggles = Gtk.Box(spacing=12)
for widget in (Gtk.Switch(active=True), Gtk.Switch(), Gtk.CheckButton(label="Cochée", active=True)):
    toggles.add(widget)
box.add(toggles)
scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
scale.set_value(40)
box.add(scale)
box.add(Gtk.ProgressBar(fraction=0.6))
rows = Gtk.ListStore(str, str)
for item in (("Documents", "12 éléments"), ("Images", "84 éléments"), ("Musique", "3 éléments")):
    rows.append(item)
tree = Gtk.TreeView(model=rows)
for index, title in enumerate(("Nom", "Contenu")):
    tree.append_column(Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=index))
tree.get_selection().select_path(0)
box.pack_start(tree, True, True, 0)
book.append_page(box, Gtk.Label(label="Commandes"))
book.append_page(Gtk.Label(label="Vide"), Gtk.Label(label="Autre"))
window.add(book)
window.show_all()
Gtk.main()
