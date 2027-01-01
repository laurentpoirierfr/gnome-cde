"""Thème d'icônes SVG : dossiers, corbeille et disques aux couleurs de la palette.

Chaque icône tient dans 64x64. Ce qui n'est pas dessiné ici vient de Yaru ou
d'Adwaita, par héritage.
"""

INDEX = """[Icon Theme]
Name={name}
Comment=Icônes inspirées de CDE
Inherits=Yaru,Adwaita,hicolor
Directories=scalable/places,scalable/devices,scalable/apps,scalable/ui

[scalable/places]
Context=Places
Size=48
MinSize=16
MaxSize=512
Type=Scalable

[scalable/devices]
Context=Devices
Size=48
MinSize=16
MaxSize=512
Type=Scalable

[scalable/apps]
Context=Applications
Size=48
MinSize=16
MaxSize=512
Type=Scalable

[scalable/ui]
Context=UI
Size=16
MinSize=8
MaxSize=512
Type=Scalable
"""

# Boutons de fenêtre CDE : petit carré pour réduire, grand carré pour agrandir.
# Formes pleines uniquement : GTK ne recolore de façon sûre que le remplissage.
_WINDOW = {
    "window-minimize": '<rect x="5" y="5" width="6" height="6" rx="1.400"/>',
    "window-maximize": '<path fill-rule="evenodd" d="M4.500 2.500h7a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2zM4.700 4.200a.5.5 0 0 0-.5.5v6.600a.5.5 0 0 0 .5.5h6.600a.5.5 0 0 0 .5-.5V4.700a.5.5 0 0 0-.5-.5z"/>',
    "window-restore": '<path fill-rule="evenodd" d="M3.800 5.500h5a1.700 1.700 0 0 1 1.700 1.700v5a1.700 1.700 0 0 1-1.700 1.700h-5a1.700 1.700 0 0 1-1.700-1.700v-5a1.700 1.700 0 0 1 1.700-1.700zM3.800 7.200v5h5v-5z"/><path d="M5.500 4V3.800A1.700 1.700 0 0 1 7.200 2.100h5a1.700 1.700 0 0 1 1.700 1.700v5a1.700 1.700 0 0 1-1.700 1.700H12V8.800h.2v-5h-5V4z"/>',
    "window-close": '<path d="M4.300 3.100L8 6.800l3.700-3.700a.85.85 0 0 1 1.200 1.200L9.200 8l3.700 3.700a.85.85 0 0 1-1.200 1.200L8 9.200l-3.700 3.700a.85.85 0 0 1-1.200-1.200L6.800 8 3.100 4.300a.85.85 0 0 1 1.200-1.200z"/>',
}

# Symboles posés sur le dossier, tracés au trait autour de (32, 39).
_GLYPHS = {
    "documents": '<path d="M26 30h9l4 4v15H26zM30 38h5M30 43h5"/>',
    "download": '<path d="M32 30v15M25 39l7 7 7-7M25 50h14"/>',
    "music": '<path d="M28 46V32l11-2v14"/><circle cx="25.500" cy="46" r="2.500"/><circle cx="36.500" cy="44" r="2.500"/>',
    "pictures": '<path d="M23 31h18v17H23zM23 45l6-6 4 4 3-3 5 5"/>',
    "videos": '<path d="M27 31l13 8.500-13 8.500z"/>',
    "publicshare": '<circle cx="32" cy="34" r="4"/><path d="M24 49c0-10 16-10 16 0"/>',
    "templates": '<path d="M24 31h16v17H24zM24 37h16M30 37v11"/>',
    "recent": '<circle cx="32" cy="39.500" r="9"/><path d="M32 34v6l4 2"/>',
    "remote": '<circle cx="32" cy="39.500" r="9"/><path d="M23 39.500h18M32 30.500c-5 5-5 13 0 18M32 30.500c5 5 5 13 0 18"/>',
    "home": '<path d="M23 40l9-9 9 9M26 38v11h12V38"/>',
}

# nom d'icône -> symbole (None : dossier nu)
FOLDERS = {
    "folder": None, "inode-directory": None,
    "folder-documents": "documents", "folder-download": "download",
    "folder-music": "music", "folder-pictures": "pictures",
    "folder-videos": "videos", "folder-publicshare": "publicshare",
    "folder-templates": "templates", "folder-recent": "recent",
    "folder-remote": "remote", "network-workgroup": "remote",
    "user-home": "home",
}


