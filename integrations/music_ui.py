"""The buddy-accessible music panel and the optional floating player.

Both are thin views over :class:`IntegrationManager`: they never talk to
Windows directly, never poll, and never enable a control the player did not
advertise.  Artwork is decoded in memory only, with the same defensive size
limits used elsewhere in DeskCompy.
"""

from __future__ import annotations

from collections import OrderedDict

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QPoint, QRectF, Qt
from PyQt6.QtGui import QColor, QImageReader, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .base import MediaSnapshot, PlaybackStatus

MAX_ARTWORK_BYTES = 4 * 1024 * 1024
MAX_ARTWORK_DIMENSION = 1024
ARTWORK_CACHE_ENTRIES = 8

PANEL_QSS = """
QDialog { background: #161022; }
QLabel { color: #f6f1e8; font: 10pt 'Segoe UI'; }
QLabel#caption { color: rgba(246, 241, 232, 150); font: 9pt 'Segoe UI'; }
QLabel#status { color: #ffc79a; font: 600 9pt 'Segoe UI'; }
QLabel#track { color: #fff4e6; font: 600 12pt 'Segoe UI'; }
QLabel#artist { color: rgba(246, 241, 232, 190); font: 10pt 'Segoe UI'; }
QLabel#art { background: rgba(255, 255, 255, 0.05);
             border: 1px solid rgba(255, 214, 160, 45);
             border-radius: 12px; color: rgba(255, 214, 160, 120);
             font: 44pt 'Segoe UI Symbol'; }
QPushButton {
    background: rgba(255, 176, 90, 40); color: #fff6ea;
    border: 1px solid rgba(255, 214, 160, 80); border-radius: 9px;
    padding: 6px 10px; font: 13pt 'Segoe UI Symbol';
}
QPushButton:hover { background: rgba(255, 176, 90, 80); }
QPushButton:disabled { color: rgba(246, 241, 232, 80);
                       background: rgba(255, 255, 255, 0.03);
                       border-color: rgba(255, 255, 255, 25); }
"""

WIDGET_QSS = """
QLabel { color: #f6f1e8; background: transparent; font: 9pt 'Segoe UI'; }
QLabel#wtitle { color: #fff4e6; font: 600 10pt 'Segoe UI'; }
QLabel#wartist { color: rgba(246, 241, 232, 170); font: 8pt 'Segoe UI'; }
QLabel#wstatus { color: #ffc79a; font: 600 8pt 'Segoe UI'; }
QPushButton {
    background: transparent; color: #ffe2bd; border: none;
    font: 12pt 'Segoe UI Symbol'; padding: 2px 5px;
}
QPushButton:hover { color: #ffffff; }
QPushButton:disabled { color: rgba(246, 241, 232, 55); }
"""


def _decode_artwork(data: bytes | None, size: int) -> QPixmap | None:
    """Decode bounded artwork bytes; nothing is written to disk."""
    if not data:
        return None
    try:
        if len(data) > MAX_ARTWORK_BYTES:
            return None
    except TypeError:
        return None
    if hasattr(QImageReader, "setAllocationLimit"):
        QImageReader.setAllocationLimit(64)
    buffer = QBuffer()
    buffer.setData(QByteArray(data))
    if not buffer.open(QIODevice.OpenModeFlag.ReadOnly):
        return None
    try:
        reader = QImageReader(buffer)
        reader.setAutoTransform(True)
        image_format = bytes(reader.format()).lower()
        if image_format not in (b"png", b"jpeg", b"jpg", b"webp"):
            return None
        original = reader.size()
        if (
            not original.isValid()
            or original.width() <= 0
            or original.height() <= 0
            or original.width() > MAX_ARTWORK_DIMENSION
            or original.height() > MAX_ARTWORK_DIMENSION
        ):
            return None
        image = reader.read()
        if image.isNull():
            return None
        pixmap = QPixmap.fromImage(image)
        if pixmap.isNull():
            return None
        return pixmap.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
    finally:
        buffer.close()


