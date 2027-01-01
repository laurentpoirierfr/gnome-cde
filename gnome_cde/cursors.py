"""Thème de pointeurs Xcursor, dessiné et rastérisé sans dépendance.

Les formes sont décrites sur une grille de 32x32 pour une taille nominale de 24.
Un pointeur est une suite de couches (polygones, couleur) peintes dans l'ordre.
"""

import math
import os
import struct
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import accumulate

GRID = 32
SIZES = (24, 36, 48, 72)  # tailles nominales ; l'image fait 4/3 de plus
SUBROWS = 4


# --- Géométrie -------------------------------------------------------------

def _oriented(polygon):
    """Même sens de parcours partout : l'union se fait alors sans trou."""
    area = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]))
    return polygon if area >= 0 else polygon[::-1]


def _disc(x, y, r, n=16):
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _stroke(points, width, closed=False):
    """Trait à bouts ronds, sous forme de polygones."""
    r = width / 2
    polygons = [_disc(x, y, r) for x, y in points]
    ends = points[1:] + points[:1] if closed else points[1:]
    for (x1, y1), (x2, y2) in zip(points, ends):
        length = math.hypot(x2 - x1, y2 - y1)
        if length:
            dx, dy = (y2 - y1) / length * r, (x1 - x2) / length * r
            polygons.append([(x1 + dx, y1 + dy), (x2 + dx, y2 + dy), (x2 - dx, y2 - dy), (x1 - dx, y1 - dy)])
    return polygons


def _move(layers, scale=1, dx=0, dy=0, angle=0):
    """Agrandit autour de l'origine, tourne autour du centre, puis décale."""
    cos, sin, mid = math.cos(math.radians(angle)), math.sin(math.radians(angle)), GRID / 2

    def point(x, y):
        x, y = x - mid, y - mid
        x, y = x * cos - y * sin + mid, x * sin + y * cos + mid
        return x * scale + dx, y * scale + dy
    return [([[point(*p) for p in polygon] for polygon in polygons], color) for polygons, color in layers]


# --- Rastérisation ---------------------------------------------------------

def _coverage(polygons, size):
    """Couverture 0..1 de l'union : (ligne, première colonne, valeurs)."""
    scale = size / GRID
    edges = []
    for polygon in map(_oriented, polygons):
        for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
            if y1 != y2:
                winding = 1 if y1 < y2 else -1
                top, bottom = ((x1, y1), (x2, y2)) if y1 < y2 else ((x2, y2), (x1, y1))
                slope = (bottom[0] - top[0]) / (bottom[1] - top[1])
                edges.append((top[1] * scale, bottom[1] * scale, top[0] * scale, slope, winding))
    for row in range(size):
        near = [e for e in edges if e[0] < row + 1 and e[1] > row]
        if not near:
            continue
        # delta cumule les variations de couverture : un segment coûte deux écritures.
        delta = [0.0] * (size + 2)
        for sub in range(SUBROWS):
            y = row + (sub + 0.5) / SUBROWS
            hits = sorted((x + (y - top) * slope, w) for top, bottom, x, slope, w in near if top <= y < bottom)
            depth = 0
            for x, winding in hits:
                if depth == 0:
                    start = x
                depth += winding
                if depth == 0:
                    for position, sign in ((start, 1), (x, -1)):
                        position = min(max(position, 0), size)
                        cell = int(position)
                        part = position - cell
                        delta[cell] += sign * (1 - part) / SUBROWS
                        delta[cell + 1] += sign * part / SUBROWS
        # Ne rendre que l'étendue touchée, souvent une petite part de la ligne.
        touched = [i for i, change in enumerate(delta) if change]
        if touched:
            first = touched[0]
            yield row, first, list(accumulate(delta[first:min(touched[-1] + 1, size)]))


def rasterize(layers, size):
    """Pixels ARGB prémultipliés, petit-boutistes, comme les attend Xcursor."""
    clear = (0, 0, 0, 0)
    pixels = [clear] * (size * size)
    for polygons, color in layers:
        ink = [int(color[i:i + 2], 16) for i in (5, 3, 1)]  # bleu, vert, rouge
        full = (*ink, 255)
        for row, first, values in _coverage(polygons, size):
            for column, cover in enumerate(values, row * size + first):
                if cover > 0.996:
                    pixels[column] = full
                elif cover > 0.004:
                    b, g, r, a = pixels[column]
                    keep = 1 - cover
                    pixels[column] = (b * keep + ink[0] * cover, g * keep + ink[1] * cover,
                                      r * keep + ink[2] * cover, a * keep + 255 * cover)
    return b"".join(
        b"\0\0\0\0" if pixel is clear else bytes(map(round, pixel)) for pixel in pixels)


