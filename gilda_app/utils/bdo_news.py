"""Avvisi ufficiali di Black Desert (NA/EU), in particolare gli annunci di manutenzione.
Si leggono direttamente dalla bacheca del sito ufficiale (nessuna chiave, nessun servizio
esterno in mezzo). Nessuna stima: la data di una manutenzione si ricava solo dal titolo
dell'avviso (es. "September 30 (Wed) Maintenance"); l'orario non c'è nell'elenco e resta
nella pagina dell'avviso, raggiungibile dal link (vedi bdo_notice.py).

Se il sito cambia aspetto la pagina si scarica ma non si trova più nessun avviso: in quel
caso si solleva ERROR_SITE_CHANGED e il programma mette le notizie in standby (vedi
MainWindow._on_news) invece di riprovare ogni cinque minuti."""
import html as html_lib
import http.client
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, timedelta

from gilda_app.utils.bdo_notice import is_official_url
from gilda_app.utils.bdoalerts_api import ERROR_BAD_RESPONSE, ERROR_NETWORK, ApiError

SITE_NEWS_URL = "https://www.naeu.playblackdesert.com/en-US/News/Notice"
FETCH_TIMEOUT_SECONDS = 10
MAX_PAGE_BYTES = 2_000_000
# La pagina si scarica ma non ha più la forma attesa (o il sito non la serve più): serve una correzione.
ERROR_SITE_CHANGED = "site_changed"

NOTICES_BOARD_TYPE = 1
NEWS_LIMIT = 10
# Bacheca "Updates" del sito: le patch notes, cioè cosa cambia a ogni manutenzione.
PATCH_NOTES_BOARD_TYPE = 2
PATCH_NOTES_LIMIT = 3

_MONTHS = {
    name: index
    for index, name in enumerate(
        ["january", "february", "march", "april", "may", "june", "july",
         "august", "september", "october", "november", "december"],
        start=1,
    )
}
_POSTED_RE = re.compile(r"([A-Za-z]{3})[a-z]* (\d{1,2}), (\d{4})")
# "October 8 (Thu) Maintenance" ma anche "Oct 16, 2026 (Fri) - Temporary Maintenance": mese per
# esteso o abbreviato (le forme lunghe prima, altrimenti "Sep" si mangerebbe "September"), anno facoltativo.
_MONTH_WORDS = sorted(list(_MONTHS) + ["jan", "feb", "mar", "apr", "jun", "jul", "aug", "sept", "sep", "oct", "nov", "dec"],
                      key=len, reverse=True)
_TITLE_DATE_RE = re.compile(
    r"\b(" + "|".join(_MONTH_WORDS) + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:,?\s*(\d{4}))?", re.IGNORECASE
)
# Avvisi di manutenzione fuori dal solito calendario del giovedì: durano meno (di solito 2 ore).
_TEMPORARY_WORDS = ("temporary", "emergency")
# Manutenzioni di servizi che non fermano il gioco ("Central Market Maintenance": il gioco resta
# acceso, e di solito dura una ventina di minuti): non sono la manutenzione dei server.
_NOT_SERVER_WORDS = ("central market", "website", "web site", "payment", "forum", "pearl shop")


@dataclass
class NewsItem:
    title: str
    url: str
    posted: date | None
    is_maintenance: bool
    maintenance_date: date | None
    is_temporary: bool = False  # "Temporary Maintenance": fuori calendario, più breve
    affects_servers: bool = True  # False per manutenzioni del solo mercato, sito, pagamenti...


def _parse_posted(text) -> date | None:
    match = _POSTED_RE.search(text) if isinstance(text, str) else None
    if not match:
        return None
    prefix = match.group(1).lower()
    month = next((index for name, index in _MONTHS.items() if name.startswith(prefix)), None)
    if month is None:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(2)))
    except ValueError:
        return None


def _parse_maintenance_date(title: str, posted: date | None) -> date | None:
    match = _TITLE_DATE_RE.search(title)
    if not match or (posted is None and not match.group(3)):
        return None
    word = match.group(1).lower()
    month = _MONTHS[word] if word in _MONTHS else next(i for name, i in _MONTHS.items() if name.startswith(word[:3]))
    day = int(match.group(2))
    try:
        if match.group(3):  # l'anno scritto nel titolo vale più di quello dedotto dalla data di pubblicazione
            return date(int(match.group(3)), month, day)
        result = date(posted.year, month, day)
    except ValueError:
        return None
    # Avviso pubblicato a fine dicembre per una manutenzione di gennaio.
    if result < posted - timedelta(days=180):
        result = result.replace(year=result.year + 1)
    return result


