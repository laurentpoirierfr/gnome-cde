import ast
import gettext
import io
import re
import xml.etree.ElementTree as ElementTree
import tempfile
import unittest
from pathlib import Path

from gnome_cde import i18n
from gnome_cde.build import ROOT, build, palettes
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
                if path.is_file() and path.suffix != ".mo":
                    if path.suffix == ".svg":
                        ElementTree.parse(path)
                    self.assertIsNone(re.search(r"\{\{|\}\}", path.read_text()), path)

    def test_translations_are_complete(self):
        used = {"Style Manager", "Palette, light or dark mode, and front panel"}  # .desktop
        for path in (ROOT / "gnome_cde").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_":
                    used.add(node.args[0].value)
        used |= set(re.findall(r"\b_\('([^']+)'\)", (ROOT / "panel/extension.js").read_text()))
        used |= set(re.findall(r"name: '([^']+)'", (ROOT / "panel/drawers.js").read_text()))
        fields = re.compile(r"\{\w+[^}]*\}|%d")
        for language, entries in i18n.catalogs().items():
            with self.subTest(language=language):
                self.assertEqual(set(entries) - {""}, used)
                mo = gettext.GNUTranslations(io.BytesIO(i18n.compile_mo(entries)))
                for source in used:
                    self.assertEqual(mo.gettext(source), entries[source])
                    self.assertEqual(sorted(fields.findall(source)), sorted(fields.findall(entries[source])))


if __name__ == "__main__":
    unittest.main()
