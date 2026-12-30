#!/bin/bash
# Pubblicazione locale di www.medievalvisions.com dal Mac mini.
#
# Sostituisce i workflow di GitHub Actions (deploy-pages, update-push-notices,
# update-gallery-index, validate*): GitHub resta solo l'archivio del codice.
# Un comando, UN SOLO deploy per pubblicazione.
#
# Uso:
#   scripts/publish.sh --check            controlla toolchain, sessione wrangler,
#                                         lista iscritti e credenziali SMTP
#                                         (dice solo se ci sono, non le stampa)
#   scripts/publish.sh --dry-run          tutto tranne commit, push, deploy,
#                                         caricamento zoom e newsletter; alla
#                                         fine i file generati tornano com'erano
#   scripts/publish.sh                    pubblica i commit non ancora su GitHub
#   scripts/publish.sh -m "messaggio"     prima committa le modifiche in sospeso
#                                         con quel messaggio, poi pubblica
#
# Prima di committare una scheda NUOVA (ogni scheda nuova, sempre):
#   python3 scripts/update_home_counts.py
# cosi' il commit della scheda comprende index.html con i numeri aggiornati.
# Altrimenti li committa il passo 4, con [skip notices]: quel tag sopprime
# notizie e newsletter di tutto il push, anche quelle della scheda nuova.
#
# Ordine dei passi (e perche' non e' a-b-c-d alla lettera del mandato):
#    1 zoom nuovi su R2     prima dei controlli: il check 9b vuole nel manifest
#                           ogni data-zoom-src, quindi lo zoom va caricato prima
#    2 indice galleria      prima dei controlli: il check 13 legge
#      e numeri della home  assets/data/gallery-index.json; i numeri di schede in
#                           index.html li riscrive update_home_counts.py
#    3 controlli            i sette di validate.yml, validate_asset_versions,
#                           i numeri della home e i loro test + npm ci / npm test; il
#                           primo errore ferma tutto (check_zoom_r2 deve dare N/N)
#    4 commit dei contenuti senza trailer; ogni commit automatico con
#                           index.html porta [skip notices]
#    5 notizie              update_push_notices.py sul range del push, con la
#                           stessa logica di Actions ([skip notices], New contro
#                           modified). Sta PRIMA della build perche' la homepage
#                           legge /assets/data/push_notices.json dal sito: se
#                           venisse dopo, servirebbe un secondo deploy
#    6 build Jekyll         _config.yml,_config.production.yml in _site, dopo
#                           build_last_updated.py (_data/last_updated.json)
#    7 push su GitHub
#    8 deploy               wrangler deploy --config wrangler.site.toml (uno solo)
#    9 verifica live        le pagine toccate dal push devono coincidere byte
#                           per byte con _site
#   10 newsletter           solo se il deploy e' riuscito; lista iscritti copiata
#                           in un file temporaneo, cancellato sempre
#   11 copie locali         backup su /Volumes/Prog
#
# Se il deploy o la newsletter falliscono dopo il push, il range del push
# resta in .git/publish-state: rilanciando lo script si riparte da li' (nuovo
# deploy, stesse notizie, newsletter non ancora spedita).
#
# File fuori dal repository:
#   ~/.config/medievalvisions/subscribers.csv   lista iscritti (stesso formato
#                                               di newsletter_subscribers.csv)
#   Portachiavi, servizio medievalvisions-smtp, account host / port /
#   username / password / from
#   Portachiavi, servizio cloudflare-mindatabase-r2: token di riserva, usato
#   solo se la sessione di `wrangler login` manca o e' scaduta
#
# I workflow di GitHub Actions sono in .github/workflows-disabled/ dal 29
# novembre 2026. Se update-push-notices.yml tornasse in .github/workflows/
# (Actions di nuovo attive) lo script pubblicherebbe solo push con
# [skip notices] nell'oggetto di un commit: altrimenti la newsletter
# partirebbe due volte.

set -uo pipefail
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE

DRY=0
CHECK=0
MSG=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --dry-run) DRY=1 ;;
    --check) CHECK=1 ;;
    -m|--message)
      [ "$#" -ge 2 ] || { echo "-m vuole un messaggio" >&2; exit 2; }
      MSG="$2"; shift ;;
    -h|--help) sed -n '2,67p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Opzione sconosciuta: $1" >&2; exit 2 ;;
  esac
  shift
done

REPO="$(cd "$(dirname "$0")/.." && pwd -P)"
cd "$REPO" || exit 1

SITE="https://www.medievalvisions.com"
SUBS_FILE="${MV_SUBSCRIBERS_FILE:-$HOME/.config/medievalvisions/subscribers.csv}"
KC_SMTP="medievalvisions-smtp"
KC_CF="cloudflare-mindatabase-r2"
STATE="$REPO/.git/publish-state"
LOCK="$REPO/.git/publish.lock"
WRANGLER="$REPO/node_modules/.bin/wrangler"
GENERATED="assets/data/gallery-index.json assets/data/zoom-manifest.json assets/data/push_notices.json assets/data/newsletter_last_notified.json"
# index.html NON sta in GENERATED: e' una pagina scritta a mano in cui
# update_home_counts.py cambia solo i numeri. Vale come file generato soltanto
# se differisce da HEAD nei soli numeri (home_counts_only).
HOME_PAGE="index.html"
FORBIDDEN_RE='^(drafts/|Autorizzazioni/|My-Site-Docs/|\.claude/settings\.local\.json$|newsletter_subscribers\.csv$|.*subscribers.*\.csv$)'
TRAILER_RE='^(Co-Authored-By|Claude-Session):'
# File temporanei di client di sincronizzazione (Google Drive: .tmp.driveupload/,
# .tmp.drivedownload/) comparsi fra la prova e il commit: mai in un commit.
TEMP_RE='(^|/)\.tmp\.'

