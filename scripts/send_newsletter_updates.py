#!/usr/bin/env python3
"""Send newsletter update notifications for new/modified content entries.

This script reads:
- assets/data/push_notices.json (latest content updates)
- newsletter_subscribers.csv (recipient list)

It sends an email to all subscribers when a new update signature appears,
and stores the last-sent signature in assets/data/newsletter_last_notified.json.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
NOTICES_PATH = REPO_ROOT / "assets" / "data" / "push_notices.json"
# La lista iscritti vive fuori dal repository (~/.config/medievalvisions/
# subscribers.csv): scripts/publish.sh la passa con NEWSLETTER_SUBSCRIBERS_FILE.
# Senza variabile vale il file nella radice, che e' quello che scriveva il
# workflow di GitHub Actions.
SUBSCRIBERS_PATH = Path(
    os.environ.get("NEWSLETTER_SUBSCRIBERS_FILE") or REPO_ROOT / "newsletter_subscribers.csv"
)
STATE_PATH = REPO_ROOT / "assets" / "data" / "newsletter_last_notified.json"


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_port(value: str | None, fallback: int) -> int:
    if not value or not value.strip():
        return fallback
    try:
        return int(value.strip())
    except ValueError:
        return fallback


def _parse_int(value: str | None, fallback: int) -> int:
    if not value or not value.strip():
        return fallback
    try:
        return int(value.strip())
    except ValueError:
        return fallback


def _normalize_threshold_mode(value: str | None) -> str:
    mode = (value or "fail").strip().lower()
    if mode in {"warn", "warning"}:
        return "warn"
    return "fail"


def _derive_smtp_host_from_imap(imap_host: str | None) -> str:
    host = (imap_host or "").strip()
    if not host:
        return ""
    if host.startswith("imap."):
        return "smtp." + host[len("imap."):]
    return host


def _load_json(path: Path, fallback: dict) -> dict:
    if not path.exists():
        return fallback
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return fallback


def _load_recipients(path: Path) -> list[str]:
    if not path.exists():
        return []

    seen: set[str] = set()
    recipients: list[str] = []

    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            email_value = (row.get("email") or "").strip().lower()
            if not email_value or "@" not in email_value:
                continue
            if email_value in seen:
                continue
            seen.add(email_value)
            recipients.append(email_value)

    return recipients


# La chiave di `push_notices.json` che porta le sole notizie di questo push.
# L'altra, `notices`, e' la lista rotolante della homepage e qui non si guarda.
LATEST_PUSH_KEY = "latest_push"


def _push_notices(payload: dict) -> list[dict] | None:
    """Le notizie del push corrente: quelle, e solo quelle, che vanno per email.

    `None` quando la chiave manca del tutto, che significa un
    `push_notices.json` scritto da una versione precedente alla separazione
    delle due liste. In quel caso non si spedisce: meglio un annuncio mancato,
    che si rimedia con un push, di un'email costruita su una lista che non si
    sa che cosa rappresenti.

    Lista vuota e' invece un esito legittimo — un push che non ha prodotto
    notizie nuove — e anch'esso non spedisce nulla.
    """
    value = payload.get(LATEST_PUSH_KEY)
    if value is None:
        return None
    return list(value)


def _signature_for_notices(notices: Iterable[dict]) -> str:
    """Firma anti-reinvio dell'elenco delle notizie, nel suo ordine.

    Guarda TUTTE le voci, non la sola testa, e di ciascuna solo i tre campi
    che dicono *che cosa e' successo a quale file*: path, `pushed_at`,
    `change_type`. Titolo e URL restano fuori di proposito — l'oggetto
    dell'email si costruisce sui titoli, e legarli alla firma farebbe partire
    un reinvio a ogni ritocco di un titolo.

    Su quale elenco. Si calcola su `latest_push`, cioe' sulle sole notizie del
    push corrente, che e' esattamente cio' che la newsletter spedisce: la
    firma deve rispondere alla domanda «c'e' qualcosa di nuovo da mandare?»,
    e a quella domanda risponde il push, non la lista rotolante della
    homepage. Calcolarla sulla lista fusa la faceva cambiare anche quando il
    push non portava nulla di proprio e a muoversi era solo il riporto.

    Perche' tutte le voci e non la sola testa. La newsletter spedisce
    l'elenco intero, quindi e' l'elenco intero a definire l'email: una firma
    sulla sola testa lascerebbe passare due errori simmetrici — una testa
    nuova con compagne gia' spedite (email che ripete contenuto vecchio senza
    che nulla lo segnali) e una testa gia' vista con compagne nuove (email
    soppressa benche' porti roba mai spedita).

    La sfumatura da accettare: se la testa e' gia' stata notificata ma le
    compagne cambiano, la newsletter riparte. E' il verso giusto, e due fix
    l'hanno reso stretto. Il ripiego su git e' limitato a `before..after`,
    quindi una lista diversa non puo' nascere dal trascinamento di storia
    vecchia; e ora che la firma guarda `latest_push`, non puo' nascere
    nemmeno dal riporto delle notizie precedenti. Se l'elenco cambia e'
    perche' questo push ha toccato schede diverse.

    I casi degeneri reggono:

    - elenco identico, rigenerato da un re-run del workflow sullo stesso push:
      `pushed_at` viene dal timestamp del commit, non dall'ora corrente,
      quindi la firma coincide e non parte una seconda email;
    - stesso insieme di voci in ordine diverso: la firma cambia, e deve, perche'
      l'ordine decide quale notizia da' il titolo all'oggetto;
    - una voce spinta fuori da MAX_NOTICES da una piu' recente: la firma
      cambia, ma cambia perche' e' entrata una voce nuova, che va spedita;
    - `latest_push` vuota (push senza notizie proprie) o assente (file scritto
      prima della separazione delle liste): `main` esce prima di arrivare qui,
      e lo stato dell'invio resta intatto.
    """
    parts: list[str] = []
    for notice in notices:
        parts.append(
            "|".join(
                [
                    str(notice.get("path") or ""),
                    str(notice.get("pushed_at") or ""),
                    str(notice.get("change_type") or ""),
                ]
            )
        )
    return "\n".join(parts)


def _change_label(change_type: str) -> str:
    return "New" if str(change_type).strip().lower() == "created" else "Updated"


SUBJECT_TITLE_MAX = 60


def _truncate_title(title: str, limit: int = SUBJECT_TITLE_MAX) -> str:
    """Accorcia un titolo lungo per l'oggetto dell'email.

    I client di posta troncano da soli intorno ai 70-80 caratteri, e il
    troncamento loro cade dove capita; meglio farlo qui, dove restano visibili
    il prefisso del sito e il conteggio delle altre novita'.
    """
    cleaned = " ".join(str(title or "").split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit].rstrip(" ,;:-") + "\u2026"


def _build_subject(notices: list[dict]) -> str:
    """Oggetto costruito sulle notizie, non fisso.

    Una notizia sola porta il suo titolo e la sua etichetta; da due in su
    porta la prima — che l'ordinamento di update_push_notices.py garantisce
    essere la piu' rilevante, con le schede nuove prima di quelle ritoccate —
    e il conteggio delle altre.
    """
    if not notices:
        return "Medieval Visions update"

    first = notices[0]
    title = _truncate_title(first.get("title") or "Untitled")

    if len(notices) == 1:
        label = _change_label(str(first.get("change_type") or "modified"))
        return f"Medieval Visions \u2014 [{label}] {title}"

    others = len(notices) - 1
    plural = "update" if others == 1 else "updates"
    return f"Medieval Visions \u2014 {title} and {others} more {plural}"


def _campaign_date() -> str:
    """Data dell'invio (UTC), calcolata una volta sola per tutto il giro."""
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def _with_campaign(href: str, campaign_date: str) -> str:
    """Aggiunge i parametri UTM di GoatCounter, prima dell'eventuale `#`.

    I parametri sono identici per tutti i destinatari: nessun identificativo
    per singolo iscritto, solo la campagna.
    """
    base, hash_sep, fragment = href.partition("#")
    query_sep = "&" if "?" in base else "?"
    base = f"{base}{query_sep}utm_source=newsletter&utm_campaign=newsletter-{campaign_date}"
    return f"{base}{hash_sep}{fragment}"


