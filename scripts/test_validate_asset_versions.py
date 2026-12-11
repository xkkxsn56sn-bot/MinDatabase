#!/usr/bin/env python3
"""Test minimi per validate_asset_versions.py.

Si esegue senza dipendenze — `python3 scripts/test_validate_asset_versions.py` —
stampa una riga per caso ed esce con 1 se qualcosa fallisce. Ogni caso
costruisce un sito finto in una cartella temporanea.

a. ?v= uguale ai primi 8 caratteri dell'md5: verde (percorso con e senza '/').
b. ?v= sbagliato: rosso, e il messaggio nomina pagina, file e md5 vero
   (e' il caso dell'11 dicembre: script cambiato, numero rimasto vecchio).
c. Risorsa senza ?v=: ignorata.
d. Risorsa esterna con ?v=: ignorata.
e. ?v= verso un file che non esiste: rosso.
f. Layout con <link> su piu' righe e percorso Liquid fra apici: letto.
g. Altre espressioni Liquid (per esempio la data del PDF in entry.html): ignorate.
"""

import hashlib
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_asset_versions import check  # noqa: E402

JS = b"console.log('directory');\n"
CSS = b"body { color: black; }\n"
V_JS = hashlib.md5(JS).hexdigest()[:8]
V_CSS = hashlib.md5(CSS).hexdigest()[:8]


def site(files):
    d = Path(tempfile.mkdtemp(prefix="mv-assetver-"))
    (d / "assets/js").mkdir(parents=True)
    (d / "assets/css").mkdir(parents=True)
    (d / "_layouts").mkdir()
    (d / "assets/js/dir.js").write_bytes(JS)
    (d / "assets/css/base.css").write_bytes(CSS)
    for name, text in files.items():
        (d / name).write_text(text, encoding="utf-8")
    return d


CASES = [
    ("a verde", {"p.html": f'<script src="/assets/js/dir.js?v={V_JS}" defer></script>'
                           f'<script src="assets/js/dir.js?v={V_JS}"></script>'}, 0, 2, None),
    ("b rosso", {"p.html": '<script src="/assets/js/dir.js?v=00000000" defer></script>'}, 1, 1,
     f"p.html: dir.js?v=00000000 ma l'md5 del file comincia con {V_JS}"),
    ("c senza ?v=", {"p.html": '<script src="/assets/js/dir.js" defer></script>'}, 0, 0, None),
    ("d esterna", {"p.html": '<script src="https://cdn.example/x.js?v=1"></script>'}, 0, 0, None),
    ("e file assente", {"p.html": '<script src="/assets/js/nessuno.js?v=12345678"></script>'}, 1, 1,
     "non esiste"),
    ("f layout Liquid", {"_layouts/l.html": f'<link\n  rel="stylesheet"\n  href="{{{{ \'/assets/css/base.css\' | relative_url }}}}?v={V_CSS}" />'},
     0, 1, None),
    ("g Liquid ignorato", {"_layouts/l.html": "<link rel=\"stylesheet\" href=\"{{ site.x }}/a.css?v={{ site.time }}\">"},
     0, 0, None),
]


def main():
    failed = 0
    for label, files, want_err, want_checked, want_msg in CASES:
        errors, checked = check(site(files))
        good = (len(errors) > 0) == bool(want_err) and checked == want_checked
        if want_msg:
            good = good and any(want_msg in e for e in errors)
        print(f"{'ok  ' if good else 'FAIL'} {label}: errori={errors} controllate={checked}")
        failed += not good
    print(f"{len(CASES) - failed}/{len(CASES)} casi passati")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
