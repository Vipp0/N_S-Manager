from datetime import datetime, timezone

from gilda_app.utils.bdo_timers import BossGroup, BossTimers, countdown_text, upcoming_bosses


def utc(day, hour, minute=0):
    return datetime(2026, 9, day, hour, minute, tzinfo=timezone.utc)


def test_upcoming_bosses_drops_past_ones():
    timers = BossTimers(upcoming=[BossGroup(["Garmoth"], utc(24, 12)), BossGroup(["Kutum"], utc(24, 17))])
    remaining = upcoming_bosses(timers, utc(24, 14, 30))
    assert [g.names for g in remaining] == [["Kutum"]]


def test_upcoming_bosses_respects_the_limit():
    timers = BossTimers(upcoming=[BossGroup([f"Boss{n}"], utc(24, 12 + n)) for n in range(5)])
    assert len(upcoming_bosses(timers, utc(24, 11), limit=3)) == 3


def test_countdown_text():
    now = datetime(2026, 9, 24, 11, 4, tzinfo=timezone.utc)
    assert countdown_text(datetime(2026, 9, 24, 12, 0, tzinfo=timezone.utc), now) == "56m"
    assert countdown_text(datetime(2026, 9, 25, 0, 0, tzinfo=timezone.utc), now) == "12h 56m"
    assert countdown_text(datetime(2026, 10, 1, 0, 0, tzinfo=timezone.utc), now) == "6g 12h"
    assert countdown_text(datetime(2026, 9, 24, 11, 0, tzinfo=timezone.utc), now) == "0m"
