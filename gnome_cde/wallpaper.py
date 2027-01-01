"""Fonds d'écran SVG : les motifs de CDE, redessinés en vectoriel."""

import math
import random

# Matrice de Bayer 4x4 : ordre d'allumage des points quand la trame se densifie.
_BAYER = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
WIDTH, HEIGHT, DOT = 3840, 2160, 10


def _path(segments):
    return "".join(f"M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" for x1, y1, x2, y2 in segments)


def _engrave(path, c, width=4):
    """Trait gravé : un sillon sombre et son arête éclairée."""
    return (f'<g fill="none" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{path}" stroke="{c["wall_glint"]}" transform="translate({width} {width})"/>'
            f'<path d="{path}" stroke="{c["wall_line"]}"/></g>')


def _gradient(c, width, height):
    """Dégradé tramé de wall_b (haut) vers wall_a (bas)."""
    tile = DOT * 4
    band = height // tile // 17 * tile
    defs, bands = [], []
    for level in range(1, 16):
        dots = "".join(
            f'<rect x="{i % 4 * DOT}" y="{i // 4 * DOT}" width="{DOT}" height="{DOT}"/>'
            for i, rank in enumerate(_BAYER) if rank < level
        )
        defs.append(
            f'<pattern id="t{level}" width="{tile}" height="{tile}" '
            f'patternUnits="userSpaceOnUse"><g fill="{c["wall_a"]}">{dots}</g></pattern>'
        )
        bands.append(
            f'<rect y="{band * level}" width="{width}" height="{band}" fill="url(#t{level})"/>'
        )
    bands.append(
        f'<rect y="{band * 16}" width="{width}" height="{height - band * 16}" '
        f'fill="{c["wall_a"]}"/>'
    )
    return (f'<defs>{"".join(defs)}</defs>\n<rect width="{width}" height="{height}" fill="{c["wall_b"]}"/>\n'
            f'<g shape-rendering="crispEdges">{"".join(bands)}</g>')


def _paver(c, width, height):
    """Pavés faits de trois hexagones ; seuls leurs contours sont tracés."""
    side = 72
    dx, dy = side * math.sqrt(3), side * 1.5

    def stone(q, r):
        return ((q, r), (q - 1, r), (q, r - 1))[(q - r) % 3]
    lines, tints = [], ([], [])
    for r in range(-1, int(height / dy) + 2):
        for column in range(-1, int(width / dx) + 2):
            q = column - r // 2
            x, y = (q + r / 2) * dx, r * dy
            corners = [(x + side * math.sin(math.radians(a)), y - side * math.cos(math.radians(a)))
                       for a in range(0, 360, 60)]
            # Trois côtés suffisent : les autres appartiennent aux voisins.
            for i, (nq, nr) in ((0, (q + 1, r - 1)), (1, (q + 1, r)), (2, (q, r + 1))):
                if stone(q, r) != stone(nq, nr):
                    lines.append((*corners[i], *corners[i + 1]))
            tone = random.Random(str(stone(q, r))).randrange(4)
            if tone < 2:
                tints[tone].append("M" + "L".join(f"{px:.1f} {py:.1f}" for px, py in corners) + "Z")
    return (f'<path d="{"".join(tints[0])}" fill="{c["wall_glint"]}" opacity=".22"/>'
            f'<path d="{"".join(tints[1])}" fill="{c["wall_line"]}" opacity=".16"/>' + _engrave(_path(lines), c))


