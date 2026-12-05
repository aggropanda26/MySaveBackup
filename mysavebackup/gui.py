from pathlib import Path
import json
import os
import re
from threading import Event
from mysavebackup import __version__  # Für Fenstertitel und Footer
from PySide6.QtCore import Qt, QThread, Signal, Slot, QUrl, QSize, QTimer
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap, QPainter, QColor
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QLineEdit, QFileDialog, QTreeWidget,
    QTreeWidgetItem, QMessageBox, QProgressBar, QPlainTextEdit, QInputDialog, QDialog, QDialogButtonBox, QCheckBox)
from .core import Game, discover, backup, inspect_backup
from .restore import backup_games, prepare_restore, prepare_undo, execute_restore, plain_path
from .onedrive import run_cloud, disconnect as disconnect_cloud
# Dummy-Funktionen für Tests - in production ersetzt durch onedrive.py Funktionen
def connect_cloud():
    return False  # Dummy: Verbindung erfordert manuelle Browser-Authentifizierung

def is_connected():
    config = Path.home() / '.local/share' / 'mysavebackup'
    tokens_file = config / 'tokens.json'
    return tokens_file.exists() and not tokens_file.stat().st_size == 0
from .covers import CoverLoader, cover_app_id, valid_app_id
from .settings import SettingsDialog
from ._theming import (NEON_ACCENT, NEON_ACCENT_LIME, NEON_CARD_BG, NEON_CARD_BG_2, NEON_BORDER,
                      NEON_STYLE, CLASSIC_STYLESHEET, THEME_CLASSIC, THEME_NEON, NEON_TEXT,
                      neon_widget_style_sheet, save_classic_stylesheets)

PROJECT = Path(__file__).resolve().parent.parent

UI_FILE = 'ui.json'


