"""Timer di Black Desert: i dati (ResetTimers, BossTimers) e i conti alla rovescia. Gli orari
assoluti si calcolano in bdo_schedule.py dagli orari fissi del gioco; i conti alla rovescia
si ricavano da quelli, così restano esatti a ogni ridisegno."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

# Chiavi dei reset mostrati (ResetTimers.resets), nell'ordine in cui si mostrano. Se una chiave
# manca non si mostra. Il nome mostrato è in i18n ("timer.<chiave>").
RESET_KEYS = [
    "daily_reset",
    "weekly_reset",
    "imperial_delivery",
    "trade_reset",
    "barter_reset",
]
BOSS_ROWS_LIMIT = 8


@dataclass
class ResetTimers:
    resets: dict[str, datetime] = field(default_factory=dict)
    # Ciclo giorno/notte: ciclo attuale ("Day"/"Night") e istante del prossimo cambio.
    cycle: str | None = None
    cycle_change: datetime | None = None


@dataclass
class BossGroup:
    names: list[str]
    when: datetime


@dataclass
class BossTimers:
    upcoming: list[BossGroup] = field(default_factory=list)
    previous_names: list[str] = field(default_factory=list)
    previous_when: datetime | None = None


def countdown_text(target: datetime, now: datetime | None = None) -> str:
    """"55m", "12h 55m", "6d 12h". Con l'orario già passato: "ora"."""
    delta = target - (now or datetime.now(timezone.utc))
    if delta <= timedelta(0):
        return "0m"
    minutes = int(delta.total_seconds() // 60)
    hours, minutes = divmod(minutes, 60)
    if hours >= 24:
        days, hours = divmod(hours, 24)
        return f"{days}g {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{max(minutes, 1)}m"


def upcoming_bosses(timers: BossTimers, now: datetime | None = None, limit: int = BOSS_ROWS_LIMIT) -> list[BossGroup]:
    """Solo i boss non ancora comparsi: tra un aggiornamento e l'altro qualcuno può
    essere già passato."""
    now = now or datetime.now(timezone.utc)
    return [group for group in timers.upcoming if group.when > now][:limit]