class ArtworkCache:
    def __init__(self, entries: int = ARTWORK_CACHE_ENTRIES) -> None:
        self._entries = max(1, entries)
        self._cache: OrderedDict[str, QPixmap | None] = OrderedDict()

    def pixmap(self, snapshot: MediaSnapshot | None, size: int) -> QPixmap | None:
        if snapshot is None:
            return None
        key = snapshot.track.artwork_key or (
            f"{snapshot.track.title}|{snapshot.track.artist}"
        )
        # Two players can report the same title or no metadata at all. Keep
        # their cached artwork apart by session as well as by track.
        key = f"{size}|{snapshot.session_id}|{key}"
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        pixmap = _decode_artwork(snapshot.track.artwork, size)
        self._cache[key] = pixmap
        self._cache.move_to_end(key)
        while len(self._cache) > self._entries:
            self._cache.popitem(last=False)
        return pixmap

    def clear(self) -> None:
        self._cache.clear()


def _status_line(snapshot: MediaSnapshot | None, detail: str) -> str:
    if snapshot is None:
        return detail or "No media session is playing."
    app = snapshot.app_name
    if snapshot.status is PlaybackStatus.PLAYING:
        return f"Playing · {app}"
    if snapshot.status is PlaybackStatus.PAUSED:
        return f"Paused · {app}"
    if snapshot.status is PlaybackStatus.STOPPED:
        return f"Stopped · {app}"
    return f"Connected · {app}"


def _capabilities(snapshot: MediaSnapshot | None) -> dict[str, bool]:
    if snapshot is None:
        return {"play_pause": False, "previous": False, "next": False}
    caps = snapshot.capabilities
    return {
        "play_pause": caps.play_pause,
        "previous": caps.previous,
        "next": caps.next,
    }