def _build_message(
    subject: str,
    sender: str,
    recipient: str,
    notices: list[dict],
    site_base_url: str,
    campaign_date: str | None = None,
) -> EmailMessage:
    campaign_date = campaign_date or _campaign_date()
    lines_text: list[str] = [
        "Medieval Visions content update",
        "",
        "The following entries were recently added or modified:",
        "",
    ]
    lines_html: list[str] = [
        "<p><strong>Medieval Visions content update</strong></p>",
        "<p>The following entries were recently added or modified:</p>",
        "<ul>",
    ]

    for notice in notices:
        title = str(notice.get("title") or "Untitled")
        section = str(notice.get("section") or "Other")
        change_type = _change_label(str(notice.get("change_type") or "modified"))
        page_url = str(notice.get("page_url") or "/")
        if page_url.startswith("http://") or page_url.startswith("https://"):
            href = page_url
        else:
            href = f"{site_base_url.rstrip('/')}/{page_url.lstrip('/')}"
        href = _with_campaign(href, campaign_date)
        href_html = href.replace("&", "&amp;")

        lines_text.append(f"- [{change_type}] {title} ({section}) -> {href}")
        lines_html.append(f"<li><strong>{change_type}</strong> {title} ({section}) - <a href=\"{href_html}\">Open entry</a></li>")

    lines_text.extend(
        [
            "",
            "You are receiving this because you subscribed on medievalvisions.com.",
            "For support, you are kindly requested to contact: contact@medievalvisions.com",
            "Thank you for your interest in Medieval Visions!",
        ]
    )
    lines_html.extend(
        [
            "</ul>",
            "<p>You are receiving this because you subscribed on medievalvisions.com.</p>",
            "<p>For support, you are kindly requested to contact: <a href=\"mailto:contact@medievalvisions.com\">contact@medievalvisions.com</a></p>",
            "<p>Thank you for your interest in Medieval Visions!</p>",

        ]
    )

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.set_content("\n".join(lines_text))
    msg.add_alternative("\n".join(lines_html), subtype="html")
    return msg


