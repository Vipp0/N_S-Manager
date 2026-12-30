import urllib.error
from datetime import date
from unittest.mock import patch

import pytest

from gilda_app.utils import bdo_news as news
from gilda_app.utils.bdo_news import ERROR_SITE_CHANGED, parse_news, parse_news_page, upcoming_maintenance
from gilda_app.utils.bdoalerts_api import ERROR_NETWORK, ApiError

OFFICIAL = "https://www.naeu.playblackdesert.com/News/Notice/Detail?groupContentNo="


def news_page(*rows):
    """Una pagina della bacheca come la serve il sito: il carosello in cima (da ignorare) e poi l'elenco."""
    carousel = "".join(
        f'<div class="news_item"><a href="{url}" name="btnDetail"><div class="row">'
        f'<div class="title_area"><span class="title line_clamp">{title}</span></div></div></a></div>'
        for title, url, _ in rows[:1]
    )
    items = "".join(
        f'<li><a href="{url}" style="cursor:pointer;" name="btnDetail" data-boardno="1"><p class="img_area"></p>'
        f'<div class="desc_area"><strong class="title"><span class="line_clamp">{title}</span>\n'
        f'<span class="desc">x</span><span class="date">{posted}</span></strong></div></a></li>'
        for title, url, posted in rows
    )
    return (
        "<html><body><ul><li><a href='/menu'>Menu</a></li></ul>"
        f'<div class="news_list">{carousel}</div><ul class="thumb_nail_list">{items}</ul></body></html>'
    )


def test_news_page_is_read_from_the_list_and_not_from_the_carousel():
    page = news_page(
        ("December 31 (Thu) Maintenance", OFFICIAL + "11031&countryType=en-US", "Dec 29, 2026 (UTC)"),
        ("Adventurers&#39; Oasis: 2027 Anniversary Fiesta", OFFICIAL + "11029", "Dec 24, 2026 (UTC)"),
        ("December 24 (Thu) Central Market Maintenance", OFFICIAL + "11011", "Dec 24, 2026 (UTC)"),
    )
    items = parse_news_page(page)
    assert len(items) == 3  # il carosello e il menu non contano
    assert items[0].title == "December 31 (Thu) Maintenance"
    assert items[0].maintenance_date == date(2026, 12, 31) and items[0].posted == date(2026, 12, 29)
    assert items[0].url == OFFICIAL + "11031&countryType=en-US" and items[0].affects_servers
    assert items[1].title == "Adventurers' Oasis: 2027 Anniversary Fiesta" and not items[1].is_maintenance
    assert items[2].is_maintenance and not items[2].affects_servers


def test_news_page_keeps_only_links_to_the_official_site():
    items = parse_news_page(news_page(("Qualcosa", "https://altro-sito.example/x", "Dec 29, 2026 (UTC)")))
    assert items[0].title == "Qualcosa" and items[0].url == ""


def test_news_page_without_notices_means_the_site_changed():
    for page in ("", "<html><body>Pagina nuova</body></html>", "<ul><li>solo menu</li></ul>"):
        with pytest.raises(ApiError) as caught:
            parse_news_page(page)
        assert caught.value.kind == ERROR_SITE_CHANGED


def test_fetch_news_reads_the_requested_board_and_cuts_to_the_limit():
    seen = []

    def fake_download(url):
        seen.append(url)
        return news_page(*[(f"Titolo {n}", OFFICIAL + str(n), "Dec 29, 2026 (UTC)") for n in range(30)])

    with patch.object(news, "_download_page", fake_download):
        assert len(news.fetch_news()) == news.NEWS_LIMIT
        assert len(news.fetch_news(news.PATCH_NOTES_BOARD_TYPE, news.PATCH_NOTES_LIMIT)) == news.PATCH_NOTES_LIMIT
    assert seen[0].endswith("?boardType=1") and seen[1].endswith("?boardType=2")


def _http_error(code):
    return urllib.error.HTTPError("https://x", code, "x", {}, None)


@pytest.mark.parametrize("failure, kind", [
    (_http_error(404), ERROR_SITE_CHANGED),
    (_http_error(403), ERROR_SITE_CHANGED),
    (_http_error(503), ERROR_NETWORK),
    (urllib.error.URLError("offline"), ERROR_NETWORK),
    (TimeoutError(), ERROR_NETWORK),
])
def test_download_errors_become_a_kind_the_window_understands(failure, kind):
    with patch.object(news.urllib.request, "urlopen", side_effect=failure):
        with pytest.raises(ApiError) as caught:
            news._download_page("https://www.naeu.playblackdesert.com/x")
    assert caught.value.kind == kind


def test_patch_notes_use_the_updates_board():
    seen = []

    def fake_download(url):
        seen.append(url)
        return news_page(
            ("Patch Notes - October 22, 2026", OFFICIAL + "1", "Oct 22, 2026 (UTC)"),
            ("[Black Desert+] Update Details - October 14, 2026", OFFICIAL + "2", "Oct 14, 2026 (UTC)"),
            ("Pearl Shop Update - October 8, 2026", OFFICIAL + "3", "Oct 8, 2026 (UTC)"),
            ("Patch Notes - October 1, 2026", OFFICIAL + "4", "Oct 1, 2026 (UTC)"),
        )

    with patch.object(news, "_download_page", fake_download):
        items = news.fetch_news(news.PATCH_NOTES_BOARD_TYPE, news.PATCH_NOTES_LIMIT)
    assert seen[0].endswith("?boardType=2")
    assert [i.title for i in items][0] == "Patch Notes - October 22, 2026" and items[0].posted == date(2026, 10, 22)
    assert not any(i.is_maintenance for i in items)  # le patch notes non sono avvisi di manutenzione

