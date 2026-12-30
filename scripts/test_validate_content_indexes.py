#!/usr/bin/env python3
"""Batteria di test per il check 7 di validate_content_indexes.py.

Si esegue senza dipendenze — `python3 scripts/test_validate_content_indexes.py` —
e stampa una riga per caso, uscendo con codice 1 se qualcosa fallisce.

Il check 7 e' nato guardando i soli link che finivano in '.html'. Per mesi
tutto il resto gli e' passato accanto: la scheda di Andrea di Bonaiuto ha
portato online due rimandi morti,
'/Content/Churches/Santa%20Maria%20Novella.md' e
'/Content/Churches/Camposanto%20Monumentale%20Pisa.md', che nessun controllo
poteva vedere perche' non finivano in '.html'. La scansione che ha esteso il
check ne ha trovati altri sette della stessa famiglia — vecchia nomenclatura
con gli spazi, nessuna estensione — su tre schede.

I casi qui sotto fissano il contratto nuovo, e i primi sono letteralmente
quei due link.

a. I due morti di Bonaiuto: '.md' e '%20' verso un file che non esiste.
   Rosso. Sono il caso di regressione che da' il nome alla batteria.
b. I due bersagli veri, nella forma canonica '.html'. Verde.
c. Un link '.md' verso un file che esiste: rosso lo stesso. Il sito pubblica
   pagine, GitHub mostra sorgenti: '.md' funziona la' e non qui, e quando il
   .md esiste il bersaglio giusto esiste per definizione con l'altra
   estensione. Il messaggio deve proporla.
d. La forma senza estensione, quella dei sette trovati dalla scansione.
   Rosso, con la forma canonica dedotta dalla rinomina spazi -> trattini.
e. L'URL-encoding si scioglie prima del confronto: '%20' e lo spazio sono lo
   stesso bersaglio, e un '.html' encoded che risolve e' verde.
f. Le maiuscole si confrontano esatte. exists() su macOS direbbe di si' a un
   nome che GitHub Pages non trova, ed e' l'errore che il check 9 gia'
   combatte sulle immagini: qui vale la stessa logica.
g. L'ancora si scarta prima del confronto: il bersaglio e' il file, le ancore
   dei contenitori hanno il check 8.
h. Estrazione: i link si leggono dalle tre sedi reali. Il caso '- url:' in
   linea e' una regressione vera — Maestro-di-Vico-lAbate.md scrive cosi', e
   una regex tarata sul solo 'url:' a inizio riga perderebbe due link che il
   check vecchio invece vedeva.
i. Estrazione, verso opposto: la prosa che nomina percorsi come `Content/**`
   non e' fatta di link e non va verificata, altrimenti il file di istruzioni
   diventa rosso da solo.
j. Il grafo di raggiungibilita' del check 6 si costruisce sui soli link
   validi: un link rotto o non canonico non rende raggiungibile nulla.
k. Check 12, i nomi delle immagini dei codici: il nome deriva dalla
   didascalia. Il caso di regressione e' l'Armagh con `armagh-f32v.jpg`, la
   forma senza zeri e col prefisso corto che ha dato il nome alla regola;
   poi aperture, numeri romani, pagine, la larghezza a quattro cifre
   dell'Amiatinus, le etichette senza foglio e il Godescalc 07 (f. 4v).
l. Check 9b, i file di zoom: il caso reale (Lippo fig. 06, NG752) e i
   negativi — refuso nel percorso, maiuscole, nome fuori convenzione, base
   mancante o non usata dalla scheda, file orfano.
m. Check 9b dopo il trasferimento su R2: gli zoom si cercano nel manifest
   (assets/data/zoom-manifest.json), le basi su disco. Uno zoom che non e'
   piu' su disco ma e' nel manifest e' verde; uno su disco ma non nel
   manifest e' rosso; un manifest mancante o rotto e' un'anomalia; gli
   orfani sono voci del manifest che nessuna scheda usa. Uno zoom sostituito
   si chiama <slug>-NN-zoom-vN.jpg con N >= 2: -v2 verde, -v1 rosso. Poi la verifica di
   R2 (check_zoom_r2.py) su risposte finte: 200 giusto, 404, tipo sbagliato,
   byte o sha256 diversi; poi i nuovi tentativi: un "Connection reset by
   peer" seguito da 200 e' verde dopo un'attesa di 1 s, un 404 o un 403 non
   si ritentano, un 503 persistente si ritenta con attese 1, 3, 9. Poi
   --only: con --sha, GET + sha256 solo sui file indicati (anche con Zoom/
   davanti) e HEAD sugli altri; senza --only si scarica tutto come prima;
   un percorso fuori dal manifest e' rosso. Poi le connessioni riusate, su
   un server HTTP/1.1 locale: richieste dello stesso thread su una sola
   connessione, User-Agent e Referer su ognuna; una connessione chiusa dal
   server si riapre subito senza contare un nuovo tentativo; una connessione
   nuova rifiutata e' un errore transitorio; --workers 3 apre al piu' tre
   connessioni; il default e' 12; un 429 si ritenta e si conta; --workers 0
   e' rifiutato.
o. Check 14, le immagini di museo senza licenza CC: una didascalia con «©»,
   «courtesy», «with permission» o «su concessione» e senza link a
   creativecommons.org vuole <figure data-no-download>; con il marcatore e'
   verde, senza e' rossa (con numero di figura), e una figura Commons senza
   dicitura resta verde. «©» con la licenza CC linkata (National Gallery
   CC BY-NC-ND) e' verde; «©» con la licenza CC scritta senza link e' rossa.
p. Check 12 legge ogni <figure>, anche con attributi: fino al 24 novembre
   2026 il pattern pretendeva '<figure>' nudo, e tre immagini di contesto in
   figure con classe (dimma-08, lorsch-01, usserianus-secundus-03) sono
   rimaste fuori forma senza che il check le vedesse.
q. Saints ha una pagina elenco dal 30 dicembre 2026: una scheda di santo senza
   voce in saints-directory.json e' rossa (check 1), una voce fuori ordine
   pure (check 4), e la voce in elenco non basta al check 6: il santo dev'essere
   linkato da un'altra scheda.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_content_indexes as v  # noqa: E402
import codex_image_names as cin  # noqa: E402
import check_zoom_r2 as r2  # noqa: E402

FAILURES = []


def check(label, condition, detail=""):
    if condition:
        print(f"ok    {label}")
    else:
        print(f"FAIL  {label}" + (f"  [{detail}]" if detail else ""))
        FAILURES.append(label)


def category(raw):
    verdict = v.classify_content_link(raw)
    return None if verdict is None else verdict[0]


def detail_of(raw):
    verdict = v.classify_content_link(raw)
    return "" if verdict is None else verdict[1]


# --- a. i due morti di Bonaiuto -----------------------------------------
BONAIUTO_DEAD = (
    "/Content/Churches/Santa%20Maria%20Novella.md",
    "/Content/Churches/Camposanto%20Monumentale%20Pisa.md",
)
for dead in BONAIUTO_DEAD:
    check(
        f"a. morto di Bonaiuto segnalato: {dead}",
        category(dead) is not None,
        "il check lo lascia passare",
    )

check(
    "a. e il vecchio filtro non li vedeva (finivano in .md, non in .html)",
    all(not d.endswith(".html") for d in BONAIUTO_DEAD),
)

# --- b. i bersagli veri, in forma canonica ------------------------------
for good in (
    "/Content/Churches/Basilica-Santa-Maria-Novella.html",
    "/Content/Papers/Battistero-San-Giovanni-Camposanto-Monumentale-Pisa.html",
    "/Content/Artists/XIV-c/Andrea-di-Bonaiuto.html",
):
    check(f"b. link canonico verde: {good}", category(good) is None, category(good) or "")

# --- c. .md verso file esistente: rosso comunque ------------------------
EXISTING_MD = "/Content/Churches/Basilica-Santa-Maria-Novella.md"
check(
    "c. .md verso file esistente e' rosso lo stesso",
    category(EXISTING_MD) == "Link interno con estensione .md",
    category(EXISTING_MD) or "verde",
)
check(
    "c. e il messaggio propone la forma .html",
    "/Content/Churches/Basilica-Santa-Maria-Novella.html" in detail_of(EXISTING_MD),
    detail_of(EXISTING_MD),
)

# --- d. la forma senza estensione dei sette trovati ---------------------
NO_EXT = "/Content/Churches/Cappella Bardi"
check(
    "d. link senza estensione segnalato",
    category(NO_EXT) == "Link interno senza estensione .html",
    category(NO_EXT) or "verde",
)
check(
    "d. e la forma canonica viene dedotta (spazi -> trattini)",
    "/Content/Churches/Cappella-Bardi.html" in detail_of(NO_EXT),
    detail_of(NO_EXT),
)

# --- e. URL-decode prima del confronto ----------------------------------
check(
    "e. '%20' e lo spazio sono lo stesso bersaglio",
    category("/Content/Churches/Cappella%20Bardi") == category(NO_EXT),
)
ENCODED_OK = "/Content/Artists/XIII-c/Giunta-Pisano.html"
check(
    "e. un .html encoded che risolve resta verde",
    category(ENCODED_OK.replace("-", "%2D")) is None,
    category(ENCODED_OK.replace("-", "%2D")) or "",
)

# --- f. maiuscole esatte -------------------------------------------------
WRONG_CASE = "/Content/Churches/basilica-santa-maria-novella.html"
check(
    "f. maiuscole sbagliate: rosso anche se il Mac troverebbe il file",
    category(WRONG_CASE) == "Link interno con maiuscole errate",
    category(WRONG_CASE) or "verde",
)
check(
    "f. e il messaggio nomina il file vero su disco",
    "Basilica-Santa-Maria-Novella.md" in detail_of(WRONG_CASE),
    detail_of(WRONG_CASE),
)

# --- g. l'ancora si scarta prima del confronto --------------------------
check(
    "g. l'ancora non entra nel confronto",
    category("/Content/Churches/Basilica-Santa-Maria-Novella.html#nave") is None,
)
check(
    "g. e un bersaglio rotto resta rotto anche con l'ancora",
    category("/Content/Churches/Non-Esiste.html#x")
    == "Link interno a pagina inesistente",
)

# --- h. estrazione dalle tre sedi ---------------------------------------
SAMPLE = """---
meta:
  - title: "RELATED ENTRIES"
    links:
      - title: "Tizio"
        url: "/Content/Artists/XIII-c/Giotto-di-Bondone.html"
      - url: "/Content/Artists/XIII-c/Maestro-del-Bigallo.html"
      - url: /Content/Artists/XIII-c/Ugolino di Tedice
