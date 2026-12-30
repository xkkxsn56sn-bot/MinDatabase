#!/usr/bin/env python3
"""Test per update_home_counts.py.

Si esegue senza dipendenze — `python3 scripts/test_update_home_counts.py` —
stampa una riga per caso ed esce con 1 se qualcosa fallisce.

a. ARTIST_SECTIONS coincide con SECTIONS di assets/js/artists-directory.js:
   stessi id, stessi secoli, stesso ordine. Si legge il testo dello script.
b. Lo script della pagina, eseguito con Node su un DOM finto e sul JSON vero,
   mostra in ogni sezione tanti artisti quanti ne conta update_home_counts.py.
   Coglie anche una modifica alle regole (planSections) che lascia SECTIONS
   com'e'. Senza Node il caso si salta e lo si dice; publish.sh lo ha sempre.
c. Il campo "section" vince sul secolo; un valore sconosciuto lascia l'artista
   col suo secolo; un secolo che nessuna sezione raccoglie e' un errore.
d. Zero, JSON mancante, data-count mancante, sconosciuto o senza numero: exit 1
   e index.html intatto.
e. I numeri vecchi si riscrivono e il resto del file non cambia, a capo CRLF
   compresi; --check li segnala e non scrive.
f. --counts-only: vero con i soli numeri cambiati, falso con altro testo.
g. index.html del repository ha tutti i data-count attesi.
"""
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import update_home_counts as u  # noqa: E402

FAILURES = []


def check(label, condition, detail=""):
    print(f"{'ok   ' if condition else 'FAIL '} {label}" + (f"  [{detail}]" if detail and not condition else ""))
    if not condition:
        FAILURES.append(label)