def _svg(body, c):
    """Enveloppe commune, avec les deux matières : couleur et métal."""
    def gradient(name, top, bottom):
        return (f'<linearGradient id="{name}" x1="0" y1="0" x2="0" y2="1">'
                f'<stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>'
            + gradient("color", c["icon_light"], c["icon"])
            + gradient("back", c["icon_dark"], c["icon_deep"])
            + gradient("metal", c["icon_metal_light"], c["icon_metal"])
            + gradient("alt", c["icon_alt_light"], c["icon_alt"])
            + gradient("paper", c["icon_paper"], c["icon_paper_dark"])
            + f'</defs>{body}</svg>\n')


def _block(x, y, w, h, fill, r=6):
    """Bloc adouci : le biseau se réduit à un reflet sur l'arête haute."""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="url(#{fill})"/>'
        f'<path d="M{x + 0.6} {y + r}a{r - 0.6} {r - 0.6} 0 0 1 {r - 0.6} {0.6 - r}h{w - 2 * r}'
        f'a{r - 0.6} {r - 0.6} 0 0 1 {r - 0.6} {r - 0.6}" '
        'fill="none" stroke="#fff" stroke-opacity=".4" stroke-width="1.200"/>'
    )


def _stroke(paths, color, width=3):
    return (f'<g fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round">{paths}</g>')


_TAB = '<path d="M5 {0}V15a6 6 0 0 1 6-6h10.500a6 6 0 0 1 4.200 1.700l3 3A4.500 4.500 0 0 0 32 15h21a6 6 0 0 1 6 6v{1}z" fill="url(#back)"/>'


def _folder(c, glyph=None):
    return _svg(_TAB.format(36, 15) + _block(5, 21, 54, 35, "color", 7)
                + (_stroke(_GLYPHS[glyph], c["icon_ink"]) if glyph else ""), c)


def _folder_open(c):
    return _svg(
        _TAB.format(46, 9) +
        '<path d="M17.500 27H56a5 5 0 0 1 4.800 6.400l-5.200 18A6.500 6.500 0 0 1 49.400 56H10a5 5 0 0 1-4.800-6.400'
        'l5.800-18A6.700 6.700 0 0 1 17.500 27z" fill="url(#color)"/>'
        '<path d="M17.500 27.600H56" stroke="#fff" stroke-opacity=".4" stroke-width="1.200"/>', c)


def _desktop(c):
    return _svg(
        '<path d="M26 46h12l2 9H24z" fill="{0}"/>'.format(c["icon_metal_ink"]) +
        _block(18, 53, 28, 5, "metal", 2.5) + _block(4, 8, 56, 41, "metal", 7) +
        '<rect x="8" y="12" width="48" height="33" rx="4" fill="url(#back)"/>'
        '<rect x="13" y="17" width="20" height="14" rx="2.500" fill="url(#color)"/>'
        f'<rect x="20" y="38" width="24" height="4" rx="2" fill="{c["icon_light"]}"/>', c)


def _trash(c, full):
    paper = (f'<rect x="17" y="6" width="15" height="16" rx="2.500" transform="rotate(-10 24 14)" fill="{c["icon_light"]}"/>'
             f'<rect x="32" y="5" width="15" height="16" rx="2.500" transform="rotate(9 40 13)" fill="{c["icon"]}"/>') if full else ""
    return _svg(
        paper + '<path d="M13 21h38l-2.700 31.500A6 6 0 0 1 42.300 58H21.700a6 6 0 0 1-6-5.500z" fill="url(#metal)"/>' +
        _stroke('<path d="M25 31l1 17M32 31v17M39 31l-1 17"/>', c["icon_metal_ink"]) +
        _block(8, 15, 48, 8, "metal", 4), c)


def _server(c):
    return _svg("".join(
        _block(7, y, 50, 15, "metal", 5) +
        f'<circle cx="16" cy="{y + 7.5}" r="3" fill="{c["icon_dark"]}"/>' +
        _stroke(f'<path d="M34 {y + 7.5}h14"/>', c["icon_metal_ink"])
        for y in (7, 24.5, 42)), c)


def _disk(c, removable):
    plug = f'<rect x="23" y="4" width="18" height="16" rx="3" fill="{c["icon_metal_ink"]}"/>' if removable else ""
    return _svg(
        plug + _block(10, 14 if removable else 6, 44, 44 if removable else 52, "metal", 7) +
        '<rect x="16" y="20" width="32" height="18" rx="4" fill="url(#color)"/>'
        f'<circle cx="20" cy="49" r="3" fill="{c["icon_dark"]}"/>' +
        _stroke('<path d="M31 49h15"/>', c["icon_metal_ink"]), c)