# --- ambiente: Ruby della build, locale UTF-8 (SCSS), Node 22 se c'e' ------
export LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8
if [ -d "$HOME/.gem/ruby/3.4.1" ]; then
  export GEM_PATH="$HOME/.gem/ruby/3.4.1:$HOME/.rubies/ruby-3.4.1/lib/ruby/gems/3.4.0"
fi
for d in /opt/homebrew/opt/node@22/bin /usr/local/opt/node@22/bin; do
  [ -x "$d/node" ] && { export PATH="$d:$PATH"; break; }
done

# --- uscita ----------------------------------------------------------------
TMPD="$(mktemp -d "${TMPDIR:-/tmp}/mv-publish.XXXXXX")"
chmod 700 "$TMPD"
SUMMARY=()
HAVE_LOCK=0

cleanup() {
  if [ "$DRY" -eq 1 ] && [ -d "$TMPD/saved" ]; then
    for f in $GENERATED; do
      if [ -f "$TMPD/saved/$f" ]; then cp -p "$TMPD/saved/$f" "$f"; fi
    done
    # La home torna com'era solo se nessuno l'ha toccata durante la prova.
    if [ -f "$TMPD/home-after" ]; then
      if cmp -s "$HOME_PAGE" "$TMPD/home-after"; then cp -p "$TMPD/saved/$HOME_PAGE" "$HOME_PAGE"
      else echo "AVVISO $HOME_PAGE e' cambiato durante la prova: lasciato com'e'"; fi
    fi
  fi
  rm -rf "$TMPD"          # contiene la copia temporanea degli iscritti
  [ "$HAVE_LOCK" -eq 1 ] && rmdir "$LOCK" 2>/dev/null
  return 0
}
trap cleanup EXIT
trap 'echo; echo "Interrotto."; exit 130' INT TERM

if [ -t 1 ]; then B=$'\e[1m'; G=$'\e[32m'; R=$'\e[31m'; Y=$'\e[33m'; N=$'\e[0m'; else B=""; G=""; R=""; Y=""; N=""; fi
step()  { CUR="$1"; echo; echo "${B}== $1${N}"; }
ok()    { echo "${G}OK${N}   $*"; SUMMARY+=("OK    $CUR — $*"); }
skip()  { echo "${Y}SALTO${N} $*"; SUMMARY+=("SALTO $CUR — $*"); }
info()  { echo "     $*"; }
summary() {
  echo; echo "${B}== Riepilogo${N}"
  [ "$DRY" -eq 1 ] && echo "(dry-run: niente commit, push, deploy, caricamenti ne' newsletter)"
  for l in "${SUMMARY[@]+"${SUMMARY[@]}"}"; do echo "  $l"; done
}
fail()  {
  echo "${R}ERRORE${N} $*"; SUMMARY+=("ERRORE $CUR — $*")
  if [ -f "$STATE" ] && [ "$DRY" -eq 0 ]; then
    SUMMARY+=("Il push e' gia' su GitHub: rilanciare scripts/publish.sh riparte dal deploy.")
  fi
  summary; exit 1
}
mask()  { sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/<indirizzo>/g'; }
kc()    { security find-generic-password -s "$1" -a "$2" -w 2>/dev/null; }
home_counts_only() { python3 scripts/update_home_counts.py --counts-only >/dev/null 2>&1; }
kc_has(){ security find-generic-password -s "$1" -a "$2" >/dev/null 2>&1; }

wrangler_session() {
  # 0 = sessione di `wrangler login` valida. Fuori dal repository, cosi' il
  # wrangler.toml del webhook non entra in gioco.
  grep -q "You are logged in" <<<"$(cd "$TMPD" && "$WRANGLER" whoami 2>&1)"
}

# --- --check ---------------------------------------------------------------
if [ "$CHECK" -eq 1 ]; then
  CUR="check"
  rc=0
  want_jekyll="$(sed -n 's/^    jekyll (\(.*\))$/\1/p' Gemfile.lock)"
  have_jekyll="$(bundle exec jekyll -v 2>/dev/null | awk '{print $2}')"
  if [ -n "$have_jekyll" ] && [ "$have_jekyll" = "$want_jekyll" ]; then echo "OK    Jekyll $have_jekyll (Gemfile.lock $want_jekyll), $(ruby -v | awk '{print $1, $2}')"
  else echo "NO    Jekyll locale '${have_jekyll:-assente}', Gemfile.lock $want_jekyll"; rc=1; fi
  nv="$(node -v 2>/dev/null)"
  case "$nv" in v22.*) echo "OK    Node $nv" ;; v*) echo "AVVISO Node $nv (validate.yml usa 22; jsdom 29 accetta anche >=24)" ;; *) echo "NO    Node assente"; rc=1 ;; esac
  if [ -x "$WRANGLER" ]; then echo "OK    wrangler $("$WRANGLER" --version 2>/dev/null | tail -1)"; else echo "NO    wrangler: manca node_modules (npm ci)"; rc=1; fi
  if wrangler_session; then echo "OK    sessione wrangler login valida"
  elif security find-generic-password -s "$KC_CF" >/dev/null 2>&1; then echo "AVVISO sessione wrangler assente/scaduta: si userebbe il token di riserva del Portachiavi"
  else echo "NO    sessione wrangler assente e nessun token di riserva"; rc=1; fi
  security find-generic-password -s "$KC_CF" >/dev/null 2>&1 && echo "OK    token di riserva $KC_CF nel Portachiavi" || echo "AVVISO token di riserva $KC_CF assente"
  if [ -f "$SUBS_FILE" ]; then
    perm="$(stat -f %Lp "$SUBS_FILE")"
    res="$(NEWSLETTER_SUBSCRIBERS_FILE="$SUBS_FILE" python3 -I - <<'PY'