def run(repo, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = u.main(list(args), repo=repo)
    return code, out.getvalue()


# --- a. la tabella dello script della pagina -------------------------------
JS_PATH = u.REPO / "assets" / "js" / "artists-directory.js"
js = JS_PATH.read_text(encoding="utf-8")


def js_sections(text):
    """{id: keys} da const SECTIONS = [...]; None se non si riesce a leggere."""
    block = re.search(r"const SECTIONS = \[\n(.*?)\n  \];", text, re.S)
    if not block:
        return None
    ids = list(re.finditer(r'\bid:\s*"([^"]+)"', block[1]))
    ends = [m.start() for m in ids[1:]] + [len(block[1])]
    found = {}
    for m, end in zip(ids, ends):
        keys = re.search(r"\bkeys:\s*\[([^\]]*)\]", block[1][m.end():end])
        if not keys:
            return None
        found[m[1]] = re.findall(r'"([^"]+)"', keys[1])
    return found


page = js_sections(js)
check("a. ARTIST_SECTIONS uguale a SECTIONS della pagina",
      page is not None and list(page.items()) == list(u.ARTIST_SECTIONS.items()), str(page))
moved = js_sections(js.replace('keys: ["XI Century", "XII Century"]', 'keys: ["XII Century"]'))
check("a. un secolo spostato nello script si vede", moved != u.ARTIST_SECTIONS and moved != page)

# --- b. lo script vero, eseguito -------------------------------------------
HARNESS = """
const fs = require("fs");
const [script, data] = process.argv.slice(1);
const node = (tag) => ({ tag, children: [], appendChild(c) { this.children.push(c); } });
const container = node("div");
container.replaceChildren = (fragment) => {
  const counts = {};
  fragment.children.forEach((section) => {
    counts[section.id] = section.children.find((c) => c.tag === "ul").children.length;
  });
  console.log(JSON.stringify(counts));
};
globalThis.document = {
  getElementById: () => container,
  createElement: node,
  createDocumentFragment: () => node("fragment"),
  createTextNode: () => node("text"),
};
globalThis.window = { location: { hash: "" } };
globalThis.fetch = async () => ({ ok: true, json: async () => JSON.parse(fs.readFileSync(data, "utf8")) });
(0, eval)(fs.readFileSync(script, "utf8"));
"""
DATA_DIR = u.REPO / "assets" / "data"
artists_json = DATA_DIR / "artists-directory.json"
if shutil.which("node"):
    res = subprocess.run(["node", "-e", HARNESS, str(JS_PATH), str(artists_json)],
                         capture_output=True, text=True)
    shown = json.loads(res.stdout) if res.returncode == 0 and res.stdout.startswith("{") else None
    counted = u.count_artists(u.load_directory(artists_json))
    check("b. la pagina Artists mostra gli stessi numeri", shown == counted,
          f"pagina {shown}, script {counted} {res.stderr[-300:]}")
else:
    print("salto b. Node assente: la pagina Artists non e' stata eseguita")

# --- c. le regole ------------------------------------------------------------
base = {"VII Century": [{"name": "A"}, {"name": "B", "section": "byzantine"}],
        "XIV Century": [{"name": "C", "section": "gotico"}]}
got = u.count_artists(base)
check("c. il campo section vince sul secolo", (got["insular"], got["byzantine"]) == (1, 1), str(got))
check("c. un section sconosciuto resta col secolo", got["gothic"] == 1, str(got))
try:
    u.count_artists({**base, "XV Century": [{"name": "D"}]})
    check("c. secolo senza sezione: errore", False)
except u.CountError as e:
    check("c. secolo senza sezione: errore", "XV Century" in str(e))

# --- d, e, f. su un repository finto -------------------------------------------
KEYS = ["artists", *(f"artists-{s}" for s in u.ARTIST_SECTIONS), *u.DIRECTORIES]


def fake_repo(tmp, html=None, drop=None, empty=None):
    repo = Path(tmp)
    data = repo / "assets" / "data"
    data.mkdir(parents=True)
    artists = {keys[0]: [{"name": s}] for s, keys in u.ARTIST_SECTIONS.items() if keys}
    artists["XIV Century"].append({"name": "z", "section": "byzantine"})
    files = {"artists-directory.json": artists}
    files.update({name: {"T": [{"name": "x"}, {"name": "y"}]} for name in u.DIRECTORIES.values()})
    if empty:
        files[empty] = {"T": []}
    for name, content in files.items():
        if name != drop:
            (data / name).write_text(json.dumps(content), encoding="utf-8")
    if html is None:
        html = "".join(f'<p><span data-count="{k}">99</span> entries</p>\r\n' for k in KEYS)
    (repo / u.HOME).write_bytes(html.encode("utf-8"))
    return repo


GOOD = "".join(f'<span data-count="{k}">99</span>\n' for k in KEYS)
for label, kwargs, want in [
    ("conteggio a zero", {"empty": "saints-directory.json"}, "conteggio a zero: saints"),
    ("JSON mancante", {"drop": "papers-directory.json"}, "papers-directory.json"),
    ("data-count mancante", {"html": GOOD.replace('"codices"', '"papers"')}, "manca il data-count: codices"),
    ("data-count sconosciuto", {"html": GOOD + '<span data-count="popes">3</span>'}, "sconosciuto: popes"),
    ("data-count senza numero", {"html": GOOD.replace(">99<", "><", 1)}, "non ha la forma"),
]:
    with tempfile.TemporaryDirectory() as tmp:
        repo = fake_repo(tmp, **kwargs)
        before = (repo / u.HOME).read_bytes()
        code, out = run(repo)
        check(f"d. {label}: rosso e file intatto",
              code == 1 and want in out and (repo / u.HOME).read_bytes() == before, out)

with tempfile.TemporaryDirectory() as tmp:
    repo = fake_repo(tmp)
    home = repo / u.HOME
    before = home.read_bytes()
    code, out = run(repo, "--check")
    check("e. --check segnala i numeri vecchi e non scrive",
          code == 1 and "artists 99 -> 7" in out and home.read_bytes() == before, out)
    code, out = run(repo)
    want = before.replace(b'"artists">99', b'"artists">7')
    for key in KEYS[1:]:
        want = want.replace(f'"{key}">99'.encode(), f'"{key}">{2 if key in u.DIRECTORIES else 1}'.encode())
    check("e. riscrive i numeri e nient'altro", code == 0 and home.read_bytes() == want, out)
    check("e. poi --check e' verde", run(repo, "--check")[0] == 0)

    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                       cwd=repo, check=True, capture_output=True)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "--no-verify", "-m", "x")
    home.write_bytes(before)
    check("f. solo numeri cambiati: vero", run(repo, "--counts-only")[0] == 0)
    home.write_bytes(before.replace(b"entries", b"schede", 1))
    check("f. numeri e altro testo: falso", run(repo, "--counts-only")[0] == 1)

# --- g. la home vera -----------------------------------------------------------
try:
    u.render(u.read_home(u.REPO), u.compute_counts(DATA_DIR))
    check("g. index.html ha tutti i data-count attesi", True)
except u.CountError as e:
    check("g. index.html ha tutti i data-count attesi", False, str(e))

print()
if FAILURES:
    print(f"{len(FAILURES)} test falliti: " + "; ".join(FAILURES))
    sys.exit(1)
print("Tutti i test passati.")
