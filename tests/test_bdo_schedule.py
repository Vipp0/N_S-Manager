"""Timer calcolati nel programma (bdo_schedule.py). Le prove con il 24 settembre 2026 confrontano il calcolo con una
risposta vera del servizio bdoalerts di quel giorno (richiesta alle 11:05 UTC): reset giornaliero 25/9 00:00 UTC,
settimanale 1/10 00:00 UTC, consegna imperiale 12:00 UTC, cambio del ciclo 11:39 UTC, boss Garmoth alle 14:00, Sangoon
e Karanda alle 16:00 (ora dell'Europa centrale, CEST), ultimo comparso Golden Pig King e Kzarka alle 02:00."""
from datetime import datetime, timezone

import pytest

from gilda_app.utils import bdo_schedule as sched
from gilda_app.utils.bdoalerts_api import ApiError


def utc(year, month, day, hour=0, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=timezone.utc)


# -- reset ----------------------------------------------------------------------------------------
def test_resets_match_the_real_service_answer_of_24_september_2026():
    timers = sched.compute_reset_timers(utc(2026, 9, 24, 11, 5))
    assert timers.resets["daily_reset"] == utc(2026, 9, 25)
    assert timers.resets["weekly_reset"] == utc(2026, 10, 1)  # giovedì
    assert timers.resets["imperial_delivery"] == utc(2026, 9, 24, 12)
    assert timers.cycle == "Day"
    assert abs((timers.cycle_change - utc(2026, 9, 24, 11, 39)).total_seconds()) <= 60  # il servizio diceva 11:39


def test_weekly_reset_is_the_next_thursday_even_on_a_thursday():
    assert sched.compute_reset_timers(utc(2026, 12, 30, 10)).resets["weekly_reset"] == utc(2026, 12, 31)  # mercoledì
    assert sched.compute_reset_timers(utc(2026, 12, 31, 10)).resets["weekly_reset"] == utc(2027, 1, 7)  # giovedì


@pytest.mark.parametrize("now, expected", [
    (utc(2026, 12, 30, 11, 4), utc(2026, 12, 30, 12)),
    (utc(2026, 12, 30, 12, 0), utc(2026, 12, 30, 15)),
    (utc(2026, 12, 30, 23, 30), utc(2026, 12, 31)),
])
def test_imperial_delivery_every_three_hours_from_midnight(now, expected):
    assert sched.compute_reset_timers(now).resets["imperial_delivery"] == expected


@pytest.mark.parametrize("now, expected", [
    (utc(2026, 12, 30, 11, 4), utc(2026, 12, 30, 14)),
    (utc(2026, 12, 30, 23, 0), utc(2026, 12, 31, 2)),
    (utc(2026, 12, 30, 0, 30), utc(2026, 12, 30, 2)),
])
def test_trade_reset_every_four_hours_from_two(now, expected):
    assert sched.compute_reset_timers(now).resets["trade_reset"] == expected


def test_barter_reset_at_six_utc():
    assert sched.compute_reset_timers(utc(2026, 12, 30, 5, 59)).resets["barter_reset"] == utc(2026, 12, 30, 6)
    assert sched.compute_reset_timers(utc(2026, 12, 30, 6, 0)).resets["barter_reset"] == utc(2026, 12, 31, 6)


def test_black_shrine_reset_is_not_invented():
    assert "blackshrine_reset" not in sched.compute_reset_timers(utc(2026, 12, 30)).resets


@pytest.mark.parametrize("now, cycle, change", [
    (utc(2026, 12, 30, 3, 30), "Day", utc(2026, 12, 30, 3, 40)),
    (utc(2026, 12, 30, 3, 50), "Night", utc(2026, 12, 30, 4, 20)),
    (utc(2026, 12, 30, 4, 10), "Night", utc(2026, 12, 30, 4, 20)),  # la notte scavalca l'ora piena
    (utc(2026, 12, 30, 4, 30), "Day", utc(2026, 12, 30, 7, 40)),
    (utc(2026, 12, 30, 0, 5), "Night", utc(2026, 12, 30, 0, 20)),  # la notte 23:40-00:20 scavalca la mezzanotte
    (utc(2026, 12, 30, 0, 30), "Day", utc(2026, 12, 30, 3, 40)),
    (utc(2026, 12, 30, 23, 50), "Night", utc(2026, 12, 31, 0, 20)),
])
def test_day_night_cycle(now, cycle, change):
    timers = sched.compute_reset_timers(now)
    assert (timers.cycle, timers.cycle_change) == (cycle, change)


def test_day_night_cycle_matches_the_bdo_clock_example():
    # libreria bdo-clock: alle 20:20 UTC del 2018-06-08 è giorno e il prossimo cambio è alle 23:40
    timers = sched.compute_reset_timers(utc(2018, 6, 8, 20, 20))
    assert (timers.cycle, timers.cycle_change) == ("Day", utc(2018, 6, 8, 23, 40))