import csv, os
p = os.environ["NEWSLETTER_SUBSCRIBERS_FILE"]
with open(p, newline="", encoding="utf-8") as h:
    r = csv.DictReader(h)
    head = r.fieldnames or []
    emails = {(row.get("email") or "").strip().lower() for row in r}
emails = {e for e in emails if "@" in e}
ok = head[:1] == ["email"]
print(("OK" if ok else "NO"), len(emails), ",".join(head))
PY
)"
    set -- $res
    if [ "$1" = "OK" ]; then echo "OK    lista iscritti: $2 indirizzi validi, colonne $3, permessi $perm"
    else echo "NO    lista iscritti: intestazione inattesa ($3)"; rc=1; fi
    [ "$perm" = "600" ] || echo "AVVISO permessi della lista $perm (meglio 600: chmod 600 \"$SUBS_FILE\")"
  else echo "NO    lista iscritti assente: $SUBS_FILE"; rc=1; fi
  for a in host port username password from; do
    if kc_has "$KC_SMTP" "$a"; then echo "OK    Portachiavi $KC_SMTP / $a"; else echo "NO    Portachiavi $KC_SMTP / $a assente"; rc=1; fi
  done
  bp="$(head -1 .backup_path 2>/dev/null)"
  if [ -n "$bp" ] && [ -d "$(dirname "$bp")" ]; then echo "OK    volume di backup montato ($bp)"; else echo "AVVISO volume di backup non montato (${bp:-.backup_path assente})"; fi
  [ -f .github/workflows/update-push-notices.yml ] && echo "INFO  Actions ancora attive: si pubblica solo con [skip notices]"
  exit "$rc"
fi

# --- preliminari -------------------------------------------------------------
step "0 preliminari"
mkdir "$LOCK" 2>/dev/null || fail "un'altra pubblicazione e' in corso ($LOCK); se non e' vero: rmdir \"$LOCK\""
HAVE_LOCK=1

branch="$(git rev-parse --abbrev-ref HEAD)"
[ "$branch" = "main" ] || fail "il ramo e' '$branch', non main"
git fetch --quiet origin main || fail "git fetch origin main non riuscito"
behind="$(git rev-list --count HEAD..origin/main)"
[ "$behind" -eq 0 ] || fail "il ramo locale e' indietro di $behind commit rispetto a GitHub: git pull --rebase origin main"

RESUME=0
if [ -f "$STATE" ] && [ "$DRY" -eq 0 ]; then
  BEFORE="$(cat "$STATE")"
  git cat-file -e "$BEFORE^{commit}" 2>/dev/null || fail "$STATE indica un commit che non esiste: $BEFORE"
  RESUME=1
  info "ripresa di una pubblicazione interrotta: range da ${BEFORE:0:8}"
else
  BEFORE="$(git rev-parse origin/main)"
fi

# Modifiche in sospeso: i file generati da questo script non contano.
dirty="$(git status --porcelain --untracked-files=all | sed -E 's/^.. //; s/^"(.*)"$/\1/; s/.* -> //')"
for f in $GENERATED; do dirty="$(printf '%s\n' "$dirty" | grep -v -x -F "$f")"; done
# Numeri della home rimasti da un giro interrotto: generati anche quelli. Se in
# index.html c'e' altro, resta fra le modifiche da committare a mano o con -m.
if grep -q -x -F "$HOME_PAGE" <<<"$dirty" && home_counts_only; then
  dirty="$(printf '%s\n' "$dirty" | grep -v -x -F "$HOME_PAGE")"
