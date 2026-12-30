"""Timer di Black Desert calcolati dentro il programma (nessuna chiave, nessun servizio esterno).

Sono orari fissi decisi dal gioco, presi dal sito ufficiale (Adventurer's Guide, naeu.playblackdesert.com):
- Reset giornaliero: ogni giorno alle 00:00 UTC (avviso ufficiale sul cambio d'ora: 01:00 CET = 00:00 UTC).
- Reset settimanale: ogni giovedì alle 00:00 UTC (reset settimanale delle missioni stagionali e di Atoraxxion,
  "ogni giovedì alle 00:00, ora del server"; ogni altra funzione può avere il suo: vedi il commento sotto).
- Consegna imperiale: la quantità di consegna dei pesci si azzera ogni 3 ore dalle 00:00 UTC (pagina "Trading").
- Reset commercio: i prezzi dei beni di scambio cambiano ogni 4 ore, alle 02, 06, 10, 14, 18 e 22 UTC (pagina "Trading").
- Reset baratto: ogni giorno alle 06:00 UTC si azzerano i punti di aggiornamento del baratto (pagina "Sailing & Bartering").
- Ciclo giorno/notte: 4 ore in tutto, 3h20 di giorno e 40 minuti di notte; la notte comincia alle 03:40 UTC
  e poi ogni 4 ore. L'orario di partenza non è scritto sul sito ufficiale: viene dalla libreria "bdo-clock"
  (23:40 UTC del 2018-06-08, cioè 03:40 + 5 cicli) e dall'ultima risposta reale del servizio bdoalerts (11:39 UTC,
  un minuto prima): da confermare guardando il gioco.
- Boss del mondo: la tabella ufficiale "World Boss Schedule" (NA in ora del Pacifico, EU in ora dell'Europa
  centrale), trascritta qui sotto. Gli orari sono sull'orologio locale, quindi in estate (PDT/CEST) cambiano
  rispetto a UTC. Pearl Abyss sposta gli orari con una manutenzione vicina al cambio d'ora, non nel minuto
  esatto in cui scattano gli orologi: per qualche giorno all'anno l'ora può essere sfasata di un'ora.

Non calcolato (nessuna fonte sicura): il reset di Black Shrine ("a mezzanotte di domenica", ambiguo) e i reset di
altre funzioni. La tabella dei boss può cambiare con una patch: dell'ultima modifica trascritta (TABLE_EDIT)
si confronta la data scritta sulla pagina ufficiale (vedi fetch_table_edit) e se è più recente si avvisa."""
import re
from datetime import date, datetime, timedelta, timezone

from gilda_app.utils.bdo_news import download_page
from gilda_app.utils.bdo_timers import BossGroup, BossTimers, ResetTimers
from gilda_app.utils.bdoalerts_api import ApiError

BOSS_TABLE_PAGE = "https://www.naeu.playblackdesert.com/en-US/Wiki?wikiNo=482"
# "Last Edited on" della pagina quando la tabella è stata trascritta. Se la pagina è stata modificata dopo, la
# tabella nel programma può essere vecchia.
TABLE_EDIT = datetime(2026, 10, 29, 16, 27, tzinfo=timezone.utc)
ERROR_REGION_UNSUPPORTED = "region_unsupported"
SUPPORTED_REGIONS = ("eu", "na")  # il sito ufficiale pubblica orari solo per NA/EU

# Orari UTC dei reset.
DAILY_RESET_HOUR = 0
WEEKLY_RESET_WEEKDAY = 3  # giovedì (lunedì = 0)
DELIVERY_EVERY_HOURS = 3
TRADE_RESET_HOURS = (2, 6, 10, 14, 18, 22)
BARTER_RESET_HOUR = 6
CYCLE_LENGTH = timedelta(hours=4)
NIGHT_LENGTH = timedelta(minutes=40)
NIGHT_START = timedelta(hours=3, minutes=40)  # dentro ogni ciclo di 4 ore che parte da mezzanotte UTC

PREVIOUS_LOOKBACK = timedelta(days=2)
LOOKAHEAD_DAYS = 9