def parse_news(payload: dict) -> list[NewsItem]:
    updates = payload.get("updates")
    if not isinstance(updates, list):
        raise ApiError(ERROR_BAD_RESPONSE)
    items = []
    for raw in updates:
        if not isinstance(raw, dict) or not isinstance(raw.get("title"), str):
            continue
        title = raw["title"].strip()
        posted = _parse_posted(raw.get("date_posted"))
        is_maintenance = "maintenance" in title.lower()
        url = raw.get("url") if isinstance(raw.get("url"), str) else ""
        items.append(
            NewsItem(
                title=title,
                url=url if url.startswith("https://") else "",
                posted=posted,
                is_maintenance=is_maintenance,
                maintenance_date=_parse_maintenance_date(title, posted) if is_maintenance else None,
                is_temporary=is_maintenance and any(word in title.lower() for word in _TEMPORARY_WORDS),
                affects_servers=not any(word in title.lower() for word in _NOT_SERVER_WORDS),
            )
        )
    return items


def upcoming_maintenances(items: list[NewsItem], today: date) -> list[NewsItem]:
    """Gli annunci di manutenzione dei server da oggi in poi, dal più vicino (a parità di giorno,
    nell'ordine delle news: il più recente per primo)."""
    candidates = [
        i for i in items if i.maintenance_date is not None and i.maintenance_date >= today and i.affects_servers
    ]
    return sorted(candidates, key=lambda i: i.maintenance_date)


def upcoming_maintenance(items: list[NewsItem], today: date) -> NewsItem | None:
    """L'annuncio di manutenzione più vicino tra oggi e il futuro, se ce n'è uno. Non sa se è già
    finito: per scegliere quello da mostrare vedi maintenance_estimate.pick_current."""
    candidates = upcoming_maintenances(items, today)
    return candidates[0] if candidates else None


_LIST_ITEM_RE = re.compile(r"<li\b[^>]*>(.*?)</li>", re.S | re.I)
_HREF_RE = re.compile(r'href="([^"]+)"')
_TITLE_RE = re.compile(r'<span class="line_clamp">(.*?)</span>', re.S)
_DATE_RE = re.compile(r'<span class="date">(.*?)</span>', re.S)


def parse_news_page(page: str) -> list[NewsItem]:
    """Gli avvisi dell'elenco della bacheca (solo le voci con il link "Detail": il carosello in
    cima alla pagina ripete gli stessi avvisi con un'altra struttura e non si legge). Solleva
    ApiError(ERROR_SITE_CHANGED) se non se ne trova nessuno: è il segno che il sito è cambiato."""
    rows = []
    for block in _LIST_ITEM_RE.findall(page):
        if 'name="btnDetail"' not in block:
            continue
        href, title, posted = _HREF_RE.search(block), _TITLE_RE.search(block), _DATE_RE.search(block)
        if not (href and title):
            continue
        url = html_lib.unescape(href.group(1)).strip()
        rows.append(
            {
                "title": html_lib.unescape(re.sub(r"<[^>]+>", "", title.group(1))).strip(),
                # L'indirizzo si apre nel browser: solo pagine del sito ufficiale.
                "url": url if is_official_url(url) else "",
                "date_posted": html_lib.unescape(posted.group(1)).strip() if posted else "",
            }
        )
    items = parse_news({"updates": rows})
    if not items:
        raise ApiError(ERROR_SITE_CHANGED)
    return items


def _download_page(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "Night-Shade-Manager", "Accept-Language": "en-US"})
    try:
        with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
            return response.read(MAX_PAGE_BYTES).decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        # Pagina sparita o accesso rifiutato: il sito è cambiato. Gli errori del server sono passeggeri.
        raise ApiError(ERROR_SITE_CHANGED if exc.code in (403, 404, 410) else ERROR_NETWORK) from None
    except (urllib.error.URLError, OSError, http.client.HTTPException):
        raise ApiError(ERROR_NETWORK) from None


def fetch_news(board_type: int = NOTICES_BOARD_TYPE, limit: int = NEWS_LIMIT) -> list[NewsItem]:
    """Gli ultimi `limit` avvisi della bacheca `board_type` (1 avvisi, 2 aggiornamenti). Solleva solo ApiError."""
    return parse_news_page(_download_page(f"{SITE_NEWS_URL}?boardType={int(board_type)}"))[:limit]
