"""Conversions sRGB <-> OKLCH et contraste WCAG, sans dépendance."""

import math
from dataclasses import dataclass


def _to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _to_gamma(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _oklch_to_linear(l, c, h):
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    x = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    y = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    z = (l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z,
        -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z,
        -0.0041960863 * x - 0.7034186147 * y + 1.7076147010 * z,
    )


@dataclass(frozen=True)
class Color:
    """Couleur OKLCH : clarté 0..1, chroma 0..~0.4, teinte en degrés."""

    l: float
    c: float
    h: float

    @classmethod
    def from_hex(cls, text):
        r, g, b = (_to_linear(int(text[i:i + 2], 16) / 255) for i in (1, 3, 5))
        x = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
        y = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
        z = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
        a = 1.9779984951 * x - 2.4285922050 * y + 0.4505937099 * z
        b = 0.0259040371 * x + 0.7827717662 * y - 0.8086757660 * z
        return cls(
            0.2104542553 * x + 0.7936177850 * y - 0.0040720468 * z,
            math.hypot(a, b),
            math.degrees(math.atan2(b, a)) % 360,
        )

    def with_(self, l=None, max_c=None):
        """Change la clarté et plafonne la chroma, à teinte constante."""
        return Color(
            self.l if l is None else l,
            self.c if max_c is None else min(self.c, max_c),
            self.h,
        )

    def linear_rgb(self):
        """RVB linéaire, en réduisant la chroma tant qu'on sort du gamut."""
        c = self.c
        while True:
            rgb = _oklch_to_linear(self.l, c, self.h)
            if c <= 0 or all(-1e-4 <= v <= 1 + 1e-4 for v in rgb):
                return tuple(min(1.0, max(0.0, v)) for v in rgb)
            c = max(0.0, c - 0.004)

    def hex(self):
        return "#" + "".join(
            f"{round(_to_gamma(v) * 255):02x}" for v in self.linear_rgb()
        )

    def luminance(self):
        r, g, b = self.linear_rgb()
        return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((a.luminance(), b.luminance()), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def text_on(background):
    """Encre claire ou sombre, teintée comme le fond : la plus lisible."""
    inks = (background.with_(l=0.17, max_c=0.02), background.with_(l=0.985, max_c=0.006))
    return max(inks, key=lambda ink: contrast(ink, background))


def readable(color, backgrounds, ratio=4.5):
    """Écarte la clarté de `color` des fonds jusqu'au contraste demandé."""
    step = 0.01 if backgrounds[0].l < 0.5 else -0.01
    while 0.02 < color.l < 0.98 and min(contrast(color, b) for b in backgrounds) < ratio:
        color = color.with_(l=color.l + step)
    return color