class MusicPanel(QDialog):
    """A non-modal now-playing panel opened from the buddy's menu."""

    def __init__(self, manager, parent=None, on_visibility=None) -> None:
        super().__init__(parent)
        self._manager = manager
        self._on_visibility = on_visibility
        self._artwork = ArtworkCache()
        self._snapshot: MediaSnapshot | None = None
        self.setWindowTitle("Music")
        self.setModal(False)
        # Closing the panel must never quit the app when the buddy is perched
        # in the tray; the tray icon is still the app's home.
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setMinimumWidth(340)
        self.setStyleSheet(PANEL_QSS)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(8)

        self.art = QLabel("♪")
        self.art.setObjectName("art")
        self.art.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.art.setFixedSize(180, 180)
        art_row = QHBoxLayout()
        art_row.addStretch(1)
        art_row.addWidget(self.art)
        art_row.addStretch(1)
        layout.addLayout(art_row)

        self.status = QLabel("No media session is playing.")
        self.status.setObjectName("status")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status)

        self.title_label = QLabel("Nothing playing")
        self.title_label.setObjectName("track")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setWordWrap(True)
        layout.addWidget(self.title_label)

        self.artist_label = QLabel("Start playback in a media app")
        self.artist_label.setObjectName("artist")
        self.artist_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.artist_label.setWordWrap(True)
        layout.addWidget(self.artist_label)

        controls = QHBoxLayout()
        controls.addStretch(1)
        self.prev_button = self._button("⏮", "Previous track", manager.previous)
        self.play_button = self._button("▶", "Play or pause", manager.play_pause)
        self.next_button = self._button("⏭", "Next track", manager.next)
        for button in (self.prev_button, self.play_button, self.next_button):
            controls.addWidget(button)
        controls.addStretch(1)
        layout.addLayout(controls)

        hint = QLabel(
            "Only controls your player supports are enabled. "
            "Nothing is sent anywhere."
        )
        hint.setObjectName("caption")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setWordWrap(True)
        layout.addWidget(hint)

        manager.media_changed.connect(self._apply_snapshot)
        manager.sessions_changed.connect(self._on_manager_changed)
        manager.integration_changed.connect(self._on_manager_changed)
        self._apply_snapshot(manager.snapshot)

    def _button(self, text: str, tip: str, handler) -> QPushButton:
        button = QPushButton(text)
        button.setToolTip(tip)
        button.setAccessibleName(tip)
        button.clicked.connect(lambda *_: handler())
        return button

    def _on_manager_changed(self, *_args: object) -> None:
        self._refresh()

    def _apply_snapshot(self, snapshot: object) -> None:
        self._snapshot = snapshot if isinstance(snapshot, MediaSnapshot) else None
        self._refresh()

    def _refresh(self) -> None:
        snapshot = self._snapshot
        self.status.setText(_status_line(snapshot, self._manager.detail))
        if snapshot is None:
            self.title_label.setText("Nothing playing")
            self.artist_label.setText(
                "Start playback in a media app, or pick one under Integrations."
            )
            self.art.setPixmap(QPixmap())
            self.art.setText("♪")
        else:
            track = snapshot.track
            self.title_label.setText(track.title or "Unknown track")
            artist = track.artist or snapshot.app_name
            album = f" · {track.album}" if track.album else ""
            self.artist_label.setText(f"{artist}{album}")
            art = self._artwork.pixmap(snapshot, 168)
            if art is not None:
                self.art.setText("")
                self.art.setPixmap(art)
            else:
                self.art.setPixmap(QPixmap())
                self.art.setText("♪")

        caps = _capabilities(snapshot)
        self.prev_button.setEnabled(caps["previous"])
        self.next_button.setEnabled(caps["next"])
        self.play_button.setEnabled(caps["play_pause"])
        playing = bool(snapshot and snapshot.status is PlaybackStatus.PLAYING)
        self.play_button.setText("⏸" if playing else "▶")
        self.prev_button.setToolTip(
            "Previous track" if caps["previous"]
            else "This player does not allow previous-track control."
        )
        self.next_button.setToolTip(
            "Next track" if caps["next"]
            else "This player does not allow next-track control."
        )
        self.play_button.setToolTip(
            "Play or pause" if caps["play_pause"]
            else "This player does not allow play/pause control."
        )

    def showEvent(self, event) -> None:  # noqa: N802
        self._manager.refresh()
        self._refresh()
        super().showEvent(event)
        if self._on_visibility is not None:
            self._on_visibility(True)

    def closeEvent(self, event) -> None:  # noqa: N802
        super().closeEvent(event)
        # Make the state visible to the attention check before reporting; a
        # closeEvent can arrive before Qt marks the widget hidden.
        self.hide()
        if self._on_visibility is not None:
            self._on_visibility(False)


