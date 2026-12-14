#!/usr/bin/env python3
"""
build_last_updated.py

Scrive _data/last_updated.json: per ogni scheda .md sotto Content/ (tranne
Content/prompts/) la data dell'ultimo commit che ha toccato il file, nella
forma AAAA-MM-GG. I layout entry.html e papers-entry.html la leggono come
site.data.last_updated[page.path] e la mostrano in fondo alla scheda,
«Last updated: 14 December 2026».

PERCHE' UNO SCRIPT E NON UN PLUGIN
    La gem github-pages impone safe: true e un plugins_dir casuale: un
    Generator in _plugins/ non verrebbe mai caricato. _data/ invece si legge
    anche in modalita' safe.

UNA SOLA CHIAMATA A GIT
    git log --name-only -z -- Content percorre la storia dal commit piu'
    recente al piu' vecchio: la prima volta che un file compare e' il suo
    ultimo commit. Equivale a `git log -1 --format=%cs -- <file>` per ogni
    file, ma costa una chiamata sola (pochi centesimi di secondo).
    -z: nomi senza virgolette ne' escape (spazi, accenti come Niccolo').

IL FILE NON SI COMMITTA
    _data/last_updated.json e' in .gitignore: e' un prodotto della build,
    come _site/. Se fosse tracciato, ogni pubblicazione lo cambierebbe e
    servirebbe un commit in piu'.

QUANDO MANCA QUALCOSA
    git assente, cartella che non e' un repository, nessun commit: lo
    script scrive un dizionario vuoto, avvisa su stderr ed esce con 0.
    Le schede non ancora committate non sono nel dizionario, ne' quelle
    cancellate o rinominate (conta solo il nome attuale). In tutti questi
    casi il layout non mostra la riga, e la build non fallisce.

USO
    python3 scripts/build_last_updated.py
Eseguire dalla radice del repo (publish.sh lo chiama subito prima della build).
"""

import json
import re
import subprocess
import sys
from pathlib import Path

OUT = Path("_data/last_updated.json")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def collect():
    try:
        res = subprocess.run(
            ["git", "-c", "core.quotepath=false", "log",
             "--format=%x00%cs", "--name-only", "-z", "--", "Content"],
            capture_output=True, check=True,
        )
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"build_last_updated: date da git non disponibili ({e}); nessuna riga «Last updated»", file=sys.stderr)
        return {}
    dates = {}
    current = None
    tokens = res.stdout.decode("utf-8", errors="replace").split("\0")
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == "" and i + 1 < len(tokens) and DATE_RE.match(tokens[i + 1]):
            current = tokens[i + 1]
            i += 2
            continue
        name = tok.lstrip("\n")
        if (current and name.startswith("Content/") and name.endswith(".md")
                and not name.startswith("Content/prompts/") and Path(name).is_file()):
            dates.setdefault(name, current)
        i += 1
    return dates


def main():
    dates = collect()
    OUT.parent.mkdir(exist_ok=True)
    text = json.dumps(dict(sorted(dates.items())), ensure_ascii=False, indent=0) + "\n"
    OUT.write_text(text, encoding="utf-8")
    print(f"build_last_updated: {len(dates)} schede datate in {OUT}")


if __name__ == "__main__":
    main()