def _style(c):
    """Gestionnaire de style : quatre pastilles de palette sur une fenêtre."""
    chips = "".join(
        f'<rect x="{x}" y="{y}" width="17" height="13" rx="3" fill="{c[name]}"/>'
        for x, y, name in ((13, 24, "icon_dark"), (34, 24, "ws2"), (13, 41, "ws3"), (34, 41, "ws1")))
    return _svg(
        _block(5, 6, 54, 52, "metal", 8) +
        '<path d="M5 19v-5a8 8 0 0 1 8-8h38a8 8 0 0 1 8 8v5z" fill="url(#color)"/>'
        f'<rect x="44" y="9.500" width="7" height="6" rx="1.500" fill="{c["icon_ink"]}"/>' + chips, c)


# --- Applications : les motifs de CDE, redessinés -------------------------

def _rect(x, y, w, h, fill, r=2):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def _files(c):
    """Le tiroir à dossiers suspendus du gestionnaire de fichiers."""
    tabs = (_rect(11, 7, 36, 24, "url(#alt)", 4) + _rect(17, 12, 38, 24, "url(#paper)", 4)
            + _rect(9, 17, 46, 20, "url(#color)", 4))
    return _svg(tabs + _block(5, 24, 54, 33, "metal", 6) + _rect(20, 32, 24, 11, c["icon_metal_ink"], 3)
                + _rect(22.5, 34.5, 19, 6, c["icon_paper"], 1.5) + _rect(24, 47, 16, 4, c["icon_metal_ink"], 2), c)


def _calendar(c):
    """La page du mois, ses anneaux et son jour marqué."""
    days = "".join(
        _rect(13 + 8.2 * col, 29 + 8 * row, 5.4, 5.4, c["icon_dark"] if (col, row) == (2, 1) else c["icon_metal"], 1.4)
        for row in range(3) for col in range(5) if (col, row) != (4, 2))
    return _svg(_block(7, 9, 50, 49, "paper", 7)
                + '<path d="M7 23v-7a7 7 0 0 1 7-7h36a7 7 0 0 1 7 7v7z" fill="url(#color)"/>'
                + _rect(17, 4, 5, 11, c["icon_metal_ink"], 2.5) + _rect(42, 4, 5, 11, c["icon_metal_ink"], 2.5)
                + days + f'<path d="M57 46v5a7 7 0 0 1-7 7h-5z" fill="{c["icon_metal"]}"/>', c)


def _terminal(c):
    """Le moniteur cathodique et son clavier."""
    return _svg(_rect(25, 42, 14, 6, c["icon_metal_ink"], 0) + _block(8, 5, 48, 39, "metal", 7)
                + _rect(13, 10, 38, 27, c["icon_screen"], 4)
                + _stroke('<path d="M18 17l5 5-5 5M27 28h9"/>', c["icon_light"])
                + _block(4, 47, 56, 12, "metal", 4)
                + _stroke('<path d="M10 51.500h33M10 55h25M49 51.500h5"/>', c["icon_metal_ink"], 2), c)


def _settings(c):
    """Le tableau de réglages : trois curseurs Motif."""
    sliders = "".join(
        _rect(14, y, 36, 4, c["icon_metal_ink"]) + _rect(14, y, x - 12, 4, c["icon_dark"])
        + _block(x, y - 4.5, 10, 13, fill, 3)
        for y, x, fill in ((19, 33, "color"), (32, 18, "alt"), (45, 38, "color")))
    return _svg(_block(5, 6, 54, 52, "metal", 9) + sliders, c)


def _calculator(c):
    keys = "".join(
        _rect(16 + 8.6 * col, 27 + 7.6 * row, 6.4, 5.4,
              "url(#color)" if col == 3 else c["icon_paper"], 1.6)
        for row in range(4) for col in range(4))
    return _svg(_block(10, 4, 44, 56, "metal", 7) + _rect(15.5, 10, 33, 12, c["icon_screen"], 3)
                + _stroke('<path d="M37 16h7"/>', c["icon_light"]) + keys, c)