def encode(frames, hotspot, delay=0):
    """Fichier Xcursor : toutes les tailles de toutes les images."""
    chunks = []
    for nominal in SIZES:
        size = nominal * 4 // 3
        x, y = (min(size - 1, round(v * size / GRID)) for v in hotspot)
        for layers in frames:
            chunks.append((nominal, struct.pack("<9I", 36, 0xFFFD0002, nominal, 1, size, size, x, y, delay)
                           + rasterize(layers, size)))
    position = 16 + 12 * len(chunks)
    toc = b""
    for nominal, data in chunks:
        toc += struct.pack("<3I", 0xFFFD0002, nominal, position)
        position += len(data)
    return b"Xcur" + struct.pack("<3I", 16, 0x10000, len(chunks)) + toc + b"".join(d for _, d in chunks)


# --- Dessins ---------------------------------------------------------------

def _shapes(c):
    """Table nom -> (images, point actif)."""
    ink, paper, accent = c["cursor_ink"], c["cursor_paper"], c["cursor_accent"]

    def solid(polygon):
        """Forme pleine sombre, cernée de clair : lisible sur tout fond."""
        return [(_stroke(polygon, 3, closed=True), paper), ([polygon], ink)]

    def lines(*paths, color=ink, width=2.4):
        polygons = [p for path in paths for p in _stroke(path, width)]
        halo = [p for path in paths for p in _stroke(path, width + 2.8)]
        return [(halo, paper), (polygons, color)]

    def hand(fingers, palm, folds):
        """Main claire à contour sombre, pour que les doigts restent distincts."""
        def union(extra):
            return [p for a, b, w in fingers for p in _stroke([a, b], w + extra)] + [palm] + (
                _stroke(palm, extra, closed=True) if extra else [])
        return [(union(2.8), ink), (union(0), paper),
                ([p for path in folds for p in _stroke(path, 1.1)], ink)]

    arrow = solid([(5, 3), (5, 23.5), (9.9, 19.1), (13.3, 26.6), (17, 24.9), (13.7, 17.6), (20, 17.2)])

    def badge(*paths):
        return [([_disc(22.5, 23.5, 7.4, 28)], paper), ([_disc(22.5, 23.5, 6.2, 28)], accent),
                ([p for path in paths for p in _stroke(path, 1.9)], paper)]

    def hourglass(fall, angle=0):
        """`fall` : part du sable déjà tombée, de 0 à 1."""
        def half(y):  # demi-largeur intérieure du verre à la hauteur y
            return 0.9 + abs(y - 16) / 9 * 5.2
        top, heap = 8 + 7.5 * fall, 24.8 - 7 * fall
        layers = [
            (_stroke([(9, 6), (23, 6)], 5.4) + _stroke([(9, 26), (23, 26)], 5.4)
             + _stroke([(10, 7), (22, 7), (16.9, 16), (22, 25), (10, 25), (15.1, 16)], 4.2, closed=True), paper),
            (_stroke([(10.2, 7), (21.8, 7), (16.9, 16), (21.8, 25), (10.2, 25), (15.1, 16)], 1.8, closed=True), ink),
            ([[(10.6, 7), (21.4, 7), (16.6, 16), (15.4, 16)], [(15.4, 16), (16.6, 16), (21.4, 25), (10.6, 25)]], paper),
        ]
        if fall < 1:
            layers.append(([[(16 - half(top) + .6, top), (16 + half(top) - .6, top), (16.5, 15.8), (15.5, 15.8)]], accent))
            layers.append((_stroke([(16, 15), (16, 24)], 1), accent))
        if fall > 0:
            layers.append(([[(16, heap), (21, 24.8), (11, 24.8)]], accent))
        layers.append((_stroke([(9, 6), (23, 6)], 2.8) + _stroke([(9, 26), (23, 26)], 2.8), ink))
        return _move(layers, angle=angle)

    steps = [hourglass(i / 8) for i in range(9)] + [hourglass(1, angle) for angle in (45, 90, 135)]
    # Poignées Motif : une flèche pousse vers le bord ou le coin qu'on déplace.
    edge = lines([(8, 6), (24, 6)], width=3.2) + lines([(16, 26), (16, 12)], [(10.5, 17), (16, 11.5), (21.5, 17)])
    corner = (lines([(6, 17), (6, 6), (17, 6)], width=3.2)
              + lines([(25, 25), (12, 12)], [(12, 19.5), (11.8, 11.8), (19.5, 12)]))
    double = lines([(16, 4.5), (16, 27.5)], [(11, 9.5), (16, 4.5), (21, 9.5)], [(11, 22.5), (16, 27.5), (21, 22.5)])
    split = double + lines([(7, 16), (25, 16)], width=3.2)
    cross = double + _move(double, angle=90, dx=0)
    cross += [(_stroke([(16, 4.5), (16, 27.5)], 2.4), ink)]
    beam = lines([(12, 5), (16, 7), (20, 5)], [(16, 7), (16, 25)], [(12, 27), (16, 25), (20, 27)], width=2)
    lens = [(_stroke([(20, 20), (26.5, 26.5)], 6.4), paper), ([_disc(13.5, 13.5, 10.6, 36)], paper),
            (_stroke([(20, 20), (26.5, 26.5)], 3.6), ink), ([_disc(13.5, 13.5, 9.2, 36)], ink),
            ([_disc(13.5, 13.5, 6.8, 36)], paper)]
    minus, plus = [(10.3, 13.5), (16.7, 13.5)], [(13.5, 10.3), (13.5, 16.7)]
    ban = [([_disc(16, 16, 12, 40)], paper), ([_disc(16, 16, 10.6, 40)], "#b3261e"), ([_disc(16, 16, 7, 36)], paper),
           (_stroke([(10.5, 10.5), (21.5, 21.5)], 3.4), "#b3261e")]

    pointing = hand([((12.5, 5), (12.5, 18), 4), ((16.7, 12), (16.7, 18), 4), ((20.7, 13), (20.7, 19), 3.8),
                     ((24.2, 15), (24.2, 20), 3.2), ((7.2, 16.5), (11.5, 22), 3.8)],
                    [(10.5, 16), (25.8, 17.5), (25.6, 22), (23, 27.5), (13.5, 27.5), (9.5, 22)],
                    [[(14.7, 12.5), (14.7, 17)], [(18.8, 13.5), (18.8, 17.5)], [(22.6, 15), (22.6, 18)]])
    palm = [(9.5, 16), (25, 16), (25, 21), (22, 27.5), (13, 27.5), (9, 22)]
    opened = hand([((11, 7.5), (11.5, 18), 3.6), ((15.3, 5.5), (15.3, 18), 3.6), ((19.4, 6.5), (19.3, 18), 3.6),
                   ((23.4, 9.5), (23.1, 18), 3.4), ((5.8, 16), (11, 22.5), 3.6)], palm,
                  [[(13.3, 9.5), (13.3, 16.5)], [(17.3, 8.5), (17.3, 16.5)], [(21.3, 9.5), (21.3, 16.5)]])
    closed = hand([((11, 13), (11.5, 18), 3.6), ((15.3, 12), (15.3, 18), 3.6), ((19.4, 12.3), (19.3, 18), 3.6),
                   ((23.4, 13.8), (23.1, 18), 3.4), ((8.3, 18), (11, 22), 3.6)], palm,
                  [[(13.3, 13), (13.3, 16.5)], [(17.3, 12.5), (17.3, 16.5)], [(21.3, 13.5), (21.3, 16.5)]])

    shapes = {
        "default": ([arrow], (4, 2)),
        "pointer": ([pointing], (12.5, 3)),
        "grab": ([opened], (16, 16)), "grabbing": ([closed], (16, 16)),
        "text": ([beam], (16, 16)), "vertical-text": ([_move(beam, angle=90)], (16, 16)),
        "wait": (steps, (16, 16)),
        "progress": ([arrow + _move(s, 0.56, 14, 13.5) for s in steps], (4, 2)),
        "help": ([arrow + badge([(20.3, 21.8), (21, 20.3), (22.6, 19.8), (24.3, 20.6), (24.3, 22.2), (22.5, 23.8), (22.5, 24.6)],
                                [(22.5, 27.2), (22.5, 27.3)])], (4, 2)),
        "copy": ([arrow + badge([(19.5, 23.5), (25.5, 23.5)], [(22.5, 20.5), (22.5, 26.5)])], (4, 2)),
        "alias": ([arrow + badge([(20, 26), (20.3, 23), (25, 22.5)], [(22.8, 20), (25.3, 22.5), (22.8, 25)])], (4, 2)),
        "context-menu": ([arrow + badge([(20, 21.2), (25, 21.2)], [(20, 23.7), (25, 23.7)], [(20, 26.2), (25, 26.2)])], (4, 2)),
        "crosshair": ([lines([(16, 5), (16, 27)], [(5, 16), (27, 16)], width=1.8)], (16, 16)),
        "cell": ([lines([(16, 8), (16, 24)], [(8, 16), (24, 16)], width=4.4)], (16, 16)),
        "move": ([cross], (16, 16)),
        "not-allowed": ([ban], (16, 16)),
        "zoom-in": ([lens + [(_stroke(minus, 2) + _stroke(plus, 2), accent)]], (13.5, 13.5)),
        "zoom-out": ([lens + [(_stroke(minus, 2), accent)]], (13.5, 13.5)),
        "ns-resize": ([double], (16, 16)), "ew-resize": ([_move(double, angle=90)], (16, 16)),
        "nesw-resize": ([_move(double, angle=45)], (16, 16)), "nwse-resize": ([_move(double, angle=-45)], (16, 16)),
        "row-resize": ([split], (16, 16)), "col-resize": ([_move(split, angle=90)], (16, 16)),
    }
    for turn, (side, angle) in enumerate((("n", "nw"), ("e", "ne"), ("s", "se"), ("w", "sw"))):
        spot_edge = ((16, 6), (26, 16), (16, 26), (6, 16))[turn]
        spot_corner = ((6, 6), (26, 6), (26, 26), (6, 26))[turn]
        shapes[f"{side}-resize"] = ([_move(edge, angle=90 * turn)], spot_edge)
        shapes[f"{angle}-resize"] = ([_move(corner, angle=90 * turn)], spot_corner)
    return shapes