PAYLOAD = {
    "updates": [
        {"title": "Known Issues (Last Updated: 09/23/2026 12:00 UTC)", "url": "https://x/1", "date_posted": "Sep 23, 2026 (UTC)"},
        {"title": "September 23 (Wed) Maintenance", "url": "https://x/2", "date_posted": "Sep 22, 2026 (UTC)"},
        {"title": "BLACK DESERT MASTER CLASS 2026", "url": "http://insicuro", "date_posted": "Sep 15, 2026 (UTC)"},
        {"title": "October 1 (Thu) Maintenance", "url": "https://x/3", "date_posted": "Sep 29, 2026 (UTC)"},
        {"nonsense": True},
    ]
}


def test_parse_news_flags_maintenance_and_dates():
    items = parse_news(PAYLOAD)
    assert len(items) == 4
    assert [i.is_maintenance for i in items] == [False, True, False, True]
    assert items[1].maintenance_date == date(2026, 9, 23)
    assert items[1].posted == date(2026, 9, 22)
    assert items[0].maintenance_date is None


def test_parse_news_drops_non_https_urls():
    assert parse_news(PAYLOAD)[2].url == ""


def test_upcoming_maintenance_picks_nearest_future():
    items = parse_news(PAYLOAD)
    assert upcoming_maintenance(items, date(2026, 9, 24)).maintenance_date == date(2026, 10, 1)
    assert upcoming_maintenance(items, date(2026, 10, 2)) is None


def test_maintenance_notice_across_new_year():
    payload = {"updates": [{"title": "January 2 (Thu) Maintenance", "url": "", "date_posted": "Dec 30, 2026 (UTC)"}]}
    assert parse_news(payload)[0].maintenance_date == date(2027, 1, 2)


def test_parse_news_rejects_garbage():
    with pytest.raises(ApiError):
        parse_news({"updates": "boh"})


def _title_item(title, posted="Oct 15, 2026 (UTC)"):
    return parse_news({"updates": [{"title": title, "url": "", "date_posted": posted}]})[0]


def test_temporary_maintenance_title_with_abbreviated_month_and_year():
    # titolo reale del 16 ottobre 2026: mese abbreviato, anno scritto, trattino
    item = _title_item("Oct 16, 2026 (Fri) - Temporary Maintenance")
    assert item.is_maintenance and item.is_temporary
    assert item.maintenance_date == date(2026, 10, 16)


def test_regular_maintenance_is_not_temporary_and_still_parsed():
    item = _title_item("October 15 (Thu) Maintenance", "Oct 13, 2026 (UTC)")
    assert item.is_maintenance and not item.is_temporary
    assert item.maintenance_date == date(2026, 10, 15)


@pytest.mark.parametrize(
    "title",
    ["Sept 3 (Thu) Maintenance", "Sep 3 (Thu) Maintenance", "September 3 (Thu) Maintenance", "Sep. 3rd Maintenance"],
)
def test_month_spellings_are_all_understood(title):
    assert _title_item(title, "Sep 1, 2026 (UTC)").maintenance_date == date(2026, 9, 3)


def test_year_written_in_the_title_beats_the_posted_date():
    assert _title_item("Jan 2, 2027 (Sat) - Temporary Maintenance", "Dec 30, 2026 (UTC)").maintenance_date == date(2027, 1, 2)
    # senza data di pubblicazione leggibile ma con l'anno nel titolo si ricava comunque
    assert _title_item("Oct 16, 2026 Temporary Maintenance", "boh").maintenance_date == date(2026, 10, 16)


def test_non_maintenance_titles_with_dates_are_ignored():
    item = _title_item("BLACK DESERT MASTER CLASS 2026 (Last Updated: October 15, 2026 (Thu) 15:00 UTC)")
    assert not item.is_maintenance and item.maintenance_date is None and not item.is_temporary


def test_temporary_maintenance_is_the_upcoming_one_on_its_own_day():
    items = parse_news({"updates": [
        {"title": "Oct 16, 2026 (Fri) - Temporary Maintenance", "url": "", "date_posted": "Oct 15, 2026 (UTC)"},
        {"title": "October 22 (Thu) Maintenance", "url": "", "date_posted": "Oct 20, 2026 (UTC)"},
    ]})
    assert upcoming_maintenance(items, date(2026, 10, 16)).is_temporary
    assert not upcoming_maintenance(items, date(2026, 10, 17)).is_temporary


def test_central_market_maintenance_is_not_a_server_maintenance():
    # 16 ottobre 2026: oltre alla temporanea c'era un avviso del solo Central Market (20 minuti,
    # il gioco resta acceso): non deve far partire stato "in manutenzione" né il banner dei server
    items = parse_news({"updates": [
        {"title": "October 16 (Fri) Central Market Maintenance", "url": "", "date_posted": "Oct 16, 2026 (UTC)"},
        {"title": "Oct 16, 2026 (Fri) - Temporary Maintenance", "url": "", "date_posted": "Oct 15, 2026 (UTC)"},
    ]})
    assert items[0].is_maintenance and not items[0].affects_servers and items[0].maintenance_date == date(2026, 10, 16)
    assert items[1].affects_servers and items[1].is_temporary
    assert upcoming_maintenance(items, date(2026, 10, 16)).is_temporary  # vince la temporanea
    assert upcoming_maintenance(items[:1], date(2026, 10, 16)) is None  # da sola: nessuna manutenzione dei server


@pytest.mark.parametrize("title", ["October 22 (Thu) Website Maintenance", "Oct 5 (Mon) Payment Service Maintenance"])
def test_other_non_server_maintenances_are_ignored_for_the_server_status(title):
    item = _title_item(title)
    assert item.is_maintenance and not item.affects_servers