fi
dirty="$(printf '%s\n' "$dirty" | sed '/^$/d')"
bad="$(printf '%s\n' "$dirty" | grep -E "$FORBIDDEN_RE")"
[ -z "$bad" ] || fail "fra le modifiche ci sono percorsi da non committare mai: $(echo $bad)"
if [ -n "$dirty" ] && [ -z "$MSG" ]; then
  echo "$dirty" | sed 's/^/     /'
  if [ "$DRY" -eq 1 ]; then info "(in una pubblicazione vera servirebbe -m \"messaggio\" per committarle)"
  else fail "ci sono modifiche non committate: committarle prima o passare -m \"messaggio\""; fi
fi

# Commit da pubblicare: niente trailer.
pending="$(git rev-list "$BEFORE..HEAD")"
for c in $pending; do
  if grep -q -i -E "$TRAILER_RE" <<<"$(git log -1 --format=%B "$c")"; then
    fail "il commit ${c:0:8} ha un trailer Co-Authored-By/Claude-Session: va tolto (git commit --amend o rebase) prima di pubblicare"
  fi
done
grep -q -i -E "$TRAILER_RE" <<<"$MSG" && fail "il messaggio passato con -m contiene un trailer"

# Con le Actions ancora attive, solo push [skip notices].
# Si ricalcola dopo il passo 4, che puo' aggiungere un commit con il tag.
set_skip_tag() {
  local subjects; subjects="$(git log --format=%s "$BEFORE..HEAD"; printf '%s\n' "$MSG")"
  SKIP_TAG=0
  if grep -q -i -E '\[skip[ _-]?notices\]' <<<"$subjects"; then SKIP_TAG=1; fi
}
set_skip_tag
if [ -f .github/workflows/update-push-notices.yml ] && [ "$DRY" -eq 0 ] && [ "$SKIP_TAG" -eq 0 ]; then
  fail "le Actions sono ancora attive: senza [skip notices] la newsletter partirebbe due volte. Aggiungere il tag all'oggetto o disattivare prima i workflow"
fi

# Wrangler: sessione di login, altrimenti token di riserva (mai stampato).
[ -x "$WRANGLER" ] || fail "manca node_modules/.bin/wrangler: npm ci"
CF_VIA="sessione wrangler login"
if ! wrangler_session; then
  tok="$(security find-generic-password -s "$KC_CF" -w 2>/dev/null)"
  [ -n "$tok" ] || fail "sessione wrangler scaduta e token di riserva assente: node_modules/.bin/wrangler login"
  export CLOUDFLARE_API_TOKEN="$tok"; unset tok
  CF_VIA="token di riserva dal Portachiavi ($KC_CF) — la sessione wrangler login e' scaduta"
  echo "${Y}AVVISO${N} $CF_VIA"
fi

# Copie dei file generati: in dry-run tornano com'erano alla fine.
if [ "$DRY" -eq 1 ]; then
  for f in $GENERATED "$HOME_PAGE"; do mkdir -p "$TMPD/saved/$(dirname "$f")"; cp -p "$f" "$TMPD/saved/$f"; done
fi
ok "main allineato a GitHub; $(printf '%s\n' "$pending" | sed '/^$/d' | wc -l | tr -d ' ') commit da pubblicare; Cloudflare via $CF_VIA"

# --- 1 zoom nuovi su R2 ------------------------------------------------------
step "1 zoom nuovi su R2"
new_zoom="$(python3 -I - "$REPO" <<'PY'
import re, sys, urllib.parse
from pathlib import Path
repo = Path(sys.argv[1])
sys.path.insert(0, str(repo / "scripts"))
from validate_content_indexes import ZOOM_REF_RE, load_zoom_manifest
manifest = load_zoom_manifest() or set()
refs = set()
for md in (repo / "Content").rglob("*.md"):
    for ref in ZOOM_REF_RE.findall(md.read_text(encoding="utf-8", errors="replace")):
        refs.add(urllib.parse.unquote(ref).lstrip("/"))
for r in sorted(refs - manifest):
    print(r)
PY
)" || fail "lettura dei data-zoom-src non riuscita"
if [ -z "$new_zoom" ]; then
  ok "nessuno zoom citato dalle schede manca dal manifest"
else
  n="$(printf '%s\n' "$new_zoom" | wc -l | tr -d ' ')"
  only=(); while IFS= read -r z; do only+=(--only "$z"); done <<< "$new_zoom"
  if [ "$DRY" -eq 1 ]; then
    scripts/sync_zoom_r2.sh "${only[@]}" 2>&1 | sed 's/^/     /'
    skip "$n zoom da caricare (dry-run: non caricati; il check 9b qui sotto li segnalera')"
  else
    scripts/sync_zoom_r2.sh --apply "${only[@]}" 2>&1 | sed 's/^/     /'
    [ "${PIPESTATUS[0]}" -eq 0 ] || fail "caricamento degli zoom su R2 non riuscito"
    ok "$n zoom caricati su R2, manifest aggiornato"
  fi
fi

# --- 2 indice della galleria e numeri della home ------------------------------
step "2 indice della galleria e numeri della home"
python3 scripts/build_gallery_index.py > "$TMPD/gallery.log" 2>&1 || { sed 's/^/     /' "$TMPD/gallery.log"; fail "build_gallery_index.py"; }
tail -2 "$TMPD/gallery.log" | sed 's/^/     /'
if git diff --quiet -- assets/data/gallery-index.json; then ok "indice invariato"; else ok "indice aggiornato"; fi
python3 scripts/update_home_counts.py > "$TMPD/home.log" 2>&1 || { sed 's/^/     /' "$TMPD/home.log"; fail "update_home_counts.py"; }
[ "$DRY" -eq 1 ] && cp -p "$HOME_PAGE" "$TMPD/home-after"
ok "numeri della home: $(tail -1 "$TMPD/home.log")"

