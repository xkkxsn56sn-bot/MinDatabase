#!/bin/bash
# Controllo mensile degli zoom su R2 (solo verifica: non carica, non cancella,
# non committa nulla).
#
# Fa, in ordine:
#   1. python3 scripts/check_zoom_r2.py --sha
#      scarica TUTTI gli zoom del manifest da https://zoom.medievalvisions.com
#      e confronta stato 200, Content-Type image/jpeg, byte e sha256;
#   2. scripts/sync_zoom_r2.sh (prova a vuoto, senza --apply)
#      dice se in Zoom/Images ci sono zoom nuovi, cambiati o mancanti rispetto
#      al manifest;
#   3. scrive un riepilogo e lo aggiunge allo storico.
#
# Uscite:
#   logs/r2/r2-mensile-AAAA-MM-GG.log   output completo dei due passi + riepilogo
#   logs/r2/storico.log                 una riga per controllo (data, esito, conteggi)
# I *.log sono ignorati da git.
#
# Codice di uscita: 0 se tutto torna (N/N, nessun FAIL, niente di nuovo o cambiato
# o mancante), 1 altrimenti. In caso di problemi NON ricaricare e NON
# sovrascrivere nulla su R2: uno zoom cambiato si sostituisce con il nome
# -zoom-vN (vedi «MinDatabase - AI Agent Instructions.md», procedura per un
# lotto di zoom).
#
# Uso:
#   scripts/monthly_r2_check.sh [--workers N]

set -uo pipefail

WORKERS=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --workers) [ "$#" -ge 2 ] || { echo "--workers vuole un numero" >&2; exit 2; }
               WORKERS="--workers $2"; shift ;;
    -h|--help) sed -n '2,27p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Opzione sconosciuta: $1" >&2; exit 2 ;;
  esac
  shift
done

REPO="$(cd "$(dirname "$0")/.." && pwd -P)"
cd "$REPO" || exit 2
DAY="$(date +%Y-%m-%d)"
mkdir -p logs/r2
LOG="logs/r2/r2-mensile-$DAY.log"
HIST="logs/r2/storico.log"
: > "$LOG"

say() { echo "$*" | tee -a "$LOG"; }

say "== Controllo mensile R2 — $DAY $(date +%H:%M) =="
say "repo: $REPO"
say ""

# 1. verifica completa contro R2
say "== 1. check_zoom_r2.py --sha (tutti gli zoom) =="
START=$(date +%s)
# shellcheck disable=SC2086
python3 scripts/check_zoom_r2.py --sha $WORKERS 2>&1 | tee -a "$LOG"
RC1=${PIPESTATUS[0]}
SECS=$(( $(date +%s) - START ))
SUMMARY1="$(grep -E '^[0-9]+/[0-9]+ zoom ok' "$LOG" | tail -1)"
NFAIL=$(grep -c '^FAIL ' "$LOG")
NRETRY=$(grep -c '^RETRY ' "$LOG")
say "(durata ${SECS}s, codice $RC1)"
say ""

# 2. prova a vuoto del sync
say "== 2. sync_zoom_r2.sh (prova a vuoto) =="
SYNC_OUT="$(scripts/sync_zoom_r2.sh 2>&1)"
RC2=$?
echo "$SYNC_OUT" | tee -a "$LOG" >/dev/null
echo "$SYNC_OUT"
COUNTS="$(echo "$SYNC_OUT" | grep -Eo 'new: [0-9]+, changed: [0-9]+, missing locally: [0-9]+' | tail -1)"
NEW=$(echo "$COUNTS" | sed -E 's/.*new: ([0-9]+).*/\1/')
CHG=$(echo "$COUNTS" | sed -E 's/.*changed: ([0-9]+).*/\1/')
MIS=$(echo "$COUNTS" | sed -E 's/.*missing locally: ([0-9]+).*/\1/')
say "(codice $RC2)"
say ""

# 3. riepilogo
OK=1
REASONS=""
if [ "$RC1" -ne 0 ] || [ "$NFAIL" -gt 0 ]; then OK=0; REASONS="$REASONS; R2: $NFAIL FAIL"; fi
if [ -z "$SUMMARY1" ]; then OK=0; REASONS="$REASONS; riepilogo di check_zoom_r2 assente"
else
  A=$(echo "$SUMMARY1" | sed -E 's#^([0-9]+)/([0-9]+).*#\1#'); B=$(echo "$SUMMARY1" | sed -E 's#^([0-9]+)/([0-9]+).*#\2#')
  [ "$A" = "$B" ] || { OK=0; REASONS="$REASONS; R2 non N/N ($A/$B)"; }
fi
if [ "$RC2" -ne 0 ] || [ -z "$COUNTS" ]; then OK=0; REASONS="$REASONS; prova del sync non riuscita"
else
  [ "${NEW:-0}" = 0 ] || { OK=0; REASONS="$REASONS; $NEW zoom locali non su R2"; }
  [ "${CHG:-0}" = 0 ] || { OK=0; REASONS="$REASONS; $CHG zoom locali diversi dal manifest"; }
  [ "${MIS:-0}" = 0 ] || { OK=0; REASONS="$REASONS; $MIS zoom del manifest mancanti in locale"; }
fi

say "== Riepilogo =="
say "R2:    ${SUMMARY1:-(nessun riepilogo)}"
say "       FAIL: $NFAIL, RETRY: $NRETRY, durata ${SECS}s"
say "Sync:  ${COUNTS:-(nessun conteggio)}"
if [ "$OK" -eq 1 ]; then
  VERDICT="OK"
  say "Esito: OK — tutti gli zoom rispondono e coincidono con il manifest; niente da caricare."
else
  VERDICT="ATTENZIONE${REASONS}"
  say "Esito: ATTENZIONE${REASONS}"
  say "Non ricaricare né sovrascrivere nulla su R2: riportare le righe FAIL/RETRY e la prova del sync."
fi
say "Log completo: $LOG"

echo "$DAY | $VERDICT | ${SUMMARY1:-?} | FAIL $NFAIL RETRY $NRETRY | ${COUNTS:-?} | ${SECS}s" >> "$HIST"

[ "$OK" -eq 1 ] && exit 0 || exit 1
