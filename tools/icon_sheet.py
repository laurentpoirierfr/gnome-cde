"""Planche de toutes les icônes du thème. Usage : icon_sheet.py sortie.png palette..."""
import sys
from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gnome_cde import icons, palette  # noqa: E402
from gnome_cde.build import find_palette  # noqa: E402

CELL = 76
rows = []
for name in sys.argv[2:]:
    colors = palette.load(find_palette(name))
    for dark in (False, True):
        values = palette.derive(colors, dark)
        # Les symboles de fenêtre sont monochromes : recolorés par GTK, montrés tels quels.
        drawn = dict.fromkeys(icons.render(palette.derive(colors, False)).values())
        drawn = list(drawn)
        for start in range(0, len(drawn), 13):
            rows.append((int(values["view"][1:] + "ff", 16), drawn[start:start + 13]))

sheet = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8,
                             CELL * max(len(r) for _, r in rows), CELL * len(rows))
for y, (background, row) in enumerate(rows):
    sheet.new_subpixbuf(0, y * CELL, sheet.get_width(), CELL).fill(background)
    for x, svg in enumerate(row):
        stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(svg.encode()))
        icon = GdkPixbuf.Pixbuf.new_from_stream_at_scale(stream, 64, 64, True, None)
        left, top = x * CELL + 6, y * CELL + 6
        icon.composite(sheet, left, top, 64, 64, left, top, 1, 1, GdkPixbuf.InterpType.BILINEAR, 255)
sheet.savev(sys.argv[1], "png", [], [])
