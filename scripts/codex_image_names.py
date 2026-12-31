#!/usr/bin/env python3
"""Regola dei nomi delle immagini sotto Content/Codex/ (vedi «Codex Image Names»
nel file delle istruzioni).

Modulo condiviso, senza dipendenze, da due consumatori:
  - scripts/rename_codex_images.py ricava i nomi dalle didascalie;
  - scripts/validate_content_indexes.py (check 12) verifica che i nomi
    esistenti rispettino la regola e coincidano con il foglio della didascalia.

La didascalia e' la fonte: il nome ne deriva, mai il contrario.

Dopo il foglio il nome puo' portare il suffisso «-<incisore o editore><anno>» o
«-<anno>» della riproduzione antica da cui viene l'immagine: f001r-mai1835,
f044v-1895.
"""
import re

DEFAULT_WIDTH = 3
WIDTH = {"Codex-Amiatinus": 4}

# Conflitti di foglio aperti nelle schede: due didascalie rivendicano lo stesso
# foglio senza essere dettaglio o seconda fonte. Il file resta col nome che ha,
# il controllo lo salta, finche' la scheda non decide (vedi pending-checks).
OPEN_CONFLICTS = set()

# Codici dispersi: i fogli conservati fuori dalla biblioteca principale della
# scheda portano un prefisso di collezione davanti al foglio, perche' hanno una
# foliazione propria (Vienna, Cod. Theol. gr. 31, ff. 25-26 non sono i ff. 25-26
# di San Pietroburgo). Il prefisso puo' anche distinguere due manoscritti
# trattati nella stessa scheda (il codice del Rupertsberg e quello di Salem
# degli Scivias). Prefisso -> parola che la didascalia deve contenere.
COLLECTIONS = {
    "Codex-Petropolitanus-Purpureus": {"london": "London", "vienna": "Vienna"},
    "Scivias-of-Hildegard-of-Bingen": {"rupertsberg": "Rupertsberg", "salem": "Salem"},
}

LABELS = ("cover-front", "cover-back", "spine", "binding", "shrine", "satchel")
CONTEXT_RE = r"context-[a-z0-9]+(?:-[a-z0-9]+)*"

FOL = r"(?:fols?\.?|folios?)"
OPENING_RE = re.compile(FOL + r"\s*(\d+)([rv])\s*[-–]\s*(\d+)([rv])\b", re.I)
LEAF_RE = re.compile(FOL + r"\s*(\d+)(bis\s*)?([rv])\b", re.I)
ROMAN_RE = re.compile(r"\bfols?\.?\s*([IVXLC]+)([rv])\b")
PAGE_RE = re.compile(r"\bpp?\.\s*(\d+)\b", re.I)
RANGE_RE = re.compile(FOL + r"\s*(\d+)\s*[-–]\s*(\d+)\b", re.I)


def slug_of(basename):
    return basename.lower()


def width_of(basename):
    return WIDTH.get(basename, DEFAULT_WIDTH)


def locator_from_caption(caption, width):
    """Il luogo del foglio nella didascalia, nella forma dei nomi, o None."""
    text = re.sub(r"<[^>]+>", "", caption)
    m = OPENING_RE.search(text)
    if m:
        return f"f{int(m[1]):0{width}d}{m[2].lower()}-{int(m[3]):0{width}d}{m[4].lower()}"
    m = LEAF_RE.search(text)
    if m:
        return f"f{int(m[1]):0{width}d}{'bis' if m[2] else ''}{m[3].lower()}"
    m = ROMAN_RE.search(text)
    if m:
        return f"f-{m[1].lower()}-{m[2]}"
    m = PAGE_RE.search(text)
    if m:
        return f"p{int(m[1]):0{width}d}"
    m = RANGE_RE.search(text)
    if m:
        return f"f{int(m[1]):0{width}d}-{int(m[2]):0{width}d}"
    return None


def name_re(basename):
    slug = re.escape(slug_of(basename))
    return re.compile(
        rf"^{slug}-(?:(?:(?P<coll>[a-z]+)-)?(?P<loc>f\d+(?:bis)?[rv](?:-\d+[rv])?|f-[ivxlc]+-[rv]|f\d+-\d+|p\d+)"
        rf"(?P<suf>(?:-d\d{{2}}|-alt)*(?:-(?:[a-z]+)?1[5-9]\d{{2}})?)"
        rf"|(?P<label>{'|'.join(LABELS)}|{CONTEXT_RE})|(?P<num>\d{{2}}))"
        rf"\.(?:jpe?g|png|webp|mp4)$"
    )


def check_name(basename, folder, filename, caption):
    """Messaggio di errore, o None se il nome rispetta la regola."""
    if (basename, filename) in OPEN_CONFLICTS:
        return None
    if folder != basename:
        return f"cartella '{folder}' invece di '{basename}'"
    m = name_re(basename).match(filename)
    if not m:
        return f"'{filename}' non rispetta la forma {slug_of(basename)}-<foglio|etichetta>"
    if m["coll"]:
        place = COLLECTIONS.get(basename, {}).get(m["coll"])
        if place is None:
            return f"'{filename}': prefisso di collezione '{m['coll']}' non elencato per {basename}"
        if place not in re.sub(r"<[^>]+>", "", caption):
            return f"'{filename}': la didascalia non nomina {place}"
    if m["label"] and m["label"].startswith("context-"):
        return None  # immagine di un altro manoscritto: il foglio in didascalia non è di questo codice
    expected = locator_from_caption(caption, width_of(basename))
    if expected is None:
        if m["loc"]:
            return f"'{filename}' nomina un foglio, la didascalia no"
        return None
    if not m["loc"]:
        return f"la didascalia dice {expected}, il nome no"
    if m["loc"] != expected:
        return f"la didascalia dice {expected}, il nome {m['loc']}"
    return None