# Tabelle: (ora, minuto, [lunedì ... domenica]); ogni cella è "Boss, Boss" oppure "" se non c'è nessun boss.
_BOSS_TABLES = {
    "eu": [  # CET / CEST
        (0, 15, ["Uturi, Kutum", "Sangoon, Karanda", "Golden Pig King, Kzarka", "Uturi, Nouver", "Golden Pig King, Karanda", "Bulgasal, Kzarka", "Bulgasal, Nouver"]),
        (2, 0, ["Sangoon, Karanda", "", "", "Golden Pig King, Kzarka", "Bulgasal, Nouver", "Uturi, Offin", "Golden Pig King, Kutum"]),
        (12, 0, ["Sangoon, Nouver", "Bulgasal, Kutum", "Sangoon, Karanda", "", "Uturi, Kutum", "Golden Pig King, Nouver", "Uturi, Kzarka"]),
        (14, 0, ["Garmoth"] * 7),
        (16, 0, ["Uturi, Kutum", "Golden Pig King, Nouver", "Bulgasal, Offin", "Sangoon, Karanda", "Bulgasal, Kzarka", "", "Vell"]),
        (18, 0, ["Rawr-Rawr"] * 7),
        (19, 0, ["Golden Pig King, Nouver", "Uturi, Kzarka", "Vell", "Bulgasal, Kutum", "Sangoon, Offin", "Sangoon, Karanda", ""]),
        (19, 15, ["", "", "", "", "", "", "Garmoth"]),
        (22, 15, ["Bulgasal, Kzarka", "Quint, Muraka", "Uturi, Nouver", "Quint, Muraka", "Golden Pig King, Kutum", "", "Sangoon, Karanda"]),
        (23, 15, ["Garmoth", "Garmoth", "Garmoth", "Garmoth", "Garmoth", "", "Garmoth"]),
    ],
    "na": [  # PST / PDT
        (0, 0, ["Golden Pig King, Kzarka", "Sangoon, Nouver", "Golden Pig King, Kutum", "Bulgasal, Karanda", "Uturi, Kzarka", "Bulgasal, Nouver", "Sangoon, Offin"]),
        (10, 0, ["Uturi, Nouver", "Golden Pig King, Kutum", "Bulgasal, Nouver", "Sangoon, Kzarka", "Bulgasal, Karanda", "Uturi, Kzarka", "Golden Pig King, Kutum"]),
        (12, 0, ["Garmoth"] * 7),
        (14, 0, ["", "", "", "Quint, Muraka", "Sangoon, Kutum", "", "Vell"]),
        (16, 0, ["Rawr-Rawr"] * 7),
        (17, 0, ["Sangoon, Karanda", "Bulgasal, Kzarka", "Vell", "Uturi, Offin", "Golden Pig King, Nouver", "Quint, Muraka", "Garmoth"]),
        (20, 15, ["Golden Pig King, Kutum", "Sangoon, Nouver", "Sangoon, Karanda", "Bulgasal, Kutum", "Uturi, Kzarka", "", "Uturi, Karanda"]),
        (21, 15, ["Garmoth", "Garmoth", "Garmoth", "Garmoth", "Garmoth", "", "Garmoth"]),
        (22, 15, ["Bulgasal, Offin", "Uturi, Karanda", "Uturi, Kzarka", "Golden Pig King, Nouver", "Sangoon, Karanda", "Golden Pig King, Kutum", "Bulgasal, Nouver"]),
    ],
}


def _last_sunday(year: int, month: int) -> date:
    day = date(year, month, 31) if month in (3, 10) else date(year, month, 30)
    return day - timedelta(days=(day.weekday() + 1) % 7)


def _nth_sunday(year: int, month: int, n: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (n - 1))


def is_dst(region: str, moment_utc: datetime) -> bool:
    """Ora legale in vigore in quell'istante: Europa (dall'ultima domenica di marzo all'ultima di ottobre,
    alle 01:00 UTC) o America del Pacifico (dalla seconda domenica di marzo alla prima di novembre, alle 02:00 locali)."""
    year = moment_utc.year
    if region == "eu":
        start = datetime.combine(_last_sunday(year, 3), datetime.min.time(), timezone.utc) + timedelta(hours=1)
        end = datetime.combine(_last_sunday(year, 10), datetime.min.time(), timezone.utc) + timedelta(hours=1)
    else:
        start = datetime.combine(_nth_sunday(year, 3, 2), datetime.min.time(), timezone.utc) + timedelta(hours=10)
        end = datetime.combine(_nth_sunday(year, 11, 1), datetime.min.time(), timezone.utc) + timedelta(hours=9)
    return start <= moment_utc < end


def _standard_offset(region: str) -> timedelta:
    return timedelta(hours=1) if region == "eu" else timedelta(hours=-8)


def local_to_utc(region: str, local: datetime) -> datetime:
    """L'istante UTC di un orario sull'orologio della regione (naive in ingresso)."""
    standard = _standard_offset(region)
    guess = (local - standard).replace(tzinfo=timezone.utc)
    offset = standard + timedelta(hours=1) if is_dst(region, guess) else standard
    return (local - offset).replace(tzinfo=timezone.utc)


def utc_to_local(region: str, moment_utc: datetime) -> datetime:
    offset = _standard_offset(region) + (timedelta(hours=1) if is_dst(region, moment_utc) else timedelta(0))
    return (moment_utc + offset).replace(tzinfo=None)


