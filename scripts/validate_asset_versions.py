#!/usr/bin/env python3
"""
validate_asset_versions.py

Verifica che il numero di versione ?v= degli script e dei fogli di stile
locali corrisponda al file: il valore deve essere uguale ai primi 8 caratteri
dell'md5 del file servito.

Contesto: l'11 dicembre 2026 la pagina Artists e' rimasta vuota in Safari.
L'HTML era nuovo, lo script era quello vecchio rimasto in cache (_headers:
max-age=600). La cura e' artists-directory.js?v=<md5>: quando lo script
cambia cambia anche l'URL, e il browser non puo' usare la copia vecchia.
Il numero pero' si aggiorna a mano; se lo script cambia e il numero no, la
protezione sparisce senza che nulla lo dica. Questo controllo lo dice.

Dove guarda: le pagine di primo livello (*.html, *.md nella radice) e i
layout in _layouts/. Legge i <script src> e i <link rel="stylesheet" href>
che puntano a un file del sito e portano ?v=. Le risorse senza ?v= e quelle
esterne (http:, https:, //) le ignora. Un percorso scritto come
{{ '/assets/...' | relative_url }}?v=... si legge dal letterale fra apici;
altre espressioni Liquid si ignorano.

USCITA
    exit 0  ogni ?v= coincide con l'md5 del suo file
    exit 1  almeno uno diverge, o il file non esiste

USO
    python3 scripts/validate_asset_versions.py
Eseguire dalla radice del repo.
"""

import hashlib
import re
import sys
from pathlib import Path

TAG_RE = re.compile(r"<(script|link)\b([^>]*)>", re.IGNORECASE | re.DOTALL)
ATTR_RE = re.compile(r"""\b([a-zA-Z-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.DOTALL)
LIQUID_PATH_RE = re.compile(r"""^\{\{\s*['"]([^'"]+)['"]\s*\|\s*(?:relative_url|absolute_url)\s*\}\}(.*)$""")
VERSION_RE = re.compile(r"(?:^|&)v=([^&#]*)")


def attrs(raw):
    return {m.group(1).lower(): (m.group(2) if m.group(2) is not None else m.group(3))
            for m in ATTR_RE.finditer(raw)}


def references(text):
    """(tipo, url) per ogni script o foglio di stile con src/href."""
    for m in TAG_RE.finditer(text):
        kind = m.group(1).lower()
        a = attrs(m.group(2))
        if kind == "script" and a.get("src"):
            yield a["src"]
        elif kind == "link" and "stylesheet" in (a.get("rel") or "").lower().split() and a.get("href"):
            yield a["href"]


def local_versioned(url):
    """(percorso, versione) se l'URL e' locale e porta ?v=, altrimenti None."""
    url = url.strip()
    lm = LIQUID_PATH_RE.match(url)
    if lm:
        url = lm.group(1) + lm.group(2).strip()
    elif "{{" in url or "{%" in url:
        return None
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", url) or url.startswith("//"):
        return None
    url = url.split("#", 1)[0]
    if "?" not in url:
        return None
    path, query = url.split("?", 1)
    vm = VERSION_RE.search(query)
    if not vm:
        return None
    return path, vm.group(1)


def check(root):
    """Lista dei messaggi d'errore; vuota se tutto torna. Secondo valore: risorse controllate."""
    root = Path(root)
    pages = sorted(root.glob("*.html")) + sorted(root.glob("*.md")) + sorted((root / "_layouts").glob("*.html"))
    errors, checked = [], 0
    for page in pages:
        rel = page.relative_to(root).as_posix()
        text = page.read_text(encoding="utf-8", errors="replace")
        for url in references(text):
            found = local_versioned(url)
            if not found:
                continue
            path, version = found
            checked += 1
            name = Path(path).name
            target = root / path.lstrip("/")
            if not target.is_file():
                errors.append(f"{rel}: {name}?v={version} ma il file {path} non esiste")
                continue
            digest = hashlib.md5(target.read_bytes()).hexdigest()
            if version != digest[:8]:
                errors.append(f"{rel}: {name}?v={version} ma l'md5 del file comincia con {digest[:8]}")
    return errors, checked


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    errors, checked = check(root)
    for e in errors:
        print(e)
    if errors:
        print(f"FALLITO: {len(errors)} numeri di versione su {checked} non coincidono con il file "
              "(aggiorna ?v= ai primi 8 caratteri dell'md5)")
        return 1
    print(f"OK: {checked} risorse con ?v= coincidono con l'md5 del file")
    return 0


if __name__ == "__main__":
    sys.exit(main())
