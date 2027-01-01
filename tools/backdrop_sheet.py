"""Planche des fonds. Usage : backdrop_sheet.py sortie.png palette[:dark]..."""
import sys
import time
from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, Gio, GLib  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from gnome_cde import palette, wallpaper  # noqa: E402
from gnome_cde.build import find_palette  # noqa: E402

W, H = 480, 270
rows = [spec.partition(":") for spec in sys.argv[2:]]
sheet = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, (W + 8) * len(wallpaper.PATTERNS), (H + 8) * len(rows))
sheet.fill(0xFFFFFFFF)
for y, (name, _sep, dark) in enumerate(rows):
    colors = palette.derive(palette.load(find_palette(name)), bool(dark))
    for x, pattern in enumerate(wallpaper.PATTERNS):
        start = time.monotonic()
        svg = wallpaper.render(colors, pattern).encode()
        made = time.monotonic()
        stream = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(svg))
        image = GdkPixbuf.Pixbuf.new_from_stream_at_scale(stream, 1920, 1080, True, None)
        print(f"{name} {pattern} : {len(svg) // 1024} Kio, {made - start:.2f} s puis {time.monotonic() - made:.2f} s")
        # Un extrait à l'échelle 1/2 d'un écran de 1920x1080.
        image = image.scale_simple(960, 540, GdkPixbuf.InterpType.BILINEAR).new_subpixbuf(0, 270, W, H)
        flat = image.composite_color_simple(W, H, GdkPixbuf.InterpType.NEAREST, 255, 8, 0, 0)
        if flat.get_has_alpha():
            plain = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, False, 8, W, H)
            flat.composite(plain, 0, 0, W, H, 0, 0, 1, 1, GdkPixbuf.InterpType.NEAREST, 255)
            flat = plain
        flat.copy_area(0, 0, W, H, sheet, x * (W + 8), y * (H + 8))
sheet.savev(sys.argv[1], "png", [], [])