def _boss_slots(region: str, start: datetime, end: datetime) -> list[BossGroup]:
    """Tutte le comparse tra due istanti UTC, in ordine. Boss con lo stesso orario stanno in un gruppo solo."""
    table = _BOSS_TABLES[region]
    groups = []
    day = utc_to_local(region, start).date() - timedelta(days=1)
    last_day = utc_to_local(region, end).date() + timedelta(days=1)
    while day <= last_day:
        for hour, minute, cells in table:
            names = [n.strip() for n in cells[day.weekday()].split(",") if n.strip()]
            if not names:
                continue
            when = local_to_utc(region, datetime(day.year, day.month, day.day, hour, minute))
            if start <= when < end:
                groups.append(BossGroup(names, when))
        day += timedelta(days=1)
    groups.sort(key=lambda g: g.when)
    return groups


def compute_boss_timers(region: str, now: datetime | None = None) -> BossTimers:
    """Prossimi boss (da adesso a nove giorni) e l'ultimo comparso, dalla tabella ufficiale."""
    if region not in _BOSS_TABLES:
        raise ApiError(ERROR_REGION_UNSUPPORTED)
    now = now or datetime.now(timezone.utc)
    result = BossTimers(upcoming=[g for g in _boss_slots(region, now, now + timedelta(days=LOOKAHEAD_DAYS)) if g.when > now])
    past = _boss_slots(region, now - PREVIOUS_LOOKBACK, now + timedelta(seconds=1))
    if past:
        result.previous_names, result.previous_when = past[-1].names, past[-1].when
    return result


def _next_at_hours(now: datetime, hours: tuple[int, ...]) -> datetime:
    """Il prossimo istante UTC con una di queste ore esatte (dopo adesso)."""
    for days in range(0, 3):
        day = (now + timedelta(days=days)).replace(hour=0, minute=0, second=0, microsecond=0)
        for hour in hours:
            candidate = day + timedelta(hours=hour)
            if candidate > now:
                return candidate
    raise AssertionError("unreachable")


def compute_reset_timers(now: datetime | None = None) -> ResetTimers:
    """Reset e ciclo giorno/notte, tutti calcolati dagli orari UTC fissi (valgono per NA ed EU)."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    result = ResetTimers()
    result.resets["daily_reset"] = midnight + timedelta(days=1)
    days_to_weekly = (WEEKLY_RESET_WEEKDAY - now.weekday()) % 7 or 7
    result.resets["weekly_reset"] = midnight + timedelta(days=days_to_weekly)
    result.resets["imperial_delivery"] = _next_at_hours(now, tuple(range(0, 24, DELIVERY_EVERY_HOURS)))
    result.resets["trade_reset"] = _next_at_hours(now, TRADE_RESET_HOURS)
    result.resets["barter_reset"] = _next_at_hours(now, (BARTER_RESET_HOUR,))
    # Le notti cominciano alle 03:40 UTC e poi ogni 4 ore (e durano 40 minuti, quindi scavalcano le ore piene).
    since_night_start = (now - midnight - NIGHT_START) % CYCLE_LENGTH
    last_night_start = now - since_night_start
    if since_night_start < NIGHT_LENGTH:
        result.cycle, result.cycle_change = "Night", last_night_start + NIGHT_LENGTH
    else:
        result.cycle, result.cycle_change = "Day", last_night_start + CYCLE_LENGTH
    return result


_EDIT_RE = re.compile(r"Last Edited on\s*:\s*([A-Za-z]{3}) (\d{1,2}), (\d{4}), (\d{1,2}):(\d{2}) \(UTC\)")
_MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


def parse_table_edit(page: str) -> datetime | None:
    """La data di ultima modifica scritta nella pagina ("Last Edited on : Oct 29, 2026, 16:27 (UTC)"), se c'è."""
    match = _EDIT_RE.search(re.sub(r"<[^>]+>", " ", page))
    if not match or match.group(1).lower() not in _MONTHS:
        return None
    month = _MONTHS.index(match.group(1).lower()) + 1
    try:
        return datetime(int(match.group(3)), month, int(match.group(2)), int(match.group(4)), int(match.group(5)), tzinfo=timezone.utc)
    except ValueError:
        return None


def fetch_table_edit() -> datetime | None:
    """Quando la pagina ufficiale dei boss è stata modificata l'ultima volta; None se non si riesce a leggerla
    (rete assente o pagina diversa: in quel caso non si avvisa di niente). Non solleva mai."""
    try:
        return parse_table_edit(download_page(BOSS_TABLE_PAGE))
    except Exception:
        return None


def table_outdated(edit: datetime | None) -> bool:
    """Vero se la pagina ufficiale è stata modificata dopo la tabella trascritta nel programma."""
    return edit is not None and edit > TABLE_EDIT
