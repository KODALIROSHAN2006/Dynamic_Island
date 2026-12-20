"""Main frameless Dynamic Island window, gesture controller, and region capture overlay."""

from __future__ import annotations

import ctypes as ct
import time
from ctypes import wintypes as wt
from dataclasses import replace as dc_replace
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import (
    QByteArray,
    QEvent,
    QObject,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    Qt,
    QTimer,
    QUrl,
)
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QContextMenuEvent,
    QCursor,
    QDesktopServices,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDragMoveEvent,
    QDropEvent,
    QEnterEvent,
    QGuiApplication,
    QImage,
    QKeyEvent,
    QLinearGradient,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPixmap,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QLineEdit,
    QMenu,
    QRubberBand,
    QWidget,
)

from ..adapters import gemini_credentials, win_audio, win_system, win_video, win_window
from ..core import theme as t
from ..core.clock import CountdownTimer
from ..core.models import (
    DEFAULT_GEMINI_MODEL,
    OPENROUTER_AUTO_MODEL,
    Place,
    Settings,
    ToastNotice,
)
from ..core.strings import LABELS as S
from ..core.strings import MENU, OPTIONS, TITLE
from ..core.study import (
    ClipboardEntry,
    NotificationEntry,
    PomodoroSession,
    SmartSearchMatch,
    StudyWorkspace,
    add_notification,
    capture_clipboard_entry,
    run_local_smart_search,
)
from ..services import orbit, qr
from ..services.ai_search import (
    OPENROUTER_PROVIDER_ID,
    AssistantMessage,
    ConversationTurn,
    DirectGeminiProvider,
    SearchError,
    SearchHistoryEntry,
    SearchProvider,
    SearchResult,
    compute_assistant_height,
    create_search_provider,
    openrouter_free_catalog,
    summarize_preview,
    upsert_history,
)
from ..services.coordinator import IslandCoordinator
from ..shelf import OWN as OWN_MIME_FORMAT
from ..shelf import Item as ShelfItem
from ..shelf import Shelf as ShelfService
from ..shelf import import_previous, private
from ..shelf import private_native as is_private_native_clipboard
from . import forms, screens
from . import resources as res

if TYPE_CHECKING:
    from .dialogs import IslandSheet
from .primitives import Surface, Target
from .shadow import ShadowWindow

BUTTON = Qt.MouseButton
KEY = Qt.Key
MAIN_VIEWS = frozenset({"Idle", "Media", "Timer", "IdleBig", "MediaBig", "TimerBig"})
PANEL_VIEWS = frozenset({"Menu", "Quick"})
ACTIVE_MOTION_VIEWS = PANEL_VIEWS | frozenset(
    {
        "Timer",
        "TimerBig",
        "Finished",
        "Headset",
        "Media",
        "MediaBig",
        "Weather",
        "Resources",
    }
)
ISLAND_FLAGS = (
    Qt.WindowType.Tool
    | Qt.WindowType.FramelessWindowHint
    | Qt.WindowType.WindowStaysOnTopHint
    | Qt.WindowType.NoDropShadowWindowHint
)


class SelectRegion(QWidget):
    """Full-virtual-desktop translucent overlay for screen region QR selection."""

    def __init__(self, host: IslandWindow) -> None:
        super().__init__(None, ISLAND_FLAGS)
        self.host = host
        self.band = QRubberBand(QRubberBand.Shape.Rectangle, self)
        screen = host.screen() or QGuiApplication.primaryScreen()
        if screen is not None:
            self.setGeometry(screen.virtualGeometry())
        self.setWindowOpacity(0.35)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.origin = QPoint()
        self.setStyleSheet(f"background:{t.BLACK}")
        self.show()
        self.activateWindow()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != BUTTON.LeftButton:
            self.host.cancel_scan()
            return
        self.origin = event.position().toPoint()
        self.band.setGeometry(QRect(self.origin, self.origin))
        self.band.show()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self.band.setGeometry(
            QRect(self.origin, event.position().toPoint()).normalized()
        )

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        rect = self.band.geometry().translated(self.pos())
        self.close()
        self.host.region = rect
        self.host.capture_delay.start()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == KEY.Key_Escape:
            self.host.cancel_scan()