def _send_messages(
    host: str,
    port: int,
    username: str | None,
    password: str | None,
    sender: str,
    notices: list[dict],
    recipients: list[str],
    subject: str,
    site_base_url: str,
    use_ssl: bool,
    use_starttls: bool,
    campaign_date: str | None = None,
) -> int:
    campaign_date = campaign_date or _campaign_date()
    if use_ssl:
        server: smtplib.SMTP | smtplib.SMTP_SSL
        server = smtplib.SMTP_SSL(host, port, timeout=30, context=ssl.create_default_context())
    else:
        server = smtplib.SMTP(host, port, timeout=30)

    sent = 0
    try:
        server.ehlo()
        if use_starttls and not use_ssl:
            server.starttls(context=ssl.create_default_context())
            server.ehlo()

        if username and password:
            server.login(username, password)

        for recipient in recipients:
            msg = _build_message(subject, sender, recipient, notices, site_base_url, campaign_date)
            server.send_message(msg)
            sent += 1
    finally:
        server.quit()

    return sent


# I log di CI sono pubblici e gli iscritti no: nessun percorso dello script
# stampa un indirizzo, nemmeno mascherato (con due iscritti la maschera non
# nasconderebbe nulla). Si stampano solo numeri; le eccezioni di smtplib, che
# possono citare i destinatari rifiutati, passano da qui.
_EMAIL_RE = re.compile(r"[^\s<>\"',;:()\[\]]+@[^\s<>\"',;:()\[\]]+")


