"""Stato dei server di Black Desert (in pratica: senza manutenzione oppure in manutenzione), per regione.
Si ricava dagli avvisi ufficiali: vedi maintenance_estimate.py."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

# Ordine con cui le regioni compaiono nella scheda. Il nome mostrato è in i18n ("region.<chiave>").
REGIONS = ["eu", "na", "console-eu", "console-na", "kr", "sa", "asia"]
DEFAULT_REGION = "eu"


@dataclass
class RegionStatus:
    in_maintenance: bool
    ends_at: datetime | None = None
    # Vero se la manutenzione viene da un avviso o da una stima (vedi maintenance_estimate.py).
    estimated: bool = False
    # Con estimated: l'orario viene dall'avviso ufficiale e non dalla stima di riserva.
    official: bool = False


def remaining_text(status: RegionStatus, now: datetime | None = None) -> str | None:
    """Tempo che manca alla fine della manutenzione ("2h 15m", "40m"), None se la fine
    non è nota o è già passata."""
    if status.ends_at is None:
        return None
    delta = status.ends_at - (now or datetime.now(timezone.utc))
    if delta <= timedelta(0):
        return None
    minutes = int(delta.total_seconds() // 60)
    hours, minutes = divmod(minutes, 60)
    if hours >= 24:
        days, hours = divmod(hours, 24)
        return f"{days}g {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{max(minutes, 1)}m"