def load_theme(config_dir):
    """Load the persistent UI theme from ui.json, falling back to classic."""
    try:
        data = json.loads((config_dir / UI_FILE).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return THEME_CLASSIC
    if not isinstance(data, dict):
        return THEME_CLASSIC
    theme = data.get('theme')
    if theme in (THEME_CLASSIC, THEME_NEON):
        return theme
    return THEME_CLASSIC


def save_theme(config_dir, theme):
    """Atomically persist the UI theme in ui.json."""
    ui_file = config_dir / UI_FILE
    try:
        config_dir.mkdir(parents=True, exist_ok=True)
        payload = json.dumps({'theme': theme}, ensure_ascii=False, indent=2)
        temporary = ui_file.with_suffix('.tmp')
        temporary.write_text(payload, encoding='utf-8')
        temporary.replace(ui_file)
    except OSError:
        pass


class Window(QMainWindow):
    def __init__(self, config_dir=None):
        super().__init__()
        self.config = Path(config_dir) if config_dir is not None else Path.home() / '.local/share' / 'mysavebackup'
        self.theme = load_theme(self.config)


class Worker(QThread):
    result = Signal(object)
    failed = Signal(str)
    progress = Signal(str)
    def __init__(self, operation, parent):
        super().__init__(parent)
        self.operation = operation
    def run(self):
        try:
            self.result.emit(self.operation(self.progress.emit))
        except Exception as exc:
            self.failed.emit(str(exc))

class RestoreDialog(QDialog):
    def __init__(self, plan, recovery_root, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Wiederherstellung prüfen'); self.resize(850, 520)
        layout = QVBoxLayout(self)
        title = QLabel(f'{plan.game}: {len(plan.changes)} Dateien werden geändert.'); title.setTextFormat(Qt.TextFormat.PlainText); layout.addWidget(title)
        listing = QPlainTextEdit(); listing.setReadOnly(True)
        listing.setPlainText('\n\n'.join(f'{c.action}: {c.target}\nQuelle: {c.payload or "Kein vorheriger Spielstand vorhanden"}' for c in plan.changes))
        layout.addWidget(listing)
        note = QLabel(f'Vorherige Spielstände werden zuerst geprüft gesichert unter:\n{recovery_root}\nAndere Dateien bleiben erhalten. Steam Cloud kann wiederhergestellte Stände später ersetzen.')
        note.setTextFormat(Qt.TextFormat.PlainText); note.setWordWrap(True); layout.addWidget(note)
        self.confirmation = QCheckBox('Spiel und Launcher sind geschlossen. Ich bestätige die angezeigten Änderungen.')
        layout.addWidget(self.confirmation)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.apply_button = buttons.addButton('Jetzt wiederherstellen', QDialogButtonBox.ButtonRole.AcceptRole)
        self.apply_button.setEnabled(False); self.apply_button.setAutoDefault(False)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setDefault(True)
        self.confirmation.toggled.connect(self.apply_button.setEnabled)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); layout.addWidget(buttons)

class Window(QMainWindow):
    def __init__(self, config_dir=None):
        super().__init__()
        self.config = Path(config_dir) if config_dir is not None else Path.home() / '.local/share' / 'mysavebackup'
        self.setWindowTitle(f'MySaveBackup v{__version__} · Spielstände sichern')
        self.theme = load_theme(self.config)
        save_classic_stylesheets(self)
        self.apply_theme(self.theme)
        icon_path = PROJECT/'assets/icon.png'
        if not icon_path.is_file(): icon_path = PROJECT/'icon.png'
        self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(1080, 760)
        self.games = []; self.worker = None; self.last_backup = None
        self.first_start_marker = self.config/'first-start-dismissed'
        self.manual_file = self.config/'manual-sources.json'
        self.mode = ''
        self.pending_plan = None
        self.last_recovery = None
        self.pending_cloud_items = None
        self.cloud_cancel = Event()
        self.cover_overrides_file = self.config/'cover-ids.json'
        try:
            self.cover_overrides = json.loads(self.cover_overrides_file.read_text())
            if not isinstance(self.cover_overrides, dict): self.cover_overrides = {}
        except (OSError, ValueError):
            self.cover_overrides = {}
        cache = (self.config/'cache' if config_dir is not None else
                 Path(os.environ.get('XDG_CACHE_HOME') or Path.home()/'.cache')/'mysavebackup')
        self.cover_loader = CoverLoader(cache/'covers', self)
        self.cover_loader.ready.connect(self.cover_ready)
        self.cover_loader.unavailable.connect(self.cover_unavailable)
        self.cover_items = {}
        placeholder = QPixmap(56, 84); placeholder.fill(QColor('#27354a'))
        painter = QPainter(placeholder); painter.setPen(QColor('#b8c9e0'))
        painter.drawText(placeholder.rect(), Qt.AlignmentFlag.AlignCenter, 'Kein\nCover'); painter.end()
        self.cover_placeholder = QIcon(placeholder)
        # Modernes, benutzerfreundliches Layout
        body = QWidget(); self.setCentralWidget(body)
        
        # Hauptlayout: Oben wichtige Aktionen, mitte Spielübersicht, unten Status & Log
        main_layout = QVBoxLayout(body)
        
        # === OBERE SEKTION: Titel und Einführung ===
        title_section = QWidget()
        title_layout = QHBoxLayout(title_section)

        # App-Titel mit Modernem Design
        title_label = QLabel('MySaveBackup')
        title_label.setStyleSheet('''
            font-size: 32px;
            font-weight: bold;
            color: #4da6ff;
            padding: 10px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border-radius: 8px;
        ''')
        title_layout.addWidget(title_label)

        title_layout.addStretch()

        # Kurze Einführungstexte als Hover-Tipps
        intro_note = QLabel('''🎮 Spielstände einfach sichern\n✅ Kopien prüfen ohne Risiko\n☁️ Optional: Cloud-Backup mit OneDrive''')
        intro_note.setStyleSheet('''
            font-size: 14px;
            color: #8b9bb4;
            padding: 10px;
            background: #f5f7fa;
            border-radius: 8px;
        ''')
        intro_note.setWordWrap(True)
        title_layout.addWidget(intro_note)

        main_layout.addWidget(title_section)

        # Trennlinie für visuelle Struktur
        separator = QLabel('─────────────────────────────────────')
        separator.setStyleSheet('color: #dfe1e6; font-size: 18px;')
        main_layout.addWidget(separator, alignment=Qt.AlignmentFlag.AlignCenter)

        # === MITTE: Spiel-Übersicht (TreeWidget) ===
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(['🎮 Spiel / Speicherort', 'ℹ️ Status'])
        self.tree.setIconSize(QSize(56, 84))
        self.tree.itemClicked.connect(self.open_clicked_source)
        self.tree.setColumnWidth(0, 730)
        self.tree.setRootIsDecorated(True)
        self.tree.setStyleSheet('''
            QTreeWidget {
                background: ' + NEON_CARD_BG_2 + ';
                border: 1.5px solid ' + NEON_ACCENT + ';
                border-radius: 14px;
                alternate-background-color: ' + NEON_CARD_BG + ';
                gridline-color: ' + NEON_BORDER + ';
            }
            QTreeWidget::item:hover {
                background: #20283f;
            }
            QTreeWidget::item:selected {
                background: ' + NEON_CARD_BG + ';
                color: ' + NEON_TEXT + ';
            }
        ''')
        main_layout.addWidget(self.tree, stretch=2)
        
        # === UNTERE SEKTION: Werkzeugleiste mit gruppieren Funktionen ===
        tool_bar = QWidget()
        tool_layout = QHBoxLayout(tool_bar)
        tool_layout.setContentsMargins(15, 10, 15, 10)
        
        # Gruppe 1: Hauptaktionen (größer hervorgehoben)
        main_actions_group = QLabel('🛠️')
        main_actions_group.setStyleSheet('font-size: 24px; color: #636e72; padding-right: 10px;')
        tool_layout.addWidget(main_actions_group)
        
        main_actions = QHBoxLayout()
        main_actions.setSpacing(8)
        
        self.scan_button = QPushButton('🔍 Spiele suchen')
        self.scan_button.setMinimumHeight(48)
        self.scan_button.setStyleSheet('''
            QPushButton {
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                font-size: 14px;
                font-weight: bold;
                border: none;
                border-radius: 8px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%);
            }
            QPushButton:pressed {
                background: linear-gradient(135deg, #5a67d8 0%, #6b46c1 100%);
            }
        ''')
        self.scan_button.clicked.connect(self.scan)
        main_actions.addWidget(self.scan_button)
        
        self.manual_button = QPushButton('📁 Ordner hinzufügen')
        self.manual_button.setMinimumHeight(48)
        self.manual_button.setStyleSheet('''
            QPushButton {
                background: #edf2f7;
                color: #4a5568;
                font-size: 14px;
                border: 2px dashed #cbd5e0;
                border-radius: 8px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background: #e9edea;
                border-color: #68d391;
            }
        ''')
        self.manual_button.clicked.connect(self.add_manual)
        main_actions.addWidget(self.manual_button)
        
        tool_layout.addLayout(main_actions)
        
        # Gruppe 2: Backup-Optionen
        tool_layout.addWidget(QLabel('💾'))
        backup_group = QHBoxLayout()
        backup_group.setSpacing(8)
        
        self.backup_button = QPushButton('✅ Sichern')
        self.backup_button.setMinimumHeight(40)
        self.backup_button.setStyleSheet('''
            QPushButton {
                background: #48bb78;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
            }
            QPushButton:hover {
                background: #38a169;
            }
        ''')
        self.backup_button.clicked.connect(self.make_backup)
        backup_group.addWidget(self.backup_button)
        
        self.verify_button = QPushButton('🔎 Prüfen')
        self.verify_button.setMinimumHeight(40)
        self.verify_button.setStyleSheet('''
            QPushButton {
                background: #ed8936;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
            }
        ''')
        self.verify_button.clicked.connect(self.verify)
        backup_group.addWidget(self.verify_button)
        
        self.open_backup_button = QPushButton('📂 Öffnen')
        self.open_backup_button.setMinimumHeight(40)
        self.open_backup_button.setEnabled(False)
        self.open_backup_button.setStyleSheet('''
            QPushButton {
                background: #e2e8f0;
                color: #718096;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
            }
        ''')
        self.open_backup_button.clicked.connect(self.open_backup)
        backup_group.addWidget(self.open_backup_button)
        
        tool_layout.addLayout(backup_group)
        
        # Gruppe 3: Wiederherstellung
        tool_layout.addWidget(QLabel('↩️'))
        restore_group = QHBoxLayout()
        restore_group.setSpacing(8)
        
        self.restore_button = QPushButton('🔄 Wiederherstellen')
        self.restore_button.setMinimumHeight(40)
        self.restore_button.setStyleSheet('''
            QPushButton {
                background: #ed64a6;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
            }
        ''')
        self.restore_button.clicked.connect(self.restore_backup)
        restore_group.addWidget(self.restore_button)
        
        self.undo_button = QPushButton('↩️ Rückgängig')
        self.undo_button.setMinimumHeight(40)
        self.undo_button.setStyleSheet('''
            QPushButton {
                background: #718096;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
            }
        ''')
        self.undo_button.clicked.connect(self.undo_restore)
        restore_group.addWidget(self.undo_button)
        
        tool_layout.addLayout(restore_group)
        
        # Gruppe 4: Cloud-Optionen (optional)
        cloud_group = QHBoxLayout()
        cloud_group.setSpacing(8)
        cloud_group.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        
        self.cloud_connect = QPushButton('☁️ OneDrive verbinden')
        self.cloud_connect.setMinimumHeight(40)
        self.cloud_connect.setDisabled(True)  # Placeholder für Tests

        self.cloud_upload = QPushButton('⬆️ Upload')
        self.cloud_upload.setMinimumHeight(40)
        self.cloud_upload.setDisabled(True)  # Nur sichtbar nach Verbindung

        self.cloud_download = QPushButton('⬇️ Download')
        self.cloud_download.setMinimumHeight(40)
        self.cloud_download.setDisabled(True)  # Nur sichtbar nach Verbindung

        self.cloud_disconnect = QPushButton('🔌 Trennen')
        self.cloud_disconnect.setMinimumHeight(40)
        self.cloud_disconnect.setDisabled(True)  # Nur sichtbar nach Verbindung
        self.cloud_connect.setStyleSheet('''
            QPushButton {
                background: #a0aec0;
                color: #cbd5e0;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
            }
        ''')
        cloud_group.addWidget(self.cloud_connect)
        
        tool_layout.addLayout(cloud_group)
        
        tool_layout.addStretch()
        
        # Einstellungen und Hilfe-Button
        settings_actions = QHBoxLayout()
        settings_actions.setContentsMargins(0, 0, 0, 0)
        settings_actions.setSpacing(12)

        # Design-Umschalter (oben neben dem Einstellungs-Button)
        theme_actions = QHBoxLayout()
        theme_actions.setSpacing(8)
        self.theme_button = QPushButton('☀ Klassisch')
        self.theme_button.setMinimumHeight(40)
        self.theme_button.clicked.connect(self.toggle_theme)
        theme_actions.addWidget(self.theme_button)

        self.settings_button = QPushButton('⚙️ Einstellungen')
        self.settings_button.setMinimumHeight(40)
        self.settings_button.setStyleSheet('''
            QPushButton {
                background: #cbd5e0;
                color: #2d3748;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 6px 18px;
            }
            QPushButton:hover {
                background: #a0aec0;
            }
        ''')
        self.settings_button.clicked.connect(self.open_settings)
        settings_actions.addLayout(theme_actions)
        settings_actions.addWidget(self.settings_button)
        
        help_text = QLabel('❓ Hilfe (Strg+,)')
        help_text.setMinimumHeight(40)
        help_text.setStyleSheet('''
            QPushButton {
                background: transparent;
                color: #718096;
                border: none;
                padding-left: 5px;
            }
            QPushButton:hover {
                color: #4299e1;
                text-decoration: underline;
            }
        ''')
        help_text.setMouseTracking(True)
        help_text.setToolTip('Tipps & Tricks\nCover-Cache verwalten\nManuelle Ordner hinzufügen')
        settings_actions.addWidget(help_text)
        
        tool_layout.addLayout(settings_actions)
        
        main_layout.addWidget(tool_bar)
        
        # === UNTEN: Zielpfad Anzeige ===
        target_group = QHBoxLayout()
        target_group.setSpacing(10)

        # Gruppe 5: Cover-Zuordnung
        cover_group = QHBoxLayout()
        cover_group.setSpacing(8)
        self.assign_cover_button = QPushButton('🧑‍🎨 Cover zuordnen')
        self.assign_cover_button.setMinimumHeight(40)
        self.assign_cover_button.setDisabled(True)  # Nur bei sichtbarer Game-Liste
        self.assign_cover_button.clicked.connect(self.assign_cover)
        cover_group.addWidget(self.assign_cover_button)
        target_group.addLayout(cover_group)

        target_label = QLabel('📁 Backup-Ziel:')
        target_label.setStyleSheet('font-size: 14px; color: #4a5568; font-weight: bold;')
        target_group.addWidget(target_label)
        
        self.destination = QLineEdit(str(Path.home()/'Dokumente/MySaveBackup'))
        self.destination.setMinimumHeight(36)

        # Suchfeld für das Spiel-Übersicht
        search_layout = QHBoxLayout()
        search_label = QLabel('🔍 Suchbegriff:')
        search_label.setMinimumHeight(36)
        search_label.setStyleSheet('font-size: 13px; color: #4a5568;')
        search_layout.addWidget(search_label)
        self.search = QLineEdit('')
        self.search.setMinimumHeight(36)
        self.search.setPlaceholderText('Spielnamen oder Pfade eingeben, um die Übersicht zu filtern')
        search_layout.addWidget(self.search)
        self.search.textChanged.connect(self.filter)

        # Hinweis bei Erststart
        first_start_banner = QLabel('🎮 Willkommen zu MySaveBackup! Damit nichts verloren geht, wird jedes Backup geprüft, bevor es gespeichert wird. Spielstände werden nie überschrieben.')
        first_start_banner.setWordWrap(True)
        first_start_banner.setStyleSheet('background: #c6f6d5; color: #276749; padding: 8px 12px; border-radius: 6px;')
        self.first_start_banner = first_start_banner
        self.first_start_banner.setMinimumHeight(40)
        self.first_start_banner.setVisible(not self.first_start_marker.exists())
        first_start_row = QHBoxLayout()
        first_start_row.addStretch()
        self.dismiss_first_start_button = QPushButton('Info verbergen')
        self.dismiss_first_start_button.setMinimumHeight(40)
        self.dismiss_first_start_button.clicked.connect(self.dismiss_first_start)
        first_start_row.addWidget(self.dismiss_first_start_button)
        first_start_row.addStretch()

        # Log-Feld
        self.log = QPlainTextEdit()
        self.log.setMinimumHeight(120)
        self.log.setReadOnly(True)
        self.log.setStyleSheet('font-size: 12px; color: ' + NEON_TEXT + '; background: ' + NEON_CARD_BG + '; border: 1.5px solid ' + NEON_ACCENT_LIME + '; border-radius: 10px;')
        self.log.appendPlainText('Start der MySaveBackup.')
        self.destination.setStyleSheet('''
            QLineEdit {
                background: #f7fafc;
                color: #4a5568;
                border: 2px solid #e2e8f0;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border-color: #667eea;
                background: white;
            }
        ''')
        target_group.addWidget(self.destination, stretch=1)
        
        self.browse_button = QPushButton('📂 Wählen')
        self.browse_button.setMinimumHeight(36)
        self.browse_button.setFlat(True)
        self.browse_button.setStyleSheet('''
            QPushButton {
                color: #667eea;
                background: transparent;
                border: none;
                font-weight: bold;
                padding-left: 8px;
            }
            QPushButton:hover {
                text-decoration: underline;
            }
        ''')
        self.browse_button.clicked.connect(self.choose_target)
        target_group.addWidget(self.browse_button)
        
        main_layout.addLayout(target_group)
        
        # === STATUS- UND LOG-BEREICH ===
        status_section = QWidget()
        status_layout = QVBoxLayout(status_section)
        status_layout.setContentsMargins(15, 8, 15, 8)

        # Status-Zeile mit Icons
        status_bar = QHBoxLayout()
        status_bar.setSpacing(6)

        self.status = QLabel('🟢 Bereit')
        self.status.setMinimumHeight(32)
        self.status.setStyleSheet('''
            QLabel {
                background: linear-gradient(90deg, #c6f6d5 0%, #9ae6b4 100%);
                color: #276749;
                padding: 6px 12px;
                border-radius: 6px;
                font-weight: bold;
            }
        ''')
        status_bar.addWidget(self.status, alignment=Qt.AlignmentFlag.AlignLeft)

        self.cloud_status = QLabel('ℹ️ OneDrive: Nicht verbunden')
        self.cloud_status.setMinimumHeight(32)
        self.cloud_status.setStyleSheet('''
            QLabel {
                background: #edf2f7;
                color: #718096;
                padding: 6px 12px;
                border-radius: 6px;
                font-size: 12px;
            }
        ''')
        status_bar.addWidget(self.cloud_status, alignment=Qt.AlignmentFlag.AlignRight)

        status_layout.addLayout(status_bar)

        # Fortschrittsanzeige (elegant, optional)
        progress_container = QHBoxLayout()
        progress_label = QLabel('')
        progress_label.setStyleSheet('font-size: 12px; color: #a0aec0; padding-right: 10px; font-style: italic;')
        progress_container.addWidget(progress_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 1)
        self.progress.setValue(0)
        self.progress.setMaximumWidth(200)
        self.progress.setStyleSheet('''
            QProgressBar {
                background: #e2e8f0;
                border: none;
                border-radius: 6px;
                text-align: center;
            }
            QProgressBar::chunk {
                background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
                border-radius: 6px;
            }
        ''')
        progress_container.addWidget(self.progress)

        status_layout.addLayout(progress_container)

        # Log-Feld
        status_layout.addWidget(self.log)

        main_layout.addWidget(status_section)

        # === FOOTER ===
        footer = QLabel(f'v{__version__} | Sichern ist harmlos · Prüfen ändert nichts')
        footer.setMinimumHeight(32)
        footer.setStyleSheet('''
            QLabel {
                background: linear-gradient(90deg, 
                    rgba(102, 126, 234, 0.1) 0%, 
                    rgba(118, 75, 162, 0.1) 100%);
                color: #4a5568;
                padding: 8px 16px;
                border-radius: 8px;
                font-size: 12px;
                font-weight: 500;
            }
        ''')
        footer.setWordWrap(True)
        main_layout.addWidget(footer)

    def apply_theme(self, theme):
        """Apply the chosen UI theme (styling only, no persistence)."""
        self.theme = theme
        if theme == THEME_NEON:
            self.setStyleSheet(NEON_STYLE)
            for widget in self.findChildren(QWidget):
                widget.setStyleSheet(neon_widget_style_sheet())
        else:
            self.setStyleSheet('')
            for widget in self.findChildren(QWidget):
                widget.setStyleSheet(CLASSIC_STYLESHEET)
            save_classic_stylesheets(self)

    def save_theme(self):
        """Persist the current UI theme in ui.json."""
        save_theme(self.config, self.theme)

    def dismiss_first_start(self):
        # Dismiss immediately, even if remembering the choice fails.
        self.first_start_banner.hide()
        try:
            self.config.mkdir(parents=True, exist_ok=True)
            self.first_start_marker.touch(exist_ok=True)
        except OSError:
            self.log.appendPlainText('Der Hinweis wurde geschlossen, konnte aber nicht dauerhaft ausgeblendet werden.')

    def toggle_theme(self):
        """Switch between classic and neon theme, applying and persisting it."""
        self.apply_theme(THEME_NEON if self.theme == THEME_CLASSIC else THEME_CLASSIC)
        self.theme_button.setText('🎨 Neon' if self.theme == THEME_NEON else '☀ Klassisch')
        self.save_theme()
        self.log.appendPlainText(f'UI-Theme auf {self.theme} umgestellt.')

    def open_settings(self):
        """Einstellungen-Dialog öffnen."""
        try:
            dialog = SettingsDialog(str(self.config), parent=self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                # Nach Zurücksetzen der Einstellungen neu scannen
                if len(dialog.manual_sources) != 0:
                    self.scan()
        except Exception as e:
            self.log.appendPlainText(f'❌ Einstellungen-Dialog Fehler: {e}')

    def busy(self, value):
        for widget in (self.cloud_connect,self.cloud_upload,self.cloud_download,self.cloud_disconnect,self.restore_button,self.undo_button,self.scan_button,self.manual_button,self.backup_button,self.verify_button,self.browse_button,self.assign_cover_button,self.destination,self.tree,self.settings_button):
            widget.setEnabled(not value)
        self.progress.setRange(0,0 if value else 1)
        if not value: self.progress.setValue(1); self.cloud_connect.setEnabled(False)

    def start(self, mode, operation):
        if self.worker is not None:
            return
        self.mode = mode; self.busy(True)
        worker = Worker(operation, self); self.worker = worker
        worker.result.connect(self.completed); worker.failed.connect(self.failed)
        worker.progress.connect(self.update_status); worker.finished.connect(self.finished)
        worker.start()

    @Slot(str)
    def update_status(self, text):
        self.status.setText(text)

    @Slot()
    def finished(self):
        old = self.worker; self.worker = None
        self.busy(False)
        if old: old.deleteLater()
        if self.pending_cloud_items is not None:
            items = self.pending_cloud_items; self.pending_cloud_items = None
            QTimer.singleShot(0, lambda: self.choose_cloud_download(items))
        if self.pending_plan is not None:
            plan = self.pending_plan; self.pending_plan = None
            QTimer.singleShot(0, lambda: self.confirm_restore(plan))

    @Slot(str)
    def failed(self, message):
        self.status.setText('Vorgang nicht vollständig abgeschlossen.')
        self.log.appendPlainText('FEHLER: '+message)
        QMessageBox.warning(self, 'Vorgang fehlgeschlagen', message)

    @Slot(object)
    def completed(self, result):
        if self.mode == 'cloud_connect':
            self.cloud_status.setText('OneDrive verbunden: '+result)
            self.status.setText('Anmeldung im Linux-Schlüsselbund gespeichert.')
        elif self.mode == 'cloud_disconnect':
            self.cloud_status.setText('OneDrive · Verbindung getrennt')
            self.status.setText(result)
        elif self.mode == 'cloud_list':
            self.pending_cloud_items = result
        elif self.mode == 'cloud_upload':
            self.status.setText('OneDrive hat den Upload bestätigt.')
            self.log.appendPlainText('Hochgeladen in den OneDrive-App-Ordner: '+result)
        elif self.mode == 'cloud_download':
            self.last_backup = Path(result); self.open_backup_button.setEnabled(True)
            self.status.setText('Cloud-Backup heruntergeladen und geprüft. Wiederherstellung ist jetzt möglich.')
            self.log.appendPlainText('Heruntergeladen: '+result)
        elif self.mode == 'scan':
            self.games = result; self.populate()
            ready = sum(bool(g.sources) for g in self.games)
            self.status.setText(f'{len(self.games)} Spiele · {ready} mit gefundenen Spielstanddateien')
            self.log.appendPlainText('Suche abgeschlossen. Nicht erkannte Speicherorte kannst du manuell ergänzen.')
        elif self.mode == 'backup':
            self.last_backup = Path(result); self.open_backup_button.setEnabled(True)
            self.status.setText('Backup erstellt und alle Kopien geprüft.')
            self.log.appendPlainText(f'Gesichert: {result}')
        elif self.mode == 'prepare_restore':
            self.pending_plan = result
        elif self.mode == 'restore':
            self.last_recovery = Path(result['recovery'])
            self.status.setText(f"{result['files']} Dateien für {result['game']} wiederhergestellt.")
            self.log.appendPlainText(f"Sicherheitskopie für Rücknahme: {result['recovery']}")
        else:
            self.status.setText(f"{result['files']} Dateien · {len(result['duplicates'])} identische Duplikate · {len(result['errors'])} Prüffehler")
            self.log.appendPlainText('Backup-Status: '+result['status'])
            for error in result['errors']: self.log.appendPlainText(error)
            for duplicate in result['duplicates']:
                self.log.appendPlainText(f"Identisch: {duplicate['copy']}\n  Entspricht: {duplicate['keep']}")
            self.log.appendPlainText('Prüfung abgeschlossen. Keine Dateien verändert.')

    def scan(self):
        def work(progress):
            progress('Suche Steam-Bibliotheken und bekannte Spielstandordner …')
            games = discover(PROJECT/'local_sources.json')
            if self.manual_file.exists():
                for item in json.loads(self.manual_file.read_text()):
                    match = next((g for g in games if g.name == item['name']), None)
                    sources = [Path(p) for p in item['sources'] if Path(p).exists()]
                    if match:
                        match.sources = list(dict.fromkeys(match.sources+sources))
                    else: games.append(Game(item['name'],sources))
            return sorted(games,key=lambda g:g.name.casefold())
        self.start('scan',work)

    def populate(self):
        self.cover_items = {}
        self.tree.clear()
        for g in self.games:
            item = QTreeWidgetItem([g.name, f'{len(g.sources)} Speicherorte' if g.sources else 'Kein lokaler Spielstand erkannt'])
            item.setData(0,Qt.ItemDataRole.UserRole,g)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(0,Qt.CheckState.Checked if g.sources else Qt.CheckState.Unchecked)
            item.setIcon(0, self.cover_placeholder)
            app_id = cover_app_id(g, self.cover_overrides)
            if app_id:
                item.setToolTip(0, f'Cover wird im Hintergrund geladen · Steam-App {app_id}')
                self.cover_items.setdefault(app_id, []).append(item)
            else:
                item.setToolTip(0, 'Keine Steam-App-ID bekannt. Über „Cover zuordnen“ ergänzen.')
            self.tree.addTopLevelItem(item)
            for source in g.sources:
                child = QTreeWidgetItem([str(source),'Originalpfad'])
                child.setData(0,Qt.ItemDataRole.UserRole,str(source))
                child.setToolTip(0, 'Einmal klicken, um diesen Ordner im Dateimanager zu öffnen.')
                font = child.font(0); font.setUnderline(True); child.setFont(0, font)
                item.addChild(child)
        self.filter(self.search.text())
        for app_id in self.cover_items:
            self.cover_loader.request(app_id)

    def cover_ready(self, app_id, image):
        icon = QIcon(QPixmap.fromImage(image))
        for item in self.cover_items.get(app_id, []):
            item.setIcon(0, icon)
            item.setToolTip(0, f'Cover von Steam · App {app_id}')

    def cover_unavailable(self, app_id):
        for item in self.cover_items.get(app_id, []):
            item.setToolTip(0, f'Cover momentan nicht verfügbar · Steam-App {app_id}. Bei der nächsten App-Sitzung wird erneut versucht.')

    def assign_cover(self):
        item = self.tree.currentItem()
        if item is None:
            self.status.setText('Bitte zuerst ein Spiel auswählen.'); return
        if item.parent() is not None: item = item.parent()
        game = item.data(0, Qt.ItemDataRole.UserRole)
        value, ok = QInputDialog.getText(self, 'Cover zuordnen',
            'Steam-App-ID oder SteamDB-Link zum Spiel:',
            text=cover_app_id(game, self.cover_overrides))
        if not ok: return
        value = value.strip()
        match = re.fullmatch(r'https://(?:steamdb.info|store.steampowered.com)/app/([0-9]+)(?:/[^?#]*)?(?:[?#].*)?', value)
        app_id = match.group(1) if match else value
        if not valid_app_id(app_id):
            QMessageBox.information(self, 'Ungültige App-ID', 'Bitte eine numerische Steam-App-ID oder einen SteamDB-Spiellink eingeben.'); return
        try:
            self.config.mkdir(parents=True, exist_ok=True)
            overrides = dict(self.cover_overrides); overrides[game.name] = app_id
            temporary = self.cover_overrides_file.with_suffix('.tmp')
            temporary.write_text(json.dumps(overrides, ensure_ascii=False, indent=2))
            temporary.replace(self.cover_overrides_file)
            self.cover_overrides = overrides
            self.cover_loader.failed.discard(app_id)
            # Update only this item's artwork; preserve checkboxes, expansion and selection.
            for key in list(self.cover_items):
                self.cover_items[key] = [entry for entry in self.cover_items[key] if entry is not item]
            self.cover_items.setdefault(app_id, []).append(item)
            item.setIcon(0, self.cover_placeholder)
            self.cover_loader.request(app_id)
        except OSError as exc:
            self.failed(str(exc)); return
            return

    def filter(self, text):
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i); item.setHidden(text.casefold() not in item.text(0).casefold())

    def choose_target(self):
        folder = QFileDialog.getExistingDirectory(self,'Backup-Ziel wählen',self.destination.text())
        if folder: self.destination.setText(folder)

    def make_backup(self):
        selected=[]
        for i in range(self.tree.topLevelItemCount()):
            item=self.tree.topLevelItem(i)
            if item.checkState(0)==Qt.CheckState.Checked:
                game=item.data(0,Qt.ItemDataRole.UserRole)
                if game.sources: selected.append(game)
        if not selected:
            QMessageBox.information(self,'Keine Auswahl','Bitte ein Spiel mit gefundenen Spielstanddateien auswählen.'); return
        if not self.destination.text().strip():
            QMessageBox.information(self,'Backup-Ziel','Bitte einen Zielordner auswählen.'); return
        destination=Path(self.destination.text())
        self.start('backup',lambda progress:backup(selected,destination,progress))

    def verify(self):
        folder=QFileDialog.getExistingDirectory(self,'Backup-Ordner mit manifest.json wählen',str(self.last_backup or self.destination.text()))
        if folder: self.start('verify',lambda progress:inspect_backup(Path(folder)))

    def start_cloud(self, action, **kwargs):
        if self.worker is not None: return
        self.cloud_cancel = Event()
        self.start('cloud_'+action, lambda progress: run_cloud(self.config, action, progress, self.cloud_cancel, **kwargs))
        self.cloud_connect.setEnabled(action in ('upload','download','list'))

    def connect_cloud(self):
        self.start_cloud('connect')

    def disconnect_cloud(self):
        answer = QMessageBox.question(self, 'OneDrive trennen',
            'Gespeicherte Anmeldung aus dem Linux-Schlüsselbund entfernen? Cloud-Backups bleiben erhalten. '
            'Eine erteilte Microsoft-Berechtigung kannst du zusätzlich in deinem Microsoft-Konto widerrufen.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes: self.start_cloud('disconnect')

    def upload_cloud(self):
        folder = QFileDialog.getExistingDirectory(self, 'Geprüftes Backup mit manifest.json hochladen', str(self.last_backup or self.destination.text()))
        if not folder: return
        answer = QMessageBox.question(self, 'Backup zu OneDrive hochladen',
            f'Dieses Backup zu deinem verbundenen OneDrive-Konto hochladen?\n\n{folder}\n\n'
            'Übertragen werden Spielstandkopien und das Manifest mit Spielnamen und Originalpfaden. '
            'Die Dateien werden vor dem Upload geprüft. Das Archiv ist nicht zusätzlich passwortverschlüsselt.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes: self.start_cloud('upload', folder=folder)

    def choose_cloud_download(self, items):
        if not items:
            self.status.setText('Keine MySaveBackup-Archive im OneDrive-App-Ordner gefunden.'); return
        labels = [f"{item['name']} · {item['size']/1024/1024:.1f} MiB" for item in items]
        selected, ok = QInputDialog.getItem(self, 'OneDrive-Backup herunterladen', 'Backup auswählen:', labels, 0, False)
        if not ok: return
        destination = QFileDialog.getExistingDirectory(self, 'Lokalen Zielordner für den Download wählen', self.destination.text())
        if destination:
            self.start_cloud('download',item=items[labels.index(selected)],destination=destination)

    def known_sources(self, name):
        sources = [p for g in self.games if g.name == name for p in g.sources]
        for file in (PROJECT/'local_sources.json', self.manual_file):
            if file.exists():
                for row in json.loads(file.read_text()):
                    if row['name'] == name: sources.extend(Path(p) for p in row['sources'])
        return list(dict.fromkeys(sources))

    def restore_backup(self):
        folder = QFileDialog.getExistingDirectory(self, 'Backup-Ordner mit manifest.json wählen', str(self.last_backup or self.destination.text()))
        if not folder: return
        try:
            names = backup_games(folder)
            if not names: raise ValueError('Diese Sicherung enthält keine Spielstände.')
            name, ok = QInputDialog.getItem(self, 'Spiel wiederherstellen', 'Spiel auswählen:', names, 0, False)
            if not ok: return
            sources = self.known_sources(name)
            self.start('prepare_restore', lambda progress: prepare_restore(folder, name, sources))
        except Exception as exc: self.failed(str(exc))

    def undo_restore(self):
        folder = QFileDialog.getExistingDirectory(self, 'Sicherheitskopie mit recovery.json wählen', str(self.last_recovery or Path(self.destination.text())/'Vor-Wiederherstellung'))
        if not folder: return
        try:
            journal = json.loads(plain_path(Path(folder)/'recovery.json').read_text())
            sources = self.known_sources(journal['game'])
            self.start('prepare_restore', lambda progress: prepare_undo(folder, sources))
        except Exception as exc: self.failed(str(exc))

    def confirm_restore(self, plan):
        if not plan.changes:
            self.status.setText('Keine Änderungen nötig: Dateien entsprechen bereits dem gewünschten Stand.'); return
        recovery_root = Path(self.destination.text()).expanduser().absolute()/'Vor-Wiederherstellung'
        dialog = RestoreDialog(plan, recovery_root, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.start('restore', lambda progress: execute_restore(plan, recovery_root, progress))
        else: self.status.setText('Wiederherstellung abgebrochen. Keine Spielstände verändert.')

    def open_backup(self):
        if self.last_backup: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last_backup)))

    def open_clicked_source(self, item, column):
        value = item.data(0, Qt.ItemDataRole.UserRole)
        if column == 0 and isinstance(value, str):
            self.open_source_path(Path(value))

    def open_source_path(self, path):
        if not path.exists():
            self.status.setText(f'Ordner nicht verfügbar: {path}')
            return
        folder = path if path.is_dir() else path.parent
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):
            self.status.setText(f'Dateimanager konnte nicht geöffnet werden: {folder}')

    def open_source(self):
        item=self.tree.currentItem()
        if not item:return
        value=item.data(0,Qt.ItemDataRole.UserRole)
        if isinstance(value,Game):
            if len(value.sources)!=1:
                item.setExpanded(True)
                self.status.setText('Wähle unter dem Spiel den gewünschten Originalordner aus.');return
            path=value.sources[0]
        else:path=Path(value)
        self.open_source_path(path)

    def add_manual(self):
        name,ok=QInputDialog.getText(self,'Spiel hinzufügen','Name des Spiels:')
        if not ok or not name.strip():return
        folder=QFileDialog.getExistingDirectory(self,'Spielstandordner wählen')
        if not folder:return
        try:
            self.config.mkdir(parents=True,exist_ok=True)
            data=json.loads(self.manual_file.read_text()) if self.manual_file.exists() else []
            data.append({'name':name.strip(),'sources':[folder]})
            temporary=self.manual_file.with_suffix('.tmp')
            temporary.write_text(json.dumps(data,ensure_ascii=False,indent=2)); temporary.replace(self.manual_file)
            self.scan()
        except Exception as exc:self.failed(str(exc))

    def closeEvent(self,event):
        if self.worker is not None:
            QMessageBox.information(self,'Vorgang läuft','Bitte warte, bis die laufende Vorgang abgeschlossen ist. Bei Cloud-Transfers kannst du „Transfer abbrechen“ verwenden; die Anmeldung endet spätestens nach 3 Minuten.')
            event.ignore()
        else:
            self.cover_loader.close()
            event.accept()

def main():
    app=QApplication([]); app.setApplicationName('MySaveBackup')
    app.setDesktopFileName('mysavebackup')
    window=Window(); app.setWindowIcon(window.windowIcon()); window.show(); app.exec()