---

Prosa con [un link](/Content/Churches/Cappella-Bardi.html) e un
<a href="/Content/Saints/Saint-Ambrose.html">href inline</a>.
"""
extracted = [t for t in v.iter_link_targets(SAMPLE) if "Content/" in t]
check(
    "h. la sede 'url:' quotata e' letta senza virgolette",
    "/Content/Artists/XIII-c/Giotto-di-Bondone.html" in extracted,
    str(extracted),
)
check(
    "h. la forma '- url:' in linea non si perde (caso Maestro-di-Vico-lAbate)",
    "/Content/Artists/XIII-c/Maestro-del-Bigallo.html" in extracted,
    str(extracted),
)
check(
    "h. un url non quotato con spazi arriva intero, non troncato",
    "/Content/Artists/XIII-c/Ugolino di Tedice" in extracted,
    str(extracted),
)
check(
    "h. il link markdown viene letto",
    "/Content/Churches/Cappella-Bardi.html" in extracted,
    str(extracted),
)
check(
    "h. l'href inline viene letto",
    "/Content/Saints/Saint-Ambrose.html" in extracted,
    str(extracted),
)

# --- i. la prosa non e' fatta di link -----------------------------------
PROSE = "I markdown sotto `Content/Artists/`, `Content/**/*.md` e `Content/prompts/`."
check(
    "i. i percorsi citati in prosa non vengono estratti",
    [t for t in v.iter_link_targets(PROSE) if "Content/" in t] == [],
    str(list(v.iter_link_targets(PROSE))),
)

# --- j. il grafo del check 6 usa i soli link validi ---------------------
check(
    "j. un link canonico e risolvibile e' un arco del grafo",
    v.content_link_target("/Content/Saints/Saint-Ambrose.html") is not None,
)
for broken in BONAIUTO_DEAD + (NO_EXT, WRONG_CASE, "/Content/Churches/Non-Esiste.html"):
    check(
        f"j. un link non valido non e' un arco: {broken}",
        v.content_link_target(broken) is None,
    )

# --- k. i nomi delle immagini dei codici --------------------------------
def nm(base, folder, fn, cap):
    return cin.check_name(base, folder, fn, cap)


A = "Book-of-Armagh"
check("k. foglio con zeri e slug intero: verde",
      nm(A, A, "book-of-armagh-f032v.jpg", "..., fol. 32v. Armagh") is None)
check("k. l'Armagh vecchio (prefisso corto, senza zeri): rosso",
      nm(A, A, "armagh-f32v.jpg", "fol. 32v") is not None)
check("k. senza zeri con lo slug giusto: rosso",
      nm(A, A, "book-of-armagh-f32v.jpg", "fol. 32v") is not None)
check("k. foglio diverso dalla didascalia: rosso",
      "f053r" in (nm(A, A, "book-of-armagh-f054v.jpg", "fol. 53r") or ""))
check("k. cartella diversa dal nome della scheda: rosso",
      nm("Lindisfarne-Gospels", "Lindisfarne", "lindisfarne-gospels-f025v.jpg", "folio 25v") is not None)
check("k. maiuscola nel nome: rosso",
      nm("Codex-Usserianus-Primus", "Codex-Usserianus-Primus", "Usserianus-01.jpg", "fol. 149v") is not None)
AM = "Codex-Amiatinus"
check("k. Amiatinus a quattro cifre: verde",
      nm(AM, AM, "codex-amiatinus-f0796v.jpg", "fol. 796v") is None)
check("k. Amiatinus a tre cifre: rosso",
      nm(AM, AM, "codex-amiatinus-f796v.jpg", "fol. 796v") is not None)
check("k. apertura: verde",
      nm(AM, AM, "codex-amiatinus-f0002v-0003r.jpg", "fol. 2v-3r") is None)
LO = "Codex-Aureus-of-Lorsch"
check("k. pagina: verde", nm(LO, LO, "codex-aureus-of-lorsch-p026.jpg", "Pal. lat. 50, p. 26") is None)
check("k. numero romano: verde", nm(LO, LO, "codex-aureus-of-lorsch-f-i-v.jpg", "fol. Iv.") is None)
check("k. dettaglio: verde", nm(A, A, "book-of-armagh-f032v-d01.jpg", "fol. 32v") is None)
check("k. seconda fonte: verde", nm(A, A, "book-of-armagh-f032v-alt.jpg", "fol. 32v") is None)
check("k. riproduzione antica, editore e anno: verde",
      nm(A, A, "book-of-armagh-f032v-mai1835.jpg", "fol. 32v") is None)
check("k. riproduzione antica, solo anno: verde",
      nm(A, A, "book-of-armagh-f032v-1895.jpg", "fol. 32v") is None)
check("k. riproduzione antica, foglio diverso dalla didascalia: rosso",
      "f032v" in (nm(A, A, "book-of-armagh-f033v-mai1835.jpg", "fol. 32v") or ""))
check("k. editore senza anno: rosso",
      nm(A, A, "book-of-armagh-f032v-mai.jpg", "fol. 32v") is not None)
check("k. anno fuori misura: rosso",
      nm(A, A, "book-of-armagh-f032v-mai2835.jpg", "fol. 32v") is not None)
M = "Book-of-Mulling"
check("k. etichetta senza foglio: verde", nm(M, M, "book-of-mulling-shrine.jpg", "Shrine (cumdach)") is None)
check("k. etichetta con un foglio in didascalia: rosso",
      nm(M, M, "book-of-mulling-shrine.jpg", "folio 94v") is not None)
check("k. etichetta fuori lista: rosso", nm(M, M, "book-of-mulling-cumdach.jpg", "Shrine") is not None)
check("k. contesto: verde", nm(AM, AM, "codex-amiatinus-context-jarrow-dedication.jpg", "Inscription") is None)
check("k. foglio nel nome, nessuno in didascalia: rosso", nm(M, M, "book-of-mulling-f001r.jpg", "Shrine") is not None)
G = "Godescalc-Evangelistary"
check("k. Godescalc 07 corretto al f. 4v: verde", nm(G, G, "godescalc-evangelistary-f004v.jpg", "folio 4v") is None)
check("k. Godescalc 07 col vecchio nome: rosso", nm(G, G, "godescalc-evangelistary-07.jpg", "folio 4v") is not None)
check("k. nessun conflitto aperto", cin.OPEN_CONFLICTS == set())

# --- l. i file di zoom (check 9b) ---------------------------------------
D = "Images/Lippo-di-Dalmasio-degli-Scannabecchi/lippo-di-dalmasio-degli-scannabecchi"
FILES = {f"{D}-06.jpg", f"{D}-06-zoom.jpg"}
ex = FILES.__contains__


def zc(text, files=None):
    f = FILES if files is None else files
    return [c for c, _ in v.zoom_ref_problems(text, f.__contains__)]


FIG = f'<img src="/{D}-06.jpg" data-zoom-src="/{D}-06-zoom.jpg" alt="">'
check("l. il caso reale (Lippo fig. 06, NG752): verde", zc(FIG) == [], str(zc(FIG)))
check("l. scheda senza data-zoom-src: verde", zc(f'<img src="/{D}-06.jpg">') == [])
TYPO = f'<img src="/{D}-06.jpg" data-zoom-src="/{D}-06-zom.jpg">'
check("l. refuso nel percorso: rosso (inesistente)",
      "data-zoom-src inesistente" in zc(TYPO), str(zc(TYPO)))
CASE = f'<img src="/{D}-06.jpg" data-zoom-src="/{D}-06-ZOOM.jpg">'
check("l. maiuscole sbagliate: rosso", "data-zoom-src inesistente" in zc(CASE))
BADNAME = f'<img src="/{D}-06.jpg" data-zoom-src="/{D}-06-large.jpg">'
check("l. nome fuori convenzione: rosso",
      "File zoom fuori convenzione" in zc(BADNAME, FILES | {f"{D}-06-large.jpg"}))
NONUM = f'<img src="/{D}-06.jpg" data-zoom-src="/{D}-zoom.jpg">'
check("l. senza numero NN: rosso",
      "File zoom fuori convenzione" in zc(NONUM, FILES | {f"{D}-zoom.jpg"}))
C = "Images/Liber-Divinorum-Operum/liber-divinorum-operum"
CF = {f"{C}-f001v.jpg", f"{C}-f001v-zoom.jpg", f"{C}-f001v-002r.jpg", f"{C}-f001v-002r-zoom.jpg",
      f"{C}-f001-zoom.jpg"}
CODEXZ = f'<img src="/{C}-f001v.jpg" data-zoom-src="/{C}-f001v-zoom.jpg">'
check("l. zoom di codice nominato per foglio (Liber f. 1v): verde", zc(CODEXZ, CF) == [], str(zc(CODEXZ, CF)))
OPENZ = f'<img src="/{C}-f001v-002r.jpg" data-zoom-src="/{C}-f001v-002r-zoom.jpg">'
check("l. zoom di codice su un'apertura: verde", zc(OPENZ, CF) == [], str(zc(OPENZ, CF)))
NOSIDE = f'<img src="/{C}-f001v.jpg" data-zoom-src="/{C}-f001-zoom.jpg">'
check("l. zoom di codice con foglio senza lato: rosso",
      "File zoom fuori convenzione" in zc(NOSIDE, CF), str(zc(NOSIDE, CF)))
NOBASE = f'<img src="/{D}-07.jpg" data-zoom-src="/{D}-07-zoom.jpg">'
check("l. base mancante su disco: rosso",
      "Base del file zoom mancante" in zc(NOBASE, FILES | {f"{D}-07-zoom.jpg"}))
UNUSED = f'<img src="/{D}-05.jpg" data-zoom-src="/{D}-06-zoom.jpg">'
check("l. base esistente ma non usata dalla scheda: rosso",
      "Base del file zoom non usata dalla scheda" in zc(UNUSED))
check("l. data-zoom-src non e' piu' letto dal check 9 (niente doppione)",
      v.IMG_REF_RE.findall(FIG) == [f"/{D}-06.jpg"], str(v.IMG_REF_RE.findall(FIG)))
check("l. orfano: rosso",
      v.zoom_orphans({f"{D}-06-zoom.jpg"}, [f"{D}-06-zoom.jpg", f"{D}-09-zoom.jpg"])
      == [f"{D}-09-zoom.jpg"])
check("l. nessun orfano: verde",
      v.zoom_orphans({f"{D}-06-zoom.jpg"}, [f"{D}-06-zoom.jpg"]) == [])

# --- m. 9b contro il manifest, e la verifica di R2 ----------------------
import contextlib  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import tempfile  # noqa: E402
from collections import defaultdict  # noqa: E402

BASES = {f"{D}-06.jpg"}
MANIFEST = {f"{D}-06-zoom.jpg"}


def zm(text, bases=BASES, manifest=MANIFEST):
    return [c for c, _ in v.zoom_ref_problems(text, bases.__contains__, manifest.__contains__)]


check("m. zoom nel manifest e non su disco (dopo R2): verde", zm(FIG) == [], str(zm(FIG)))
check("m. zoom su disco ma non nel manifest: rosso",
      "data-zoom-src inesistente" in zm(FIG, BASES | MANIFEST, set()))
check("m. base mancante su disco, zoom nel manifest: rosso",
      "Base del file zoom mancante" in zm(NOBASE, BASES, MANIFEST | {f"{D}-07-zoom.jpg"}))
check("m. maiuscole sbagliate rispetto al manifest: rosso",
      "data-zoom-src inesistente" in zm(CASE))
V2 = f'<img src="/{D}-06.jpg" data-zoom-src="/{D}-06-zoom-v2.jpg">'
check("m. zoom sostituito, nome -zoom-v2: verde",
      zm(V2, BASES, MANIFEST | {f"{D}-06-zoom-v2.jpg"}) == [], str(zm(V2, BASES, MANIFEST | {f"{D}-06-zoom-v2.jpg"})))
V1 = f'<img src="/{D}-06.jpg" data-zoom-src="/{D}-06-zoom-v1.jpg">'
check("m. versione -v1 (N < 2): rosso, fuori convenzione",
      "File zoom fuori convenzione" in zm(V1, BASES, MANIFEST | {f"{D}-06-zoom-v1.jpg"}))
# Etichette del check 12 (codex_image_names.LABELS e context-...): verdi;
# etichette incomplete, attaccate o -v1: rosse.
S = "Images/Scivias-of-Hildegard-of-Bingen/scivias-of-hildegard-of-bingen"
for tail, ok in (("cover-front-zoom.jpg", True), ("binding-zoom-v2.jpg", True),
                 ("context-west-front-zoom.jpg", True), ("cover-zoom.jpg", False),
                 ("coverfront-zoom.jpg", False), ("cover-front-zoom-v1.jpg", False)):
    base = tail.split("-zoom")[0]
    LT = f'<img src="/{S}-{base}.jpg" data-zoom-src="/{S}-{tail}">'
    got = zm(LT, {f"{S}-{base}.jpg"}, {f"{S}-{tail}"})
    if ok:
        check(f"m. zoom con etichetta di codice {tail}: verde", got == [], str(got))
    else:
        check(f"m. zoom con etichetta di codice {tail}: rosso, fuori convenzione",
              "File zoom fuori convenzione" in got, str(got))
check("m. orfano del manifest: rosso",
      v.zoom_orphans(set(), MANIFEST) == sorted(MANIFEST))

with tempfile.TemporaryDirectory() as tmp:
    good = Path(tmp) / "zoom-manifest.json"
    good.write_text(json.dumps({"zoom_base": "https://zoom.example", "bucket": "b",
                                "files": [{"path": f"{D}-06-zoom.jpg"}]}), encoding="utf-8")
    bad = Path(tmp) / "rotto.json"
    bad.write_text("{non json", encoding="utf-8")
    check("m. manifest letto: percorsi esatti",
          v.load_zoom_manifest(good) == {f"{D}-06-zoom.jpg"})
    check("m. manifest mancante: None", v.load_zoom_manifest(Path(tmp) / "manca.json") is None)
    check("m. manifest rotto: None", v.load_zoom_manifest(bad) is None)
    an = defaultdict(list)
    v.check_zoom_files([], an, manifest_path=v.REPO_ROOT / "assets" / "data" / "manca-di-proposito.json")
    check("m. manifest illeggibile: anomalia", "Manifest degli zoom illeggibile" in an)

BODY = b"\xff\xd8zoom"
ENTRY = {"path": f"{D}-06-zoom.jpg", "bytes": len(BODY), "sha256": hashlib.sha256(BODY).hexdigest()}
OK = {"content-type": "image/jpeg", "content-length": str(len(BODY))}
check("m. R2: URL dal manifest",
      r2.zoom_url("https://zoom.medievalvisions.com/", "/Images/A/a-01-zoom.jpg")
      == "https://zoom.medievalvisions.com/Images/A/a-01-zoom.jpg")
REQ = r2.build_request("https://zoom.medievalvisions.com/Images/A/a-01-zoom.jpg", False)
check("m. R2: richiesta col Referer del sito (regola WAF)",
      REQ.get_header("Referer") == "https://www.medievalvisions.com/" and REQ.get_method() == "HEAD")
check("m. R2: --sha usa GET col Referer del sito",
      r2.build_request("https://zoom.medievalvisions.com/x", True).get_method() == "GET"
      and r2.build_request("https://zoom.medievalvisions.com/x", True).get_header("Referer") == r2.SITE_REFERER)
check("m. R2: 200 con tipo e byte giusti: verde", r2.entry_problems(ENTRY, (200, OK, None), False) == [])
check("m. R2: 404: rosso", r2.entry_problems(ENTRY, (404, {}, None), False) == ["status 404"])
check("m. R2: tipo sbagliato: rosso",
      r2.entry_problems(ENTRY, (200, {**OK, "content-type": "text/html"}, None), False)
      == ["content-type text/html"])
check("m. R2: byte diversi: rosso",
      r2.entry_problems(ENTRY, (200, {**OK, "content-length": "3"}, None), False)
      == [f"bytes 3 != {len(BODY)}"])
check("m. R2: sha256 uguale con --sha: verde", r2.entry_problems(ENTRY, (200, OK, BODY), True) == [])
check("m. R2: sha256 diverso con --sha: rosso",
      "sha256 diverso" in r2.entry_problems(ENTRY, (200, OK, b"\xff\xd8ZOOM"), True))


def fake_fetcher(responses):
    """Fetcher finto che restituisce le risposte in ordine e conta le chiamate."""
    queue = list(responses)
    calls = []
    def fetcher(url, full):
        calls.append(url)
        return queue.pop(0)
    return fetcher, calls


RESET = ("error: <urlopen error [Errno 104] Connection reset by peer>", {}, None)
waits = []
fetcher, calls = fake_fetcher([RESET, (200, OK, None)])
resp, n = r2.fetch_with_retry("u", False, fetcher=fetcher, sleep=waits.append)
check("m. R2: reset e poi 200: verde al secondo tentativo",
      r2.entry_problems(ENTRY, resp, False) == [] and n == 2 and waits == [1] and len(calls) == 2,
      f"{n} tentativi, attese {waits}")
for code in (404, 403):
    waits = []
    fetcher, calls = fake_fetcher([(code, {}, None), (200, OK, None)])
    resp, n = r2.fetch_with_retry("u", False, fetcher=fetcher, sleep=waits.append)
    check(f"m. R2: {code} non si ritenta", resp[0] == code and n == 1 and waits == [])
waits = []
fetcher, calls = fake_fetcher([(503, {}, None)] * 4)
resp, n = r2.fetch_with_retry("u", False, fetcher=fetcher, sleep=waits.append)
check("m. R2: 503 persistente: quattro tentativi, attese 1-3-9, rosso",
      resp[0] == 503 and n == 4 and waits == [1, 3, 9]
      and r2.entry_problems(ENTRY, resp, False) == ["status 503"])
check("m. R2: 429 e timeout sono transitori, 403 no",
      r2.is_transient(429) and r2.is_transient("error: timed out") and not r2.is_transient(403))

# --only: con --sha, GET + sha256 solo sui file indicati, HEAD sugli altri.
E3 = [{"path": f"Images/A/a-0{i}-zoom.jpg", "bytes": len(BODY),
       "sha256": hashlib.sha256(BODY).hexdigest()} for i in (1, 2, 3)]
check("m. R2: --only normalizza Zoom/ e la barra iniziale",
      r2.normalize_only(["Zoom/Images/A/a-01-zoom.jpg", "/Images/A/a-02-zoom.jpg", " "])
      == {"Images/A/a-01-zoom.jpg", "Images/A/a-02-zoom.jpg"})
check("m. R2: --sha senza --only: GET su tutti",
      [f for _, f in r2.plan(E3, True, set())] == [True, True, True])
check("m. R2: --sha --only: GET solo sui file indicati",
      [f for _, f in r2.plan(E3, True, {"Images/A/a-02-zoom.jpg"})] == [False, True, False])
check("m. R2: --only senza --sha: tutto HEAD",
      [f for _, f in r2.plan(E3, False, {"Images/A/a-02-zoom.jpg"})] == [False, False, False])


def run_r2_main(argv, body=BODY):
    """main() di check_zoom_r2 su un manifest finto con fetch finto: (exit, chiamate)."""
    import contextlib, io, json, tempfile
    calls = []
    def fake_fetch(url, full):
        calls.append((url.rsplit("/", 1)[1], full))
        return 200, dict(OK), (body if full else None)
    with tempfile.TemporaryDirectory() as tmp:
        mf = Path(tmp) / "m.json"
        mf.write_text(json.dumps({"zoom_base": "https://z.example", "files": E3}))
        saved, r2.fetch = r2.fetch, fake_fetch
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                rc = r2.main([*argv, "--manifest", str(mf)])
        finally:
            r2.fetch = saved
    return rc, sorted(calls), out.getvalue()


rc, calls, out = run_r2_main(["--sha", "--only", "Images/A/a-01-zoom.jpg", "--only", "Zoom/Images/A/a-03-zoom.jpg"])
check("m. R2: main --sha --only: GET su 2, HEAD sul terzo, verde",
      rc == 0 and calls == [("a-01-zoom.jpg", True), ("a-02-zoom.jpg", False), ("a-03-zoom.jpg", True)]
      and "GET + sha256 su 2, HEAD sugli altri 1" in out, f"{rc} {calls} {out!r}")
rc, calls, out = run_r2_main(["--sha"])
check("m. R2: main --sha senza --only: come prima, GET su tutti",
      rc == 0 and all(f for _, f in calls) and len(calls) == 3 and "(GET + sha256, " in out)
rc, calls, out = run_r2_main([])
check("m. R2: main senza opzioni: come prima, HEAD su tutti",
      rc == 0 and not any(f for _, f in calls) and len(calls) == 3 and "(HEAD, " in out)
rc, calls, out = run_r2_main(["--sha", "--only", "Images/A/a-09-zoom.jpg"])
check("m. R2: --only con un percorso fuori dal manifest: rosso",
      rc == 1 and "a-09-zoom.jpg: non e' nel manifest" in out)
rc, calls, out = run_r2_main(["--sha", "--only", "Images/A/a-02-zoom.jpg"], body=b"\xff\xd8ZOOM")
check("m. R2: --only con sha256 diverso sul file indicato: rosso",
      rc == 1 and "FAIL Images/A/a-02-zoom.jpg" in out)

# Connessioni riusate: un server HTTP/1.1 locale conta connessioni e richieste.
import http.server, socket, threading  # noqa: E401,E402


class ZoomHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # keep-alive
    log = []      # (porta del client, metodo, percorso, User-Agent, Referer)
    hits = {}     # percorso -> richieste viste

    def log_message(self, *args):
        pass

    def answer(self, with_body):
        path = self.path
        n = ZoomHandler.hits[path] = ZoomHandler.hits.get(path, 0) + 1
        ZoomHandler.log.append((self.client_address[1], self.command, path,
                                self.headers.get("User-Agent"), self.headers.get("Referer")))
        if "missing" in path:
            code, body = 404, b""
        elif "busy" in path and n == 1:
            code, body = 429, b""
        else:
            code, body = 200, BODY
        self.send_response(code)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if with_body:
            self.wfile.write(body)
        if "stale" in path:
            self.close_connection = True  # chiude senza avvisare: il client la crede viva

    def do_HEAD(self):
        self.answer(False)

    def do_GET(self):
        self.answer(True)


SRV = http.server.ThreadingHTTPServer(("127.0.0.1", 0), ZoomHandler)
threading.Thread(target=SRV.serve_forever, daemon=True).start()
LOCAL = f"http://127.0.0.1:{SRV.server_address[1]}"


def reset_server():
    ZoomHandler.log.clear()
    ZoomHandler.hits.clear()
    r2._local.__dict__.clear()  # nessuna connessione residua nel thread dei test


def ran_in_thread(fn):
    """Esegue fn in un thread nuovo, con connessioni sue."""
    box = []
    t = threading.Thread(target=lambda: box.append(fn()))
    t.start()
    t.join()
    return box[0]


reset_server()
h1, g1, h2 = ran_in_thread(lambda: (r2.fetch(f"{LOCAL}/Images/A/a-01-zoom.jpg", False),
                                    r2.fetch(f"{LOCAL}/Images/A/a-02-zoom.jpg", True),
                                    r2.fetch(f"{LOCAL}/Images/A/a-03-zoom.jpg", False)))
ports = {row[0] for row in ZoomHandler.log}
check("m. R2 keep-alive: tre richieste dello stesso thread, una connessione",
      len(ZoomHandler.log) == 3 and len(ports) == 1, f"{len(ports)} connessioni")
check("m. R2 keep-alive: HEAD senza corpo, GET con corpo, esiti verdi",
      h1[2] is None and g1[2] == BODY and h2[2] is None
      and [row[1] for row in ZoomHandler.log] == ["HEAD", "GET", "HEAD"]
      and all(r2.entry_problems(ENTRY, r, full) == []
              for r, full in ((h1, False), (g1, True), (h2, False))))
check("m. R2 keep-alive: User-Agent e Referer su ogni richiesta",
      all(row[3] == r2.USER_AGENT and row[4] == r2.SITE_REFERER for row in ZoomHandler.log))

reset_server()
first, (second, n) = ran_in_thread(lambda: (
    r2.fetch(f"{LOCAL}/Images/A/stale-zoom.jpg", False),
    r2.fetch_with_retry(f"{LOCAL}/Images/A/a-01-zoom.jpg", False, sleep=waits.append)))
check("m. R2 keep-alive: connessione chiusa dal server, si riapre subito senza nuovo tentativo",
      first[0] == 200 and second[0] == 200 and n == 1
      and len({row[0] for row in ZoomHandler.log}) == 2, f"{first[0]} {second[0]} {n}")

dead = socket.socket()
dead.bind(("127.0.0.1", 0))
DEAD = f"http://127.0.0.1:{dead.getsockname()[1]}"
dead.close()  # porta libera: nessuno ascolta
err = ran_in_thread(lambda: r2.fetch(f"{DEAD}/x-zoom.jpg", False))
check("m. R2 keep-alive: connessione nuova rifiutata: errore transitorio",
      isinstance(err[0], str) and err[0].startswith("error: ") and r2.is_transient(err[0]), str(err[0]))


def local_main(paths, *argv):
    import contextlib, io, json, tempfile
    files = [{"path": p, "bytes": len(BODY), "sha256": hashlib.sha256(BODY).hexdigest()} for p in paths]
    with tempfile.TemporaryDirectory() as tmp:
        mf = Path(tmp) / "m.json"
        mf.write_text(json.dumps({"zoom_base": LOCAL, "files": files}))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = r2.main([*argv, "--manifest", str(mf)])
    return rc, out.getvalue()


reset_server()
NINE = [f"Images/A/a-{i:02d}-zoom.jpg" for i in range(1, 10)]
rc, out = local_main(NINE, "--workers", "3")
conns = len({row[0] for row in ZoomHandler.log})
check("m. R2 --workers 3: nove HEAD su al piu' tre connessioni, verde",
      rc == 0 and len(ZoomHandler.log) == 9 and conns <= 3
      and "9/9 zoom ok" in out and "3 alla volta" in out and "risposte 429: 0" in out,
      f"rc {rc}, {conns} connessioni, {out!r}")
check("m. R2: default di --workers e' 12", r2.MAX_WORKERS == 12
      and "12 alla volta" in local_main(NINE[:1])[1])

reset_server()
rc, out = local_main(["Images/A/busy-zoom.jpg", "Images/A/missing-zoom.jpg"], "--workers", "2")
check("m. R2: un 429 si ritenta, si conta nel riepilogo e nella riga RETRY",
      "RETRY Images/A/busy-zoom.jpg: 2 tentativi (429, 200)" in out and "risposte 429: 1" in out, out)
check("m. R2: un 404 resta rosso anche sul server locale",
      rc == 1 and "FAIL Images/A/missing-zoom.jpg: status 404 (dopo 1 tentativi)" in out, out)
try:
    import contextlib, io
    with contextlib.redirect_stderr(io.StringIO()):
        r2.main(["--workers", "0"])
    zero = None
except SystemExit as exc:
    zero = exc.code
check("m. R2: --workers 0 rifiutato", zero == 2)
SRV.shutdown()

# --- n. Check 13: l'indice della galleria --------------------------------
# Fino al 22 novembre 2026 build_gallery_index.py leggeva data-zoom-src al
# posto di src, e 542 miniature puntavano a uno zoom che non sta in Images/.
import build_gallery_index as gbi  # noqa: E402
# L'ordine conta: la vecchia regex, greedy, prendeva l'ultima occorrenza,
# quindi l'attributo-esca va dopo quello vero, come nelle schede.
FIG = ('<figure><img src="/Images/A/a-01.jpg" alt="Vero" data-alt="falso"\n'
       '  data-zoom-src="/Images/A/a-01-zoom.jpg"></figure>')
check("n. build: src vero, non data-zoom-src",
      gbi.IMG_SRC_RE.search(FIG).group(1) == "/Images/A/a-01.jpg")
check("n. build: alt vero, non data-alt", gbi.IMG_ALT_RE.search(FIG).group(1) == "Vero")
with tempfile.TemporaryDirectory(dir=v.REPO_ROOT) as tmp:
    real = next(p for p in sorted((v.REPO_ROOT / "Images").rglob("*.jpg"))
                if "-zoom" not in p.name)
    real_src = "/" + real.relative_to(v.REPO_ROOT).as_posix()
    def gi(srcs):
        path = Path(tmp) / "gallery-index.json"
        path.write_text(json.dumps([{"src": s, "entry": "X"} for s in srcs]), encoding="utf-8")
        an = defaultdict(list)
        v.check_gallery_index(an, path)
        return an
    check("n. galleria: src esistente: verde", not gi([real_src]))
    check("n. galleria: src di zoom: rosso",
          "Galleria: src punta a uno zoom" in gi(["/Images/A/a-01-zoom.jpg"]))
    check("n. galleria: src inesistente: rosso",
          "Galleria: src inesistente" in gi(["/Images/Nessuna/nessuna-01.jpg"]))
    check("n. galleria: maiuscole sbagliate: rosso",
          "Galleria: src inesistente" in gi([real_src.replace("/Images/", "/images/")]))
# Dal 1 dicembre 2026 le figure data-no-download restano fuori dalla
# galleria: il permesso del museo (es. MiC prot. 8429, Rainaldetto 15-16)
# vale solo per la scheda monografica.
NODL = ('<figure data-no-download>\n  <img src="/Images/A/a-02.jpg" alt="y">\n'
        '  <figcaption>Photo: su concessione del Ministero.</figcaption>\n</figure>\n')
LIBERA = '<figure class="x">\n  <img src="/Images/A/a-03.jpg" alt="z">\n</figure>\n'
blocks, excl = gbi.gallery_blocks(FIG + "\n" + NODL + LIBERA)
check("n. build: figura data-no-download esclusa, le altre restano",
      excl == 1 and [gbi.IMG_SRC_RE.search(b).group(1) for b in blocks]
      == ["/Images/A/a-01.jpg", "/Images/A/a-03.jpg"], repr((blocks, excl)))
check("n. build: data-no-download-x non e' il marcatore",
      gbi.gallery_blocks(NODL.replace("data-no-download", "data-no-download-x"))[1] == 0)
indexed = {f["src"] for f in json.loads(v.GALLERY_INDEX.read_text(encoding="utf-8"))}
nodl_srcs = {gbi.IMG_SRC_RE.search(m.group(2)).group(1)
             for md in sorted(v.CONTENT_DIR.rglob("*.md"))
             for m in gbi.FIGURE_RE.finditer(md.read_text(encoding="utf-8"))
             if gbi.NO_DOWNLOAD_ATTR_RE.search(m.group(1)) and gbi.IMG_SRC_RE.search(m.group(2))}
check("n. galleria: nessuna figura data-no-download nell'indice del repository",
      nodl_srcs and not (indexed & nodl_srcs), sorted(indexed & nodl_srcs)[:5])
check("n. galleria: rainaldetto-17 e -16 fuori dall'indice",
      not any(s.endswith(("/rainaldetto-17.jpg", "/rainaldetto-16.jpg")) for s in indexed))
an = defaultdict(list)
v.check_gallery_index(an)
check("n. galleria: indice del repository pulito",
      not an, "; ".join(f"{k}: {len(x)}" for k, x in an.items()))

# --- o. Check 14: immagini concesse da un museo --------------------------
FREE = ('<figure>\n  <img src="/Images/A/a-01.jpg" alt="x">\n'
        '  <figcaption>Photo: Wikimedia Commons, CC BY-SA 4.0.</figcaption>\n</figure>\n')
def perm(attr, caption):
    return (f'<figure{attr}>\n  <img src="/Images/A/a-02.jpg" alt="y">\n'
            f'  <figcaption>{caption}</figcaption>\n</figure>\n')
MIBAC = "Photo: © Pinacoteca. Courtesy of MIBAC – Archivio Fotografico."
check("o. concessa con data-no-download: verde",
      not v.permission_figure_problems(FREE + perm(" data-no-download", MIBAC)))
check("o. concessa senza data-no-download: rossa, figura 2",
      v.permission_figure_problems(FREE + perm("", MIBAC)) == ["figura 2 (a-02.jpg, riga 5)"],
      repr(v.permission_figure_problems(FREE + perm("", MIBAC))))
check("o. «reproduced with permission» e «su concessione» contano",
      len(v.permission_figure_problems(
          perm("", "Image reproduced with permission of the museum.")
          + perm(' class="x"', "Foto su concessione del Ministero."))) == 2)
check("o. figura Commons senza marcatore: verde", not v.permission_figure_problems(FREE))
check("o. © senza link CC: rosso",
      v.permission_figure_problems(perm("", "Photo: © Musée du Louvre, Paris."))
      == ["figura 1 (a-02.jpg, riga 1)"])
check("o. © con link CC: verde",
      not v.permission_figure_problems(perm("", '© The National Gallery, London, '
          '<a href="https://creativecommons.org/licenses/by-nc-nd/4.0/">CC BY-NC-ND 4.0</a>.')))
check("o. © con licenza CC scritta senza link: rosso",
      len(v.permission_figure_problems(
          perm("", "Photo © The National Gallery, London, CC BY-NC-ND 4.0."))) == 1)
an = defaultdict(list)
v.check_permission_figures(sorted(v.CONTENT_DIR.rglob("*.md")), an)
check("o. schede del repository pulite",
      not an, "; ".join(x for k in an for x in an[k]))

# --- p. Check 12 su figure con attributi ---------------------------------
def codex12(body):
    """Esegue il check 12 su una scheda finta Content/Codex/Codex-Prova.md."""
    saved = v.CONTENT_DIR
    with tempfile.TemporaryDirectory(dir=v.REPO_ROOT) as tmp:
        try:
            v.CONTENT_DIR = Path(tmp)
            (Path(tmp) / "Codex").mkdir()
            md = Path(tmp) / "Codex" / "Codex-Prova.md"
            md.write_text(body, encoding="utf-8")
            an = defaultdict(list)
            v.check_codex_image_names([md], an)
            return an
        finally:
            v.CONTENT_DIR = saved
CAP12 = "<figcaption>Codex Prova, Somewhere, MS 1, fol. 12r.</figcaption>"
check("p. figure con classe e nome sbagliato: rosso",
      "Nome immagine Codex" in codex12(
          '<figure class="figure--right figure--right-400">\n'
          f'  <img src="/Images/Codex-Prova/prova-03.jpg" alt="x">\n  {CAP12}\n</figure>\n'))
check("p. figure con data-no-download e nome giusto: verde",
      not codex12('<figure data-no-download>\n'
                  f'  <img src="/Images/Codex-Prova/codex-prova-f012r.jpg" alt="x">\n  {CAP12}\n</figure>\n'))
check("p. figure nuda e nome giusto: verde (controllo del caso base)",
      not codex12(f'<figure>\n  <img src="/Images/Codex-Prova/codex-prova-f012r.jpg" alt="x">\n  {CAP12}\n</figure>\n'))

# --- q. Saints: pagina elenco e link da un'altra scheda -------------------
def saints_run(names, linked):
    """Esegue main() su un repository finto con due santi; ritorna il rapporto.

    names: le voci di saints-directory.json; linked: i santi che la scheda di
    chiesa linka. Il resto del repository finto e' vuoto e produce altre
    anomalie, che qui non si guardano.
    """
    saved = (v.REPO_ROOT, v.CONTENT_DIR, v.DATA_DIR, v.SECTION_JSON)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        try:
            v.REPO_ROOT, v.CONTENT_DIR = root, root / "Content"
            v.DATA_DIR = root / "assets" / "data"
            v.SECTION_JSON = {k: v.DATA_DIR / p.name for k, p in saved[3].items()}
            v.DATA_DIR.mkdir(parents=True)
            for folder in ("Saints", "Churches"):
                (v.CONTENT_DIR / folder).mkdir(parents=True)
            for s in ("Saint-A", "Saint-B"):
                (v.CONTENT_DIR / "Saints" / f"{s}.md").write_text(
                    f"---\nlayout: entry\ntitle: {s}\n---\n", encoding="utf-8")
            (v.CONTENT_DIR / "Churches" / "C.md").write_text(
                "---\nlayout: entry\ntitle: C\n---\n"
                + "".join(f"[x](/Content/Saints/{s}.html)\n" for s in linked), encoding="utf-8")
            entries = [{"name": n, "href": f"/Content/Saints/{n}.html"} for n in names]
            (v.DATA_DIR / "saints-directory.json").write_text(
                json.dumps({"Saints": entries}), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                v.main()
            return out.getvalue()
        finally:
            v.REPO_ROOT, v.CONTENT_DIR, v.DATA_DIR, v.SECTION_JSON = saved
BOTH = ["Saint-A", "Saint-B"]
NO_ENTRY = "  - Content/Saints/Saint-B.md"
NOT_LINKED = "=== Scheda in Saints/ non linkata da nessun'altra scheda"
report = saints_run(BOTH, BOTH)
check("q. santi in elenco e linkati: verde",
      "Content/Saints/" not in report and "saints-directory" not in report, report)
report = saints_run(["Saint-A"], BOTH)
check("q. santo senza voce nell'elenco: rosso",
      "=== File .md senza voce nel JSON di sezione" in report and NO_ENTRY in report
      and NOT_LINKED not in report, report)
report = saints_run(BOTH, ["Saint-A"])
check("q. santo in elenco ma non linkato da una scheda: rosso",
      NOT_LINKED in report and NO_ENTRY in report, report)
check("q. santi fuori ordine alfabetico: rosso",
      "Ordine alfabetico non rispettato" in saints_run(BOTH[::-1], BOTH))

print()
if FAILURES:
    print(f"{len(FAILURES)} test falliti: " + "; ".join(FAILURES))
    sys.exit(1)
print("Tutti i test passati.")