# --- 3 controlli -------------------------------------------------------------
step "3 controlli (validate.yml)"
run_check() {
  local name="$1"; shift
  if "$@" > "$TMPD/check.log" 2>&1; then
    printf '     ok   %-34s %s\n' "$name" "$(tail -1 "$TMPD/check.log" | cut -c1-90)"
  else
    tail -25 "$TMPD/check.log" | mask | sed 's/^/     | /'
    fail "$name"
  fi
}
run_check validate_content_indexes      python3 scripts/validate_content_indexes.py
run_check validate_scholars_frontmatter python3 scripts/validate_scholars_frontmatter.py
run_check validate_reachability         python3 scripts/validate_reachability.py
run_check validate_nav_consistency      python3 scripts/validate_nav_consistency.py
run_check validate_asset_versions       python3 scripts/validate_asset_versions.py
run_check update_home_counts            python3 scripts/update_home_counts.py --check
run_check check_zoom_r2                 python3 scripts/check_zoom_r2.py
zl="$(grep -E '^[0-9]+/[0-9]+ zoom ok' "$TMPD/check.log" | head -1)"
za="${zl%%/*}"; zb="${zl#*/}"; zb="${zb%% *}"
[ -n "$zl" ] && [ "$za" = "$zb" ] || fail "check_zoom_r2 non da' N/N: ${zl:-nessun conteggio}"
run_check test_update_push_notices      python3 scripts/test_update_push_notices.py
run_check test_validate_content_indexes python3 scripts/test_validate_content_indexes.py
run_check test_validate_asset_versions  python3 scripts/test_validate_asset_versions.py
run_check test_update_home_counts       python3 scripts/test_update_home_counts.py
run_check "npm ci"                      npm ci --no-audit --no-fund
run_check "npm test"                    npm test
ok "11 controlli Python + npm test passati; zoom $za/$zb"

# --- 4 commit dei contenuti ----------------------------------------------------
step "4 commit"
commit_paths() { # $1 = messaggio, resto = percorsi (vuoto = tutto)
  local m="$1"; shift
  if [ "$#" -gt 0 ]; then git add -- "$@"; else git add -A; fi
  local staged; staged="$(git diff --cached --name-only)"
  if grep -q -E "$FORBIDDEN_RE" <<<"$staged"; then
    git reset --quiet
    fail "il commit includerebbe percorsi vietati: $(printf '%s\n' "$staged" | grep -E "$FORBIDDEN_RE" | tr '\n' ' ')"
  fi
  # Solo aggiunte e modifiche: la cancellazione di file temporanei gia' committati resta possibile.
  local temp; temp="$(git diff --cached --name-only --diff-filter=ACMRT | grep -E "$TEMP_RE" || true)"
  if [ -n "$temp" ]; then
    git reset --quiet
    fail "il commit includerebbe $(printf '%s\n' "$temp" | wc -l | tr -d ' ') file temporanei: $(printf '%s\n' "$temp" | head -20 | tr '\n' ' ')"
  fi
  [ -n "$staged" ] || return 1
  git -c commit.template= commit --quiet --no-verify -m "$m" || fail "git commit"
  info "$(git log -1 --format='%h %s')"
}
gen_changed=""
for f in assets/data/gallery-index.json assets/data/zoom-manifest.json; do
  git diff --quiet -- "$f" || gen_changed="$gen_changed $f"
done
git diff --quiet HEAD -- "$HOME_PAGE" || gen_changed="$gen_changed $HOME_PAGE"
if [ "$DRY" -eq 1 ]; then
  if [ -n "$dirty$gen_changed" ]; then
    # $gen_changed resta senza virgolette: un file per parola (vedi sotto).
    # shellcheck disable=SC2086
    skip "dry-run: sarebbero committati $( { printf '%s\n' "$dirty"; printf '%s\n' $gen_changed; } | sed '/^$/d' | sort -u | wc -l | tr -d ' ') file"
  else ok "niente da committare"; fi
elif [ -n "$MSG" ] && [ -n "$dirty$gen_changed" ]; then
  commit_paths "$MSG"
  ok "contenuti committati"
elif [ -n "$gen_changed" ]; then
  # Con altre modifiche in index.html non si arriva qui (il passo 0 le vuole
  # committate): il controllo copre chi lo modifica mentre lo script gira.
  case "$gen_changed" in *"$HOME_PAGE"*)
    home_counts_only || fail "$HOME_PAGE e' cambiato durante la pubblicazione, non solo nei numeri: committarlo a mano e rilanciare" ;;
  esac
  # Con index.html dentro, il messaggio porta sempre [skip notices] (regola di
  # Alberto, 30 dicembre 2026, senza eccezioni). Il tag vale per tutto il push:
  # per annunciare una scheda nuova i numeri vanno nel commit della scheda.
  m="chore: update gallery index"
  case "$gen_changed" in
    " $HOME_PAGE") m="chore: update home page counts [skip notices]" ;;
    *zoom-manifest*"$HOME_PAGE") m="chore: update zoom manifest, gallery index and home page counts [skip notices]" ;;
    *"$HOME_PAGE") m="chore: update gallery index and home page counts [skip notices]" ;;
    *zoom-manifest*) m="chore: update zoom manifest and gallery index" ;;
  esac
  # shellcheck disable=SC2086
  commit_paths "$m" $gen_changed
  ok "file generati committati"