class IslandWindow(QWidget):
    """Top-center Dynamic Island pill overlay with gesture, keyboard, and drag-and-drop support."""

    def __init__(self, root: Path, live: bool = True) -> None:
        super().__init__(None, ISLAND_FLAGS)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle(TITLE)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)

        previous = root
        root = previous / "desktop-v2"
        imported = import_previous(previous,root)
        self.path = root / "extended.json"
        base = root / "preferences.json"
        self.cfg = Settings.load(self.path if self.path.exists() else base if base.exists() else previous / "preferences.json")
        self.cfg.rim=False
        self._last_notice: ToastNotice | None = None
        self.skin, self.shortcuts = orbit.extensions(root)
        self.game_stats = "Reading game statistics…"
        self.art_colors: dict[bool,str] = {}
        self.coordinator = IslandCoordinator(self.cfg, live)
        if not imported:
            self.coordinator.toast("Notice","Previous shelf kept separately")
        self.shelf = ShelfService(root, watch=False)
        self.history = ShelfService(root / "clipboard-history", watch=False, capacity=20, pinned_only=True)
        self.history.changed.connect(self._refresh_clipboard_items)
        self.shelf.changed.connect(self.refresh_cards)
        self.shelf.failed.connect(
            lambda: self.coordinator.toast("Notice", S["ShelfError"])
        )

        self.thumbs: dict[str, QPixmap] = {}
        self.motion = win_window.animations_enabled()
        if live and self.motion:
            from .earbuds import local_connected_duration

            duration = local_connected_duration(self.path, bundled=True)
            if duration is not None:
                self.coordinator.bt.earbuds_stay = duration
        self.os_dark = win_window.system_uses_dark_theme()
        self.resolved_theme = t.resolve_theme_name(self.cfg.theme_mode, self.os_dark)
        self.colors = dc_replace(t.get_palette(self.resolved_theme), **self.skin)
        self.shade = ShadowWindow()
        self.earbuds_revealed_name = ""
        self.earbuds_reveal_at = 0.0

        self.page = ""
        self.demo = ""
        self.picker = ""
        self.view = "Idle"
        self.hits: list[Target] = []
        self.focus = -1
        self.pointer = QPointF(-100, -100)
        self.down: QPointF | None = None
        self.pressed = ""
        self.drag: Target | None = None
        self.dropping = False
        self.closed = False
        self.scanning = False
        self.selector: SelectRegion | None = None
        self.region: QRect | None = None
        self.link = ""
        self.toggle_value = float(self.cfg.dnd)

        self.minutes = 25
        self.timer = CountdownTimer()
        self.pomodoro = PomodoroSession(
            focus_min=self.cfg.pomodoro_focus_min,
            short_min=self.cfg.pomodoro_short_min,
            long_min=self.cfg.pomodoro_long_min,
        )
        self.alarm = win_audio.AlarmPlayer()
        self.started = 0.0
        self.finished = 0.0
        self.finished_title = ""
        self.before = ""

        self.study_path = root / "study.json"
        self.study = StudyWorkspace.load(self.study_path)
        self.study_tab = "todo"
        self.study_todo_filter = "all"
        self.study_calendar_feedback = ""
        self.list_offset = 0
        self.settings_offset = 0
        self.settings_max_offset = 0
        self.clipboard_items: list[ClipboardEntry] = [
            ClipboardEntry(id=i.uid, text=i.text, created_at=i.created)
            for i in self.history.items if i.text
        ]
        self.notifications: list[NotificationEntry] = []
        self.smart_matches: list[SmartSearchMatch] = []

        self.cover = QPixmap()
        self.art_data = b""
        self.queued_copy = ""
        self.deltas = {"Volume": 0.0, "Brightness": 0.0}
        self._last_clock_minute: tuple[int, int] = (-1, -1)
        self.paint_count = 0
        self.autostart_active = win_window.autostart_enabled()
        self._search_style_sig: tuple[int, str] | None = None
        self._fullscreen_hidden = False
        self._fullscreen_video_target: tuple[int, int] | None = None
        self._fullscreen_video_confirmed = False
        self._hovered = False

        self.input = QLineEdit(self)
        self.input.setAcceptDrops(False)
        self.input.setMaxLength(128)
        self.input.setFont(res.cached_font(14, False))
        self.input.setPlaceholderText(S["Search"])
        self.input.hide()
        self.city_delay = QTimer(self, interval=250, singleShot=True)
        self.city_delay.timeout.connect(lambda: self.coordinator.search_city(self.input.text()))
        self.input.textEdited.connect(self._schedule_city)
        self.input.returnPressed.connect(self.first_city)
        self.input.installEventFilter(self)

        self.ai_provider = self.make_ai_provider()
        self.ai_submitted_query = ""
        self.ai_answer = ""
        self.ai_streaming_text = ""
        self.ai_loading = False
        self.ai_error = ""
        self.ai_copied_until = 0.0
        self.ai_scroll = 0.0
        self.ai_max_scroll = 0.0
        self.ai_serial = 0
        self.ai_in_flight = False
        self.ai_messages: list[AssistantMessage] = []
        self.ai_active_thread_id = ""
        self.ai_history: list[SearchHistoryEntry] = []
        self.ai_show_history = False
        self.ai_auto_scroll_bottom = False
        self.ai_gemini_available = False
        self.ai_status_state = "checking"
        self.ai_status_model = ""
        self.ai_status_error = ""
        self.ai_status_serial = 0
        self.ai_web_supported = True

        self.search_input = QLineEdit(self)
        self.search_input.setFont(res.cached_font(13, False))
        self.search_input.setAcceptDrops(False)
        self.search_input.setPlaceholderText(S["AskAnything"])
        self.search_input.hide()
        self.search_input.textChanged.connect(self._on_search_text_changed)
        self.search_input.returnPressed.connect(self.submit_ai_search)
        self.search_input.installEventFilter(self)

        if live:
            cb = QApplication.clipboard()
            if cb is not None:
                cb.dataChanged.connect(self._on_clipboard_changed)

        self.frame = QTimer(self, interval=16)
        self.frame.setTimerType(Qt.TimerType.PreciseTimer)
        self.frame.timeout.connect(self.tick)
        self.hold = QTimer(self, interval=400, singleShot=True)
        self.hold.setTimerType(Qt.TimerType.PreciseTimer)
        self.hold.timeout.connect(self.long_press)
        self.collapse = QTimer(self, interval=550, singleShot=True)
        self.collapse.timeout.connect(self.close_page)
        self.copy_delay = QTimer(
            self, interval=QApplication.doubleClickInterval(), singleShot=True
        )
        self.copy_delay.timeout.connect(
            lambda: self.shelf.transfer(self.queued_copy, self, "copy")
        )
        self.capture_delay = QTimer(self, interval=160, singleShot=True)
        self.capture_delay.timeout.connect(self.capture)

        self.size_from = (126.0, 36.0)
        self.dim = self.size_from
        self.changed = 0.0
        self.outside = False

        self.adjust()
        self.show()
        win_window.disable_frame(int(self.winId()))
        self.frame.start()
        # Check the provider only when the user opens the assistant.

    def refresh_cards(self) -> None:
        active_uids = {item.uid for item in self.shelf.items}
        self.thumbs = {
            uid: pix for uid, pix in self.thumbs.items() if uid in active_uids
        }
        self.update()

    def thumbnail(self, item: ShelfItem) -> QPixmap:
        if item.uid not in self.thumbs:
            image = QPixmap(str(self.shelf.preview(item)))
            self.thumbs[item.uid] = image
            if image.isNull() and not item.text:
                def ready(img: QImage | None) -> None:
                    if img is not None and item.uid in self.thumbs:
                        self.thumbs[item.uid] = QPixmap.fromImage(img)
                        self.update()

                self.coordinator.submit_job(
                    "thumb" + item.uid,
                    lambda: win_system.shell_thumbnail(str(self.shelf.file(item))),
                    ready,
                )
        return self.thumbs[item.uid]

    def target(self) -> tuple[int, int]:
        if self.view == "Idle" and self.cfg.mode == "Game":
            return 268, 36
        search_h = (
            compute_assistant_height(
                messages=self.ai_messages,
                loading=self.ai_loading,
                error=self.ai_error,
                show_history=self.ai_show_history,
                history_count=len(self.ai_history),
                streaming_content=self.ai_streaming_text,
                smart_match_count=len(self.smart_matches),
                has_submitted_query=bool(self.ai_submitted_query),
            )
            if self.view == "AiSearch"
            else None
        )
        if self.view == "Clipboard":
            if not self.cfg.clipboard_consent:
                return 428, 200
            rows = min(4, (len(self.history.items) + 4) // 5)
            return 428, (92 + 77 * rows) if rows else 163
        if self.view == "StudyHub":
            from .screens.study import panel_height

            return 406, panel_height(self)
        if self.view == "Settings":
            from .screens.settings import settings_height, settings_rows

            return 362, settings_height(len(settings_rows(self)))
        width, height = screens.resolve_target_size(
            self.view,
            self.picker,
            self.timer.total,
            search_height=search_h,
        )
        return width, height

    def resolve(self) -> str:
        if self.finished:
            return "Finished"
        if self.demo:
            return self.demo
        notice = self.coordinator.notice
        if (
            notice
            and self.cfg.mode != "Game"
            and not (self.page == "Quick" and notice.kind in ("Volume", "Brightness"))
            # Do not lose hardware notices merely because another panel is open.
            and notice.kind in screens.SIZES
        ):
            return notice.kind
        if self.page:
            return self.page
        if self.coordinator.media.active and (
            self.coordinator.media.playing
            or time.monotonic() - self.coordinator.paused_at < 30.0
        ):
            return "Media"
        if self.timer.total:
            return "Timer"
        return "Idle"

    def has_multiple_displays(self) -> bool:
        return len(QGuiApplication.screens()) > 1

    def _target_screen(self) -> QRect:
        screens_list = QGuiApplication.screens()
        chosen = QGuiApplication.primaryScreen()
        if self.cfg.monitor == "active" and len(screens_list) > 1:
            pos = QCursor.pos()
            for scr in screens_list:
                if scr.geometry().contains(pos):
                    chosen = scr
                    break
        elif self.cfg.monitor and len(screens_list) > 1:
            for scr in screens_list:
                if scr.name() == self.cfg.monitor:
                    chosen = scr
                    break
        return chosen.availableGeometry() if chosen is not None else QRect(0, 0, 1920, 1080)

    def adjust(self, force_repaint: bool = True) -> None:
        now = time.monotonic()
        name = self.resolve()
        headset = self.coordinator.display_headset
        if headset is None:
            self.earbuds_revealed_name = ""
            self.earbuds_reveal_at = 0.0
        elif name == "IdleBig" and headset[0] != self.earbuds_revealed_name:
            self.earbuds_revealed_name = headset[0]
            self.earbuds_reveal_at = now
        view_changed = name != self.view
        if view_changed:
            self.frame.setInterval(16)
            self.changed = now
            self.size_from = self.dim
            self.view = name
            self.hits = []
            self.hold.stop()
            self.focus = -1
            self.setAccessibleName(S.get(name, TITLE))

        w, h = self.target()
        k = min(1.0, (now - self.changed) / 0.26)
        amount = orbit.spring(k) if self.motion and self.cfg.mode != 'Economy' else 1.0
        a, b = self.size_from
        self.dim = (a + (w - a) * amount, b + (h - b) * amount)

        screen = self._target_screen()
        factor = min(
            self.cfg.scale / 100.0,
            (screen.height() - self.cfg.gap - 12) / h,
            (screen.width() - 12) / w,
        )
        width, height = (round(dim * factor) for dim in self.dim)
        rect = QRect(
            screen.center().x() - width // 2,
            screen.top() + self.cfg.gap,
            width,
            height,
        )
        geo_changed = self.geometry() != rect
        if geo_changed:
            self.setGeometry(rect)
        # The external shadow backdrop is disabled in every view.

        if name == "Place":
            self.input.setGeometry(
                round(16 * factor),
                round(47 * factor),
                round((w - 32) * factor),
                round(37 * factor),
            )
            if self.input.isHidden():
                pal = self.colors
                self.input.setStyleSheet(
                    f"background:{pal.input_bg};color:{pal.text};"
                    f"border:1px solid {pal.hairline};border-radius:12px;"
                    f"padding:0 12px;font-size:{round(14 * factor)}px"
                )
                self.input.show()
                self.input.setFocus()
        else:
            self.input.hide()

        if name in ("IdleBig", "AiSearch"):
            bar_y = 134 if name == "IdleBig" else 50
            self.search_input.setPlaceholderText(
                S["AskFollowUp"] if (name == "AiSearch" and self.ai_messages) else S["AskAnything"]
            )
            self.search_input.setGeometry(
                round(42 * factor),
                round(bar_y * factor),
                round((w - 94) * factor),
                round(34 * factor),
            )
            pal = self.colors
            style_sig = (round(13 * factor), pal.text)
            if style_sig != self._search_style_sig:
                self._search_style_sig = style_sig
                self.search_input.setStyleSheet(
                    f"background:transparent;color:{pal.text};"
                    f"border:none;padding:0;font-size:{style_sig[0]}px"
                )
            if self.search_input.isHidden():
                self.search_input.show()
            if view_changed and name == "AiSearch" and not self.ai_loading:
                self.search_input.setFocus()
        else:
            self.search_input.hide()

        if force_repaint or view_changed or geo_changed or k < 1.0:
            self.update()

    def _minute_changed(self) -> bool:
        now_dt = datetime.now()
        current_hm = (now_dt.hour, now_dt.minute)
        if current_hm != self._last_clock_minute:
            self._last_clock_minute = current_hm
            return True
        return False

    def tick(self) -> None:
        if self.closed:
            return
        now = time.monotonic()
        coord = self.coordinator
        coord.tick()
        if coord.notice is not None and self._last_notice is not coord.notice:
            n=coord.notice
            self._last_notice=n
            if n.kind not in ("Volume","Brightness") and n.title!=S["Copied"]:
                self.notifications=add_notification(self.notifications,n.kind,n.title,n.detail,time.time())
        if coord.live and coord.due("study-alerts", 5):
            self.show_study_alert(datetime.now())
        if coord.live and self.cfg.mode == "Game" and self.view == "Idle" and coord.due("game", 2):
            def show_stats(value: str) -> None:
                self.game_stats = value
                coord.dirty = True
            coord.submit_job("game", lambda: orbit.telemetry(self.path.parent), show_stats)
        if coord.restarting:
            self.close()
            return

        if (
            self.timer.total
            and self.timer.end is not None
            and self.timer.left() <= 0.0
        ):
            self.timer.stop()
            self.before = self.page if self.page != "TimerBig" else ""
            self.finished = now
            if self.pomodoro.mode == "pomodoro":
                _, summary = self.pomodoro.complete_phase()
                self.finished_title = summary
            else:
                self.finished_title = S["Finish"]
            self.notifications = add_notification(
                self.notifications,
                "Timer",
                self.finished_title,
                "Completed countdown",
                time.time(),
            )
            if not self.cfg.dnd:
                self.alarm.play()
            coord.dirty = True

        if self.finished and now - self.finished >= 60.0:
            self.dismiss()

        if self.view == "MediaBig" and coord.live and coord.due("player", 0.4):
            coord.volume(player=True)

        data = coord.media.art
        if data != self.art_data:
            self.art_data = data
            self.cover = QPixmap()
            if data:
                self.cover.loadFromData(data)
            self.art_colors.clear()
            coord.dirty = True

        if self.page and not self.scanning and self.down is None and not QApplication.activeModalWidget() and hasattr(ct, "windll"):
            down = any(
                ct.windll.user32.GetAsyncKeyState(i) & 0x8000 for i in (1, 2, 4)
            )
            if (
                down
                and not self.outside
                and not self.rect().contains(self.mapFromGlobal(QCursor.pos()))
            ):
                self.close_page()
            self.outside = down

        if coord.live and coord.due("fullscreen", 0.25):
            self.update_fullscreen_visibility()

        if self.cfg.theme_mode == "Auto" and coord.due("theme", 2.0):
            os_dark = win_window.system_uses_dark_theme()
            if os_dark != self.os_dark:
                self.os_dark = os_dark
                self.resolved_theme = t.resolve_theme_name(self.cfg.theme_mode, self.os_dark)
                self.colors = dc_replace(t.get_palette(self.resolved_theme), **self.skin)
                coord.dirty = True

        toggle_delta = abs(self.toggle_value - float(self.cfg.dnd))
        if toggle_delta > 0.001:
            self.toggle_value += (float(self.cfg.dnd) - self.toggle_value) * (
                0.29 if self.motion else 1.0
            )
            coord.dirty = True

        fade_active = now - self.changed < 0.26
        morph_active = now - self.changed < 0.35
        timer_running = self.view in ("Timer", "TimerBig") and (
            self.timer.end is not None
        )
        continuous_motion = (
            self.view in {"Headset","Finished"}
            or (self.view in {"Media","MediaBig"} and coord.media.playing)
            or (self.view=="AiSearch" and self.ai_loading)
            or timer_running
            or (
                self.view == "IdleBig" and self.motion and self.cfg.mode != "Economy"
                and coord.system.charge is not None
                and (now - self.changed < 0.55 or coord.system.charge[0])
            )
            or (self.view == "IdleBig" and self.motion and self.cfg.mode != "Economy"
                and now - self.earbuds_reveal_at < 0.42)
            or morph_active
            or fade_active
            or abs(self.toggle_value - float(self.cfg.dnd)) > 0.01
            or (
                self.view == "AiSearch"
                and (self.ai_loading or now < self.ai_copied_until)
            )
            or coord.notice is not None
        )

        needs_repaint = continuous_motion or coord.dirty or self._minute_changed()
        self.adjust(force_repaint=needs_repaint)
        if needs_repaint:
            coord.dirty = False

        if continuous_motion:
            interval = 33 if self.cfg.mode == "Economy" else 16
        elif self.page:
            interval=40
        elif coord.live:
            interval = 125
        else:
            # Align idle offline wakeups to the next minute boundary.
            now_dt = datetime.now()
            ms_to_next_min = max(100, (60 - now_dt.second) * 1000 - now_dt.microsecond // 1000)
            interval = min(60_000, ms_to_next_min)

        if self.frame.interval() != interval:
            self.frame.setInterval(interval)

    def open_page(self, page: str) -> None:
        if page == "Shelf":  # Compatibility for existing local shortcuts.
            page = "Clipboard"
        self.collapse.stop()
        self.list_offset=0
        if page == "Settings" and self.page in ("", "Menu"):
            self.settings_offset = 0
        self.page = page
        self.city_delay.stop()
        self.demo = ""
        self.coordinator.notice = None
        self.focus = -1
        self.coordinator.resources_visible = page == "Resources"
        if page == "Resources":
            self.coordinator.next_due["resources"] = 0.0
        if page:
            self.activateWindow()
            self.setFocus()
        if page == "Place":
            self.input.clear()
            self.coordinator.search_city("")
        if page == "Update" and self.coordinator.live:
            self.coordinator.check_updates()
        if page == "Settings":
            self.autostart_active = win_window.autostart_enabled()
        if page in ("AiSearch", "AiSettings") and self.coordinator.live and page != self.view and not self.ai_in_flight:
            self.refresh_ai_status()
        self.adjust()

    def close_page(self) -> None:
        self.open_page("")

    def back(self) -> None:
        parent = {
            "Look": "Menu",
            "AiSettings":"Settings",
            "StudyHub": "Menu",
            "Clipboard": "Menu",
            "Notifications": "Menu",
            "Resources": "Menu",
            "Settings": "Menu",
            "Picker": "Settings" if self.picker == "transition" else "Look",
            "Update": "Settings",
            "Place": "Weather",
            "AiSearch": "Menu",
            "TimerSet": "Menu",
            "Qr": "Menu",
            "Weather": "Menu",
        }
        self.open_page(parent.get(self.page, ""))

    def make_ai_provider(self) -> SearchProvider:
        router = self.cfg.ai_backend_url == OPENROUTER_PROVIDER_ID
        reader = gemini_credentials.read_openrouter_key if router else gemini_credentials.read_gemini_key
        try:
            key = reader() if self.coordinator.live else ""
        except (OSError, UnicodeError):
            key = ""
        return create_search_provider(
            backend_url=self.cfg.ai_backend_url,
            gemini_key="" if router else key,
            openrouter_key=key if router else "",
            allow_public_relay=False,
        )

    def configure_gemini_key(self) -> None:
        self.configure_ai_key(openrouter=False)

    def configure_ai_key(self, *, openrouter: bool) -> None:
        from PySide6.QtWidgets import QHBoxLayout, QPushButton

        if self.ai_in_flight:
            return
        provider = "OpenRouter" if openrouter else "Gemini"
        selector = OPENROUTER_PROVIDER_ID if openrouter else ""
        writer = gemini_credentials.write_openrouter_key if openrouter else gemini_credentials.write_gemini_key
        reader = gemini_credentials.read_openrouter_key if openrouter else gemini_credentials.read_gemini_key
        from .dialogs import IslandSheet

        hint = ("Paste an OpenRouter key. Dynamic Island only lists free models."
                if openrouter else "Paste the API key you created in Google AI Studio.")
        dialog = IslandSheet(self, f"{provider} API key", hint, width=420)
        field = QLineEdit(dialog)
        field.setEchoMode(QLineEdit.EchoMode.Password)
        field.setPlaceholderText(f"Paste your {provider} key")
        field.setMaxLength(1024)
        dialog.add_field("API key", field, paste=True)
        error = dialog.feedback()
        try:
            has_saved = self.coordinator.live and bool(reader())
        except (OSError, UnicodeError):
            has_saved = False
        saved_actions = QHBoxLayout()
        use_saved = QPushButton("Use saved key", dialog)
        remove = QPushButton("Remove saved key", dialog)
        remove.setObjectName("sheetDanger")
        for button in (use_saved, remove):
            button.setAutoDefault(False)
            button.setVisible(has_saved)
            saved_actions.addWidget(button)
        if has_saved:
            dialog.content.addLayout(saved_actions)
        else:
            saved_actions.deleteLater()
        buttons = dialog.add_buttons("Save key", ok=True)

        def complain(message: str) -> None:
            error.setText(message)
            error.show()
            field.setFocus()

        def apply(key: str | None) -> None:
            try:
                if key is not None:
                    writer(key)
            except OSError:
                complain("Windows could not update the saved key. Try again or cancel.")
                return
            if key != "":
                switching = self.cfg.ai_backend_url != selector
                self.cfg.ai_backend_url = selector
                if switching:
                    self.ai_messages.clear()
                    self.ai_history.clear()  # Never send an old provider's chat to the new provider.
                    self.ai_active_thread_id = ""
                    self.ai_error = ""
                    self.ai_answer = ""
                self.save()
            self.ai_provider = self.make_ai_provider()
            dialog.accept()

        def save_key() -> None:
            import re

            key = field.text().strip()
            if len(key) >= 2 and key[0] == key[-1] and key[0] in ("'", '"'):
                key = key[1:-1].strip()
            if not re.fullmatch(r"[A-Za-z0-9_.~+/=-]{16,512}", key):
                complain("Paste the key itself, without spaces or a variable name.")
                return
            apply(key)

        buttons.accepted.connect(save_key)
        buttons.rejected.connect(dialog.reject)
        remove.clicked.connect(lambda: apply(""))
        use_saved.clicked.connect(lambda: apply(None))
        field.textEdited.connect(lambda: error.hide())

        def finished(result: int) -> None:
            field.clear()
            if result == QDialog.DialogCode.Accepted:
                self.refresh_ai_status()
            dialog.deleteLater()

        dialog.finished.connect(finished)
        self.present_ai_dialog(dialog, field)

    def choose_openrouter_model(self) -> None:
        from PySide6.QtWidgets import QComboBox, QDialogButtonBox, QLabel

        if self.ai_provider.name != "OpenRouter" or self.ai_in_flight:
            return
        from .dialogs import IslandSheet

        dialog = IslandSheet(self, "OpenRouter models", "Pick a free model for your next chat.", width=450)
        combo = QComboBox(dialog)
        combo.addItem("Auto (free models)", OPENROUTER_AUTO_MODEL)
        dialog.add_field("Model", combo)
        status = QLabel("Loading available free models.", dialog)
        status.setObjectName("sheetHint")
        status.setWordWrap(True)
        dialog.content.addWidget(status)
        buttons = dialog.add_buttons("Use model", ok=True)

        current = self.cfg.openrouter_model
        ok = buttons.button(QDialogButtonBox.StandardButton.Ok)
        ok.setEnabled(current == OPENROUTER_AUTO_MODEL)
        closed = False

        def done(rows: list[tuple[str, str]]) -> None:
            if closed or self.closed:
                return
            for ident, name in rows:
                combo.addItem(name, ident)
            index = combo.findData(current)
            if index >= 0:
                combo.setCurrentIndex(index)
            if not rows:
                status.setText("Free models could not be listed. Auto is still available.")
            elif index < 0:
                status.setText("The saved model is not listed now. Pick a free model or Auto.")
            else:
                status.setText("Choose Auto or a free model. Paid models are not listed.")
            ok.setEnabled(True)

        def apply() -> None:
            self.cfg.openrouter_model = str(combo.currentData() or OPENROUTER_AUTO_MODEL)
            self.save()
            self.update()
            dialog.accept()

        def finished(_result: int) -> None:
            nonlocal closed
            closed = True
            dialog.deleteLater()

        buttons.accepted.connect(apply)
        buttons.rejected.connect(dialog.reject)
        dialog.finished.connect(finished)
        self.present_ai_dialog(dialog, combo)
        self.coordinator.submit_job(
            f"openrouter-models:{id(dialog)}", openrouter_free_catalog, done, fail=lambda: done([])
        )

    def present_ai_dialog(self, dialog: IslandSheet, field: QWidget) -> None:
        dialog.center()
        field.setFocus()
        dialog.open()
        dialog.raise_()
        dialog.activateWindow()

    def configure_provider(self) -> None:
        from urllib.parse import urlsplit

        from PySide6.QtWidgets import QLabel

        from ..services.ai_search import resolve_backend_url

        if self.ai_in_flight:
            return
        from .dialogs import IslandSheet

        dialog = IslandSheet(
            self, "AI Provider",
            "Enter your backend address, or leave it blank to use your saved Gemini key.",
            width=438,
        )
        field = QLineEdit(self.cfg.ai_backend_url, dialog)
        field.setPlaceholderText("Backend URL or ollama:model")
        dialog.add_field("Backend address", field, paste=True)
        note = QLabel("API keys go in Gemini or OpenRouter key settings.", dialog)
        note.setObjectName("sheetHint")
        note.setWordWrap(True)
        dialog.content.addWidget(note)
        error = dialog.feedback()
        buttons = dialog.add_buttons("Save provider", ok=True)

        def apply() -> None:
            value = field.text().strip().rstrip("/")
            valid = not value
            if value.startswith("ollama:"):
                valid = bool(value[7:].strip())
            elif value:
                try:
                    url = urlsplit(value)
                    valid = (
                        resolve_backend_url(value) == value
                        and bool(url.hostname)
                        and not any((url.username, url.password, url.query, url.fragment))
                    )
                except ValueError:
                    valid = False
            if not valid:
                error.setText("Enter an HTTPS backend URL, localhost HTTP, or ollama:model. For an API key, use Set Gemini key.")
                error.show()
                field.setFocus()
                return
            if self.cfg.ai_backend_url != value:
                self.cfg.ai_backend_url = value
                self.ai_provider = self.make_ai_provider()
                self.ai_messages.clear()
                self.ai_history.clear()
                self.save()
            dialog.accept()

        def finished(result: int) -> None:
            if result == QDialog.DialogCode.Accepted:
                self.refresh_ai_status()
            dialog.deleteLater()

        buttons.accepted.connect(apply)
        buttons.rejected.connect(dialog.reject)
        field.textEdited.connect(lambda: error.hide())
        dialog.finished.connect(finished)
        self.present_ai_dialog(dialog, field)

    def refresh_ai_status(self) -> None:
        self.ai_status_serial += 1
        serial = self.ai_status_serial
        self.ai_status_state = "checking"

        provider = self.ai_provider

        def work() -> tuple[int, Any]:
            return (serial, provider.status())

        def done(outcome: tuple[int, Any]) -> None:
            check_serial, status = outcome
            if check_serial != self.ai_status_serial or self.closed or provider is not self.ai_provider:
                return
            self.ai_web_supported = status.web_search_supported
            self.ai_gemini_available = bool(status.available)
            self.ai_status_state = "connected" if status.available else "offline"
            self.ai_status_model = str(status.model or "")
            self.ai_status_error = str(status.error or "")
            self.coordinator.dirty = True
            self.update()

        def fail() -> None:
            if serial != self.ai_status_serial or self.closed:
                return
            self.ai_gemini_available = False
            self.ai_status_state = "offline"
            self.ai_status_error = S["AiOfflineHint"]
            self.update()

        self.coordinator.submit_job(f"ai_status:{serial}", work, done, fail=fail)

    def _on_search_text_changed(self, text: str) -> None:
        screen_cmds = [(key, row[0]) for key, row in MENU.items() if key != "Quit"]
        self.smart_matches = run_local_smart_search(
            text,
            self.study,
            self.clipboard_items,
            screen_cmds,
        )
        if self.view == "AiSearch":
            self.adjust()
        else:
            self.update()

    def _refresh_clipboard_items(self) -> None:
        self.clipboard_items = [
            ClipboardEntry(id=item.uid, text=item.text, created_at=item.created, pinned=item.pinned)
            for item in self.history.items if item.text
        ] if self.cfg.clipboard_consent else []
        self.update()

    def _on_clipboard_changed(self) -> None:
        if not self.cfg.clipboard_consent or self.closed:
            return
        if is_private_native_clipboard():
            return
        cb = QApplication.clipboard()
        if cb is None:
            return
        mime = cb.mimeData()
        if mime is None or private(mime) or mime.hasFormat(OWN_MIME_FORMAT):
            return
        if mime.hasImage() or any(url.isLocalFile() for url in mime.urls()):
            self.history.accept(mime, clipboard=True)
            self.list_offset = 0
            return
        text = cb.text()
        if text:
            old = self.clipboard_items
            self.clipboard_items = capture_clipboard_entry(
                self.clipboard_items,
                text,
                consent=self.cfg.clipboard_consent,
                paused=False,
                now=time.time(),
            )
            if self.clipboard_items and self.clipboard_items != old:
                self.history.submit(self.history.ingest, self.clipboard_items[0].text)
                self.list_offset = 0
            self.update()

    def show_study_alert(self, now: datetime) -> bool:
        from ..core.study_alerts import upcoming_alerts

        coord = self.coordinator
        if self.cfg.dnd or self._fullscreen_hidden or not self.isVisible() or self.finished or coord.notice is not None:
            return False
        pending = upcoming_alerts(self.study, now)
        if not pending:
            return False
        alert = pending[0]
        previous = coord.notice
        coord.toast("Notice", alert.title, alert.detail, stay=7.0)
        if coord.notice is previous:
            return False
        cutoff = (now.date() - timedelta(days=45)).isoformat()
        self.study.delivered_alerts = {
            key: stamp for key, stamp in self.study.delivered_alerts.items() if stamp >= cutoff
        }
        self.study.delivered_alerts[alert.key] = now.date().isoformat()
        self.save_study()
        return True

    def save_study(self) -> None:
        try:
            self.study.save(self.study_path)
        except OSError:
            self.coordinator.toast("Notice", S["Saving"])

    def _run_ai_request(
        self,
        prompt_text: str,
        history_turns: tuple[ConversationTurn, ...],
        pending_messages: list[AssistantMessage],
        thread_id: str,
    ) -> None:
        self.ai_serial += 1
        serial = self.ai_serial
        self.ai_in_flight = True
        self.ai_submitted_query = prompt_text
        self.ai_answer = ""
        self.ai_streaming_text = ""
        self.ai_error = ""
        self.ai_loading = True
        self.ai_show_history = False
        self.ai_active_thread_id = thread_id
        self.ai_messages = pending_messages
        self.ai_auto_scroll_bottom = True
        self.open_page("AiSearch")

        context = ""  # Only submitted questions and the current conversation leave the device.
        provider = self.ai_provider
        if provider.name == "OpenRouter":
            model: str | None = self.cfg.openrouter_model
        else:
            model = None if self.cfg.gemini_model == DEFAULT_GEMINI_MODEL else self.cfg.gemini_model
        # Personal Gemini keys use text only: Google Search grounding can require billing.
        web_search = (
            provider.name == "gemini"
            and not isinstance(provider, DirectGeminiProvider)
            and self.ai_web_supported
        )

        def on_chunk(_delta: str, assembled: str) -> None:
            def apply_chunk() -> None:
                if serial != self.ai_serial or self.closed or not self.ai_loading:
                    return
                self.ai_streaming_text = assembled
                self.ai_auto_scroll_bottom = True
                self.coordinator.dirty = True
                self.adjust()
                self.update()

            self.coordinator.gui_queue.put(apply_chunk)

        def work() -> tuple[int, SearchResult | None, str, str]:
            try:
                res_obj = provider.search(
                    prompt_text,
                    context=context,
                    history=history_turns,
                    model=model,
                    web_search=web_search,
                    on_chunk=on_chunk,
                    is_cancelled=lambda: serial != self.ai_serial or self.closed,
                )
                return (serial, res_obj, "", "")
            except SearchError as exc:
                return (serial, None, str(exc), exc.code)
            except Exception:
                return (serial, None, "Unable to complete AI request right now.", "UPSTREAM_ERROR")

        def done(outcome: tuple[int, SearchResult | None, str, str]) -> None:
            req_serial, res_obj, err_msg, err_code = outcome
            if req_serial != self.ai_serial or self.closed:
                return
            self.ai_loading = False
            self.ai_in_flight = False
            self.ai_streaming_text = ""
            if res_obj is not None:
                content = res_obj.answer
                if res_obj.sources:
                    src_lines = "\n".join(
                        f"- {s.title or s.url}: {s.url}" for s in res_obj.sources[:4]
                    )
                    content = f"{content}\n\n## Sources\n{src_lines}"
                assistant_msg = AssistantMessage(
                    id=f"assistant-{int(time.time() * 1000)}",
                    role="assistant",
                    content=content,
                    created_at=time.time(),
                    model=res_obj.model if res_obj.provider == "OpenRouter" else "",
                )
                self.ai_messages = [*self.ai_messages, assistant_msg]
                self.ai_answer = content
                self.ai_error = ""
                self.ai_gemini_available = True
                self.ai_status_state = "connected"
                self.ai_status_model = res_obj.model
                self.ai_status_error = ""
                self.ai_auto_scroll_bottom = True
                first_query = next((m.content for m in self.ai_messages if m.role == "user"), prompt_text)
                self.ai_history = upsert_history(
                    self.ai_history,
                    SearchHistoryEntry(
                        id=thread_id,
                        query=first_query,
                        preview=summarize_preview(res_obj.answer),
                        updated_at=time.time(),
                        messages=tuple(self.ai_messages),
                    ),
                )
            else:
                self.ai_error = err_msg or "Unable to complete AI request right now."
                if err_code in (
                    "BACKEND_UNREACHABLE", "AI_NETWORK_ERROR", "AI_UNAVAILABLE",
                    "AI_KEY_REQUIRED", "AI_KEY_OR_ACCESS",
                ):
                    self.ai_gemini_available = False
                    self.ai_status_state = "offline"
                    self.ai_status_error = self.ai_error
            self.coordinator.dirty = True
            self.adjust()
            self.update()

        self.coordinator.submit_job(
            f"ai_search:{serial}",
            work,
            done,
            fail=lambda: done((serial, None, "Network error while contacting AI service.", "AI_NETWORK_ERROR")),
        )

    def submit_ai_search(self, query_override: str | None = None) -> None:
        if self.ai_in_flight:
            return
        raw = query_override if query_override is not None else self.search_input.text()
        clean = raw.strip()
        if not clean:
            return

        starting_fresh = self.view == "IdleBig" or self.ai_show_history or not self.ai_messages
        base_messages = [] if starting_fresh else list(self.ai_messages)
        thread_id = (
            f"thread-{int(time.time() * 1000)}"
            if starting_fresh or not self.ai_active_thread_id
            else self.ai_active_thread_id
        )
        history_turns = tuple(
            ConversationTurn(role=m.role, content=m.content) for m in base_messages
        )
        user_msg = AssistantMessage(
            id=f"user-{int(time.time() * 1000)}",
            role="user",
            content=clean,
            created_at=time.time(),
        )
        self.search_input.clear()
        self._run_ai_request(clean, history_turns, [*base_messages, user_msg], thread_id)

    def stop_ai_search(self) -> None:
        self.ai_serial += 1
        self.ai_loading = False
        self.ai_in_flight = False
        self.ai_error = ""
        partial = self.ai_streaming_text.strip()
        self.ai_streaming_text = ""
        if partial:
            self.ai_messages = [
                *self.ai_messages,
                AssistantMessage(
                    id=f"assistant-{int(time.time() * 1000)}-stopped",
                    role="assistant",
                    content=partial,
                    created_at=time.time(),
                ),
            ]
            self.ai_answer = partial
        self.adjust()
        self.update()

    def regenerate_ai_search(self) -> None:
        if self.ai_in_flight:
            return
        last_user_idx = -1
        for idx in range(len(self.ai_messages) - 1, -1, -1):
            if self.ai_messages[idx].role == "user":
                last_user_idx = idx
                break
        prompt_text = (
            self.ai_messages[last_user_idx].content
            if last_user_idx >= 0
            else self.ai_submitted_query.strip()
        )
        if not prompt_text:
            return
        history_before = (
            tuple(ConversationTurn(role=m.role, content=m.content) for m in self.ai_messages[:last_user_idx])
            if last_user_idx >= 0
            else ()
        )
        kept = (
            list(self.ai_messages[: last_user_idx + 1])
            if last_user_idx >= 0
            else [
                AssistantMessage(
                    id=f"user-{int(time.time() * 1000)}",
                    role="user",
                    content=prompt_text,
                    created_at=time.time(),
                )
            ]
        )
        thread_id = self.ai_active_thread_id or f"thread-{int(time.time() * 1000)}"
        self._run_ai_request(prompt_text, history_before, kept, thread_id)

    def clear_ai_search(self) -> None:
        self.ai_serial += 1
        self.ai_submitted_query = ""
        self.ai_answer = ""
        self.ai_streaming_text = ""
        self.ai_loading = False
        self.ai_in_flight = False
        self.ai_error = ""
        self.ai_scroll = 0.0
        self.ai_max_scroll = 0.0
        self.ai_copied_until = 0.0
        self.ai_messages = []
        self.ai_active_thread_id = ""
        self.ai_show_history = False
        self.search_input.clear()
        if self.view == "AiSearch":
            self.search_input.setFocus()
        self.adjust()
        self.update()

    def copy_ai_answer(self) -> None:
        latest = next((m.content for m in reversed(self.ai_messages) if m.role == "assistant"), self.ai_answer)
        if not latest:
            return
        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(latest)
        self.ai_copied_until = time.monotonic() + 1.8
        self.update()

    def save(self) -> None:
        try:
            self.cfg.save(self.path)
        except OSError:
            self.coordinator.toast("Notice", S["Saving"])

    def start_timer(self, seconds: int) -> None:
        self.alarm.stop()
        self.finished = 0.0
        self.started = time.monotonic()
        self.timer.start(seconds)
        self.close_page()

    def dismiss(self) -> None:
        self.alarm.stop()
        self.finished = 0.0
        if self.pomodoro.mode=="pomodoro" and self.pomodoro.phase!="focus":
            self.start_timer(self.pomodoro.duration_seconds())
        else:
            self.pomodoro.mode="timer"
            self.open_page(self.before)
        self.before = ""

    def _schedule_city(self, text: str) -> None:
        # Invalidate old callbacks immediately, even during the debounce.
        self.coordinator.search_city("")
        if text.strip():
            self.city_delay.start()
        else:
            self.city_delay.stop()

    def first_city(self) -> None:
        if self.coordinator.results:
            self.place(self.coordinator.results[0])

    def place(self, place: Place | None) -> None:
        self.cfg.place = place
        self.cfg.weather_enabled = True
        self.save()
        self.coordinator.forecast = {}
        self.coordinator.next_due["weather"] = 0.0
        self.open_page("Weather")

    def choice(self, key: str) -> str:
        if key == "progress":
            return f"{self.cfg.seek} · {self.cfg.seek_hover}"
        return str(getattr(self.cfg, key))

    def action(self, key: str) -> None:
        coord = self.coordinator
        if self.finished:
            self.dismiss()
            return
        if key in ("SettingsScrollUp", "SettingsScrollDown"):
            step = -4 if key == "SettingsScrollUp" else 4
            self.settings_offset = max(0, min(self.settings_max_offset, self.settings_offset + step))
            self.update()
            return
        if key == "Back":
            self.back()
        elif key=="Collapse":
            self.close_page()
        elif key=="AIRefresh":
            self.refresh_ai_status()
        elif key=="AIConfigure":
            self.configure_provider()
        elif key == "AIGeminiKey":
            self.configure_gemini_key()
        elif key == "AIOpenRouterKey":
            self.configure_ai_key(openrouter=True)
        elif key == "OpenRouterModels":
            self.choose_openrouter_model()
        elif key == "Quit":
            self.close()
        elif key == "fullscreen_hide":
            self.cfg.fullscreen_hide = not self.cfg.fullscreen_hide
            self.save()
            self.update_fullscreen_visibility()
        elif key == "dnd":
            self.cfg.dnd = not self.cfg.dnd
            if self.cfg.dnd:
                coord.notice = None
            self.save()
        elif key == "autostart":
            self.autostart_active = win_window.set_autostart(not self.autostart_active)
        elif key == "clipboard_consent":
            self.cfg.clipboard_consent = not self.cfg.clipboard_consent
            if not self.cfg.clipboard_consent:
                self.clipboard_items = []
                self.history.submit(self.history.commit, ())
            self.save()
        elif key == "clipboard_close":
            self.open_page("")
        elif key.startswith("history_pin:"):
            self.history.submit(self.history.toggle_pin, key.split(":", 1)[1])
        elif key == "clipboard_clear":
            self.clipboard_items = []
            self.list_offset = 0
            self.history.submit(self.history.commit, ())
        elif key.startswith("history_copy:"):
            self.history.transfer(key.split(":", 1)[1], self, "copy")
            self.coordinator.toast("Notice", "Copied", "Paste with Ctrl+V")
        elif key.startswith("history_del:"):
            uid = key.split(":", 1)[1]
            item = next((item for item in self.history.items if item.uid == uid), None)
            if item is not None and item.text:
                self.clipboard_items = [entry for entry in self.clipboard_items if entry.text != item.text]
            self.history.submit(self.history.remove, uid)
        elif key == "notif_mark_read":
            self.notifications = [dc_replace(n, read=True) for n in self.notifications]
        elif key == "notif_clear":
            self.notifications = []
        elif key.startswith("study_tab:"):
            self.list_offset=0
            self.study_tab = key.split(":", 1)[1]
        elif key.startswith("study_todo_filter:"):
            self.study_todo_filter = key.split(":", 1)[1]
            self.list_offset = 0
        elif key in ("study_scroll_up", "study_scroll_down"):
            from .screens.study import ROW_LIMIT, rows_for

            limit = max(0, len(rows_for(self, self.study_tab)) - ROW_LIMIT)
            step = -ROW_LIMIT if key.endswith("up") else ROW_LIMIT
            self.list_offset = max(0, min(limit, self.list_offset + step))
        elif key.startswith("study_add_"):
            kind=key.removeprefix("study_add_")
            record=forms.entry(self,kind)
            if record is not None:
                self.list_offset=0
                group={"class":"timetable","note":"notes","todo":"todos","calendar":"events"}.get(kind,kind)
                if kind == "todo" and self.study_todo_filter == "done":
                    self.study_todo_filter = "all"
                getattr(self.study,group).insert(0,record)
                self.save_study()
        elif key.startswith("study_delete:"):
            _,group,uid=key.split(":")
            rows=getattr(self.study,group)
            rows[:]=[item for item in rows if item.id!=uid]
            self.save_study()
        elif key.startswith("todo_toggle:"):
            tid = key.split(":", 1)[1]
            self.study.todos = [
                dc_replace(item, completed=not item.completed) if item.id == tid else item
                for item in self.study.todos
            ]
            self.save_study()
        elif key.startswith("todo_edit:"):
            tid = key.split(":", 1)[1]
            todo = next((todo for todo in self.study.todos if todo.id == tid), None)
            if todo is not None:
                updated = forms.entry(self, "todo", initial=todo.title, initial_due=todo.due)
                if updated is not None:
                    self.study.todos = [
                        dc_replace(row, title=updated.title, due=updated.due) if row.id == tid else row
                        for row in self.study.todos
                    ]
                    self.save_study()
        elif key.startswith("todo_del:"):
            tid = key.split(":", 1)[1]
            self.study.todos = [item for item in self.study.todos if item.id != tid]
            self.save_study()
        elif key.startswith("note_edit:"):
            nid = key.split(":", 1)[1]
            note = next((note for note in self.study.notes if note.id == nid), None)
            if note is not None:
                edited = forms.entry(self, "note", initial=note.title, initial_due=note.due, initial_body=note.body)
                if edited is not None:
                    self.study.notes = [
                        dc_replace(n, title=edited.title, body=edited.body, due=edited.due, updated_at=edited.updated_at)
                        if n.id == nid else n for n in self.study.notes
                    ]
                    self.save_study()
        elif key.startswith("note_del:"):
            nid = key.split(":", 1)[1]
            self.study.notes = [n for n in self.study.notes if n.id != nid]
            self.save_study()
        elif key.startswith("rem_toggle:"):
            rid = key.split(":", 1)[1]
            self.study.reminders = [
                dc_replace(r, done=not r.done) if r.id == rid else r
                for r in self.study.reminders
            ]
            self.save_study()
        elif key == "study_import_ics":
            fname = forms.pick_calendar(self)
            if fname:
                try:
                    added = self.study.import_ics(Path(fname).read_text(encoding="utf-8", errors="replace"))
                    self.save_study()
                    self.study_calendar_feedback = f"{added} events imported" if added else "No new events in this file"
                except OSError:
                    self.study_calendar_feedback = "Could not read the calendar file"
        elif key.startswith("timer_mode:"):
            choice = key.split(":", 1)[1]
            self.pomodoro.mode = "pomodoro" if choice == "Pomodoro" else "timer"
        elif key.startswith("pomo_phase:"):
            phase = key.split(":", 1)[1]
            if phase in ("focus", "short", "long"):
                self.pomodoro.phase = phase  # type: ignore[assignment]
        elif key.startswith("smart_open:"):
            idx = int(key.split(":", 1)[1])
            if 0 <= idx < len(self.smart_matches):
                match = self.smart_matches[idx]
                target = match.target_view
                if target in screens.SIZES:
                    if target == "StudyHub":
                        from .screens.study import ROW_LIMIT, rows_for

                        tab = {"Note": "notes", "To-Do": "todo", "Exam": "exams",
                               "Class": "timetable", "Calendar": "calendar"}.get(match.kind)
                        if tab:
                            self.study_tab = tab
                            self.list_offset = 0
                            if tab == "todo":
                                self.study_todo_filter = "all"
                            for index, row in enumerate(rows_for(self, tab)):
                                if getattr(row, "id", None) == match.id:
                                    self.list_offset = (index // ROW_LIMIT) * ROW_LIMIT
                                    break
                    self.open_page(target)
        elif key == "mode_monitor" and self.has_multiple_displays():
            names = [scr.name() for scr in QGuiApplication.screens()]
            choices = ["", "active", *names]
            idx = choices.index(self.cfg.monitor) if self.cfg.monitor in choices else -1
            self.cfg.monitor = choices[(idx + 1) % len(choices)]
            self.save()
        elif key.startswith("theme:"):
            mode = key.split(":", 1)[1]
            if mode in ("Auto", "Light", "Dark"):
                self.cfg.theme_mode = mode
                self.os_dark = win_window.system_uses_dark_theme()
                self.resolved_theme = t.resolve_theme_name(mode, self.os_dark)
                self.colors = dc_replace(t.get_palette(self.resolved_theme), **self.skin)
                self.save()
        elif key.startswith("accent:"):
            self.cfg.accent = key.split(":", 1)[1]
            self.save()
        elif key == "TimerSet" and self.timer.total:
            self.open_page("TimerBig")
        elif key == "Transition" or key.startswith("pick:"):
            self.picker = "transition" if key == "Transition" else key.split(":")[1]
            self.open_page("Picker")
        elif key.startswith("choose:"):
            value = OPTIONS[self.picker][int(key.split(":")[1])]
            if self.picker == "progress":
                self.cfg.seek, self.cfg.seek_hover = value.split(" · ")
            else:
                setattr(self.cfg, self.picker, value)
            self.save()
        elif key == "Start":
            self.pomodoro.mode = "timer"
            self.start_timer(self.minutes * 60)
        elif key == "StartPomodoro":
            self.pomodoro.mode = "pomodoro"
            self.pomodoro.phase = "focus"
            self.pomodoro.completed_focus=0
            self.minutes = self.pomodoro.focus_min
            self.start_timer(self.pomodoro.duration_seconds())
        elif key == "Stop":
            self.pomodoro.mode="timer"
            self.timer.stop()
            self.close_page()
        elif key.startswith("minute:"):
            self.minutes = int(key.split(":")[1])
        elif key in ("Subtract", "Add"):
            self.minutes = min(
                99, max(1, self.minutes + (1 if key == "Add" else -1))
            )
        elif key == "Toggle" and self.view in ("Timer", "TimerBig"):
            self.timer.toggle()
        elif key in ("Toggle", "Previous", "Next", "Pause", "Play"):
            coord.control(key.lower())
        elif key == "Resume":
            if coord.paused_source == coord.track:
                coord.control("play")
            coord.paused_source = ""
            coord.notice = None
        elif key == "Open":
            coord.open_media_source()
        elif key in ("Mute", "Unmute", "AppMute"):
            coord.volume("mute", player=key == "AppMute")
        elif key == "Clear":
            self.list_offset = 0
            self.shelf.submit(self.shelf.commit, ())
        elif key.startswith("remove:"):
            self.shelf.submit(self.shelf.remove, key[7:])
        elif key.startswith("tile:"):
            self.queued_copy = key[5:]
            self.copy_delay.start()
        elif key.startswith("city:"):
            n = int(key[5:])
            if n < len(coord.results):
                self.place(coord.results[n])
        elif key == "Automatic":
            self.place(None)
        elif key == "Location":
            QDesktopServices.openUrl(QUrl("ms-settings:privacy-location"))
        elif key == "Try":
            if self.page == "Update":
                coord.check_updates()
            else:
                coord.next_due["weather"] = 0.0
        elif key == "Upgrade":
            coord.install_update()
        elif key in ("Screen", "Region"):
            self.close_page()
            self.scanning = True
            self.shade.hide()
            self.hide()
            self.region = None
            if key == "Region":
                self.selector = SelectRegion(self)
            else:
                self.capture_delay.start()
        elif key == "ai_submit":
            self.submit_ai_search()
        elif key == "ai_stop":
            self.stop_ai_search()
        elif key == "ai_regenerate" or key == "ai_retry":
            self.regenerate_ai_search()
        elif key == "ai_clear":
            self.clear_ai_search()
        elif key == "ai_copy":
            self.copy_ai_answer()
        elif key == "ai_history":
            self.ai_show_history = not self.ai_show_history
            self.ai_scroll = 0.0
        elif key == "ai_clear_history":
            self.ai_history = []
            self.ai_show_history = False
        elif key.startswith("ai_hist:"):
            idx = int(key.split(":", 1)[1])
            if 0 <= idx < len(self.ai_history):
                thread_record = self.ai_history[idx]
                self.ai_serial += 1
                self.ai_loading = False
                self.ai_in_flight = False
                self.ai_error = ""
                self.ai_messages = list(thread_record.messages)
                self.ai_active_thread_id = thread_record.id
                self.ai_show_history = False
                self.ai_answer = next((m.content for m in reversed(thread_record.messages) if m.role == "assistant"), "")
                self.ai_submitted_query = next((m.content for m in reversed(thread_record.messages) if m.role == "user"), thread_record.query)
                self.ai_auto_scroll_bottom = True
        elif key in screens.SIZES:
            self.open_page(key)
        self.adjust()

    def cancel_scan(self) -> None:
        if self.selector:
            self.selector.close()
            self.selector.deleteLater()
            self.selector = None
        self.scanning = False
        self.adjust()
        self.show()
        self.raise_()

    def capture(self) -> None:
        images: list[QImage] = []
        try:
            for screen in QApplication.screens():
                geo = screen.geometry()
                area = geo.intersected(self.region) if self.region else geo
                if not area.isEmpty():
                    part = area.translated(-geo.topLeft())
                    img = screen.grabWindow(
                        0, part.left(), part.top(), part.width(), part.height()
                    ).toImage()
                    if not img.isNull():
                        images.append(img)
        finally:
            self.cancel_scan()

        def work() -> str | None:
            for image in images:
                try:
                    value = qr.decode_qr_image(image)
                    if value:
                        return str(value)
                except ImportError:
                    return None
            return ""

        def done(value: str | None) -> None:
            if value is None:
                self.coordinator.toast("Notice", S["Decoder"])
            elif value:
                clipboard = QApplication.clipboard()
                if clipboard is not None:
                    clipboard.setText(value)
                if hasattr(ct, "windll"):
                    self.shelf.sequence = int(
                        ct.windll.user32.GetClipboardSequenceNumber()
                    )
                self.link = value if QUrl(value).scheme() in ("http", "https") else ""
                self.coordinator.toast("Notice", S["Copied"], value)
            else:
                self.coordinator.toast(
                    "Notice", S["NoCode" if images else "Capture"]
                )

        self.coordinator.submit_job(
            "qr",
            work,
            done,
            fail=lambda: self.coordinator.toast("Notice", S["Decode"]),
        )

    def paintEvent(self, event: QPaintEvent) -> None:
        self.paint_count += 1
        w, h = self.target()
        pal = self.colors
        with QPainter(self) as p:
            p.setRenderHints(
                QPainter.RenderHint.Antialiasing
                | QPainter.RenderHint.SmoothPixmapTransform
            )
            p.scale(self.width() / w, self.height() / h)
            path = QPainterPath()
            radius = min(float(t.RADIUS), h / 2.0)
            path.addRoundedRect(QRectF(0, 0, w, h), radius, radius)
            if self.view == "MediaBig":
                pal = t.DARK_PALETTE
            p.fillPath(path, QColor(pal.surface_solid))
            p.setClipPath(path)
            if h <= 42:
                finish = QLinearGradient(0, 0, 0, h)
                finish.setColorAt(0.0, QColor("#141416" if pal.is_dark else "#FFFFFF"))
                finish.setColorAt(0.56, QColor(pal.surface_solid))
                p.fillPath(path, finish)
            p.setOpacity(
                max(0.05, min(1.0, (time.monotonic() - self.changed) / 0.15))
            )
            c = Surface(self, p, w, h)
            c.pal = pal
            self.hits = screens.render(c, self.view)
            for i, active in enumerate(
                (self.coordinator.system.microphone, self.coordinator.system.camera)
            ):
                if active:
                    c.box(
                        w / 2.0 - 6.0 + i * 8.0,
                        2,
                        5,
                        5,
                        pal.on if i else pal.amber,
                        3,
                    )
            if self.dropping:
                p.setOpacity(1.0)
                p.fillPath(path, QColor(pal.drop_tint))

    def point(self, event: QMouseEvent) -> Target | None:
        w, h = self.target()
        self.pointer = QPointF(
            event.position().x() * w / self.width(),
            event.position().y() * h / self.height(),
        )
        return next(
            (hit for hit in reversed(self.hits) if hit.rect.contains(self.pointer)),
            None,
        )

    def slide(self, target: Target, x: float, release: bool = False) -> None:
        f = min(1.0, max(0.0, (x - target.rect.left()) / target.rect.width()))
        k = target.key
        if k == "Seek":
            if release:
                self.coordinator.control(
                    "seek", f * (self.coordinator.media.length or 0.0)
                )
        elif k == "Brightness":
            self.coordinator.set_light(round(100 * f))
        elif k in ("Volume", "AppVolume"):
            self.coordinator.volume("set", round(100 * f), k == "AppVolume")
        else:
            if k == "scale":
                self.cfg.scale = 85 + 5 * round(9 * f)
            else:
                self.cfg.gap = round(24 * f)
            if release:
                self.save()

    def panel(self, name: str) -> None:
        self.down = None
        self.hold.stop()
        self.pressed = ""
        self.coordinator.notice = None
        self.open_page("" if self.view == name else name)
        self.activateWindow()
        self.setFocus()

    def long_press(self) -> None:
        if self.down is not None and self.view in MAIN_VIEWS | {"Quick"}:
            self.panel("Quick")

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self.finished:
            self.dismiss()
            return
        hit = self.point(event)
        if event.button() in (
            BUTTON.RightButton,
            BUTTON.MiddleButton,
        ) and self.view in MAIN_VIEWS | PANEL_VIEWS | {"Volume", "Brightness"}:
            self.panel("Menu" if event.button() == BUTTON.RightButton else "Quick")
        elif event.button() == BUTTON.LeftButton:
            self.down = event.globalPosition()
            self.focus = -1
            self.pressed = hit.key if hit else ""
            self.drag = hit if hit and hit.slider else None
            if self.drag:
                self.slide(self.drag, self.pointer.x())
            elif self.view in MAIN_VIEWS or (self.view == "Quick" and not hit):
                self.hold.start()
        self.update()

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        if self.view == "Clipboard" and self.cfg.clipboard_consent:
            from .dialogs import dialog_style, uses_dark

            menu = QMenu(self)
            menu.setStyleSheet(dialog_style(uses_dark(self)))
            stop = menu.addAction("Turn off capture and clear history")
            if menu.exec(event.globalPos()) is stop:
                self.action("clipboard_consent")
                self.adjust()
            event.accept()
            return
        if self.view in MAIN_VIEWS | PANEL_VIEWS:
            event.accept()
        else:
            event.ignore()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self.point(event)
        if self.down is not None:
            distance = (event.globalPosition() - self.down).manhattanLength()
            if distance > 4:
                self.hold.stop()
            if self.drag:
                self.slide(self.drag, self.pointer.x())
            elif self.pressed.startswith("history_copy:") and distance >= QApplication.startDragDistance():
                uid = self.pressed.split(":", 1)[1]
                self.down = None
                self.pressed = ""
                self.history.transfer(uid, self, "drag")
            elif (
                self.pressed.startswith("tile:")
                and distance >= QApplication.startDragDistance()
            ):
                self.copy_delay.stop()
                self.down = None
                uid = self.pressed[5:]
                self.pressed = ""
                self.shelf.transfer(uid, self, "drag")
        self.update()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        hit = self.point(event)
        if hit and hit.key.startswith("tile:"):
            self.copy_delay.stop()
            self.down = None
            self.shelf.transfer(hit.key[5:], self, "open")
        else:
            self.mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self.hold.stop()
        if event.button() != BUTTON.LeftButton or self.down is None:
            return
        delta = event.globalPosition() - self.down
        self.down = None
        hit = self.point(event)
        key, self.pressed = self.pressed, ""
        if self.drag:
            self.slide(self.drag, self.pointer.x(), True)
            self.drag = None
        elif self.view in MAIN_VIEWS and abs(delta.x()) > 40:
            self.coordinator.control("next" if delta.x() < 0 else "previous")
        elif hit and hit.key == key:
            self.action(key)
        elif not key:
            if self.view in MAIN_VIEWS:
                self.open_page("" if self.view.endswith("Big") else self.view + "Big")
            elif self.coordinator.notice:
                if self.coordinator.notice.title == S["Copied"] and self.link:
                    QDesktopServices.openUrl(QUrl(self.link))
                self.coordinator.notice = None
        self.update()

    def wheelEvent(self, event: QWheelEvent) -> None:
        if self.view == "Settings":
            delta = event.angleDelta().y() or event.pixelDelta().y()
            if delta:
                step = -1 if delta > 0 else 1
                self.settings_offset = max(0, min(self.settings_max_offset, self.settings_offset + step))
                self.update()
                event.accept()
                return
        if self.view in ("StudyHub","Clipboard","Notifications"):
            name={"todo":"todos","calendar":"events"}.get(self.study_tab,self.study_tab)
            data = self.notifications if self.view=="Notifications" else self.history.items if self.view=="Clipboard" else getattr(self.study,name,[])
            limit = 4
            if self.view == "StudyHub":
                from .screens.study import ROW_LIMIT, rows_for

                data, limit = rows_for(self, self.study_tab), ROW_LIMIT
            delta=event.angleDelta().y() or event.pixelDelta().y()
            if delta:
                if self.view == "Clipboard":
                    cols, visible = (5, 20)
                    max_offset = max(0, ((len(data) - visible + cols - 1) // cols) * cols)
                    self.list_offset = max(0, min(max_offset, self.list_offset + (-cols if delta > 0 else cols)))
                else:
                    self.list_offset=max(0,min(len(data)-limit,self.list_offset+(-1 if delta>0 else 1)))
                self.update()
            event.accept()
            return
        if self.view == "AiSearch":
            delta = event.angleDelta().y() or event.pixelDelta().y()
            if delta and self.ai_max_scroll > 0.0:
                self.ai_scroll = max(
                    0.0, min(self.ai_max_scroll, self.ai_scroll - delta * 0.45)
                )
                self.update()
            event.accept()
            return
        if self.view == "TimerSet":
            if event.angleDelta().y():
                self.action("Add" if event.angleDelta().y() > 0 else "Subtract")
            return
        if self.view not in MAIN_VIEWS | {"Brightness", "Volume"}:
            event.ignore()
            return
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if delta:
                self.coordinator.control("cycle", 1 if delta < 0 else -1)
            return
        left = event.position().x() < self.width() / 2.0
        zone = "Brightness" if left else "Volume"
        coord = self.coordinator
        if left and coord.light is None:
            return
        self.deltas[zone] -= delta
        n = int(self.deltas[zone] / 60)
        if n:
            self.deltas[zone] -= 60 * n
            if left:
                coord.set_light((coord.light or 0) + n)
            else:
                coord.volume("step", n)
            coord.toast(zone, S[zone], stay=1.5)
        event.accept()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        k = event.key()
        if event.modifiers() == Qt.KeyboardModifier.AltModifier and not self.finished:
            panel = self.shortcuts.get(k - KEY.Key_0.value)
            if panel:
                self.open_page(panel)
                return
        if self.finished:
            if k in (KEY.Key_Return, KEY.Key_Enter, KEY.Key_Space, KEY.Key_Escape):
                self.dismiss()
            return
        if self.view in ("Timer", "TimerBig") and k in (KEY.Key_Space, KEY.Key_Escape):
            self.action("Stop" if k == KEY.Key_Escape else "Toggle")
        elif k == KEY.Key_Escape:
            self.back()
        elif self.hits:
            if k in (KEY.Key_Left, KEY.Key_Right, KEY.Key_Down, KEY.Key_Up):
                direction = 1 if k in (KEY.Key_Right, KEY.Key_Down) else -1
                if (
                    k in (KEY.Key_Left, KEY.Key_Right)
                    and 0 <= self.focus < len(self.hits)
                    and self.hits[self.focus].slider
                ):
                    hit = self.hits[self.focus]
                    coord = self.coordinator
                    if hit.key == "scale":
                        self.cfg.scale = max(
                            85, min(130, self.cfg.scale + direction * 5)
                        )
                        self.save()
                    elif hit.key == "gap":
                        self.cfg.gap = max(0, min(24, self.cfg.gap + direction))
                        self.save()
                    elif hit.key == "Brightness":
                        coord.set_light((coord.light or 0) + direction * 2)
                    elif hit.key == "Seek":
                        coord.control(
                            "seek",
                            max(0.0, coord.clock.read(time.monotonic()) + 5 * direction),
                        )
                    else:
                        coord.volume("step", direction * 2, hit.key == "AppVolume")
                else:
                    self.focus = (
                        (self.focus + direction) % len(self.hits)
                        if self.focus >= 0
                        else (0 if direction > 0 else len(self.hits) - 1)
                    )
            elif k in (
                KEY.Key_Return,
                KEY.Key_Enter,
                KEY.Key_Space,
            ) and 0 <= self.focus < len(self.hits):
                hit = self.hits[self.focus]
                if not hit.slider:
                    self.action(hit.key)
            self.update()

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if (
            obj is self.input
            and isinstance(event, QKeyEvent)
            and event.type() == QEvent.Type.KeyPress
            and event.key() in (KEY.Key_Escape, KEY.Key_Down, KEY.Key_Up)
        ):
            self.setFocus()
            self.keyPressEvent(event)
            return True
        if (
            obj is self.search_input
            and isinstance(event, QKeyEvent)
            and event.type() == QEvent.Type.KeyPress
            and event.key() == KEY.Key_Escape
        ):
            self.setFocus()
            self.back()
            return True
        return super().eventFilter(obj, event)

    def leaveEvent(self, event: QEvent) -> None:
        self._hovered = False
        self.pointer = QPointF(-100, -100)
        if (
            self.view in MAIN_VIEWS
            and self.view.endswith("Big")
            and self.down is None
            and not self.search_input.hasFocus()
        ):
            self.collapse.start()
        self.update()

    def enterEvent(self, event: QEnterEvent) -> None:
        self._hovered = True
        self.collapse.stop()

    def update_fullscreen_visibility(self) -> None:
        if self.scanning:
            return
        media = self.coordinator.media
        hwnd = int(self.winId())
        target = (
            win_window.fullscreen_video_candidate(hwnd)
            if self.cfg.fullscreen_hide and self.coordinator.live else None
        )
        if target != self._fullscreen_video_target:
            self._fullscreen_video_target = target
            self._fullscreen_video_confirmed = False
        reported_video = self.cfg.fullscreen_hide and win_window.is_foreground_fullscreen_video(
            hwnd, playing=media.playing, source=media.source, video=media.video,
        )
        if target is not None:
            self._fullscreen_video_confirmed |= reported_video
            if not self._fullscreen_video_confirmed and self.coordinator.due("video-decode-sample", 0.5):
                def decode_result(decoding: bool, observed: tuple[int, int] = target) -> None:
                    if decoding and observed == self._fullscreen_video_target:
                        self._fullscreen_video_confirmed = True

                self.coordinator.submit_job(
                    "video-decode-sample", partial(win_video.source_is_decoding_video, target[1]),
                    decode_result, self.coordinator.wmi_pool,
                )
        active = reported_video or (target is not None and self._fullscreen_video_confirmed)
        if active == self._fullscreen_hidden:
            return
        self._fullscreen_hidden = active
        if active:
            self.shade.hide()
            self.hide()
        else:
            self.setWindowOpacity(1.0)
            self.show()
        self.coordinator.dirty = True

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        data = event.mimeData()
        if self.cfg.clipboard_consent and not data.hasFormat(OWN_MIME_FORMAT) and (
            data.hasImage() or any(url.isLocalFile() for url in data.urls())
        ):
            self.dropping = True
            self.collapse.stop()
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            self.update()

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if self.dropping:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        self.dropping = False
        self.update()

    def dropEvent(self, event: QDropEvent) -> None:
        self.dropping = False
        if self.cfg.clipboard_consent and self.history.accept(event.mimeData()):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
            self.open_page("Clipboard")
        self.update()

    def nativeEvent(
        self,
        eventType: QByteArray | bytes | bytearray | memoryview,
        message: int,
    ) -> tuple[bool, int]:
        if hasattr(ct, "windll") and hasattr(self, "shelf") and not self.closed:
            msg = wt.MSG.from_address(int(message))
            if msg.message in (17, 22) or (msg.message == 536 and msg.wParam == 4):
                self.shelf.flush()
                self.history.flush()
            if msg.message == 536 and msg.wParam in (7, 18):
                self.coordinator.next_due.clear()
                self.tick()
        return False, 0

    def shutdown(self) -> None:
        if self.closed:
            return
        self.closed = True
        if self.coordinator.live and QApplication.clipboard() is not None:
            QApplication.clipboard().dataChanged.disconnect(self._on_clipboard_changed)
        self.input.removeEventFilter(self)
        self.search_input.removeEventFilter(self)
        self.hide()
        for qtimer in self.findChildren(QTimer):
            qtimer.stop()
        self.alarm.stop()
        self.history.close()
        self.shelf.close()
        self.coordinator.close()
        if self.selector:
            self.selector.close()
        self.shade.close()

    def closeEvent(self, event: QCloseEvent) -> None:
        self.shutdown()
        event.accept()
        QApplication.quit()
