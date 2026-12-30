#!/usr/bin/env python3
"""
update_home_counts.py

Riscrive in index.html il numero di schede di ogni sezione.

I numeri sono testo dentro elementi con data-count, per esempio
<span data-count="artists">188</span>: si leggono anche senza JavaScript, e
questo script li aggiorna a ogni pubblicazione (publish.sh, passo 2).

FONTE
    I JSON assets/data/*-directory.json, cioe' quello che le pagine elenco
    mostrano. MAI i file di Content/: alcune schede esistono senza essere in
    elenco.
    Le sette sezioni di Artists seguono le regole di SECTIONS e planSections
    in assets/js/artists-directory.js: una sezione raccoglie i secoli in
    `keys` piu' gli artisti il cui campo "section" nomina il suo id, qualunque
    sia il secolo. La copia qui sotto deve restare uguale a quella:
    scripts/test_update_home_counts.py fallisce se divergono.

ERRORI (exit 1, index.html non viene toccato)
    - manca un data-count atteso, o ce n'e' uno sconosciuto;
    - un data-count non contiene soltanto un numero;
    - un conteggio e' zero;
    - un JSON manca o ha una forma inattesa, o ha un secolo che nessuna
      sezione raccoglie (la somma delle sezioni non darebbe il totale).

USO
    python3 scripts/update_home_counts.py                riscrive i numeri
    python3 scripts/update_home_counts.py --check        controlla e non scrive;
                                                         exit 1 se un numero e' vecchio
    python3 scripts/update_home_counts.py --counts-only  exit 0 se index.html
                                                         differisce da HEAD al piu'
                                                         nei numeri. Lo usa
                                                         publish.sh per non
                                                         committare altro
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HOME = "index.html"

# Sezioni con un JSON mono-sezione: chiave data-count -> file.
DIRECTORIES = {
    "churches": "churches-directory.json",
    "codices": "codices-directory.json",
    "papers": "papers-directory.json",
    "saints": "saints-directory.json",
}

# Copia di SECTIONS in assets/js/artists-directory.js: id -> secoli raccolti.
ARTIST_SECTIONS = {
    "insular": ["VII Century"],
    "carolingian": ["VIII Century", "IX Century"],
    "ottonian-mozarabic": ["X Century"],
    "romanesque": ["XI Century", "XII Century"],
    "byzantine": [],
    "maniera-greca": ["XIII Century"],
    "gothic": ["XIV Century"],
}

COUNT_RE = re.compile(r'(<span\b[^>]*\bdata-count="([^"]*)"[^>]*>)([0-9]+)(</span>)')
ANY_COUNT_RE = re.compile(r"\bdata-count\s*=")


class CountError(Exception):
    """Un problema da mostrare cosi' com'e', senza traceback."""


def load_directory(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        raise CountError(f"{path.name}: {e}") from e
    if not isinstance(data, dict) or not all(isinstance(v, list) for v in data.values()):
        raise CountError(f"{path.name}: atteso un oggetto con una lista di voci per chiave")
    return data


def count_artists(data):
    """Conta gli artisti per sezione, come planSections nello script della pagina."""
    known = {key for keys in ARTIST_SECTIONS.values() for key in keys}
    stray = sorted(key for key, entries in data.items() if key not in known and entries)
    if stray:
        raise CountError(f"artists-directory.json: nessuna sezione raccoglie {', '.join(stray)}")
    century_section = {key: sid for sid, keys in ARTIST_SECTIONS.items() for key in keys}
    counts = dict.fromkeys(ARTIST_SECTIONS, 0)
    for key, entries in data.items():
        for artist in entries:
            section = artist.get("section")
            # Un valore sconosciuto lascia l'artista col suo secolo.
            counts[section if section in counts else century_section[key]] += 1
    return counts


def compute_counts(data_dir):
    artists = count_artists(load_directory(data_dir / "artists-directory.json"))
    counts = {"artists": sum(artists.values())}
    counts.update({f"artists-{sid}": n for sid, n in artists.items()})
    for key, name in DIRECTORIES.items():
        counts[key] = sum(len(v) for v in load_directory(data_dir / name).values())
    empty = [key for key, n in counts.items() if n == 0]
    if empty:
        raise CountError(f"conteggio a zero: {', '.join(empty)}")
    return counts


def render(html, counts):
    """index.html con i numeri giusti; CountError se gli elementi non tornano."""
    found = [m.group(2) for m in COUNT_RE.finditer(html)]
    if len(found) != len(ANY_COUNT_RE.findall(html)):
        raise CountError('un data-count non ha la forma <span data-count="...">numero</span>')
    unknown = sorted(set(found) - set(counts))
    if unknown:
        raise CountError(f"data-count sconosciuto: {', '.join(unknown)}")
    missing = [key for key in counts if key not in found]
    if missing:
        raise CountError(f"manca il data-count: {', '.join(missing)}")
    return COUNT_RE.sub(lambda m: f"{m[1]}{counts[m[2]]}{m[4]}", html)


def without_counts(html):
    return COUNT_RE.sub(r"\1\4", html)


def read_home(repo):
    # newline="": gli a capo restano quelli del file.
    with open(repo / HOME, encoding="utf-8", newline="") as f:
        return f.read()


def counts_only(repo):
    """Vero se index.html differisce da HEAD al piu' nei numeri."""
    head = subprocess.run(["git", "show", f"HEAD:{HOME}"], cwd=repo, capture_output=True)
    if head.returncode != 0:
        raise CountError(f"{HOME} non e' in HEAD")
    return without_counts(head.stdout.decode("utf-8")) == without_counts(read_home(repo))


def main(argv=None, repo=REPO):
    parser = argparse.ArgumentParser(description="Aggiorna i numeri di schede in index.html.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="controlla senza scrivere")
    mode.add_argument("--counts-only", action="store_true",
                      help="exit 0 se index.html differisce da HEAD al piu' nei numeri")
    args = parser.parse_args(argv)
    try:
        if args.counts_only:
            same = counts_only(repo)
            print(f"{HOME}: {'solo i numeri' if same else 'non solo i numeri'} rispetto a HEAD")
            return 0 if same else 1
        counts = compute_counts(repo / "assets" / "data")
        html = read_home(repo)
        new = render(html, counts)
    except (CountError, OSError) as e:
        print(f"ERRORE: {e}")
        return 1

    old = {m[2]: int(m[3]) for m in COUNT_RE.finditer(html)}
    summary = ", ".join(f"{key} {n}" for key, n in counts.items())
    if new == html:
        print(f"OK: numeri aggiornati ({summary})")
        return 0
    changes = ", ".join(f"{k} {old[k]} -> {n}" for k, n in counts.items() if old[k] != n) or "un doppione"
    if args.check:
        print(f"ERRORE: numeri vecchi in {HOME}: {changes}. Eseguire scripts/update_home_counts.py")
        return 1
    with open(repo / HOME, "w", encoding="utf-8", newline="") as f:
        f.write(new)
    print(f"Riscritti in {HOME}: {changes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