# Noms historiques de X11, encore demandés par des applications.
ALIASES = {
    "default": "left_ptr arrow top_left_arrow", "pointer": "hand hand1 hand2 pointing_hand",
    "grab": "openhand", "grabbing": "closedhand dnd-move", "text": "xterm ibeam",
    "wait": "watch", "progress": "left_ptr_watch half-busy", "help": "question_arrow whats_this left_ptr_help",
    "copy": "dnd-copy", "alias": "link dnd-link", "crosshair": "cross tcross", "cell": "plus",
    "move": "fleur all-scroll size_all pointer-move", "not-allowed": "no-drop dnd-no-drop crossed_circle forbidden circle",
    "ns-resize": "sb_v_double_arrow v_double_arrow size_ver", "ew-resize": "sb_h_double_arrow h_double_arrow size_hor",
    "nesw-resize": "fd_double_arrow size_bdiag", "nwse-resize": "bd_double_arrow size_fdiag",
    "row-resize": "split_v", "col-resize": "split_h",
    "n-resize": "top_side", "s-resize": "bottom_side", "e-resize": "right_side", "w-resize": "left_side",
    "nw-resize": "top_left_corner ul_angle", "ne-resize": "top_right_corner ur_angle",
    "se-resize": "bottom_right_corner lr_angle", "sw-resize": "bottom_left_corner ll_angle",
}


def render(c):
    """Table nom -> contenu Xcursor, hors alias."""
    # Les animations d'abord : ce sont les plus longues, les autres combleront.
    names = sorted(_shapes(c), key=lambda name: name not in ("wait", "progress"))
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
        return dict(zip(names, pool.map(partial(_render_one, c), names)))


def _render_one(c, name):
    frames, hotspot = _shapes(c)[name]
    return encode(frames, hotspot, 110 if len(frames) > 1 else 0)
