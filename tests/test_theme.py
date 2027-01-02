import ast
import gettext
import io
import json
import re
import xml.etree.ElementTree as ElementTree
import tempfile
import unittest
from pathlib import Path

from gnome_cde import __version__, cursors, i18n, terminal, wallpaper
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
    ("overview_fg", "overview"), ("overview_fg", "overview_card"),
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

    def test_terminal_colors_are_readable(self):
        for name, path in palettes().items():
            c = terminal.colors(load(path))
            background = Color.from_hex(c["background"])
            inks = {"foreground": c["foreground"], **{i: v for i, v in enumerate(c["ansi"]) if i}}
            for ink, value in inks.items():  # 0 est un fond, pas une encre
                with self.subTest(palette=name, ink=ink):
                    self.assertGreaterEqual(contrast(Color.from_hex(value), background), 4.45)
            self.assertGreaterEqual(contrast(Color.from_hex(c["foreground"]), Color.from_hex(c["selection"])), 4.45)

    def test_build_leaves_no_placeholder(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = build(palettes()["Broica"], Path(tmp) / "out")
            for path in out.rglob("*"):
                if path.is_file() and path.suffix != ".mo" and path.parent.name != "cursors":
                    if path.suffix == ".svg":
                        ElementTree.parse(path)
                    self.assertIsNone(re.search(r"\{\{|\}\}", path.read_text()), path)

    def test_cursors(self):
        shapes = cursors._shapes(derive(load(palettes()["Broica"]), False))
        self.assertLessEqual(set(cursors.ALIASES), set(shapes))
        for name, (frames, (x, y)) in shapes.items():
            with self.subTest(cursor=name):
                pixels = cursors.rasterize(frames[0], 32)
                self.assertEqual(len(pixels), 32 * 32 * 4)
                # Le point actif doit toucher le dessin, à un pixel près.
                near = [pixels[(row * 32 + col) * 4 + 3] for row in range(int(y) - 1, int(y) + 2)
                        for col in range(int(x) - 1, int(x) + 2)]
                self.assertGreater(max(near), 0)
                # Rien ne doit être rogné par le bord de l'image.
                edge = [pixels[(a * 32 + b) * 4 + 3] for i in range(32) for a, b in ((0, i), (31, i), (i, 0), (i, 31))]
                self.assertLess(max(edge), 200)

    def test_backdrops(self):
        colors = derive(load(palettes()["Crimson"]), True)
        for pattern in wallpaper.PATTERNS:
            with self.subTest(pattern=pattern):
                svg = wallpaper.render(colors, pattern)
                ElementTree.fromstring(svg)
                self.assertEqual(svg, wallpaper.render(colors, pattern))  # même tirage à chaque fois
                self.assertLess(len(svg), 300_000)

    def test_version(self):
        for name in ("extension", "panel", "menu"):
            metadata = json.loads((ROOT / name / "metadata.json").read_text())
            self.assertEqual(metadata["version-name"], __version__, name)
        self.assertIn(f"\n## {__version__}\n", (ROOT / "CHANGELOG.md").read_text())

    def test_translations_are_complete(self):
        used = {"Style Manager", "Palette, light or dark mode, and front panel"}  # .desktop
        for path in (ROOT / "gnome_cde").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_":
                    used.add(node.args[0].value)
        for name in ("panel", "menu"):
            used |= set(re.findall(r"\b_\('([^']+)'\)", (ROOT / name / "extension.js").read_text()))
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
