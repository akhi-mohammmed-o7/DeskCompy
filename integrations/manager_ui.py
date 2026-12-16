"""The Integration Manager dialog.

One place to discover built-ins, switch them on or off, choose automatic or
manual connection, and order environments and applications.  Planned
environments are shown as unavailable text, never as toggleable features.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from .base import IntegrationState
from .environments import (
    ENVIRONMENTS,
    IMPLEMENTED_ENVIRONMENTS,
    environment_label,
)

DIALOG_QSS = """
QDialog { background: #161022; }
QLabel { color: #f6f1e8; font: 10pt 'Segoe UI'; }
QLabel#hint { color: rgba(246, 241, 232, 150); font: 9pt 'Segoe UI'; }
QLabel#section { color: #ffc79a; font: 600 9pt 'Segoe UI'; margin-top: 4px; }
QLabel#status { color: #ffe2bd; font: 9pt 'Segoe UI'; }
QComboBox, QListWidget {
    background: rgba(255, 255, 255, 0.07); color: #fff6ea;
    border: 1px solid rgba(255, 214, 160, 60); border-radius: 7px;
    padding: 4px 6px; font: 10pt 'Segoe UI';
}
QListWidget { padding: 3px; }
QCheckBox { color: #f6f1e8; font: 10pt 'Segoe UI'; padding: 3px; }
QPushButton {
    background: rgba(255, 176, 90, 40); color: #fff6ea;
    border: 1px solid rgba(255, 214, 160, 80); border-radius: 7px;
    padding: 4px 10px; font: 10pt 'Segoe UI';
}
QPushButton:hover { background: rgba(255, 176, 90, 75); }
QPushButton:disabled { color: rgba(246, 241, 232, 90);
                       background: rgba(255, 255, 255, 0.03); }
"""

DANCE_CHOICES = (
    ("auto", "Automatic (follow playback)"),
    ("on", "Always sway while Music is active"),
    ("off", "Never dance"),
)


class IntegrationManagerDialog(QDialog):
    def __init__(self, manager, settings, parent=None) -> None:
        super().__init__(parent)
        self._manager = manager
        self._settings = settings
        self._app_ids: list[str] = []
        self._env_ids: list[str] = []
        self.setWindowTitle("Integrations")
        # A modal dialog must not take the whole tray app down when it closes.
        self.setAttribute(Qt.WidgetAttribute.WA_QuitOnClose, False)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
        self.setMinimumWidth(430)
        self.setStyleSheet(DIALOG_QSS)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(7)

        title = QLabel("Integrations")
        title.setStyleSheet("font: 600 13pt 'Segoe UI'; color: #ffe2bd;")
        layout.addWidget(title)
        hint = QLabel(
            "Only local, built-in integrations. Nothing is downloaded, and no "
            "integration can run arbitrary code."
        )
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.status = QLabel("")
        self.status.setObjectName("status")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.enabled = QCheckBox("Enable Windows media sessions")
        self.enabled.setChecked(bool(settings.music_enabled))
        layout.addWidget(self.enabled)

        self.auto_detect = QCheckBox("Detect the active media session automatically")
        self.auto_detect.setChecked(bool(settings.music_auto_detect))
        self.auto_detect.setToolTip(
            "Manual selection below still works when this is off."
        )
        layout.addWidget(self.auto_detect)

        session_row = QHBoxLayout()
        self.session_box = QComboBox()
        self.session_box.setToolTip(
            "Automatic follows the system's current session. A manual choice "
            "waits for that app instead of switching to another player."
        )
        session_row.addWidget(self.session_box, 1)
        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self._refresh_sessions)
        session_row.addWidget(self.refresh_button)
        layout.addLayout(session_row)

        layout.addWidget(self._section("Behaviour"))
        form = QFormLayout()
        form.setSpacing(7)
        self.dance_box = QComboBox()
        for key, label in DANCE_CHOICES:
            self.dance_box.addItem(label, key)
        index = self.dance_box.findData(settings.music_dance)
        self.dance_box.setCurrentIndex(max(0, index))
        form.addRow("Buddy dancing", self.dance_box)

        self.env_box = QComboBox()
        self.env_box.addItem("Automatic", "")
        for key in IMPLEMENTED_ENVIRONMENTS:
            self.env_box.addItem(environment_label(key), key)
        index = self.env_box.findData(settings.environment_manual)
        self.env_box.setCurrentIndex(max(0, index))
        form.addRow("Manual environment", self.env_box)
        layout.addLayout(form)

        self.reactions = QCheckBox("Pause all environment reactions temporarily")
        self.reactions.setChecked(not bool(settings.environment_reactions))
        self.reactions.setToolTip(
            "Hides environment-driven animation only. Music controls and the "
            "player stay usable."
        )
        layout.addWidget(self.reactions)

        layout.addWidget(self._section("Environment priority"))
        self.env_list = QListWidget()
        self.env_list.setMaximumHeight(78)
        env_row = QHBoxLayout()
        env_row.addWidget(self.env_list, 1)
        env_buttons = QVBoxLayout()
        self.env_up = QPushButton("Up")
        self.env_down = QPushButton("Down")
        env_buttons.addWidget(self.env_up)
        env_buttons.addWidget(self.env_down)
        env_row.addLayout(env_buttons)
        layout.addLayout(env_row)
        self.env_up.clicked.connect(lambda: self._move(self.env_list, -1))
        self.env_down.clicked.connect(lambda: self._move(self.env_list, 1))

        layout.addWidget(self._section("Application priority"))
        self.app_list = QListWidget()
        self.app_list.setMaximumHeight(88)
        app_row = QHBoxLayout()
        app_row.addWidget(self.app_list, 1)
        app_buttons = QVBoxLayout()
        self.app_up = QPushButton("Up")
        self.app_down = QPushButton("Down")
        app_buttons.addWidget(self.app_up)
        app_buttons.addWidget(self.app_down)
        app_row.addLayout(app_buttons)
        layout.addLayout(app_row)
        self.app_up.clicked.connect(lambda: self._move(self.app_list, -1))
        self.app_down.clicked.connect(lambda: self._move(self.app_list, 1))

        planned = QLabel(self._planned_text())
        planned.setObjectName("hint")
        planned.setWordWrap(True)
        layout.addWidget(planned)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        manager.integration_changed.connect(self._on_integration_changed)
        manager.sessions_changed.connect(self._on_sessions)
        self.enabled.toggled.connect(self._sync_enabled_state)

        self._load_environment_priority(list(settings.environment_priority))
        self._rebuild_sessions(settings.music_manual_session)
        self._rebuild_apps(list(settings.app_priority))
        self._refresh_status()
        self._sync_enabled_state(self.enabled.isChecked())

    # --- small builders --------------------------------------------------

    @staticmethod
    def _section(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("section")
        return label

    @staticmethod
    def _planned_text() -> str:
        planned = [
            spec.label
            for key, spec in ENVIRONMENTS.items()
            if not spec.implemented
        ]
        return (
            "Planned and not available yet: "
            + ", ".join(planned)
            + ". They are never activated or shown as connected."
        )

    # --- state -----------------------------------------------------------

    def _refresh_status(self) -> None:
        state = self._manager.state
        label = {
            IntegrationState.DISABLED: "Disabled",
            IntegrationState.UNAVAILABLE: "Unavailable",
            IntegrationState.IDLE: "Ready",
            IntegrationState.CONNECTED: "Connected",
            IntegrationState.PLAYING: "Playing",
            IntegrationState.PAUSED: "Paused",
            IntegrationState.ERROR: "Error",
        }.get(state, state.value.title())
        self.status.setText(f"{label} · {self._manager.detail}")
        self.enabled.setEnabled(True)
        self.auto_detect.setEnabled(self.enabled.isChecked())
        self.session_box.setEnabled(self.enabled.isChecked())
        self.refresh_button.setEnabled(self.enabled.isChecked())

    def _sync_enabled_state(self, checked: bool) -> None:
        self.auto_detect.setEnabled(checked)
        self.session_box.setEnabled(checked)
        self.refresh_button.setEnabled(checked)

    def _refresh_sessions(self) -> None:
        self._manager.refresh()
        self._rebuild_sessions(self._selected_session())

    def _on_integration_changed(self, *_args: object) -> None:
        self._refresh_status()

    def _on_sessions(self, sessions: object) -> None:
        wanted = self._selected_session()
        app_priority = self._current_app_ids()
        self._rebuild_sessions(wanted)
        self._rebuild_apps(app_priority)

    def _selected_session(self) -> str:
        return str(self.session_box.currentData() or "")

    def _current_app_ids(self) -> list[str]:
        return [
            str(self.app_list.item(index).data(Qt.ItemDataRole.UserRole))
            for index in range(self.app_list.count())
        ]

    def _rebuild_sessions(self, wanted: str) -> None:
        sessions = list(self._manager.sessions)
        self.session_box.blockSignals(True)
        self.session_box.clear()
        self.session_box.addItem("Automatic (system choice)", "")
        present = set()
        for session in sessions:
            present.add(session.session_id)
            label = session.app_name
            if session.title:
                label = f"{label} · {session.title}"
            if session.is_current:
                label = f"{label} (current)"
            self.session_box.addItem(label, session.session_id)
        if wanted and wanted not in present:
            self.session_box.addItem(
                f"Selected player (not running) · {wanted[:60]}", wanted
            )
        index = self.session_box.findData(wanted)
        self.session_box.setCurrentIndex(max(0, index))
        self.session_box.blockSignals(False)

    def _load_environment_priority(self, priority: list[str]) -> None:
        self.env_list.clear()
        self._env_ids = []
        for key in priority:
            if key not in IMPLEMENTED_ENVIRONMENTS:
                continue
            item = QListWidgetItem(environment_label(key))
            item.setData(Qt.ItemDataRole.UserRole, key)
            self.env_list.addItem(item)
            self._env_ids.append(key)
        # If an older setting somehow lost an implemented key, keep it visible.
        for key in IMPLEMENTED_ENVIRONMENTS:
            if key not in self._env_ids:
                item = QListWidgetItem(environment_label(key))
                item.setData(Qt.ItemDataRole.UserRole, key)
                self.env_list.addItem(item)
                self._env_ids.append(key)

    def _rebuild_apps(self, priority: list[str]) -> None:
        self.app_list.clear()
        self._app_ids = []
        labels: dict[str, str] = {}
        for session in self._manager.sessions:
            labels[session.session_id] = session.app_name
        for app_id in priority:
            if app_id in self._app_ids:
                continue
            label = labels.get(app_id, "Not running")
            item = QListWidgetItem(f"{label} · {app_id[:60]}")
            item.setData(Qt.ItemDataRole.UserRole, app_id)
            self.app_list.addItem(item)
            self._app_ids.append(app_id)
        for session in self._manager.sessions:
            if session.session_id in self._app_ids:
                continue
            item = QListWidgetItem(
                f"{session.app_name} · {session.session_id[:60]}"
            )
            item.setData(Qt.ItemDataRole.UserRole, session.session_id)
            self.app_list.addItem(item)
            self._app_ids.append(session.session_id)

    @staticmethod
    def _move(widget: QListWidget, delta: int) -> None:
        row = widget.currentRow()
        target = row + delta
        if row < 0 or target < 0 or target >= widget.count():
            return
        item = widget.takeItem(row)
        widget.insertItem(target, item)
        widget.setCurrentRow(target)

    # --- result ----------------------------------------------------------

    def values(self) -> dict:
        env_priority = [
            str(self.env_list.item(i).data(Qt.ItemDataRole.UserRole))
            for i in range(self.env_list.count())
        ]
        app_priority = self._current_app_ids()
        return {
            "music_enabled": self.enabled.isChecked(),
            "music_auto_detect": self.auto_detect.isChecked(),
            "music_dance": str(self.dance_box.currentData()),
            "music_manual_session": str(self.session_box.currentData() or ""),
            "environment_manual": str(self.env_box.currentData() or ""),
            "environment_priority": env_priority,
            "app_priority": app_priority,
            "environment_reactions": not self.reactions.isChecked(),
        }