else
  ok "niente da committare"
fi

# Il commit automatico dei numeri puo' aver portato il tag: il passo 10 deve
# saperlo. In prova quel commit non c'e': si dice che cosa succederebbe.
tag_before="$SKIP_TAG"
set_skip_tag
if [ "$DRY" -eq 1 ] && [ -z "$MSG" ]; then
  case "$gen_changed" in *"$HOME_PAGE"*) grep -q -x -F "$HOME_PAGE" <<<"$dirty" || SKIP_TAG=1 ;; esac
fi
if [ "$tag_before" -eq 0 ] && [ "$SKIP_TAG" -eq 1 ]; then
  echo "${Y}AVVISO${N} il commit automatico dei numeri porta [skip notices]: nessuna notizia ne' newsletter per tutto il push"
fi

# --- 5 notizie in homepage -------------------------------------------------------
step "5 notizie (push_notices.json)"
if [ "$(git rev-list --count "$BEFORE..HEAD")" -eq 0 ]; then
  skip "nessun commit nel push"
else
  # Evento sintetico con la stessa forma del payload di GitHub: before/after
  # e i messaggi dei commit, senza liste di file, cosi' update_push_notices.py
  # percorre il suo ramo abituale (git log sul range del push).
  python3 -I - "$BEFORE" "$(git rev-parse HEAD)" "$TMPD/event.json" <<'PY' || fail "evento sintetico"
import json, subprocess, sys
before, after, out = sys.argv[1:4]
shas = subprocess.run(["git", "rev-list", "--reverse", f"{before}..{after}"],
                      capture_output=True, text=True, check=True).stdout.split()
def info(sha, fmt):
    return subprocess.run(["git", "log", "-1", f"--format={fmt}", sha],
                          capture_output=True, text=True, check=True).stdout.rstrip("\n")
commits = [{"id": s, "message": info(s, "%B")} for s in shas]
head = {"id": after, "message": info(after, "%B"), "timestamp": info(after, "%cI")}
json.dump({"before": before, "after": after, "commits": commits, "head_commit": head},
          open(out, "w", encoding="utf-8"))
PY
  GITHUB_EVENT_PATH="$TMPD/event.json" python3 scripts/update_push_notices.py > "$TMPD/notices.log" 2>&1 \
    || { sed 's/^/     /' "$TMPD/notices.log"; fail "update_push_notices.py"; }
  sed 's/^/     /' "$TMPD/notices.log"
  if git diff --quiet -- assets/data/push_notices.json; then
    ok "nessuna notizia nuova$([ "$SKIP_TAG" -eq 1 ] && echo ' ([skip notices])')"
  else
    python3 -I - <<'PY' | sed 's/^/     /'
import json
d = json.load(open("assets/data/push_notices.json", encoding="utf-8"))
for n in d.get("latest_push") or []:
    print(f"[{'New' if n.get('change_type') == 'created' else 'Updated'}] {n.get('title')}  ({n.get('page_url')})")
PY
    if [ "$DRY" -eq 1 ]; then skip "dry-run: push_notices.json aggiornato solo per la build, poi ripristinato"
    else commit_paths "chore: update push notices" assets/data/push_notices.json; ok "notizie aggiornate e committate"; fi
  fi
fi

# --- 6 build Jekyll ------------------------------------------------------------------
step "6 build Jekyll"
# Date «Last updated» delle schede: ultimo commit di ogni .md (il commit del
# passo 4 e' gia' fatto). File in .gitignore, letto dai layout.
python3 scripts/build_last_updated.py > "$TMPD/last_updated.log" 2>&1 \
  || { sed 's/^/     /' "$TMPD/last_updated.log"; fail "build_last_updated.py"; }
sed 's/^/     /' "$TMPD/last_updated.log"
JEKYLL_ENV=production bundle exec jekyll build --config _config.yml,_config.production.yml --destination ./_site > "$TMPD/build.log" 2>&1 \
  || { tail -30 "$TMPD/build.log" | sed 's/^/     | /'; fail "jekyll build"; }
grep -E "done in|Destination" "$TMPD/build.log" | sed 's/^ */     /'
ok "_site: $(find _site -type f | wc -l | tr -d ' ') file"

# --- 7 push --------------------------------------------------------------------------
step "7 push su GitHub"
topush="$(git rev-list --count origin/main..HEAD)"
if [ "$DRY" -eq 1 ]; then
  git log --format='%h %s' "origin/main..HEAD" | sed 's/^/     /'
  skip "dry-run: $topush commit non spinti"