def _lattice(c, width, height):
    """Treillis en diagonale, avec un losange à chaque croisement."""
    step = 160
    lines, knots, hearts = [], [], []
    for x in range(-height // (step * 2) * step * 2, width + height, step * 2):
        lines += [(x, 0, x + height, height), (x, 0, x - height, height)]
    for row in range(height // step + 2):
        for x in range(row % 2 * step, width + step, step * 2):
            for size, out in ((30, knots), (12, hearts)):
                out.append(f"M{x} {row * step - size}l{size} {size}l-{size} {size}l-{size} -{size}z")
    return (_engrave(_path(lines), c) + _engrave("".join(knots), c)
            + f'<path d="{"".join(knots)}" fill="{c["wall_a"]}"/>'
            + f'<path d="{"".join(hearts)}" fill="{c["wall_line"]}"/>')


def _weave(c, width, height):
    """Vannerie : des brins par trois, tantôt dans un sens, tantôt dans l'autre."""
    cell, reach = 132, math.hypot(width, height) / 2
    count = int(reach / cell) + 1
    strands = []
    for i in range(-count, count):
        for j in range(-count, count):
            # Ne garder que les brins visibles une fois la trame tournée de 45°.
            x, y = (i + .5) * cell, (j + .5) * cell
            if abs(x - y) * math.sqrt(.5) > width / 2 + cell or abs(x + y) * math.sqrt(.5) > height / 2 + cell:
                continue
            for k in (-1, 0, 1):
                near, far, off = -cell / 2 + 20, cell / 2 - 20, k * cell / 3
                strands.append((x + near, y + off, x + far, y + off) if (i + j) % 2 else
                               (x + off, y + near, x + off, y + far))
    path = _path(strands)
    layers = "".join(f'<path d="{path}" stroke="{c[color]}" stroke-width="{size}" opacity="{alpha}" '
                     f'transform="translate({shift} 0)"/>'
                     for color, size, alpha, shift in (("wall_line", 32, .8, 3), ("wall_glint", 30, .8, -1),
                                                       ("wall_a", 27, 1, 1)))
    return (f'<g fill="none" stroke-linecap="round" transform="translate({width / 2} {height / 2}) rotate(45)">'
            f'{layers}</g>')


def _drops(c, width, height):
    """Gouttes d'eau, des grosses aux petites, sans qu'elles se touchent."""
    dice, placed = random.Random(1993), []
    grid = {}
    for radius, count in ((58, 40), (38, 120), (22, 420), (11, 1100), (6, 1600)):
        for _try in range(round(count * width * height / (WIDTH * HEIGHT))):
            x, y, r = dice.uniform(0, width), dice.uniform(0, height), radius * dice.uniform(.75, 1.15)
            cells = [(int(x // 150) + i, int(y // 150) + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
            if all(math.hypot(x - a, y - b) > r + s + 8 for cell in cells for a, b, s in grid.get(cell, ())):
                grid.setdefault(cells[4], []).append((x, y, r))
                placed.append(f'<use href="#d" transform="translate({x:.0f} {y:.0f}) scale({r / 50:.2f})"/>')
    return (f'<defs><linearGradient id="w" x1=".2" y1="0" x2=".8" y2="1"><stop stop-color="{c["wall_line"]}"/>'
            f'<stop offset=".55" stop-color="{c["wall_a"]}"/><stop offset="1" stop-color="{c["wall_glint"]}"/></linearGradient>'
            f'<g id="d"><ellipse cx="6" cy="10" rx="50" ry="49" fill="{c["wall_line"]}" fill-opacity=".55"/>'
            f'<circle r="50" fill="url(#w)"/><ellipse cx="-17" cy="-21" rx="13" ry="8" fill="{c["wall_glint"]}" '
            f'transform="rotate(-45 -17 -21)"/></g></defs>{"".join(placed)}')


PATTERNS = {"gradient": _gradient, "paver": _paver, "lattice": _lattice, "weave": _weave, "drops": _drops}


def render(colors, pattern="gradient", width=WIDTH, height=HEIGHT):
    """Fond complet ; une taille plus petite en montre un extrait à la même échelle."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">\n'
        f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{colors["wall_b"]}"/>'
        f'<stop offset="1" stop-color="{colors["wall_a"]}"/></linearGradient></defs>\n'
        f'<rect width="{width}" height="{height}" fill="url(#sky)"/>\n'
        f'{PATTERNS[pattern](colors, width, height)}\n</svg>\n'
    )
