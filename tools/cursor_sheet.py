"""Planche des pointeurs. Usage : cursor_sheet.py sortie.png palette..."""
import sys
from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, GLib  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gnome_cde import cursors, palette  # noqa: E402
from gnome_cde.build import find_palette  # noqa: E402

SIZE, COLUMNS = 64, 16
blocks = []
for name in sys.argv[2:]:
    colors = palette.derive(palette.load(find_palette(name)), False)
    drawn = [layers for frames, _ in cursors._shapes(colors).values() for layers in frames[::3]]
    blocks += [(0xF2F4F7FF, drawn), (0x1E2228FF, drawn)]
rows = sum(-(-len(b) // COLUMNS) for _, b in blocks)
sheet = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, COLUMNS * 76, rows * 76)
row = 0
for background, drawn in blocks:
    height = -(-len(drawn) // COLUMNS)
    sheet.new_subpixbuf(0, row * 76, COLUMNS * 76, height * 76).fill(background)
    for i, layers in enumerate(drawn):
        raw = cursors.rasterize(layers, SIZE)
        data = bytearray()
        for p in range(0, len(raw), 4):
            b, g, r, a = raw[p:p + 4]
            data += bytes(min(255, v * 255 // a) if a else 0 for v in (r, g, b)) + bytes((a,))
        image = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(data)), GdkPixbuf.Colorspace.RGB, True, 8, SIZE, SIZE, SIZE * 4)
        x, y = i % COLUMNS * 76 + 6, (row + i // COLUMNS) * 76 + 6
        image.composite(sheet, x, y, SIZE, SIZE, x, y, 1, 1, GdkPixbuf.InterpType.NEAREST, 255)
    row += height
sheet.savev(sys.argv[1], "png", [], [])
