"""Fonds d'écran SVG : le tramage des fonds CDE, redessiné en vectoriel."""

# Matrice de Bayer 4x4 : ordre d'allumage des points quand la trame se densifie.
_BAYER = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
WIDTH, HEIGHT, DOT = 3840, 2160, 10


def render(colors):
    """Dégradé tramé de wall_b (haut) vers wall_a (bas)."""
    tile = DOT * 4
    band = HEIGHT // tile // 17 * tile
    defs, bands = [], []
    for level in range(1, 16):
        dots = "".join(
            f'<rect x="{i % 4 * DOT}" y="{i // 4 * DOT}" width="{DOT}" height="{DOT}"/>'
            for i, rank in enumerate(_BAYER) if rank < level
        )
        defs.append(
            f'<pattern id="t{level}" width="{tile}" height="{tile}" '
            f'patternUnits="userSpaceOnUse"><g fill="{colors["wall_a"]}">{dots}</g></pattern>'
        )
        bands.append(
            f'<rect y="{band * level}" width="{WIDTH}" height="{band}" fill="url(#t{level})"/>'
        )
    bands.append(
        f'<rect y="{band * 16}" width="{WIDTH}" height="{HEIGHT - band * 16}" '
        f'fill="{colors["wall_a"]}"/>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" shape-rendering="crispEdges">\n'
        f'<defs>{"".join(defs)}</defs>\n'
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{colors["wall_b"]}"/>\n'
        + "\n".join(bands) + "\n</svg>\n"
    )