def _editor(c):
    """La feuille et le crayon."""
    return _svg(_block(9, 5, 38, 53, "paper", 6)
                + _stroke('<path d="M17 16h22M17 24h22M17 32h13"/>', c["icon_metal"])
                + '<g transform="rotate(-45 40 42)">'
                + f'<path d="M14 42l9-5v10z" fill="{c["icon_paper_dark"]}"/><path d="M14 42l3.600-2v4z" fill="{c["icon_ink"]}"/>'
                + _rect(23, 37, 29, 10, "url(#color)", 0) + _rect(52, 37, 4, 10, c["icon_metal_ink"], 0)
                + '<path d="M56 37h3a4 4 0 0 1 4 4v2a4 4 0 0 1-4 4h-3z" fill="url(#alt)"/></g>', c)


def _help(c):
    """Les livres de l'aide."""
    return _svg(_block(5, 13, 13, 45, "alt", 3) + _block(46, 17, 13, 41, "metal", 3)
                + _rect(8, 20, 7, 3, c["icon_paper"], 1.5) + _rect(49, 24, 7, 3, c["icon_paper"], 1.5)
                + _block(16, 6, 32, 52, "color", 5)
                + _stroke('<path d="M25.500 24a6.500 6.500 0 1 1 9.500 5.800c-2.200 1.300-3 2.600-3 5.200"/>', c["icon_ink"], 4.5)
                + f'<circle cx="32" cy="43" r="2.800" fill="{c["icon_ink"]}"/>', c)


def _printer(c):
    return _svg(_rect(17, 5, 30, 24, "url(#paper)", 3)
                + _stroke('<path d="M23 12h18M23 18h12"/>', c["icon_metal"], 2.5)
                + _block(4, 23, 56, 26, "metal", 7) + _rect(12, 37, 40, 4, c["icon_metal_ink"])
                + f'<path d="M15 40h34l3 15a3 3 0 0 1-3 3.500H15a3 3 0 0 1-3-3.500z" fill="url(#paper)"/>'
                + _rect(47, 29, 6, 4, c["icon_dark"]), c)


def _monitor(c):
    """Le témoin d'activité et ses deux voyants."""
    return _svg(_block(4, 9, 56, 46, "metal", 7) + _rect(9, 14, 46, 36, c["icon_screen"], 4)
                + f'<circle cx="17" cy="24" r="3.500" fill="{c["icon_light"]}"/><circle cx="17" cy="40" r="3.500" fill="{c["icon_alt"]}"/>'
                + _stroke('<path d="M26 27l5-6 5 6 5-8 8 6"/>', c["icon_light"], 2.8)
                + _stroke('<path d="M26 42l5-4 5 4 5-5 8 3"/>', c["icon_alt"], 2.8), c)


def _picture(c):
    """Le tableau encadré."""
    return _svg(_block(5, 8, 54, 48, "metal", 6) + _rect(11, 14, 42, 36, c["icon_paper"], 2)
                + _rect(11, 14, 42, 36, "url(#alt)", 2) + f'<circle cx="42" cy="23" r="4.500" fill="{c["icon_paper"]}"/>'
                + '<path d="M11 46l13-16 10 12 6-6 13 13a1 1 0 0 1-1 1H13a2 2 0 0 1-2-2z" fill="url(#back)"/>', c)


def _document(c):
    return _svg('<path d="M17 5h21l15 15v32a6 6 0 0 1-6 6H17a6 6 0 0 1-6-6V11a6 6 0 0 1 6-6z" fill="url(#paper)"/>'
                f'<path d="M38 5l15 15H42a4 4 0 0 1-4-4z" fill="{c["icon_metal"]}"/>'
                + _rect(18, 15, 14, 12, "url(#color)", 2)
                + _stroke('<path d="M19.500 34h25M19.500 41h25M19.500 48h15"/>', c["icon_metal"]), c)


def _clock(c):
    return _svg('<circle cx="32" cy="32" r="27" fill="url(#metal)"/><circle cx="32" cy="32" r="21" fill="url(#paper)"/>'
                + _stroke('<path d="M32 15v2M32 47v2M15 32h2M47 32h2"/>', c["icon_metal_ink"], 2.5)
                + _stroke('<path d="M32 20v12"/>', c["icon_metal_ink"], 3.5)
                + _stroke('<path d="M32 32l9 6"/>', c["icon_dark"], 3.5)
                + f'<circle cx="32" cy="32" r="3" fill="{c["icon_metal_ink"]}"/>', c)