# -- ora legale ------------------------------------------------------------------------------------
def test_daylight_saving_boundaries_2026():
    assert not sched.is_dst("eu", utc(2026, 3, 29, 0, 59)) and sched.is_dst("eu", utc(2026, 3, 29, 1, 0))
    assert sched.is_dst("eu", utc(2026, 10, 25, 0, 59)) and not sched.is_dst("eu", utc(2026, 10, 25, 1, 0))
    assert not sched.is_dst("na", utc(2026, 3, 8, 9, 59)) and sched.is_dst("na", utc(2026, 3, 8, 10, 0))
    assert sched.is_dst("na", utc(2026, 11, 1, 8, 59)) and not sched.is_dst("na", utc(2026, 11, 1, 9, 0))


def test_local_clock_conversion_follows_daylight_saving():
    winter = sched.local_to_utc("eu", datetime(2026, 12, 30, 14, 0))
    summer = sched.local_to_utc("eu", datetime(2026, 9, 24, 14, 0))
    assert winter == utc(2026, 12, 30, 13) and summer == utc(2026, 9, 24, 12)
    assert sched.local_to_utc("na", datetime(2026, 12, 30, 12, 0)) == utc(2026, 12, 30, 20)
    assert sched.local_to_utc("na", datetime(2026, 9, 24, 12, 0)) == utc(2026, 9, 24, 19)
    assert sched.utc_to_local("eu", utc(2026, 9, 24, 12)) == datetime(2026, 9, 24, 14, 0)


# -- boss ------------------------------------------------------------------------------------------
def test_bosses_match_the_real_service_answer_of_24_september_2026():
    timers = sched.compute_boss_timers("eu", utc(2026, 9, 24, 11, 5))
    first, second = timers.upcoming[0], timers.upcoming[1]
    assert (first.names, first.when) == (["Garmoth"], utc(2026, 9, 24, 12))  # 14:00 CEST
    assert (second.names, second.when) == (["Sangoon", "Karanda"], utc(2026, 9, 24, 14))  # 16:00 CEST
    assert timers.previous_names == ["Golden Pig King", "Kzarka"]
    assert timers.previous_when == utc(2026, 9, 24, 0)  # 02:00 CEST


def test_boss_times_move_with_daylight_saving_but_not_on_the_local_clock():
    winter = sched.compute_boss_timers("eu", utc(2026, 12, 30, 0, 0))  # mercoledì
    wed_14 = next(g for g in winter.upcoming if g.names == ["Garmoth"])
    assert wed_14.when == utc(2026, 12, 30, 13)  # 14:00 CET


def test_na_bosses_use_the_pacific_clock():
    timers = sched.compute_boss_timers("na", utc(2026, 12, 30, 0, 0))  # martedì sera in California, mercoledì UTC
    first = timers.upcoming[0]
    # martedì 29 dicembre, 17:00 PST = 01:00 UTC: Bulgasal e Kzarka
    assert first.names == ["Bulgasal", "Kzarka"] and first.when == utc(2026, 12, 30, 1)


def test_upcoming_bosses_are_sorted_in_the_future_and_never_empty():
    now = utc(2026, 12, 30, 13, 0)
    for region in ("eu", "na"):
        timers = sched.compute_boss_timers(region, now)
        times = [g.when for g in timers.upcoming]
        assert times == sorted(times) and all(t > now for t in times) and len(times) > 20
        assert timers.previous_when is not None and timers.previous_when <= now


def test_boss_tables_have_a_cell_for_every_day():
    for region, rows in sched._BOSS_TABLES.items():
        times = [(h, m) for h, m, _ in rows]
        assert times == sorted(times)
        assert all(len(cells) == 7 for _, _, cells in rows), region


def test_unsupported_region_is_an_error():
    with pytest.raises(ApiError) as caught:
        sched.compute_boss_timers("kr")
    assert caught.value.kind == sched.ERROR_REGION_UNSUPPORTED


# -- controllo della tabella ufficiale -----------------------------------------------------------------
def test_table_edit_is_read_from_the_official_page():
    page = "<div>Request Edit</div><div>Last Edited on : Oct 29, 2026, 16:27 (UTC)</div>"
    assert sched.parse_table_edit(page) == utc(2026, 10, 29, 16, 27)
    assert sched.parse_table_edit("<p>niente</p>") is None
    assert sched.parse_table_edit("Last Edited on : Foo 29, 2026, 16:27 (UTC)") is None


def test_table_is_outdated_only_when_the_page_was_edited_later():
    assert not sched.table_outdated(sched.TABLE_EDIT)
    assert not sched.table_outdated(utc(2026, 10, 1))
    assert sched.table_outdated(utc(2026, 11, 3, 10))
    assert not sched.table_outdated(None)  # pagina illeggibile: nessun avviso


def test_fetch_table_edit_never_raises(monkeypatch):
    def boom(url):
        raise OSError("offline")

    monkeypatch.setattr(sched, "download_page", boom)
    assert sched.fetch_table_edit() is None
    monkeypatch.setattr(sched, "download_page", lambda url: "Last Edited on : Nov 3, 2026, 10:00 (UTC)")
    assert sched.table_outdated(sched.fetch_table_edit())
