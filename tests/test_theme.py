import re
import xml.etree.ElementTree as ElementTree
import tempfile
import unittest
from pathlib import Path

from gnome_cde.build import build, palettes
from gnome_cde.color import Color, contrast
from gnome_cde.palette import derive, load

# (texte, fond) : toutes les paires réellement affichées ensemble.
PAIRS = [
    ("fg", "window"), ("fg", "view"), ("fg", "sidebar"), ("fg", "card"),
    ("fg", "popover"), ("fg", "raised"), ("fg", "raised_hover"),
    ("dim", "window"), ("dim", "popover"), ("dim", "card"),
    ("panel_fg", "panel"), ("title_fg", "title"),
    ("title_backdrop_fg", "title_backdrop"), ("accent_fg", "accent"),
    ("panel_fg", "panel_well"), ("panel_fg", "panel_hover"),
    ("ws1_fg", "ws1"), ("ws2_fg", "ws2"), ("ws3_fg", "ws3"), ("ws4_fg", "ws4"),
    ("accent_text", "window"), ("accent_text", "popover"),
]


class ThemeTest(unittest.TestCase):
    def test_hex_roundtrip(self):
        for value in ("#eda870", "#4992a7", "#000000", "#ffffff"):
            self.assertEqual(Color.from_hex(value).hex(), value)

    def test_every_palette_is_readable(self):
        for name, path in palettes().items():
            for dark in (False, True):
                colors = derive(load(path), dark)
                for ink, background in PAIRS:
                    with self.subTest(palette=name, dark=dark, pair=(ink, background)):
                        ratio = contrast(Color.from_hex(colors[ink]), Color.from_hex(colors[background]))
                        self.assertGreaterEqual(ratio, 4.45)  # 4,5 à l'arrondi 8 bits près

    def test_build_leaves_no_placeholder(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = build(palettes()["Broica"], Path(tmp) / "out")
            for path in out.rglob("*"):
                if path.is_file():
                    if path.suffix == ".svg":
                        ElementTree.parse(path)
                    self.assertIsNone(re.search(r"\{\{|\}\}", path.read_text()), path)


if __name__ == "__main__":
    unittest.main()
