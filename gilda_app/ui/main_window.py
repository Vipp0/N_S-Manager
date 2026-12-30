import os
import sqlite3
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from PySide6.QtCore import QObject, QRect, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QGuiApplication, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QFileDialog, QVBoxLayout
from qfluentwidgets import FluentIcon as FIF
from qfluentwidgets import setThemeColor
from qfluentwidgets import (
    FluentWindow,
    InfoBar,
    InfoBarPosition,
    MessageBox,
    NavigationItemPosition,
    PushButton,
    TransparentToolButton,
)

from gilda_app.db import event_log
from gilda_app.db.backup import (
    AUTO_REASON,
    EXTRA_DIR_SETTING,
    backup_database,
    is_valid_backup,
    latest_auto_backup_time,
    list_backups,
    nightly_backup_due,
    prune_auto_backups,
    restore_backup,
)
from gilda_app.db.holidays import refresh_holidays_if_needed
from gilda_app.db.database import (
    add_member,
    connect,
    delete_member,
    find_by_family_name,
    find_duplicate,
    get_members,
    get_status_history,
    delete_setting,
    get_setting,
    move_member_status,
    old_names_by_member,
    reset_database,
    set_setting,
    update_member,
)
from gilda_app.accent import ACCENT_SETTING, DEFAULT_ACCENT_KEY, accent_hex
from gilda_app.capacity import GUILD_CAPACITY_SETTING, guild_capacity
from gilda_app.i18n import get_language, tr
from gilda_app.seasons import MODE_AUTO, SEASON_MODE_SETTING, active_season, greeting_active
from gilda_app.importer.excel_export import export_workbook
from gilda_app.importer.excel_import import find_intra_file_duplicates, import_row, parse_workbook
from gilda_app.models.member import STATUS_ATTIVO, STATUS_BANNATO, STATUS_EX_MEMBRO, Member, status_label
from gilda_app.ui.bdo_page import BdoPage, timer_summary_lines
from gilda_app.ui.calendar_page import CalendarPage
from gilda_app.ui.dashboard_page import (
    TILE_BDO,
    TILE_CALENDAR,
    TILE_NOTES,
    TILE_SETTINGS,
    TILE_STATS,
    DashboardPage,
    day_text,
)
from gilda_app.ui.changelog_dialog import ChangelogDialog
from gilda_app.ui.global_search import GlobalSearchDialog
from gilda_app.ui.import_dialog import ImportPreviewDialog
from gilda_app.ui.member_dialog import MemberDialog
from gilda_app.ui.member_table import MemberListPage
from gilda_app.ui.move_dialog import MoveDialog
from gilda_app.ui.notes_page import NotesPage
from gilda_app.ui.player_profile_dialog import BdoContext
from gilda_app.ui.progress_dialog import ImportProgressDialog
from gilda_app.ui.reset_dialog import ResetConfirmDialog
from gilda_app.ui.restore_dialog import RestoreBackupDialog, format_backup_when
from gilda_app.ui.server_status_footer import (
    COLOR_MAINTENANCE,
    COLOR_ONLINE,
    ServerStatusFooter,
    announced_color,
    describe_error,
    describe_region,
    describe_region_parts,
)
from gilda_app.ui.settings_page import SettingsPage
from gilda_app.ui.update_strip import UpdateStrip
from gilda_app.ui.update_window import UpdateDownloadWorker, UpdateProgressWindow
from gilda_app.ui.whats_new_dialog import WhatsNewDialog
from gilda_app.whats_new import latest_release, releases_to_show
from gilda_app.ui.event_log_page import EventLogPage
from gilda_app.ui.stats_view import StatsPage
from gilda_app.utils.discord_format import discord_copy_text
from gilda_app.version import __version__
from gilda_app.utils.icons import ban_icon
from gilda_app.utils.paths import app_dir, backups_dir
from gilda_app.utils.bdo_guild import compare_guild, fetch_guild
from gilda_app.utils.bdo_news import (
    ERROR_SITE_CHANGED,
    PATCH_NOTES_BOARD_TYPE,
    PATCH_NOTES_LIMIT,
    fetch_news,
    upcoming_maintenances,
)
from gilda_app.utils.bdo_notice import PublishedSchedule, fetch_schedule
from gilda_app.utils.bdo_schedule import (
    ERROR_REGION_UNSUPPORTED,
    SUPPORTED_REGIONS,
    compute_boss_timers,
    compute_reset_timers,
    fetch_table_edit,
    table_outdated,
)
from gilda_app.utils.bdoalerts_api import ERROR_BAD_RESPONSE, ERROR_NO_KEY, ApiError
from gilda_app.utils.maintenance_estimate import (
    ACTIVE,
    BACK_ONLINE_BANNER,
    ESTIMATED_REGIONS,
    OVER,
    Estimate,
    adjustable,
    apply_estimate,
    estimate_for,
    parse_config,
    parse_temporary_hours,
    pending_notices,
    pick_current,
    recently_finished,
)
from gilda_app.utils.error_log import LOG_NAME, write_entry
from gilda_app.utils.restart import restart_app
from gilda_app.utils.server_status import DEFAULT_REGION, RegionStatus, fetch_server_status
from gilda_app.utils import updater
from gilda_app.utils.update_check import RELEASES_PAGE_URL, ReleaseInfo, fetch_latest_release, is_newer

STATUS_ORDER = [STATUS_ATTIVO, STATUS_EX_MEMBRO, STATUS_BANNATO]
APP_ICON_PATH = Path(__file__).resolve().parent.parent / "resources" / "app_icon.png"
WORDMARK_DEFAULT_PATH = Path(__file__).resolve().parent.parent / "resources" / "wordmark.png"
UPDATE_NOTIFIED_SETTING = "update_notified_version"
API_KEY_SETTING = "bdoalerts_api_key"
SERVER_REGION_SETTING = "server_status_region"
GUILD_NAME_SETTING = "bdo_guild_name"
MAINT_START_SETTING = "maintenance_start_pt"
WHATS_NEW_SEEN_SETTING = "whats_new_seen_version"
# Stato della finestra: il programma si apre a tutto schermo (ingrandita) a meno che non lo si sia chiuso in finestra,
# e dopo un aggiornamento o un riavvio ritrova la stessa finestra. La geometria è quella della finestra non ingrandita.
WINDOW_MAXIMIZED_SETTING = "window_maximized"
WINDOW_GEOMETRY_SETTING = "window_geometry"
WINDOW_STATE_SAVE_DELAY_MS = 600  # si salva poco dopo l'ultima modifica, non a ogni pixel di un ridimensionamento
MAINT_HOURS_SETTING = "maintenance_hours"
MAINT_TEMP_HOURS_SETTING = "maintenance_temp_hours"
SERVER_STATUS_INTERVAL_MS = 5 * 60 * 1000
TIMERS_TICK_MS = 30 * 1000
DAY_CHANGE_TICK_MS = 60 * 1000
NIGHTLY_BACKUP_CHECK_MS = 5 * 60 * 1000
# Il programma resta aperto per giorni: una nuova versione si cerca anche mentre è aperto, non solo all'avvio.
UPDATE_CHECK_INTERVAL_MS = 6 * 60 * 60 * 1000
# Ogni quanto si rilegge l'avviso ufficiale della manutenzione: spesso nel giorno stesso (può essere
# aggiornato, es. allungata), di rado prima.
NOTICE_REFRESH_SOON = timedelta(minutes=15)
NOTICE_REFRESH_LATER = timedelta(hours=6)
# Le patch notes escono una volta a settimana: basta rileggerle ogni ora.
PATCH_NOTES_REFRESH = timedelta(hours=1)
# La tabella dei boss si cambia di rado: basta guardare ogni tanto se la pagina ufficiale è stata modificata.
TABLE_CHECK_REFRESH = timedelta(hours=6)
# Se il sito ufficiale cambia struttura le notizie vanno in standby: si riprova solo ogni ora
# (o subito, con il pulsante Aggiorna) invece che ogni cinque minuti, in attesa di una correzione.
NEWS_STANDBY = timedelta(hours=1)


class _HolidayRefreshSignal(QObject):
    """Ponte verso il thread Qt: un segnale può essere emesso da un altro thread in
    sicurezza, una chiamata diretta a un widget no."""

    finished = Signal(bool)


class _UpdateCheckSignal(QObject):
    finished = Signal(object)  # ReleaseInfo oppure None


class _ServerStatusSignal(QObject):
    # Porta al thread Qt o il dict delle regioni o il "kind" dell'errore (str).
    finished = Signal(object)


class _NewsSignal(QObject):
    finished = Signal(object)


class _TableEditSignal(QObject):
    finished = Signal(object)  # datetime dell'ultima modifica della tabella ufficiale dei boss, oppure None


class _NoticeSignal(QObject):
    finished = Signal(object)  # (url, giorno, PublishedSchedule | None)


class _PatchSignal(QObject):
    finished = Signal(object)  # elenco di NewsItem oppure il "kind" dell'errore


class _GuildSignal(QObject):
    finished = Signal(object)