elif [ "$topush" -eq 0 ]; then
  [ "$RESUME" -eq 1 ] && ok "gia' su GitHub (ripresa)" || ok "niente da spingere"
else
  echo "$BEFORE" > "$STATE"
  git push --quiet origin HEAD:main || fail "git push"
  ok "$topush commit su GitHub ($(git rev-parse --short HEAD))"
fi
[ "$DRY" -eq 0 ] && [ "$(git rev-list --count "$BEFORE..HEAD")" -gt 0 ] && echo "$BEFORE" > "$STATE"

# --- 8 deploy ------------------------------------------------------------------------
step "8 deploy Cloudflare (medievalvisions-site)"
if [ "$DRY" -eq 1 ]; then
  (cd "$REPO" && "$WRANGLER" deploy --config wrangler.site.toml --dry-run --outdir "$TMPD/worker") > "$TMPD/deploy.log" 2>&1 \
    || { tail -20 "$TMPD/deploy.log" | sed 's/^/     | /'; fail "wrangler deploy --dry-run"; }
  grep -E "Total Upload|dry-run|--dry-run" "$TMPD/deploy.log" | head -3 | sed 's/^ */     /'
  skip "dry-run: configurazione e Worker validi, nulla pubblicato"
else
  "$WRANGLER" deploy --config wrangler.site.toml > "$TMPD/deploy.log" 2>&1 \
    || { tail -20 "$TMPD/deploy.log" | sed 's/^/     | /'; fail "wrangler deploy"; }
  grep -E "static assets|Uploaded|Deployed|custom domain|Current Version ID" "$TMPD/deploy.log" | sed 's/^ */     /'
  ok "deploy riuscito ($(grep -o 'Current Version ID: [0-9a-f-]*' "$TMPD/deploy.log" | head -1))"
fi

# --- 9 verifica del sito live ---------------------------------------------------------
step "9 verifica del sito live"
python3 -I - "$BEFORE" "$SITE" "$DRY" > "$TMPD/verify.log" 2>&1 <<'PY'
import hashlib, re, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path
before, site, dry = sys.argv[1], sys.argv[2], sys.argv[3] == "1"
root = Path("_site")
changed = subprocess.run(["git", "-c", "core.quotepath=false", "diff", "--name-only", f"{before}..HEAD"],
                         capture_output=True, text=True, check=True).stdout.split("\n")