def _mail(c):
    return _svg(_block(4, 12, 56, 41, "paper", 7)
                + f'<path d="M6 49l20-18M58 49L38 31" stroke="{c["icon_metal"]}" stroke-width="2.500" fill="none"/>'
                + '<path d="M5 17a7 7 0 0 1 6-5h42a7 7 0 0 1 6 5L36 35a6.500 6.500 0 0 1-8 0z" fill="url(#color)"/>', c)


def _disc(x, y, r, fill):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'


def _music(c):
    """L'enceinte à deux haut-parleurs."""
    return _svg(_block(11, 4, 42, 56, "metal", 7)
                + _disc(32, 17, 8, c["icon_metal_ink"]) + _disc(32, 17, 5.5, "url(#alt)")
                + _disc(32, 17, 2, c["icon_metal_ink"])
                + _disc(32, 41, 15, c["icon_metal_ink"]) + _disc(32, 41, 12, "url(#color)")
                + _disc(32, 41, 5.5, c["icon_dark"]) + _disc(30.5, 39.5, 1.8, c["icon_light"])
                + "".join(_disc(x, y, 1.5, c["icon_metal_ink"]) for x in (16.5, 47.5) for y in (9.5, 54.5)), c)


def _store(c):
    """Le sac de la logithèque et ses quatre applications."""
    return _svg(_stroke('<path d="M22 24v-8a10 10 0 0 1 20 0v8"/>', c["icon_metal_ink"], 4)
                + '<path d="M12 18h40a3 3 0 0 1 3 2.700L58 53a6 6 0 0 1-6 6H12a6 6 0 0 1-6-6l3-32.300a3 3 0 0 1 3-2.700z" fill="url(#color)"/>'
                + _stroke('<path d="M22 24v-3M42 24v-3"/>', c["icon_metal_ink"], 4)
                + _rect(20, 30, 11, 10, c["icon_paper"], 2.5) + _rect(33, 30, 11, 10, c["icon_dark"], 2.5)
                + _rect(20, 42, 11, 10, c["icon_dark"], 2.5) + _rect(33, 42, 11, 10, "url(#alt)", 2.5), c)


# dessin -> noms demandés par les applications et noms génériques
APPS = (
    (_style, "org.gnomecde.Style"),
    (_files, "org.gnome.Nautilus system-file-manager file-manager"),
    (_calendar, "org.gnome.Calendar x-office-calendar office-calendar"),
    (_terminal, "org.gnome.Ptyxis org.gnome.Terminal org.gnome.Console utilities-terminal"),
    (_settings, "org.gnome.Settings gnome-control-center preferences-system preferences-desktop"),
    (_calculator, "org.gnome.Calculator accessories-calculator"),
    (_editor, "org.gnome.TextEditor org.gnome.gedit accessories-text-editor text-editor"),
    (_help, "org.gnome.Yelp help-browser"),
    (_monitor, "org.gnome.SystemMonitor utilities-system-monitor"),
    (_picture, "org.gnome.Loupe org.gnome.eog image-viewer"),
    (_document, "org.gnome.Papers org.gnome.Evince evince"),
    (_clock, "org.gnome.clocks preferences-system-time"),
    (_music, "org.gnome.Rhythmbox3 rhythmbox"),
    (_store, "org.gnome.Software system-software-install software-store"),
    (_mail, "org.gnome.Evolution org.gnome.Geary internet-mail"),
)


def render(c):
    """Table chemin relatif -> contenu SVG."""
    places = {name: _folder(c, glyph) for name, glyph in FOLDERS.items()}
    places |= {
        "folder-open": _folder_open(c), "folder-drag-accept": _folder_open(c),
        "user-desktop": _desktop(c), "network-server": _server(c),
        "user-trash": _trash(c, False), "user-trash-full": _trash(c, True),
    }
    disk, key = _disk(c, False), _disk(c, True)
    devices = {
        "drive-harddisk": disk, "drive-harddisk-solidstate": disk,
        "drive-harddisk-usb": key, "drive-removable-media": key,
        "drive-removable-media-usb": key, "printer": _printer(c),
    }
    controls = {
        f"scalable/ui/{n}-symbolic.svg":
            f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="#2e3436">{shape}</svg>\n'
        for n, shape in _WINDOW.items()}
    apps = {f"scalable/apps/{name}.svg": svg
            for draw, names in APPS for svg in (draw(c),) for name in names.split()}
    return (controls | apps | {f"scalable/places/{n}.svg": svg for n, svg in places.items()}
            | {f"scalable/devices/{n}.svg": svg for n, svg in devices.items()})