class MusicWidget(QWidget):
    """An independent, optional floating player."""

    def __init__(self, manager, *, on_close=None, on_moved=None) -> None:
        super().__init__(None)
        self._manager = manager
        self._on_close = on_close
        self._on_moved = on_moved
        self._drag_from: QPoint | None = None
        self._artwork = ArtworkCache()
        self._snapshot: MediaSnapshot | None = None
        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.setFixedSize(308, 92)
        self.setStyleSheet(WIDGET_QSS)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 10, 10)
        layout.setSpacing(9)

        self.art = QLabel("♪")
        self.art.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.art.setFixedSize(58, 58)
        self.art.setStyleSheet(
            "background: rgba(255,255,255,0.05); border-radius: 9px;"
            "color: rgba(255,214,160,140); font: 20pt 'Segoe UI Symbol';"
        )
        layout.addWidget(self.art)

        text = QVBoxLayout()
        text.setSpacing(1)
        self.status = QLabel("Music")
        self.status.setObjectName("wstatus")
        self.title_label = QLabel("Nothing playing")
        self.title_label.setObjectName("wtitle")
        self.artist_label = QLabel("")
        self.artist_label.setObjectName("wartist")
        text.addWidget(self.status)
        text.addWidget(self.title_label)
        text.addWidget(self.artist_label)
        layout.addLayout(text, 1)

        buttons = QVBoxLayout()
        buttons.setSpacing(0)
        top = QHBoxLayout()
        top.setSpacing(0)
        self.prev_button = self._button("⏮", "Previous track", manager.previous)
        self.play_button = self._button("▶", "Play or pause", manager.play_pause)
        self.next_button = self._button("⏭", "Next track", manager.next)
        top.addWidget(self.prev_button)
        top.addWidget(self.play_button)
        top.addWidget(self.next_button)
        buttons.addLayout(top)
        self.close_button = QPushButton("×")
        self.close_button.setToolTip("Hide the floating player")
        self.close_button.setAccessibleName("Hide the floating player")
        self.close_button.setFixedSize(22, 18)
        self.close_button.setStyleSheet(
            "QPushButton { color: rgba(246,241,232,140); border: none;"
            " background: transparent; font: 11pt 'Segoe UI'; }"
            "QPushButton:hover { color: #ffffff; }"
        )
        self.close_button.clicked.connect(self.close)
        buttons.addWidget(self.close_button, 0, Qt.AlignmentFlag.AlignRight)
        layout.addLayout(buttons)

        manager.media_changed.connect(self._apply_snapshot)
        manager.integration_changed.connect(self._on_manager_changed)
        self._apply_snapshot(manager.snapshot)

    def _button(self, text: str, tip: str, handler) -> QPushButton:
        button = QPushButton(text)
        button.setToolTip(tip)
        button.setAccessibleName(tip)
        button.clicked.connect(lambda *_: handler())
        return button

    def _on_manager_changed(self, *_args: object) -> None:
        self._refresh()

    def _apply_snapshot(self, snapshot: object) -> None:
        self._snapshot = snapshot if isinstance(snapshot, MediaSnapshot) else None
        self._refresh()

    def _refresh(self) -> None:
        snapshot = self._snapshot
        self.status.setText(_status_line(snapshot, self._manager.detail))
        if snapshot is None:
            self.title_label.setText("Nothing playing")
            self.artist_label.setText("")
            self.art.setPixmap(QPixmap())
            self.art.setText("♪")
        else:
            track = snapshot.track
            self.title_label.setText(track.title or "Unknown track")
            self.artist_label.setText(track.artist or snapshot.app_name)
            art = self._artwork.pixmap(snapshot, 56)
            if art is not None:
                self.art.setText("")
                self.art.setPixmap(art)
            else:
                self.art.setPixmap(QPixmap())
                self.art.setText("♪")
        caps = _capabilities(snapshot)
        self.prev_button.setEnabled(caps["previous"])
        self.next_button.setEnabled(caps["next"])
        self.play_button.setEnabled(caps["play_pause"])
        playing = bool(snapshot and snapshot.status is PlaybackStatus.PLAYING)
        self.play_button.setText("⏸" if playing else "▶")

    def paintEvent(self, _event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        box = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        painter.setPen(QPen(QColor(255, 214, 160, 70), 1.0))
        painter.setBrush(QColor(22, 16, 34, 238))
        painter.drawRoundedRect(box, 14, 14)
        painter.end()

    def place_saved(self, x: int | None, y: int | None) -> None:
        screen = QApplication.primaryScreen()
        geo = screen.availableGeometry() if screen is not None else None
        if x is None or y is None:
            if geo is not None:
                self.move(
                    geo.right() - self.width() - 24,
                    geo.bottom() - self.height() - 48,
                )
            return
        if geo is not None:
            x = min(max(geo.left() + 4, x), geo.right() - self.width() - 4)
            y = min(max(geo.top() + 4, y), geo.bottom() - self.height() - 4)
        self.move(x, y)

    def showEvent(self, event) -> None:  # noqa: N802
        self._manager.refresh()
        self._refresh()
        super().showEvent(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_from = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self._drag_from is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_from)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._drag_from is not None:
            self._drag_from = None
            if self._on_moved is not None:
                self._on_moved(self.x(), self.y())
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802
        # Closing the widget hides it; it never quits DeskCompy.
        self.hide()
        event.ignore()
        if self._on_close is not None:
            self._on_close()