class MainWindow(FluentWindow):
    # Qt manda ridimensionamenti e spostamenti già mentre la finestra si sta costruendo (dentro super().__init__),
    # prima che il timer esista: finché non c'è, gli eventi non fanno niente.
    _window_state_timer = None

    def __init__(self, conn: sqlite3.Connection, db_path: Path):
        super().__init__()
        self.conn = conn
        self.db_path = db_path
        # Il colore d'accento del tema stagionale si imposta PRIMA di costruire le schede: cambiarlo a finestra
        # già costruita fa ridisegnare gli stili di tutti i widget (da mezzo secondo a due di avvio in più).
        # Il colore scelto in Impostazioni (viola Night Shade di base): da rimettere finita la festa.
        self._default_accent = QColor(accent_hex(get_setting(self.conn, ACCENT_SETTING, DEFAULT_ACCENT_KEY)))
        self._season = None
        self._season_state = None  # (tema, auguri sì/no): serve a capire a mezzanotte se qualcosa è cambiato
        early = active_season(date.today(), get_setting(self.conn, SEASON_MODE_SETTING, MODE_AUTO))
        setThemeColor(QColor(early.accent) if early is not None and early.accent else self._default_accent)

        self.setWindowTitle(f"{tr('window.title')} v{__version__}")
        self.resize(1100, 720)
        self._window_state_timer = QTimer(self)
        self._window_state_timer.setSingleShot(True)
        self._window_state_timer.setInterval(WINDOW_STATE_SAVE_DELAY_MS)
        self._window_state_timer.timeout.connect(self._save_window_state)
        # Sotto questa altezza il pannello di navigazione non fa più stare "Impostazioni"
        # (in fondo, posizione BOTTOM) dentro la finestra: qfluentwidgets non lo scorre,
        # resta semplicemente fuori dai bordi. 680 lascia un margine sopra la soglia reale (~650px).
        self.setMinimumSize(960, 680)
        self._setup_title_bar()
        QShortcut(QKeySequence.Find, self, activated=self._on_global_search)

        self.pages: dict[str, MemberListPage] = {}
        for status in STATUS_ORDER:
            page = MemberListPage(status, self, history_provider=lambda member_id: get_status_history(self.conn, member_id))
            page.setObjectName(f"page_{status}")
            page.edit_requested.connect(self._on_edit)
            page.move_requested.connect(self._on_move)
            page.delete_requested.connect(self._on_delete)
            page.add_requested.connect(self._on_add)
            self.pages[status] = page

        self.dashboard_page = DashboardPage(
            lambda: self.conn, self._notes_text, self._last_backup_text, self
        )
        self.dashboard_page.setObjectName("page_dashboard")
        self.dashboard_page.tile_clicked.connect(self._open_tile)
        self.dashboard_page.add_member_requested.connect(lambda: self._on_add(STATUS_ATTIVO))
        self.dashboard_page.add_event_requested.connect(lambda: self.calendar_page.add_event_today())
        self.dashboard_page.backup_requested.connect(self._on_backup_now)
        self.dashboard_page.maintenance_clicked.connect(lambda: self.switchTo(self.bdo_page))
        self.addSubInterface(self.dashboard_page, FIF.HOME, tr("nav.dashboard"))

        icons = {STATUS_ATTIVO: FIF.PEOPLE, STATUS_EX_MEMBRO: FIF.HISTORY, STATUS_BANNATO: ban_icon()}
        for status in STATUS_ORDER:
            self.addSubInterface(self.pages[status], icons[status], status_label(status))

        self.notes_page = NotesPage(lambda: self.conn, self)
        self.notes_page.setObjectName("page_notes")
        self.addSubInterface(self.notes_page, FIF.QUICK_NOTE, tr("nav.notes"))

        self.calendar_page = CalendarPage(lambda: self.conn, self)
        self.calendar_page.setObjectName("page_calendar")
        self.addSubInterface(self.calendar_page, FIF.CALENDAR, tr("nav.calendar"))
        self._start_holiday_refresh()
        self._start_update_check()
        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(lambda: self._start_update_check(periodic=True))
        self._update_timer.start(UPDATE_CHECK_INTERVAL_MS)

        self.bdo_page = BdoPage(self)
        self.bdo_page.setObjectName("page_bdo")
        self.bdo_page.refresh_requested.connect(self._refresh_news_now)
        self.bdo_page.estimate_extend_requested.connect(self._extend_estimate)
        self.bdo_page.estimate_finished_requested.connect(self._finish_estimate)
        self.addSubInterface(self.bdo_page, FIF.GLOBE, tr("nav.bdo"))

        self.log_page = EventLogPage(lambda: self.conn, self)
        self.log_page.setObjectName("page_log")
        self.log_page.member_requested.connect(self._open_member_from_log)
        self.addSubInterface(self.log_page, FIF.BOOK_SHELF, tr("nav.log"))

        self.stats_page = StatsPage(lambda: self.conn, self._open_nation_in_current, self)
        self.stats_page.setObjectName("page_stats")
        self.addSubInterface(self.stats_page, FIF.PIE_SINGLE, tr("nav.stats"))

        self.settings_page = SettingsPage(self)
        self.settings_page.setObjectName("page_settings")
        self.settings_page.import_requested.connect(self._on_import)
        self.settings_page.export_requested.connect(self._on_export)
        self.settings_page.reset_requested.connect(self._on_reset)
        self.settings_page.language_changed.connect(self._on_language_changed)
        self.settings_page.season_mode_changed.connect(self._on_season_mode_changed)
        self.settings_page.set_season_mode(get_setting(self.conn, SEASON_MODE_SETTING, MODE_AUTO))
        self.settings_page.accent_changed.connect(self._on_accent_changed)
        self.settings_page.set_accent(get_setting(self.conn, ACCENT_SETTING, DEFAULT_ACCENT_KEY))
        self.settings_page.capacity_changed.connect(self._on_capacity_changed)
        self.settings_page.set_capacity(guild_capacity(self.conn))
        self.settings_page.backup_now_requested.connect(self._on_backup_now)
        self.settings_page.open_backups_requested.connect(self._on_open_backups)
        self.settings_page.restore_requested.connect(self._on_restore)
        self.settings_page.extra_dir_pick_requested.connect(self._on_pick_extra_dir)
        self.settings_page.extra_dir_clear_requested.connect(self._on_clear_extra_dir)
        self.settings_page.changelog_requested.connect(self._on_changelog)
        self.settings_page.whats_new_requested.connect(self._show_whats_new_manually)
        self.settings_page.check_update_requested.connect(lambda: self._start_update_check(manual=True))
        self.settings_page.api_key_saved.connect(self._on_api_key_saved)
        self.settings_page.server_region_changed.connect(self._on_server_region_changed)
        self.settings_page.guild_name_saved.connect(self._on_guild_name_saved)
        self.settings_page.maintenance_window_changed.connect(self._on_maintenance_window_changed)
        self.settings_page.set_extra_backup_dir(get_setting(self.conn, EXTRA_DIR_SETTING))
        self.settings_page.set_bdo_settings(
            get_setting(self.conn, API_KEY_SETTING),
            get_setting(self.conn, SERVER_REGION_SETTING, DEFAULT_REGION),
            get_setting(self.conn, GUILD_NAME_SETTING),
            *parse_config(get_setting(self.conn, MAINT_START_SETTING), get_setting(self.conn, MAINT_HOURS_SETTING)),
            parse_temporary_hours(get_setting(self.conn, MAINT_TEMP_HOURS_SETTING)),
        )
        self.addSubInterface(self.settings_page, FIF.SETTING, tr("nav.settings"), NavigationItemPosition.BOTTOM)

        self._setup_server_status_footer()
        self.navigationInterface.setCurrentItem(self.dashboard_page.objectName())
        self.stackedWidget.currentChanged.connect(self._on_page_changed)
        self.apply_season(force=True)
        self.refresh_all()

    # -- tema stagionale ---------------------------------------------------------------------------------
    def apply_season(self, force: bool = False) -> None:
        """Logo, auguri e colore d'accento del periodo (Halloween, Natale...), o l'aspetto normale. Si
        richiama a mezzanotte e cambiando la scelta in Impostazioni: il programma sta aperto per giorni, e
        il tema deve cominciare e finire da solo."""
        mode = get_setting(self.conn, SEASON_MODE_SETTING, MODE_AUTO)
        season = active_season(date.today(), mode)
        greeting = season is not None and greeting_active(season, date.today(), mode)
        state = (season.key if season else None, greeting)
        if not force and state == self._season_state:
            return
        self._season, self._season_state = season, state
        # Prima il colore d'accento: cambiandolo la libreria ridisegna gli stili dei widget, e sovrascriverebbe
        # il colore della scritta di auguri impostato prima.
        setThemeColor(QColor(season.accent) if season is not None and season.accent else self._default_accent)
        wordmark = season.wordmark_path if season else WORDMARK_DEFAULT_PATH
        for page in self.pages.values():
            page.set_wordmark(wordmark)
            page.set_decor(season)
        self.dashboard_page.set_wordmark(wordmark)
        icon = QIcon(str(season.icon_path if season is not None and season.icon_path.exists() else APP_ICON_PATH))
        self.setWindowIcon(icon)  # angolo della barra del titolo e pulsante nella barra delle applicazioni
        QApplication.setWindowIcon(icon)  # anche le finestre di dialogo
        self.dashboard_page.set_decor(season)
        for page in (
            self.notes_page, self.calendar_page, self.bdo_page, self.log_page, self.stats_page, self.settings_page
        ):
            page.set_decor(season)
        if greeting:
            self.dashboard_page.set_greeting(
                tr(f"season.greeting.{season.key}"), season.accent or "", season.decor_path("icon")
            )
        else:
            self.dashboard_page.set_greeting(None)

    def _on_season_mode_changed(self, mode: str) -> None:
        set_setting(self.conn, SEASON_MODE_SETTING, mode)
        self.apply_season()

    def _on_capacity_changed(self, value: int) -> None:
        set_setting(self.conn, GUILD_CAPACITY_SETTING, str(value))
        self.dashboard_page.refresh()

    def _on_accent_changed(self, key: str) -> None:
        set_setting(self.conn, ACCENT_SETTING, key)
        self._default_accent = QColor(accent_hex(key))
        # Se è in corso una festa il suo colore resta; la scelta si vede finita la festa.
        self.apply_season(force=True)

    def closeEvent(self, event) -> None:
        # Il blocco note salva con un ritardo dopo l'ultima battitura: se si chiude
        # l'app proprio in quella finestra andrebbero perse le ultime modifiche.
        self.notes_page.save()
        self._save_window_state()
        super().closeEvent(event)

    # -- stato della finestra (ingrandita o no, posizione e misure) ----------------------------------
    def show_restored(self) -> None:
        """Mostra la finestra come era stata lasciata; la prima volta, a tutto schermo."""
        saved = get_setting(self.conn, WINDOW_GEOMETRY_SETTING)
        try:
            x, y, width, height = (int(part) for part in (saved or "").split(","))
        except ValueError:
            x = y = width = height = None
        if width is not None:
            rect = QRect(x, y, width, height)
            # Solo se la finestra cade su uno schermo che c'è ancora (un monitor scollegato non deve nasconderla).
            if (
                width >= self.minimumWidth() and height >= self.minimumHeight()
                and any(screen.availableGeometry().intersects(rect) for screen in QGuiApplication.screens())
            ):
                self.setGeometry(rect)
        if get_setting(self.conn, WINDOW_MAXIMIZED_SETTING, "1") == "1":
            self.showMaximized()
        else:
            self.show()

    def _save_window_state(self) -> None:
        """Ricorda se la finestra è ingrandita e, per quando non lo è, dove sta e quanto è grande."""
        try:
            maximized = self.isMaximized()
            rect = self.normalGeometry() if maximized else self.geometry()
            set_setting(self.conn, WINDOW_MAXIMIZED_SETTING, "1" if maximized else "0")
            if rect.width() > 0 and rect.height() > 0:
                set_setting(self.conn, WINDOW_GEOMETRY_SETTING, f"{rect.x()},{rect.y()},{rect.width()},{rect.height()}")
        except sqlite3.Error:
            pass  # database già chiuso (programma in chiusura): resta lo stato salvato prima

    def _schedule_window_state_save(self) -> None:
        if self._window_state_timer is not None:
            self._window_state_timer.start()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._schedule_window_state_save()

    def moveEvent(self, event) -> None:
        super().moveEvent(event)
        self._schedule_window_state_save()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == event.Type.WindowStateChange:
            self._schedule_window_state_save()

    def _setup_title_bar(self) -> None:
        if APP_ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(APP_ICON_PATH)))
            # FluentTitleBar.iconLabel (la piccola icona nell'angolo in alto a
            # sinistra della title bar) si aggiorna da solo alla windowIcon, non
            # serve altro codice per quella.

        # Il titolo testuale ("Night_Shade Manager", vedi window.title) resta quello
        # nativo della title bar; il wordmark grafico è nell'intestazione delle liste.
        # self.titleBar/hBoxLayout non sono API pubbliche documentate di qfluentwidgets:
        # se in una versione futura cambiasse struttura, saltiamo semplicemente il resto.
        try:
            title_bar = self.titleBar
            insert_at = title_bar.hBoxLayout.indexOf(title_bar.titleLabel) + 1
        except AttributeError:
            return
        if insert_at <= 0:
            insert_at = 2

        search_btn = TransparentToolButton(title_bar)
        search_btn.setIcon(FIF.SEARCH)
        search_btn.setFixedSize(32, 32)
        search_btn.setToolTip(tr("search.global.tooltip"))
        search_btn.clicked.connect(self._on_global_search)
        title_bar.hBoxLayout.insertWidget(insert_at, search_btn, 0, Qt.AlignLeft | Qt.AlignVCenter)

    def _on_global_search(self) -> None:
        dialog = GlobalSearchDialog(self, self.conn)
        if dialog.exec():
            result = dialog.selected_member()
            if result is not None:
                status, member_id = result
                self.switchTo(self.pages[status])
                self.pages[status].select_member_by_id(member_id)

    # -- refresh -----------------------------------------------------
    def refresh_all(self) -> None:
        old_names = old_names_by_member(self.conn)
        for status, page in self.pages.items():
            page.set_members(get_members(self.conn, status), old_names)
        self.stats_page.refresh()
        self.log_page.refresh()
        self.dashboard_page.refresh()
        if getattr(self, "_guild", None) is not None:
            self._update_guild_comparison()

    def _check_day_change(self) -> None:
        today = date.today()
        if today == self._current_day:
            return
        previous_day, self._current_day = self._current_day, today
        self.apply_season()  # un tema stagionale può cominciare o finire con il nuovo giorno
        self.refresh_all()
        self.calendar_page.follow_new_day(previous_day, today)
        self.calendar_page.refresh()
        self._start_holiday_refresh()  # si rilegge solo se è passato il tempo (ogni ~300 giorni); a mezzanotte basta
        self._update_dashboard_bdo()  # "Oggi/Domani" del banner manutenzione segue il nuovo giorno

    # -- Festività (aggiornamento in background) --------------------------
    def _start_holiday_refresh(self) -> None:
        """Il download è opzionale e non deve mai rallentare l'avvio: gira in un thread
        separato, con la sua connessione al database (sqlite3 non è condivisibile tra
        thread), e aggiorna la scheda Calendario solo se ha trovato qualcosa di nuovo."""
        self._holiday_refresh_signal = _HolidayRefreshSignal()
        self._holiday_refresh_signal.finished.connect(self._on_holidays_refreshed)
        threading.Thread(target=self._refresh_holidays_worker, daemon=True).start()

    def _refresh_holidays_worker(self) -> None:
        updated = refresh_holidays_if_needed(self.db_path)
        self._holiday_refresh_signal.finished.emit(updated)

    def _on_holidays_refreshed(self, updated: bool) -> None:
        if updated:
            self.calendar_page.refresh()

    # -- Dashboard ---------------------------------------------------------------
    def _notes_text(self) -> str:
        return self.notes_page.editor.toPlainText()

    def _last_backup_text(self) -> str | None:
        extra = get_setting(self.conn, EXTRA_DIR_SETTING)
        backups = list_backups(backups_dir(), *([Path(extra)] if extra else []))
        return format_backup_when(backups[0]) if backups else None

    def _open_tile(self, key: str) -> None:
        pages = {
            TILE_STATS: self.stats_page,
            TILE_CALENDAR: self.calendar_page,
            TILE_BDO: self.bdo_page,
            TILE_NOTES: self.notes_page,
            TILE_SETTINGS: self.settings_page,
        }
        self.switchTo(pages.get(key) or self.pages[key])

    def _on_page_changed(self, _index: int) -> None:
        # Calendario, note e backup cambiano fuori da refresh_all: la dashboard si
        # aggiorna quando ci si torna, così non mostra mai dati vecchi.
        if self.stackedWidget.currentWidget() is self.dashboard_page:
            self.dashboard_page.refresh()

    # -- Stato server BDO (footer + scheda BDO) --------------------------------
    def _setup_server_status_footer(self) -> None:
        # Le pagine stanno in widgetLayout (solo lo stackedWidget): lo si affianca al
        # footer in una colonna, così la striscia sta sotto il contenuto e non sotto
        # anche la barra di navigazione. widgetLayout non è API documentata: se cambiasse
        # struttura in una versione futura, il footer semplicemente non compare.
        self._server_statuses: dict = {}
        self._server_error: str | None = ERROR_NO_KEY
        self._server_busy = False
        self._upcoming_maintenance: str | None = None
        self._upcoming_maintenance_date: date | None = None
        self._upcoming_maintenance_temporary = False  # l'avviso è una manutenzione temporanea (più breve)
        self._upcoming_notice_url = ""
        self._news_items: list = []  # le news già lette, per i banner delle manutenzioni successive
        self._notice_cache: dict[str, tuple[datetime, PublishedSchedule | None]] = {}
        self._notice_busy = False
        self._notice_signal = _NoticeSignal()
        self._notice_signal.finished.connect(self._on_notice)
        self._patch_signal = _PatchSignal()
        self._patch_signal.finished.connect(self._on_patch_notes)
        self._patch_last_fetch: datetime | None = None
        self._news_busy = False
        self._news_standby_until: datetime | None = None  # sito cambiato: niente richieste fino a quest'ora
        # Proroga (+1 ora) e "già finita" segnalate a mano, per data di manutenzione: restano solo in memoria.
        self._estimate_adjust: dict[date, tuple[timedelta, datetime | None]] = {}
        # Per regione: quando l'API ha visto i server tornare online dopo una manutenzione (banner verde).
        self._back_online_at: dict[str, datetime] = {}
        self._maintenance_seen_live = False  # vera anche per un attimo: evita che l'avviso
        # torni "annunciata" appena finisce, lo stesso giorno in cui è cominciata davvero.
        self._server_status_signal = _ServerStatusSignal()
        self._server_status_signal.finished.connect(self._on_server_status)
        self._resets = None
        self._bosses = None
        self._timers_error: str | None = None
        self._guild = None
        self._guild_error: str | None = None
        self._guild_signal = _GuildSignal()
        self._guild_signal.finished.connect(self._on_guild)
        self._table_edit_signal = _TableEditSignal()
        self._table_edit_signal.finished.connect(self._on_table_edit)
        self._table_last_check: datetime | None = None
        self._news_signal = _NewsSignal()
        self._news_signal.finished.connect(self._on_news)
        self.server_footer = ServerStatusFooter(self)
        self.server_footer.clicked.connect(self._on_footer_clicked)
        try:
            self.widgetLayout.removeWidget(self.stackedWidget)
            column = QVBoxLayout()
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(0)
            # Striscia "nuova versione": in cima alla colonna, sotto la barra del titolo, nascosta finché
            # non serve. Se la struttura di qfluentwidgets cambiasse, resta l'avviso a comparsa (InfoBar).
            self.update_strip = UpdateStrip(self)
            self.update_strip.clicked.connect(lambda: self._offer_update(self._announced_update))
            column.addWidget(self.update_strip)
            column.addWidget(self.stackedWidget, 1)
            column.addWidget(self.server_footer)
            self.widgetLayout.addLayout(column)
        except AttributeError:
            self.server_footer.hide()
            self.update_strip = None
        self._update_server_footer()
        self._server_timer = QTimer(self)
        self._server_timer.timeout.connect(self._refresh_server_status)
        self._server_timer.start(SERVER_STATUS_INTERVAL_MS)
        # Reset, ciclo e boss si calcolano nel programma dagli orari fissi del gioco, ogni mezzo minuto.
        self._timers_tick = QTimer(self)
        self._timers_tick.timeout.connect(self._refresh_timers)
        # Anche lo stato stimato dipende dall'ora: va ricontrollato senza aspettare l'API.
        self._timers_tick.timeout.connect(self._update_server_footer)
        self._timers_tick.start(TIMERS_TICK_MS)
        self._refresh_timers()
        self._refresh_server_status()

        # Il programma resta spesso aperto per giorni: senza questo controllo, "oggi" nel
        # calendario e nella dashboard (evidenze, "Oggi/Domani", compleanni, anniversari...)
        # restava congelato al giorno in cui l'app era stata aperta. Un controllo al minuto
        # è economico (solo un confronto di date) e si accorge del cambio anche dopo una
        # sospensione del PC, senza doverne inseguire l'orario esatto della mezzanotte.
        self._current_day = date.today()
        self._day_tick = QTimer(self)
        self._day_tick.timeout.connect(self._check_day_change)
        self._day_tick.start(DAY_CHANGE_TICK_MS)

        # Il programma resta aperto per giorni: la copia automatica dell'avvio non basta, quindi
        # ogni notte se ne fa un'altra (vedi db/backup.py). Il controllo costa quasi niente.
        self._backup_tick = QTimer(self)
        self._backup_tick.timeout.connect(self._nightly_backup_check)
        self._backup_tick.start(NIGHTLY_BACKUP_CHECK_MS)

    def _server_region(self) -> str:
        return get_setting(self.conn, SERVER_REGION_SETTING, DEFAULT_REGION) or DEFAULT_REGION

    def _refresh_server_status(self) -> None:
        """Richiesta in un thread a parte (mai bloccare l'interfaccia). La chiave si
        legge qui, nel thread Qt, perché la connessione sqlite non è usabile altrove.
        Senza chiave non parte nessuna richiesta a bdoalerts (stato server, gilda); le notizie dal
        sito ufficiale partono comunque, e i timer si calcolano nel programma."""
        self._refresh_news()  # le notizie vengono dal sito ufficiale: non servono la chiave
        api_key = get_setting(self.conn, API_KEY_SETTING)
        if not api_key:
            self._on_server_status(ERROR_NO_KEY)
            return
        if self._server_busy:
            return
        self._server_busy = True
        guild_name = get_setting(self.conn, GUILD_NAME_SETTING) or ""
        threading.Thread(
            target=self._server_status_worker,
            args=(api_key, self._server_region(), guild_name),
            daemon=True,
        ).start()

    def _refresh_news_now(self) -> None:
        """Il pulsante Aggiorna: riprova subito anche se le notizie sono in standby."""
        self._news_standby_until = None
        self._refresh_server_status()

    def _refresh_news(self) -> None:
        """Avvisi e patch notes dal sito ufficiale, in un thread a parte. In standby (sito cambiato) non parte niente."""
        now = datetime.now(timezone.utc)
        if self._news_busy or (self._news_standby_until is not None and now < self._news_standby_until):
            return
        self._news_busy = True
        patches_due = self._patch_last_fetch is None or now - self._patch_last_fetch >= PATCH_NOTES_REFRESH
        table_due = self._table_last_check is None or now - self._table_last_check >= TABLE_CHECK_REFRESH
        threading.Thread(target=self._news_worker, args=(patches_due, table_due), daemon=True).start()

    def _news_worker(self, patches_due: bool, table_due: bool = False) -> None:
        # Le patch notes sono secondarie e si emettono prima: _on_news (l'ultima) libera il thread per il giro dopo.
        try:
            if table_due:
                self._table_edit_signal.finished.emit(fetch_table_edit())
            if patches_due:
                self._patch_signal.finished.emit(
                    self._fetch_or_kind(fetch_news, PATCH_NOTES_BOARD_TYPE, PATCH_NOTES_LIMIT)
                )
            self._news_signal.finished.emit(self._fetch_or_kind(fetch_news))
        except RuntimeError:  # la finestra è stata chiusa mentre si scaricava: niente da aggiornare
            pass

    @staticmethod
    def _fetch_or_kind(fetch, *args):
        """Il risultato di fetch(*args), oppure il "kind" dell'errore. Anche un imprevisto
        non previsto diventa un errore da mostrare: se il thread morisse in silenzio,
        _server_busy resterebbe vero e i controlli successivi non partirebbero più."""
        try:
            return fetch(*args)
        except ApiError as exc:
            return exc.kind
        except Exception:
            return ERROR_BAD_RESPONSE

    def _server_status_worker(self, api_key: str, region: str, guild_name: str) -> None:
        self._server_status_signal.finished.emit(self._fetch_or_kind(fetch_server_status, api_key))
        if guild_name:
            self._guild_signal.finished.emit(self._fetch_or_kind(fetch_guild, api_key, region, guild_name))
        else:
            self._guild_signal.finished.emit("no_guild_name")

    def _on_guild(self, result) -> None:
        if isinstance(result, str):
            self._guild = None
            self._guild_error = result
        else:
            self._guild = result
            self._guild_error = None
        self._update_guild_comparison()

    def _update_guild_comparison(self) -> None:
        """Ricalcolato anche quando cambiano i membri (refresh_all), non solo quando
        arrivano dati nuovi dall'API."""
        if self._guild is not None:
            names = {
                status: [m.family_name for m in get_members(self.conn, status)] for status in STATUS_ORDER
            }
            comparison = compare_guild(self._guild.members, names)
            self.bdo_page.show_guild(
                self._guild, comparison, {status: status_label(status) for status in STATUS_ORDER}
            )
        elif self._guild_error == "no_guild_name":
            self.bdo_page.show_guild_message(tr("bdo.guild_no_name"))
        elif self._guild_error:
            self.bdo_page.show_guild_message(describe_error(self._guild_error)[0])

    def _bdo_context(self) -> BdoContext | None:
        api_key = get_setting(self.conn, API_KEY_SETTING)
        if not api_key:
            return None
        return BdoContext(
            api_key=api_key,
            region=self._server_region(),
            guild_name=get_setting(self.conn, GUILD_NAME_SETTING) or "",
            guild=self._guild,
        )

    def _on_guild_name_saved(self, name: str) -> None:
        if name:
            set_setting(self.conn, GUILD_NAME_SETTING, name)
        else:
            delete_setting(self.conn, GUILD_NAME_SETTING)
        self._refresh_server_status()

    def _refresh_timers(self) -> None:
        """Reset, ciclo giorno/notte e boss, calcolati adesso dagli orari fissi del gioco (vedi bdo_schedule.py).
        Solo NA ed EU: per le altre regioni il sito ufficiale non pubblica gli orari."""
        region = self._server_region()
        if region not in SUPPORTED_REGIONS:
            self._resets = self._bosses = None
            self._timers_error = ERROR_REGION_UNSUPPORTED
        else:
            now = datetime.now(timezone.utc)
            self._resets = compute_reset_timers(now)
            self._bosses = compute_boss_timers(region, now)
            self._timers_error = None
        self.bdo_page.set_timer_data(self._resets, self._bosses, self._timers_error)
        self._render_timers()

    def _on_table_edit(self, edit) -> None:
        """La tabella dei boss del programma è quella del 29-10-2026: se la pagina ufficiale è stata
        modificata dopo, gli orari mostrati potrebbero essere vecchi e lo si dice sotto l'elenco."""
        if edit is None:  # pagina non leggibile: nessun avviso, si riprova al prossimo giro
            return
        self._table_last_check = datetime.now(timezone.utc)
        self.bdo_page.set_boss_warning(
            tr("bdo.boss_table_outdated", date=edit.strftime("%d-%m-%Y")) if table_outdated(edit) else ""
        )

    def _render_timers(self) -> None:
        self.bdo_page.render_timers()
        lines = timer_summary_lines(self._resets, self._bosses, datetime.now(timezone.utc))
        if not lines and self._timers_error:
            lines = [describe_error(self._timers_error)[0]]
        self.dashboard_page.set_timers(lines)

    def _pending(self, items) -> list:
        """Gli annunci di manutenzione non ancora finiti da più di mezz'ora, dal più vicino."""
        start, hours = parse_config(
            get_setting(self.conn, MAINT_START_SETTING), get_setting(self.conn, MAINT_HOURS_SETTING)
        )

        def published_for(item):
            cached = self._notice_cache.get(item.url)
            schedule = cached[1] if cached else None
            return schedule if schedule is not None and schedule.day == item.maintenance_date else None

        return pending_notices(
            upcoming_maintenances(items, date.today()),
            datetime.now(timezone.utc),
            start,
            hours,
            parse_temporary_hours(get_setting(self.conn, MAINT_TEMP_HOURS_SETTING)),
            published_for,
            lambda day: self._estimate_adjust.get(day, (timedelta(0), None)),
        )

    def _pick_upcoming(self, items):
        """L'annuncio da mostrare in primo piano: il primo non ancora finito da più di mezz'ora."""
        pending = self._pending(items)
        return pending[0] if pending else None

    def _extra_pending(self) -> list:
        """Le manutenzioni successive a quella in primo piano (al massimo due), per i banner impilati."""
        primary_url, primary_day = self._upcoming_notice_url, self._upcoming_maintenance_date
        return [
            item
            for item in self._pending(self._news_items)
            if not (item.url == primary_url and item.maintenance_date == primary_day)
        ][:2]

    def _on_patch_notes(self, result) -> None:
        if isinstance(result, str):
            self.bdo_page.show_patch_error(result)  # si riprova al prossimo giro (5 minuti)
        else:
            self._patch_last_fetch = datetime.now(timezone.utc)
            self.bdo_page.show_patch_notes(result)

    def _on_news(self, result) -> None:
        self._news_busy = False
        if result == ERROR_SITE_CHANGED:  # la pagina non ha più la forma attesa: standby fino alla prossima ora
            self._news_standby_until = datetime.now(timezone.utc) + NEWS_STANDBY
        self._news_items = [] if isinstance(result, str) else result
        if isinstance(result, str):
            self.bdo_page.show_news_error(result)
            self._upcoming_maintenance = None
            self._upcoming_maintenance_date = None
            self._upcoming_maintenance_temporary = False
            self._upcoming_notice_url = ""
        else:
            upcoming = self._pick_upcoming(result)
            self.bdo_page.show_news(result, upcoming)
            new_date = upcoming.maintenance_date if upcoming else None
            if new_date != self._upcoming_maintenance_date:
                self._maintenance_seen_live = False  # è un nuovo annuncio, si riparte da "annunciata"
            self._upcoming_maintenance_date = new_date
            self._upcoming_maintenance_temporary = bool(upcoming and upcoming.is_temporary)
            self._upcoming_notice_url = upcoming.url if upcoming else ""
            self._upcoming_maintenance = (
                tr(
                    "bdo.news_upcoming_temp" if upcoming.is_temporary else "bdo.news_upcoming",
                    date=upcoming.maintenance_date.strftime("%d-%m-%Y"),
                )
                if upcoming
                else None
            )
        self._maybe_fetch_notice()
        # L'annuncio può arrivare dopo lo stato dei server: footer, scheda BDO e dashboard
        # (che dipendono da entrambi) si ricalcolano subito, senza aspettare il giro successivo.
        self._update_server_footer()

    def _on_server_status(self, result) -> None:
        self._server_busy = False
        if isinstance(result, str):
            self._server_error = result
            self.bdo_page.show_error(result)
        else:
            self._server_error = None
            now = datetime.now(timezone.utc)
            for region, status in result.items():
                before = self._server_statuses.get(region)
                if before is not None and before.in_maintenance and not status.in_maintenance:
                    self._back_online_at[region] = now  # l'API stessa li ha visti tornare: certo
            self._server_statuses = result
        self._update_server_footer()

    # -- Stima della manutenzione (quando l'API dice "online" a server spenti) ----
    def _estimate_config(self) -> tuple[int, int]:
        """(inizio a Los Angeles, durata in ore): la durata è quella delle manutenzioni temporanee
        se l'avviso in corso lo è."""
        start, hours = parse_config(
            get_setting(self.conn, MAINT_START_SETTING), get_setting(self.conn, MAINT_HOURS_SETTING)
        )
        if self._upcoming_maintenance_temporary:
            hours = parse_temporary_hours(get_setting(self.conn, MAINT_TEMP_HOURS_SETTING))
        return start, hours

    # -- Orario letto dall'avviso ufficiale (se non si riesce, resta la stima di riserva) ----
    def _maybe_fetch_notice(self) -> None:
        """Rilegge l'orario dall'avviso di ogni manutenzione mostrata (la principale e le successive),
        una alla volta e solo se la lettura è vecchia."""
        if self._notice_busy:
            return
        now = datetime.now(timezone.utc)
        shown = [(self._upcoming_notice_url, self._upcoming_maintenance_date)]
        shown += [(item.url, item.maintenance_date) for item in self._extra_pending()]
        for url, day in shown:
            if not url or day is None:
                continue
            cached = self._notice_cache.get(url)
            limit = NOTICE_REFRESH_SOON if day <= now.date() + timedelta(days=1) else NOTICE_REFRESH_LATER
            if cached is not None and now - cached[0] < limit:
                continue
            self._notice_busy = True
            threading.Thread(target=self._notice_worker, args=(url, day), daemon=True).start()
            return

    def _notice_worker(self, url: str, day: date) -> None:
        schedule = fetch_schedule(url, day)
        try:
            self._notice_signal.finished.emit((url, day, schedule))
        except RuntimeError:  # la finestra è stata chiusa mentre si scaricava: niente da aggiornare
            pass

    def _on_notice(self, result) -> None:
        self._notice_busy = False
        url, _day, schedule = result
        previous = self._notice_cache.get(url)
        if schedule is None and previous is not None and previous[1] is not None:
            schedule = previous[1]  # una lettura fallita non cancella un orario già noto
        self._notice_cache[url] = (datetime.now(timezone.utc), schedule)
        self._update_server_footer()

    def _published_schedule(self) -> PublishedSchedule | None:
        cached = self._notice_cache.get(self._upcoming_notice_url)
        schedule = cached[1] if cached else None
        return schedule if schedule is not None and schedule.day == self._upcoming_maintenance_date else None

    def _current_estimate(self, now: datetime | None = None) -> Estimate | None:
        day = self._upcoming_maintenance_date
        extra, ended_at = self._estimate_adjust.get(day, (timedelta(0), None)) if day else (timedelta(0), None)
        return estimate_for(
            day, now or datetime.now(timezone.utc), *self._estimate_config(), extra, ended_at, self._published_schedule()
        )

    def _effective_statuses(self) -> dict:
        """Gli stati dell'API, con la stima al posto di "online" mentre dura la finestra."""
        return apply_estimate(self._server_statuses, self._current_estimate())

    def _update_estimate_controls(self) -> None:
        now = datetime.now(timezone.utc)
        estimate = self._current_estimate(now)
        day = self._upcoming_maintenance_date
        ended_early = bool(day and self._estimate_adjust.get(day, (None, None))[1] is not None)
        api_confirms = any(
            self._server_statuses.get(region) is not None and self._server_statuses[region].in_maintenance
            for region in ESTIMATED_REGIONS
        )
        if self._server_error or ended_early or api_confirms or not adjustable(estimate, now):
            self.bdo_page.set_estimate_controls(False)
            return
        start = estimate.start.astimezone().strftime("%H:%M")
        end = estimate.end.astimezone().strftime("%H:%M")
        # In corso bastano i pulsanti; a fine prevista passata serve la domanda "ancora fuori servizio?".
        text = tr("bdo.estimate.over", end=end) if estimate.phase != ACTIVE else ""
        self.bdo_page.set_estimate_controls(True, text, estimate.phase == ACTIVE)

    def _update_maintenance_info(self) -> None:
        """Blocco della scheda BDO: titolo "Manutenzione [temporanea] · oggi, 10:00 – 12:00" e motivo."""
        estimate = self._current_estimate()
        if self._server_error or estimate is None or estimate.phase == OVER:
            self.bdo_page.set_maintenance_info(None, "", "", "")
            return
        temporary = self._upcoming_maintenance_temporary
        in_progress = estimate.phase == ACTIVE or any(
            self._server_statuses.get(region) is not None and self._server_statuses[region].in_maintenance
            for region in ESTIMATED_REGIONS
        )
        when = day_text(
            self._upcoming_maintenance_date, date.today(), self._upcoming_maintenance_date.strftime("%d-%m-%Y")
        ).lower()
        title = tr(
            "bdo.maint_title_temp" if temporary else "bdo.maint_title",
            when=when,
            start=estimate.start.astimezone().strftime("%H:%M"),
            end=estimate.end.astimezone().strftime("%H:%M"),
        )
        api_confirms = any(
            self._server_statuses.get(region) is not None and self._server_statuses[region].in_maintenance
            and not self._server_statuses[region].estimated
            for region in ESTIMATED_REGIONS
        )
        source = "bdo.source.api" if api_confirms else "bdo.source.official" if estimate.official else "bdo.source.estimate"
        schedule = self._published_schedule()
        color = COLOR_MAINTENANCE if in_progress else announced_color(temporary)
        self.bdo_page.set_maintenance_info(title, color, schedule.reason if schedule is not None else "", tr(source))

    def _extend_estimate(self) -> None:
        day = self._upcoming_maintenance_date
        if day is None:
            return
        extra, _ = self._estimate_adjust.get(day, (timedelta(0), None))
        now = datetime.now(timezone.utc)
        end = estimate_for(day, now, *self._estimate_config(), extra).end
        if end < now:  # la manutenzione stimata era già finita: la proroga riparte da adesso
            extra += now - end
        self._estimate_adjust[day] = (extra + timedelta(hours=1), None)  # riapre anche una fine già segnalata
        self._update_server_footer()

    def _finish_estimate(self) -> None:
        day = self._upcoming_maintenance_date
        if day is not None:
            extra, _ = self._estimate_adjust.get(day, (timedelta(0), None))
            self._estimate_adjust[day] = (extra, datetime.now(timezone.utc))  # l'ora serve al banner "tornati online"
            self._update_server_footer()

    def _on_maintenance_window_changed(self, start_hour: int, hours: int, temp_hours: int) -> None:
        set_setting(self.conn, MAINT_START_SETTING, str(start_hour))
        set_setting(self.conn, MAINT_HOURS_SETTING, str(hours))
        set_setting(self.conn, MAINT_TEMP_HOURS_SETTING, str(temp_hours))
        self._update_server_footer()

    def _update_server_footer(self) -> None:
        region = self._server_region()
        label = tr(f"region.{region}")
        effective = self._effective_statuses()
        if self._server_error:
            text, color = describe_error(self._server_error)
            self.server_footer.set_state("", text, color)
        else:
            text, color = describe_region(effective.get(region))
            self.server_footer.set_state(label, text, color)
            if effective:
                self.bdo_page.show_status(effective)
        self.bdo_page.set_region(label)
        self._update_estimate_controls()
        self._update_maintenance_info()
        self._update_dashboard_bdo()

    def _on_footer_clicked(self) -> None:
        # Senza chiave la scheda BDO ripete solo lo stesso messaggio "configura la
        # chiave": conviene portare direttamente dove si inserisce, in Impostazioni.
        if get_setting(self.conn, API_KEY_SETTING):
            self.switchTo(self.bdo_page)
        else:
            self.switchTo(self.settings_page)

    def _update_dashboard_bdo(self) -> None:
        region = self._server_region()
        if self._server_error:
            self.dashboard_page.set_bdo("", None, [describe_error(self._server_error)[0]])
            self._update_maintenance_banner(None)
            return
        region_status = self._effective_statuses().get(region)
        text, detail, color = describe_region_parts(region_status, self._upcoming_maintenance_temporary)
        lines = [tr(f"region.{region}")]
        if detail:
            lines.append(detail)
        announce_color = None
        estimate = self._current_estimate() if region in ESTIMATED_REGIONS else None
        in_progress = region_status is not None and region_status.in_maintenance
        if self._upcoming_maintenance and not in_progress and not (estimate is not None and estimate.phase == OVER):
            # "Annunciata" ha senso solo prima: durante la manutenzione lo dice già lo stato, e finita
            # la finestra non c'è più niente da annunciare.
            lines.append(self._upcoming_maintenance)
            announce_color = announced_color(self._upcoming_maintenance_temporary)
        self.dashboard_page.set_bdo(text, color, lines, announce_color)
        self._update_maintenance_banner(region_status, region)

    def _update_maintenance_banner(self, region_status: RegionStatus | None, region: str | None = None) -> None:
        self._update_primary_banner(region_status, region)
        self._update_extra_banners(region)

    def _update_extra_banners(self, region: str | None) -> None:
        """Una riga "annunciata" per ogni manutenzione successiva alla principale (al massimo due)."""
        if region not in ESTIMATED_REGIONS:
            self.dashboard_page.set_extra_maintenance_banners([])
            return
        now = datetime.now(timezone.utc)
        start, hours = parse_config(
            get_setting(self.conn, MAINT_START_SETTING), get_setting(self.conn, MAINT_HOURS_SETTING)
        )
        temp_hours = parse_temporary_hours(get_setting(self.conn, MAINT_TEMP_HOURS_SETTING))
        banners = []
        for item in self._extra_pending():
            cached = self._notice_cache.get(item.url)
            schedule = cached[1] if cached else None
            published = schedule if schedule is not None and schedule.day == item.maintenance_date else None
            estimate = estimate_for(
                item.maintenance_date, now, start, temp_hours if item.is_temporary else hours, published=published
            )
            when = day_text(item.maintenance_date, date.today(), item.maintenance_date.strftime("%d-%m-%Y"))
            if estimate is None:
                continue
            banners.append(
                (
                    tr(
                        "dash.maintenance_banner_window_temp" if item.is_temporary else "dash.maintenance_banner_window",
                        when=when,
                        start=estimate.start.astimezone().strftime("%H:%M"),
                        end=estimate.end.astimezone().strftime("%H:%M"),
                        basis=tr("maint.basis.official" if estimate.official else "maint.basis.estimated"),
                    ),
                    announced_color(item.is_temporary),
                )
            )
        self.dashboard_page.set_extra_maintenance_banners(banners)

    def _update_primary_banner(self, region_status: RegionStatus | None, region: str | None = None) -> None:
        """Il banner in dashboard: "annunciata" prima che inizi (arancione se ordinaria, rossa se
        temporanea), poi "in corso" (rosso, col tempo restante, come nel footer) finché il server
        non torna online da solo. Il colore viene da announced_color, come nel riquadro BDO. Una
        volta vista partire, non deve ripresentarsi come "annunciata" lo stesso giorno se
        lo stato torna online per un attimo tra due controlli (ogni 5 minuti)."""
        if region_status is not None and region_status.in_maintenance:
            self._maintenance_seen_live = True
            if self._upcoming_maintenance_temporary:
                _headline, detail, _color = describe_region_parts(region_status)
                status_text = tr("dash.ongoing_temp_headline") + (f": {detail}" if detail else "")
            else:
                status_text, _ = describe_region(region_status)
            self.dashboard_page.set_maintenance_banner(
                tr("dash.maintenance_banner_ongoing", status=status_text), COLOR_MAINTENANCE
            )
            return
        if self._upcoming_maintenance_date is not None and not self._maintenance_seen_live:
            # Per NA/EU l'orario è noto (stimato): finita la finestra l'avviso sparisce, invece
            # di restare "annunciata" fino a mezzanotte a server già tornati online.
            temporary = self._upcoming_maintenance_temporary
            estimate = self._current_estimate() if region in ESTIMATED_REGIONS else None
            if estimate is not None and estimate.phase == OVER:
                self._show_back_online_banner(region, estimate)
                return
            when = day_text(
                self._upcoming_maintenance_date, date.today(), self._upcoming_maintenance_date.strftime("%d-%m-%Y")
            )
            if estimate is not None:
                start = estimate.start.astimezone().strftime("%H:%M")
                end = estimate.end.astimezone().strftime("%H:%M")
                key = "dash.maintenance_banner_window_temp" if temporary else "dash.maintenance_banner_window"
                basis = tr("maint.basis.official" if estimate.official else "maint.basis.estimated")
                self.dashboard_page.set_maintenance_banner(
                    tr(key, when=when, start=start, end=end, basis=basis), announced_color(temporary)
                )
                return
            key = "dash.maintenance_banner_temp" if temporary else "dash.maintenance_banner"
            self.dashboard_page.set_maintenance_banner(tr(key, when=when), announced_color(temporary))
            return
        estimate = self._current_estimate() if region in ESTIMATED_REGIONS else None
        self._show_back_online_banner(region, estimate)

    def _show_back_online_banner(self, region: str | None, estimate) -> None:
        """Banner verde per 30 minuti dopo la fine di una manutenzione: certo se la fine è stata
        confermata (a mano o dall'API), "dovrebbero" se si basa solo sull'orario previsto."""
        now = datetime.now(timezone.utc)
        seen = self._back_online_at.get(region or "")
        if seen is not None and now - seen < BACK_ONLINE_BANNER:
            text = tr("dash.back_online")
        elif recently_finished(estimate, now):
            if estimate.confirmed:
                text = tr("dash.back_online")
            else:
                text = tr("dash.maintenance_over_planned", end=estimate.end.astimezone().strftime("%H:%M"))
        else:
            self.dashboard_page.set_maintenance_banner(None)
            return
        self.dashboard_page.set_maintenance_banner(text, COLOR_ONLINE)

    def _on_api_key_saved(self, key: str) -> None:
        if key:
            set_setting(self.conn, API_KEY_SETTING, key)
        else:
            delete_setting(self.conn, API_KEY_SETTING)
            self._server_statuses = {}
        self._refresh_server_status()

    def _on_server_region_changed(self, region: str) -> None:
        set_setting(self.conn, SERVER_REGION_SETTING, region)
        self._refresh_timers()  # reset e boss dipendono dalla regione
        self._update_server_footer()
        self._refresh_server_status()

    def _on_changelog(self) -> None:
        ChangelogDialog(self).exec()

    # -- Novità dopo un aggiornamento --------------------------------------------
    def maybe_show_whats_new(self) -> None:
        """Al primo avvio dopo un aggiornamento: popup con le novità, una volta sola. La
        versione vista si salva prima di mostrarlo, così non ricompare nemmeno se il
        programma viene chiuso mentre è aperto. Mai per un ritorno a una versione più vecchia
        (la memoria non scende) né per un'installazione nuova, ancora senza dati."""
        last_seen = get_setting(self.conn, WHATS_NEW_SEEN_SETTING)
        has_data = self.conn.execute("SELECT COUNT(*) FROM members").fetchone()[0] > 0
        releases = releases_to_show(last_seen, __version__, has_data)
        if last_seen is None or is_newer(__version__, last_seen):
            set_setting(self.conn, WHATS_NEW_SEEN_SETTING, __version__)
        if releases:
            WhatsNewDialog(self, releases).exec()

    def _show_whats_new_manually(self) -> None:
        release = latest_release(__version__)
        if release is None:
            self._notify(tr("settings.whatsnew_button"), tr("whatsnew.none"))
            return
        WhatsNewDialog(self, [release]).exec()

    # -- Controllo aggiornamenti -------------------------------------------
    def _start_update_check(self, manual: bool = False, periodic: bool = False) -> None:
        """Un controllo veloce ad ogni avvio (una singola richiesta a GitHub, con
        timeout breve): se c'è una versione più recente lo si segnala una volta sola,
        non ad ogni riapertura del programma per la stessa versione già vista. Il
        controllo manuale (Impostazioni) risponde sempre, anche "sei aggiornato"."""
        self._update_manual = manual
        # periodic: controllo ripetuto a programma già aperto; se trova qualcosa avvisa con una striscia in alto
        # (non con una finestra che interrompe quello che si sta facendo).
        self._update_periodic = periodic
        self._update_check_signal = _UpdateCheckSignal()
        self._update_check_signal.finished.connect(self._on_update_checked)
        threading.Thread(target=self._check_update_worker, daemon=True).start()

    def _check_update_worker(self) -> None:
        self._update_check_signal.finished.emit(fetch_latest_release())

    def _on_update_checked(self, info: ReleaseInfo | None) -> None:
        manual = getattr(self, "_update_manual", False)
        if info is None:
            if manual:
                self._notify(tr("update.check.title"), tr("update.check_failed"), error=True)
            return
        if not is_newer(info.tag, __version__):
            if manual:
                self._notify(tr("update.check.title"), tr("update.none", version=__version__))
            return
        if not manual:
            if get_setting(self.conn, UPDATE_NOTIFIED_SETTING) == info.tag:
                return
            set_setting(self.conn, UPDATE_NOTIFIED_SETTING, info.tag)
        if getattr(self, "_update_periodic", False) and not manual:
            self._announce_update(info)
        else:
            self._offer_update(info)

    def _announce_update(self, info: ReleaseInfo) -> None:
        """Nuova versione trovata a programma aperto: striscia in alto con "Vedi", che apre la solita
        proposta di installazione. Resta finché non la si chiude, senza bloccare niente."""
        if getattr(self, "_update_window", None) is not None and self._update_window.isVisible():
            return  # un aggiornamento è già in corso
        strip = getattr(self, "update_strip", None)
        if strip is not None:
            self._announced_update = info
            strip.show_version(info.tag.lstrip("vV"))
            return
        bar = InfoBar.info(
            title=tr("update.available.title"),
            content=tr("update.available.notice", version=info.tag.lstrip("vV")),
            isClosable=True,
            duration=-1,
            position=InfoBarPosition.TOP,
            parent=self,
        )
        button = PushButton(tr("update.available.notice_button"))
        button.clicked.connect(lambda: (bar.close(), self._offer_update(info)))
        bar.addWidget(button)

    def _offer_update(self, info: ReleaseInfo) -> None:
        version = info.tag.lstrip("vV")
        can_install = info.can_install and updater.can_self_update(app_dir())
        body_key = "update.available.body_install" if can_install else "update.available.body"
        box = MessageBox(tr("update.available.title"), tr(body_key, version=version), self)
        box.yesButton.setText(tr("update.available.install" if can_install else "update.available.open"))
        box.cancelButton.setText(tr("button.later"))
        if not box.exec():
            return
        if can_install:
            self._install_update(info)
        else:
            QDesktopServices.openUrl(QUrl(RELEASES_PAGE_URL))

    def _install_update(self, info: ReleaseInfo) -> None:
        """Copia di sicurezza del database, poi schermata di avanzamento mentre si scarica e
        si prepara la nuova versione; il resto lo fa la nuova versione (vedi updater.py)."""
        try:
            self._backup("pre-update")
        except OSError:
            self._update_failed(tr("update.backup_failed"))
            return
        self._save_window_state()  # la nuova versione si apre come la finestra era, a tutto schermo se lo era
        self._update_window = UpdateProgressWindow(self._season.splash_path if self._season is not None else None)
        self._update_window.set_progress(0, "")
        self._update_window.show()
        self.hide()
        self._update_worker = UpdateDownloadWorker(info, app_dir())
        self._update_worker.progress.connect(lambda percent, text: self._update_window.set_progress(percent, text or None))
        self._update_worker.finished.connect(self._on_update_prepared)
        self._update_worker.start()

    def _on_update_prepared(self, error: str) -> None:
        if not error:
            try:
                updater.launch_apply(app_dir(), os.getpid(), get_language())
            except OSError as exc:
                error = str(exc)
        if error:
            self._update_window.close()
            self.show()
            self._update_failed(error)
            return
        self.conn.close()
        QApplication.quit()

    def _update_failed(self, error: str) -> None:
        box = MessageBox(tr("update.failed.title"), tr("update.failed.body", error=error), self)
        box.yesButton.setText(tr("update.available.open"))
        box.cancelButton.setText(tr("button.cancel"))
        if box.exec():
            QDesktopServices.openUrl(QUrl(RELEASES_PAGE_URL))

    def _on_language_changed(self, lang_code: str) -> None:
        set_setting(self.conn, "language", lang_code)
        box = MessageBox(tr("dialog.restart.title"), tr("dialog.restart.body"), self)
        box.yesButton.setText(tr("button.restart_now"))
        box.cancelButton.setText(tr("button.later"))
        if box.exec():
            self._save_window_state()
            self.conn.close()
            restart_app()

    def _notify(self, title: str, content: str, error: bool = False) -> None:
        method = InfoBar.error if error else InfoBar.success
        method(
            title=title,
            content=content,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=3500,
            parent=self,
        )

    def _open_nation_in_current(self, nation_display_name: str) -> None:
        """Da "Apri in Membri attuali" nel grafico nazioni: passa alla scheda Membri
        attuali e filtra con la ricerca già esistente lì, invece di costruire una
        vista/filtro dedicati per una cosa che la ricerca fa già."""
        page = self.pages[STATUS_ATTIVO]
        self.switchTo(page)
        page.search_box.setText(nation_display_name)

    # -- CRUD ----------------------------------------------------------
    def _find_duplicates(self, family_name: str, exclude_id: int | None):
        return find_by_family_name(self.conn, family_name, exclude_id)

    def _open_existing_member(self, member_id: int) -> None:
        """Dall'avviso doppioni: porta alla lista del membro già presente e ne apre la scheda."""
        row = self.conn.execute("SELECT status FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            return
        member = next((m for m in get_members(self.conn, row["status"]) if m.id == member_id), None)
        if member is None:
            return
        self.switchTo(self.pages[row["status"]])
        self.pages[row["status"]].select_member_by_id(member_id)
        self._on_edit(member)

    def _on_add(self, status: str) -> None:
        dialog = MemberDialog(
            self, member=None, status=status, bdo=self._bdo_context(), find_duplicates=self._find_duplicates
        )
        if not dialog.exec():
            if dialog.open_existing_id is not None:
                self._open_existing_member(dialog.open_existing_id)
            return
        values = dialog.values()
        # La lista si può cambiare nel form: quella scelta là vince su quella della
        # scheda da cui si è premuto "Aggiungi", che ne è solo la preselezione.
        status = values["status"] or status
        still_on_discord = bool(values["still_on_discord"])
        member_id = add_member(
            self.conn,
            family_name=values["family_name"],
            main_name=values["main_name"],
            discord_name=values["discord_name"],
            nations=values["nations"],
            status=status,
            note=values["note"],
            data_inserimento=values["data_inserimento"],
            still_on_discord=still_on_discord,
            birthday=values["birthday"],
        )
        self.refresh_all()

        new_member = Member(
            id=member_id,
            family_name=values["family_name"],
            main_name=values["main_name"],
            discord_name=values["discord_name"],
            status=status,
            data_inserimento=values["data_inserimento"],
            note=values["note"],
            nations=values["nations"],
            still_on_discord=still_on_discord,
        )
        QGuiApplication.clipboard().setText(discord_copy_text(new_member))
        self._notify(
            tr("notify.member_added.title"),
            tr("notify.member_added.body_clipboard", name=values["family_name"], status=status_label(status)),
        )

    def _on_edit(self, member: Member) -> None:
        dialog = MemberDialog(
            self,
            member=member,
            conn=self.conn,
            bdo=self._bdo_context(),
            find_duplicates=self._find_duplicates,
            backup_before_history_rewrite=lambda: self._backup("history"),
        )
        if dialog.exec():
            values = dialog.values()
            update_member(
                self.conn,
                member.id,
                family_name=values["family_name"],
                main_name=values["main_name"],
                discord_name=values["discord_name"],
                nations=values["nations"],
                note=values["note"],
                data_inserimento=values["data_inserimento"],
                update_date=True,
                still_on_discord=values["still_on_discord"],
                record_name_changes=True,
                update_birthday=True,
                birthday=values["birthday"],
            )
            self.refresh_all()
            self._notify(
                tr("notify.member_updated.title"),
                tr("notify.member_updated.body", name=values["family_name"]),
            )
        else:
            if dialog.history_changed:
                # Una ricostruzione dello storico scrive subito sul database anche se poi
                # il form viene chiuso con Annulla: la lista del membro può essere cambiata.
                self.refresh_all()
            if dialog.open_existing_id is not None:
                self._open_existing_member(dialog.open_existing_id)

    def _on_delete(self, member: Member) -> None:
        box = MessageBox(
            tr("dialog.delete.title"),
            tr("dialog.delete.body", name=member.family_name, main=member.main_name),
            self,
        )
        if box.exec():
            delete_member(self.conn, member.id)
            self.refresh_all()
            self._notify(tr("notify.member_deleted.title"), tr("notify.member_deleted.body", name=member.family_name))

    def _open_member_from_log(self, member_id: int) -> None:
        """Doppio click su una riga del registro: apre la lista del membro e lo seleziona (se esiste ancora)."""
        row = self.conn.execute("SELECT status FROM members WHERE id = ?", (member_id,)).fetchone()
        if row is None:
            self._notify(tr("log.gone.title"), tr("log.gone.body"), error=True)
            return
        self.switchTo(self.pages[row["status"]])
        self.pages[row["status"]].select_member_by_id(member_id)

    def _on_move(self, member: Member) -> None:
        dialog = MoveDialog(self, member=member)
        if dialog.exec():
            target = dialog.target_status()
            note = dialog.note()
            self._backup("move")
            move_member_status(self.conn, member.id, target, note=note, still_on_discord=dialog.still_on_discord())
            self.refresh_all()
            self._notify(
                tr("notify.member_moved.title"),
                tr("notify.member_moved.body", name=member.family_name, status=status_label(target)),
            )

    # -- Backup ----------------------------------------------------------
    def _extra_backup_dir(self) -> Path | None:
        value = get_setting(self.conn, EXTRA_DIR_SETTING)
        return Path(value) if value else None

    def _backup(self, reason: str):
        return backup_database(self.db_path, reason, self._extra_backup_dir())

    def _nightly_backup_check(self) -> None:
        extra = self._extra_backup_dir()
        directories = [backups_dir()] + ([extra] if extra else [])
        if not nightly_backup_due(datetime.now(), latest_auto_backup_time(*directories)):
            return
        try:
            self.notes_page.save()  # le note si salvano con un ritardo: meglio che stiano nella copia
            result = backup_database(self.db_path, AUTO_REASON, extra, conn=self.conn)
            prune_auto_backups(backups_dir())
            if extra is not None:
                prune_auto_backups(extra)
        except (OSError, sqlite3.Error) as exc:
            write_entry(app_dir() / LOG_NAME, __version__, "copia automatica notturna non riuscita", str(exc))
            self._notify(tr("backup.notify.failed.title"), tr("backup.notify.failed.body", error=exc), error=True)
            return
        self.dashboard_page.refresh()  # "ultimo backup"
        if result.extra_error:
            write_entry(app_dir() / LOG_NAME, __version__, "copia notturna nella seconda posizione non riuscita", result.extra_error)
            self._notify(
                tr("backup.notify.extra_failed.title"),
                tr("backup.notify.extra_failed.body", error=result.extra_error),
                error=True,
            )

    def _on_backup_now(self) -> None:
        result = self._backup("manual")
        if result.path is None:
            return
        event_log.log_event(
            self.conn, event_log.KIND_SYSTEM, detail={"what": "backup", "name": result.path.name}, commit=True
        )
        self.log_page.refresh()
        self._notify(tr("backup.notify.created.title"), tr("backup.notify.created.body", name=result.path.name))
        if result.extra_error:
            self._notify(
                tr("backup.notify.extra_failed.title"),
                tr("backup.notify.extra_failed.body", error=result.extra_error),
                error=True,
            )

    def _on_open_backups(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(backups_dir())))

    def _on_pick_extra_dir(self) -> None:
        path_str = QFileDialog.getExistingDirectory(self, tr("backup.pick_extra_dir"))
        if not path_str:
            return
        folder = Path(path_str)
        try:
            probe = folder / ".nightshade_write_test"
            probe.write_text("ok")
            probe.unlink()
        except OSError as exc:
            self._notify(tr("backup.notify.extra_bad.title"), tr("backup.notify.extra_bad.body", error=exc), error=True)
            return
        set_setting(self.conn, EXTRA_DIR_SETTING, str(folder))
        self.settings_page.set_extra_backup_dir(str(folder))
        self._notify(tr("backup.notify.extra_set.title"), tr("backup.notify.extra_set.body", path=str(folder)))

    def _on_clear_extra_dir(self) -> None:
        set_setting(self.conn, EXTRA_DIR_SETTING, "")
        self.settings_page.set_extra_backup_dir(None)
        self._notify(tr("backup.notify.extra_removed.title"), tr("backup.notify.extra_removed.body"))

    def _on_restore(self) -> None:
        extra = self._extra_backup_dir()
        dialog = RestoreBackupDialog(self, list_backups(backups_dir(), *([extra] if extra else [])))
        if not dialog.exec():
            return
        chosen = dialog.selected_backup()
        if chosen is None:
            return
        if not is_valid_backup(chosen.path):
            self._notify(tr("backup.notify.restore_failed.title"), tr("backup.restore.invalid"), error=True)
            return
        confirm = MessageBox(
            tr("backup.restore.confirm.title"),
            tr("backup.restore.confirm.body", when=format_backup_when(chosen)),
            self,
        )
        if not confirm.exec():
            return

        self.notes_page.save()
        self._backup("pre-restore")
        self.conn.close()
        try:
            restore_backup(chosen.path, self.db_path)
        except OSError as exc:
            self.conn = connect(self.db_path)
            self._notify(
                tr("backup.notify.restore_failed.title"),
                tr("backup.notify.restore_failed.body", error=exc),
                error=True,
            )
            return
        try:  # il registro vive nel database ripristinato: l'evento si scrive lì, prima di riavviare
            restored = connect(self.db_path)
            event_log.log_event(
                restored, event_log.KIND_SYSTEM, detail={"what": "restore", "backup": chosen.path.name}, commit=True
            )
            restored.close()
        except sqlite3.Error:
            pass
        self._save_window_state()
        restart_app()

    # -- Import / Export / Reset ---------------------------------------
    def _on_import(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(self, tr("dialog.pick_import_file"), "", "Excel (*.xlsx)")
        if not path_str:
            return
        self.run_import(Path(path_str))

    def run_import(self, path: Path) -> None:
        """Anteprima + import di un file Excel: usato sia dal menu Impostazioni sia
        dal primo avvio (import automatico proposto se il database è vuoto), così
        entrambi i casi passano dalla stessa anteprima che segnala i doppioni invece
        di scartarli silenziosamente con la policy 'salta' di default."""
        try:
            preview = parse_workbook(path)
        except Exception as exc:  # foglio mancante, file non Excel, danneggiato, aperto altrove...
            self._notify(tr("notify.import_failed.title"), tr("notify.import_failed.body", error=exc), error=True)
            return

        duplicate_count = sum(
            1 for row in preview.rows if find_duplicate(self.conn, row.family_name, row.main_name) is not None
        )
        intra_duplicates = find_intra_file_duplicates(preview.rows)

        dialog = ImportPreviewDialog(self, preview, duplicate_count, intra_duplicates)
        if not dialog.exec():
            return

        self._backup("import")
        policy = dialog.duplicate_policy()
        outcome = {"inserted": 0, "updated": 0, "skipped": 0}
        total = len(preview.rows)

        progress = ImportProgressDialog(self)
        progress.show()
        QApplication.processEvents()
        try:
            for i, row in enumerate(preview.rows, start=1):
                result = import_row(self.conn, row, on_duplicate=policy, commit=False)
                outcome[result] = outcome.get(result, 0) + 1
                if i % 10 == 0 or i == total:
                    progress.set_progress(i, total)
                    QApplication.processEvents()
            self.conn.commit()
        finally:
            progress.close()

        event_log.log_event(self.conn, event_log.KIND_SYSTEM, detail={"what": "import", **outcome}, commit=True)
        self.refresh_all()
        self._notify(
            tr("notify.import_done.title"),
            tr(
                "notify.import_done.body",
                inserted=outcome.get("inserted", 0),
                updated=outcome.get("updated", 0),
                skipped=outcome.get("skipped", 0),
            ),
        )

    def _on_export(self) -> None:
        path_str, _ = QFileDialog.getSaveFileName(self, tr("dialog.pick_export_file"), "gilda_export.xlsx", "Excel (*.xlsx)")
        if not path_str:
            return
        try:
            export_workbook(self.conn, Path(path_str))
        except OSError as exc:
            self._notify(tr("notify.export_failed.title"), str(exc), error=True)
            return
        self._notify(tr("notify.export_done.title"), tr("notify.export_done.body", path=path_str))

    def _on_reset(self) -> None:
        warn = MessageBox(tr("dialog.reset_warn.title"), tr("dialog.reset_warn.body"), self)
        if not warn.exec():
            return

        confirm = ResetConfirmDialog(self)
        if not confirm.exec():
            return

        self._backup("reset")
        reset_database(self.conn)
        event_log.log_event(self.conn, event_log.KIND_SYSTEM, detail={"what": "reset"}, commit=True)
        self.refresh_all()
        self._notify(tr("notify.reset_done.title"), tr("notify.reset_done.body"))