def _redact_addresses(text: str) -> str:
    return _EMAIL_RE.sub("<address>", text)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    # Prima ogni argomento era ignorato: `--help` lanciava l'invio vero. Il
    # parser e' minimo di proposito: un flag ignoto esce con errore (codice 2)
    # prima che main() legga una sola riga di stato.
    parser = argparse.ArgumentParser(
        description=(
            "Send the newsletter for the current push. Configuration is read "
            "from the environment (SMTP_*, NEWSLETTER_*, FORCE_NOTIFY)."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "compute and print status, subject and the number of recipients "
            "(never their addresses), then exit: nothing is sent and the "
            "state file is not written; works even when the signature was "
            "already notified"
        ),
    )
    parser.add_argument(
        "--print-body",
        action="store_true",
        help=(
            "implies --dry-run and also prints the text and HTML bodies of "
            "the email, built for a placeholder recipient (headers and real "
            "addresses are never printed)"
        ),
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    print_body = args.print_body
    dry_run = args.dry_run or print_body
    notices_json = _load_json(NOTICES_PATH, {"notices": []})

    # L'email annuncia il push corrente, non la lista rotolante della
    # homepage: si legge `latest_push` e nient'altro.
    notices = _push_notices(notices_json)
    if notices is None:
        print(
            f"No '{LATEST_PUSH_KEY}' key in push notices: file written before the "
            "rolling/current split. Skipping newsletter notification."
        )
        return 0
    if not notices:
        print("No notices from the current push. Skipping newsletter notification.")
        return 0

    state = _load_json(STATE_PATH, {})
    current_signature = _signature_for_notices(notices)
    force_notify = _parse_bool(os.getenv("FORCE_NOTIFY"), default=False)
    signature_already_notified = state.get("last_signature") == current_signature

    if not force_notify and signature_already_notified:
        print("Newsletter status: skipped: already notified")
        print("Latest notices were already notified. Skipping.")
        if not dry_run:
            return 0
        print("[dry-run] Continuing only to show what would have been sent.")

    if dry_run and (force_notify or not signature_already_notified):
        print("Newsletter status: dry-run: would send")
    elif force_notify and signature_already_notified:
        print("Newsletter status: sent: forced resend")
        print("FORCE_NOTIFY is enabled and the latest notice signature matches the previous send. Continuing with forced resend.")
    elif not signature_already_notified:
        print("Newsletter status: sent: new notice")
        print("Latest notice signature is new. Continuing with newsletter send.")

    recipients = _load_recipients(SUBSCRIBERS_PATH)
    recipient_override = (os.getenv("NEWSLETTER_RECIPIENT_OVERRIDE") or "").strip()
    if recipient_override:
        print("NEWSLETTER_RECIPIENT_OVERRIDE is set; using override recipients only.")
        recipients = [item.strip().lower() for item in recipient_override.split(",") if item.strip()]

    if not recipients:
        print(f"No recipients found in {SUBSCRIBERS_PATH.name}. Skipping.")
        return 0

    print(f"Resolved {len(recipients)} newsletter recipient(s).")

    min_recipients = _parse_int(os.getenv("NEWSLETTER_MIN_RECIPIENTS"), 1)
    if min_recipients < 1:
        min_recipients = 1

    threshold_mode = _normalize_threshold_mode(os.getenv("NEWSLETTER_MIN_RECIPIENTS_MODE"))

    if len(recipients) < min_recipients and not dry_run:
        message = (
            f"Recipient safety check: resolved {len(recipients)} recipient(s), "
            f"minimum required is {min_recipients}."
        )
        if threshold_mode == "warn":
            print(f"WARNING: {message} Continuing because NEWSLETTER_MIN_RECIPIENTS_MODE=warn.")
        else:
            print(f"ERROR: {message}")
            return 1

    imap_host = (os.getenv("IMAP_HOST") or "").strip()
    imap_username = (os.getenv("IMAP_USERNAME") or "").strip() or None
    imap_password = (os.getenv("IMAP_PASSWORD") or "").strip() or None

    host = (os.getenv("SMTP_HOST") or "").strip() or _derive_smtp_host_from_imap(imap_host)
    username = (os.getenv("SMTP_USERNAME") or "").strip() or imap_username
    password = (os.getenv("SMTP_PASSWORD") or "").strip() or imap_password
    sender = (os.getenv("SMTP_FROM") or "contact@medievalvisions.com").strip()
    # NEWSLETTER_SUBJECT resta la scorciatoia per forzare un oggetto fisso;
    # senza di essa l'oggetto si costruisce sulle notizie del giro.
    subject = (os.getenv("NEWSLETTER_SUBJECT") or "").strip() or _build_subject(notices)
    site_base_url = (os.getenv("SITE_BASE_URL") or "https://www.medievalvisions.com").strip()
    secure_mode = (os.getenv("SMTP_SECURE") or "starttls").strip().lower()

    campaign_date = _campaign_date()

    if dry_run:
        print("[dry-run] Nothing sent, state file untouched.")
        print(f"[dry-run] Subject: {subject}")
        print(f"[dry-run] Notices: {len(notices)}")
        print(f"[dry-run] Recipients: {len(recipients)}")
        if len(recipients) < min_recipients:
            print(
                f"[dry-run] A real run would abort: {len(recipients)} recipient(s), "
                f"minimum required is {min_recipients}."
            )
        if print_body:
            msg = _build_message(subject, sender, "recipient@example.invalid", notices, site_base_url, campaign_date)
            text_part = msg.get_body(preferencelist=("plain",))
            html_part = msg.get_body(preferencelist=("html",))
            print("[dry-run] ----- text body -----")
            print(text_part.get_content() if text_part else "")
            print("[dry-run] ----- html body -----")
            print(html_part.get_content() if html_part else "")
        return 0

    if not host:
        print("SMTP_HOST not configured. Skipping newsletter notification.")
        return 0

    use_ssl = secure_mode == "ssl"
    use_starttls = secure_mode != "ssl"
    default_port = 465 if use_ssl else 587
    port = _parse_port(os.getenv("SMTP_PORT"), default_port)

    try:
        sent_count = _send_messages(
            host=host,
            port=port,
            username=username,
            password=password,
            sender=sender,
            notices=notices,
            recipients=recipients,
            subject=subject,
            site_base_url=site_base_url,
            use_ssl=use_ssl,
            use_starttls=use_starttls,
            campaign_date=campaign_date,
        )
    except Exception as exc:
        print(f"Failed to send newsletter notifications: {_redact_addresses(str(exc))}")
        return 1

    now_iso = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    state_payload = {
        "last_sent_at": now_iso,
        "last_signature": current_signature,
        "last_notice_count": len(notices),
        "last_recipient_count": len(recipients),
    }
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state_payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    print(f"Sent newsletter update to {sent_count} recipient(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