if dry:  # in prova contano anche le modifiche non committate
    changed += subprocess.run(["git", "-c", "core.quotepath=false", "diff", "--name-only", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.split("\n")
PERMALINK = re.compile(r"^permalink:\s*[\"']?([^\"'\s]+)", re.M)
def target(src):
    p = Path(src)
    if p.suffix.lower() in (".md", ".markdown", ".html") and p.exists():
        head = p.read_text(encoding="utf-8", errors="replace")[:3000]
        m = PERMALINK.search(head.split("\n---", 1)[0]) if head.startswith("---") else None
        if m:
            perm = m.group(1).lstrip("/")
            out = perm + "index.html" if perm.endswith("/") or perm == "" else perm
        else:
            out = str(p.with_suffix(".html"))
    else:
        out = src
    if not (root / out).is_file():
        return None
    # I file elencati in .assetsignore stanno in _site ma non vengono
    # pubblicati: sul sito rispondono 404 per scelta.
    if any(out == pat or out.startswith(pat.rstrip("/") + "/") for pat in IGNORED):
        return None
    return out
IGNORED = []
if (root / ".assetsignore").is_file():
    IGNORED = [l.strip() for l in (root / ".assetsignore").read_text().splitlines()
               if l.strip() and not l.lstrip().startswith("#")]
outs = ["index.html", "assets/data/push_notices.json"]
for c in changed:
    c = c.strip()
    if c:
        t = target(c)
        if t and t not in outs:
            outs.append(t)
outs = outs[:80]
def fetch(path):
    url = site + "/" + urllib.parse.quote(path) + f"?publish={int(time.time())}"
    req = urllib.request.Request(url, headers={"User-Agent": "medievalvisions-publish", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:
        return str(e), b""
# Dal 16 dic 2026 Cloudflare inserisce subito dopo <body> un link nascosto,
# diverso a ogni richiesta: <a href=".../cdn-cgi/content?id=..." ...
# style="display: none !important; ..."></a>. Solo nelle pagine .html si toglie
# quel solo elemento (dopo <body>, href con /cdn-cgi/ o la homepage, stile con
# display: none); nient'altro viene normalizzato.
CF_BODY = re.compile(rb"<body\b[^>]*>")
CF_LINK = re.compile(rb"(\s*)(<a\b([^>]*)>[^<]*</a>)")
CF_HOME = {site.encode(), site.encode() + b"/", b"/"}
def strip_cf_link(raw):
    b = CF_BODY.search(raw)
    a = CF_LINK.match(raw, b.end()) if b else None
    if not a:
        return raw
    attrs = a.group(3)
    href = re.search(rb'\shref="([^"]*)"', attrs)
    style = re.search(rb'\sstyle="([^"]*)"', attrs)
    if not (href and style and re.search(rb"display:\s*none", style.group(1))):
        return raw
    if b"/cdn-cgi/" not in href.group(1) and href.group(1) not in CF_HOME:
        return raw
    return raw[:a.start(2)] + raw[a.end(2):]
home, _ = fetch("")
print(f"homepage {site}/ -> {home}")
pending = list(outs)
results = {}
cf_only = set()
for attempt in range(6 if not dry else 1):
    still = []
    for o in pending:
        st, body = fetch(o)
        local = hashlib.sha256((root / o).read_bytes()).digest()
        same = st == 200 and hashlib.sha256(body).digest() == local
        if st == 200 and not same and o.endswith(".html"):
            same = hashlib.sha256(strip_cf_link(body)).digest() == local
            if same:
                cf_only.add(o)
        results[o] = (st, same)
        if not same:
            still.append(o)
    pending = still
    if not pending:
        break
    time.sleep(10)
same = [o for o, (st, s) in results.items() if s]
diff = [o for o, (st, s) in results.items() if not s]
for o in diff:
    print(f"  diverso: /{o} (HTTP {results[o][0]})")
if cf_only:
    n = len(cf_only)
    print(f"  {n} {'pagina identica' if n == 1 else 'pagine identiche'} dopo aver tolto il link nascosto di Cloudflare")
print(f"RESULT {home} {len(same)} {len(results)}")
PY
vrc=$?
grep -v '^RESULT' "$TMPD/verify.log" | sed 's/^/     /'
res="$(grep '^RESULT' "$TMPD/verify.log")"; set -- $res
[ "$vrc" -eq 0 ] && [ -n "$res" ] || fail "verifica non eseguita"
[ "$2" = "200" ] || fail "la homepage non risponde 200 ($2)"
if [ "$DRY" -eq 1 ]; then
  ok "sito live raggiungibile; $3/$4 pagine coinvolte gia' identiche alla build locale (le altre cambierebbero col deploy)"
else
  [ "$3" = "$4" ] || fail "solo $3/$4 pagine aggiornate sul sito live dopo un minuto"
  ok "sito live risponde; $3/$4 pagine coinvolte identiche alla build"
fi

# --- 10 newsletter ---------------------------------------------------------------------
step "10 newsletter"
nl_run() { # $@ = argomenti per send_newsletter_updates.py
  [ -f "$SUBS_FILE" ] || return 3
  ( umask 077; cp "$SUBS_FILE" "$TMPD/subscribers.csv" ) || return 3
  NEWSLETTER_SUBSCRIBERS_FILE="$TMPD/subscribers.csv" \
  SITE_BASE_URL="$SITE" \
  SMTP_HOST="$(kc "$KC_SMTP" host)" SMTP_PORT="$(kc "$KC_SMTP" port)" \
  SMTP_USERNAME="$(kc "$KC_SMTP" username)" SMTP_PASSWORD="$(kc "$KC_SMTP" password)" \
  SMTP_FROM="$(kc "$KC_SMTP" from)" \
    python3 scripts/send_newsletter_updates.py "$@" > "$TMPD/newsletter.log" 2>&1
  local rc=$?
  rm -f "$TMPD/subscribers.csv"
  mask < "$TMPD/newsletter.log" | sed 's/^/     /'
  return $rc
}
if [ "$SKIP_TAG" -eq 1 ]; then
  skip "[skip notices]: nessuna newsletter"
elif [ "$DRY" -eq 1 ]; then
  if [ -f "$SUBS_FILE" ]; then nl_run --dry-run; ok "anteprima (dry-run), nulla spedito"
  else skip "lista iscritti assente ($SUBS_FILE): anteprima non possibile"; fi
else
  [ -f "$SUBS_FILE" ] || fail "lista iscritti assente: $SUBS_FILE"
  for a in host port username password from; do kc_has "$KC_SMTP" "$a" || fail "Portachiavi: manca $KC_SMTP / $a"; done
  nl_run || fail "invio della newsletter non riuscito (il sito e' gia' pubblicato; rilanciando si ritenta l'invio)"
  if git diff --quiet -- assets/data/newsletter_last_notified.json; then
    ok "nessun invio necessario (firma gia' spedita o nessuna notizia)"
  else
    commit_paths "chore: record newsletter send" assets/data/newsletter_last_notified.json
    git pull --quiet --rebase origin main || fail "git pull --rebase prima del push dello stato newsletter"
    git push --quiet origin HEAD:main || fail "push dello stato newsletter"
    ok "newsletter spedita, stato committato e spinto"
  fi
fi
[ "$DRY" -eq 0 ] && rm -f "$STATE"

# --- 11 copie locali ------------------------------------------------------------------
step "11 copie locali"
if [ "$DRY" -eq 1 ]; then
  scripts/backup_to_volume.sh --dry-run 2>&1 | tail -3 | sed 's/^/     /'
  skip "dry-run: copie solo simulate"
else
  scripts/backup_to_volume.sh 2>&1 | tail -3 | sed 's/^/     /'
  if [ "${PIPESTATUS[0]}" -eq 0 ]; then ok "backup su $(head -1 .backup_path 2>/dev/null)"
  else skip "backup non riuscito (vedi .git/backup_to_volume.log)"; fi
fi

summary
exit 0
