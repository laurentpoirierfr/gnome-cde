"""Traductions gettext, lues directement dans po/*.po : aucun outil requis.

Les textes sources sont en anglais. Ajouter une langue = ajouter po/<code>.po.
"""

import ast
import gettext
import io
import os
import struct
from pathlib import Path

PO = Path(__file__).resolve().parent.parent / "po"
DOMAIN = "gnome-cde"


def parse(path):
    """Table msgid -> msgstr. Couvre ce qu'on emploie : ni pluriels, ni contextes."""
    entries, field, current = {}, None, {}

    def flush():
        if current.get("msgstr"):
            entries[current["msgid"]] = current["msgstr"]

    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        keyword, _, rest = line.partition(" ")
        if keyword in ("msgid", "msgstr"):
            if keyword == "msgid":
                flush()
                current = {}
            field, line = keyword, rest
            current[field] = ""
        elif not line.startswith('"'):
            raise ValueError(f"{path}: unsupported line {line!r}")
        current[field] += ast.literal_eval(line)
    flush()
    return entries


def compile_mo(entries):
    """Contenu binaire d'un fichier .mo, le format que lit aussi GNOME Shell."""
    pairs = [(k.encode(), v.encode()) for k, v in sorted(entries.items(), key=lambda e: e[0].encode())]
    offset = 28 + 16 * len(pairs)
    tables, data = [], b""
    for column in (0, 1):
        for pair in pairs:
            tables.append(struct.pack("<II", len(pair[column]), offset + len(data)))
            data += pair[column] + b"\0"
    header = struct.pack("<7I", 0x950412DE, 0, len(pairs), 28, 28 + 8 * len(pairs), 0, 0)
    return header + b"".join(tables) + data


def catalogs():
    return {path.stem: parse(path) for path in sorted(PO.glob("*.po"))}


def _wanted_languages():
    """Codes demandés par l'environnement, selon les règles de gettext."""
    locale = next((os.environ[v] for v in ("LC_ALL", "LC_MESSAGES", "LANG") if os.environ.get(v)), "C")
    if locale.partition(".")[0] in ("C", "POSIX"):
        return
    for name in (*os.environ.get("LANGUAGE", "").split(":"), locale):
        name = name.partition(".")[0].partition("@")[0]
        if name:
            yield name
            yield name.partition("_")[0]


def _load():
    for name in _wanted_languages():
        if name == "en":
            break
        if (PO / f"{name}.po").is_file():
            return gettext.GNUTranslations(io.BytesIO(compile_mo(parse(PO / f"{name}.po"))))
    return gettext.NullTranslations()


_ = _load().gettext
