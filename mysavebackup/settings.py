"""Einstellungsdialog mit allen Konfigurationsoptionen."""

from pathlib import Path
import json
from mysavebackup import __version__  # Für Fenstertitel
from PySide6.QtCore import Qt, QStandardPaths
from PySide6.QtGui import QFont, QAction, QKeySequence
from PySide6.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                               QLineEdit, QPushButton, QCheckBox, QListWidget,
                               QListWidgetItem, QGroupBox, QScrollArea, QMessageBox, QDialogButtonBox, QComboBox)

from .core import discover
from ._theming import THEME_CLASSIC, THEME_NEON


class SettingsDialog(QDialog):
    """Einstellungsdialog mit allen Konfigurationsoptionen."""
    
    def __init__(self, config_dir, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f'Einstellungen (MySaveBackup v{__version__})')
        self.resize(700, 600)
        # Standard-Config unter .local/share verwenden
        self.config_dir = Path(config_dir) if config_dir else Path.home() / '.local/share' / 'mysavebackup'
        
        # Config-Dateien laden (erstellen wenn nicht vorhanden)
        self.sources_file = self.config_dir / 'manual-sources.json'
        self.cover_overrides_file = self.config_dir / 'cover-ids.json'
        
        try:
            if self.sources_file.exists():
                with open(self.sources_file) as f:
                    self.manual_sources = json.load(f)
            else:
                self.manual_sources = []
        except (json.JSONDecodeError, Exception):
            print(f"Warnung: {self.sources_file} nicht lesbar, leer initialisiert")
            self.manual_sources = []
        
        try:
            if self.cover_overrides_file.exists():
                with open(self.cover_overrides_file) as f:
                    self.cover_overrides = json.load(f)
            else:
                self.cover_overrides = {}
        except (json.JSONDecodeError, Exception):
            print(f"Warnung: {self.cover_overrides_file} nicht lesbar")
            self.cover_overrides = {}
        
        # Widget bauen
        layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        
        content_layout = QVBoxLayout(content)
        
        # Backup-Ziel Einordnung
        self.group_target = QGroupBox('Backup-Ziel')
        target_layout = QVBoxLayout(self.group_target)
        target_layout.addWidget(QLabel('Zuordneter Speicherort:'))
        self.target_input = QLineEdit(str(Path.home() / 'Dokumente/MySaveBackup'))
        self.target_input.setPlaceholderText('z.B. ~/Dokumente/MySaveBackup')
        self.browse_target_btn = QPushButton('Ordner wählen ...')
        self.browse_target_btn.clicked.connect(self._browse_target)
        target_row = QHBoxLayout()
        target_row.addWidget(QLabel(str(Path.home() / 'Dokumente/MySaveBackup')))
        target_row.addWidget(self.target_input, 1)
        target_row.addWidget(self.browse_target_btn)
        target_layout.addLayout(target_row)
        
        self.group_target.setEnabled(False)  # Nur Info-Zweck
        
        content_layout.addWidget(self.group_target)
        
        # Manuelle Ordner-Quellen
        self.group_manual = QGroupBox('Manuelle Spielstandordner')
        manual_layout = QVBoxLayout(self.group_manual)
        manual_layout.addWidget(QLabel('Kann manuell Spielpfade hinzufügen.'))
        
        self.manual_list = QListWidget()
        for entry in self.manual_sources:
            item_text = f"{entry['name']}: {', '.join(entry['sources'])}"
            item = QListWidgetItem(item_text)
            self.manual_list.addItem(item)
        
        self.manual_list.itemDoubleClicked.connect(self._edit_manual_source)
        manual_layout.addWidget(self.manual_list)
        
        btn_box = QHBoxLayout()
        btn_box.addStretch()
        add_btn = QPushButton('Neu hinzufügen ...')
        add_btn.clicked.connect(self._add_manual_source)
        edit_btn = QPushButton('Bearbeiten')
        edit_btn.clicked.connect(self._edit_manual_source)
        remove_btn = QPushButton('Entfernen')
        remove_btn.clicked.connect(self._remove_manual_source)
        
        btn_box.addWidget(add_btn)
        btn_box.addWidget(edit_btn)
        btn_box.addWidget(remove_btn)
        
        manual_layout.addLayout(btn_box)
        content_layout.addWidget(self.group_manual)
        
        # Cover-Cache
        self.group_cover = QGroupBox('Cover (Spielbilder)')
        cover_layout = QVBoxLayout(self.group_cover)
        
        cache_dir_input = QLineEdit(str(
            Path.home() / '.cache' / 'mysavebackup' / 'covers'))
        browse_cache_btn = QPushButton('Cache-Ordner wählen ...')
        browse_cache_btn.clicked.connect(lambda: self._select_folder(cache_dir_input))
        
        cover_layout.addWidget(QLabel('Cover-Cache-Ordner:'))
        cache_row = QHBoxLayout()
        cache_row.addWidget(cache_dir_input, 1)
        cache_row.addWidget(browse_cache_btn)
        cover_layout.addLayout(cache_row)
        
        reset_cover_btn = QPushButton('Cache leeren')
        reset_cover_btn.clicked.connect(self._clear_cover_cache)
        cover_layout.addWidget(reset_cover_btn)
        
        content_layout.addWidget(self.group_cover)
        
        # OneDrive-Einstellungen
        self.group_onedrive = QGroupBox('OneDrive Cloud-Backup (optional)')
        onedrive_layout = QVBoxLayout(self.group_onedrive)
        
        connect_info = QLabel(
            'Mit verbundenem OneDrive-Konto kannst du geprüfte Backups nach deinen eigenen\n'
            'Cloud-Speicher hochladen. Dies erfordert Microsoft-Abonnent: "Persönliche Konten".'
        )
        connect_info.setWordWrap(True)
        onedrive_layout.addWidget(connect_info)
        
        self.connect_onedrive_btn = QPushButton('Mit OneDrive verbinden')
        self.connect_onedrive_btn.clicked.connect(self._connect_onedrive)
        onedrive_layout.addWidget(self.connect_onedrive_btn)
        
        self.disconnect_onedrive_btn = QPushButton('Verbindung trennen')
        self.disconnect_onedrive_btn.clicked.connect(self._disconnect_onedrive)
        self.disconnect_onedrive_btn.setEnabled(False)
        onedrive_layout.addWidget(self.disconnect_onedrive_btn)
        
        content_layout.addWidget(self.group_onedrive)

        # Design-Auswahl (Klassisch / Neon)
        self.group_theme = QGroupBox('Design')
        theme_layout = QVBoxLayout(self.group_theme)
        theme_layout.addWidget(QLabel('Übersicht:'))
        self.theme_label = QLabel('☀ Klassisch')
        theme_layout.addWidget(self.theme_label)
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(['☀ Klassisch', '🎨 Neon'])
        self.theme_combo.setCurrentIndex(0 if self._current_theme() == THEME_CLASSIC else 1)
        theme_layout.addWidget(self.theme_combo)
        self.theme_combo.currentTextChanged.connect(self._apply_theme)
        theme_layout.addStretch()
        theme_row = QHBoxLayout()
        theme_row.addLayout(theme_layout)
        theme_row.addStretch()
        content_layout.addWidget(self.group_theme)

        # Info (Version dynamisch aus __version__)
        self.group_info = QGroupBox('Info')
        info_layout = QVBoxLayout(self.group_info)
        version_label = QLabel(f'Version: {__version__}')
        version_label.setWordWrap(True)
        info_layout.addWidget(version_label)
        # Versionlabel dynamisch aus __version__ (kein hart verdrahteter Text)
        self.version_label = version_label

        # Buttons
        buttons_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Close |
            QDialogButtonBox.StandardButton.Reset,
            self
        )
        buttons_box.rejected.connect(self._on_reset_clicked)
        layout.addWidget(buttons_box)
    
    def _browse_target(self):
        folder = QStandardPaths.getExistingDirectory(
            self, 'Backup-Ziel wählen', self.target_input.text())
        if folder:
            self.target_input.setText(folder)
    
    def _select_folder(self, input_widget):
        folder = QStandardPaths.getExistingDirectory(
            self, 'Cache-Ordner wählen', input_widget.text())
        if folder:
            input_widget.setText(folder)
    
    def _clear_cover_cache(self):
        from os import path as osp
        cache_dir = Path(self.cover_overrides_file.parent / 'cache' / 'covers')
        try:
            import shutil
            shutil.rmtree(cache_dir)
            QMessageBox.information(
                self, 'Cache geleert',
                f'Der Cover-Cache unter {cache_dir} wurde entfernt.\nNeue Covern werden beim nächsten Start nachgeladen.'
            )
        except Exception as e:
            QMessageBox.critical(self, 'Fehler beim Leeren', str(e))
    
    def _add_manual_source(self):
        name, ok = QInputDialog.getText(
            self, 'Spielstandordner hinzufügen',
            'Name des Spiels:'
        )
        if not ok:
            return
        
        sources_widget = QListWidget()
        while True:
            folder = QStandardPaths.getExistingDirectory(
                self, f'Spielstand-Ordner für "{name}" wählen')
            if folder is None or folder == '':
                break
            sources_widget.addItem(folder)
        
        msg = QMessageBox(self)
        msg.setInformativeText('Ordner hinzufügen:')
        msg.setInformativeText(sources_widget.toPlainText())
        msg.setWindowTitle('Quellen bestätigen')
        msg.addButton(QDialogButtonBox.StandardButton.Close)
        msg.addButton(QDialogButtonBox.StandardButton.Ok, 0)
        
        if msg.exec() != QDialogButtonBox.StandardButton.Accepted:
            return
        
        sources = [Path(s).resolve() for s in sources_widget.selectedItems()]
        
        try:
            with open(self.sources_file) as f:
                manual_sources = json.load(f)
        except (OSError, json.JSONDecodeError):
            manual_sources = []
        
        manual_sources.append({
            'name': name.strip(),
            'sources': [s for s in sources]
        })
        
        with open(self.sources_file, 'w') as f:
            json.dump(manual_sources, f, indent=2)
        
        # Liste aktualisieren
        self.manual_list.clear()
        for entry in manual_sources:
            item_text = f"{entry['name']}: {', '.join(entry['sources'])}"
            item = QListWidgetItem(item_text)
            self.manual_list.addItem(item)
    
    def _edit_manual_source(self):
        if not self.manual_list.currentItem():
            return
        
        idx = self.manual_list.row(self.manual_list.currentItem())
        sources_widget = QListWidget()
        
        # Aktuelle Quellen extrahieren
        entry = self.manual_sources[idx]
        for s in entry['sources']:
            sources_widget.addItem(s)
        
        msg = QMessageBox(self)
        msg.setInformativeText('Ordner bearbeiten:')
        msg.setWindowTitle('Quellen bestätigen')
        msg.addButton(QDialogButtonBox.StandardButton.Close)
        msg.addButton(QDialogButtonBox.StandardButton.Ok, 0)
        
        if msg.exec() != QDialogButtonBox.StandardButton.Accepted:
            return
        
        new_sources = [Path(s).resolve() for s in sources_widget.selectedItems()]
        
        # Liste aktualisieren
        entry['sources'] = [s for s in new_sources]
        
        with open(self.sources_file, 'w') as f:
            json.dump(self.manual_sources, f, indent=2)
        
        self.manual_list.setItemText(idx, 
            f"{entry['name']}: {', '.join(entry['sources'])}")
    
    def _remove_manual_source(self):
        if not self.manual_list.currentItem():
            return
        
        idx = self.manual_list.row(self.manual_list.currentItem())
        
        msg = QMessageBox.question(
            self, 'Quelle entfernen',
            f'Möchtest du wirklich "{self.manual_sources[idx]["name"]}" entfernen?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if msg == QMessageBox.StandardButton.Yes:
            # Quelle aus Datei entfernen
            self.manual_sources.pop(idx)
            
            with open(self.sources_file, 'w') as f:
                json.dump(self.manual_sources, f, indent=2)
            
            self.manual_list.takeItem(idx)
    
    def _current_theme(self):
        try:
            theme = self.config_dir / 'ui.json'
            if theme.exists():
                import json
                data = json.loads(theme.read_text())
                if isinstance(data, dict):
                    return data.get('theme')
        except Exception:
            pass
        return THEME_CLASSIC

    def _apply_theme(self, text):
        theme = THEME_NEON if text == '🎨 Neon' else THEME_CLASSIC
        from mysavebackup.gui import save_theme, Window
        save_theme(self.config_dir, theme)
        self.theme_label.setText('🎨 Neon' if theme == THEME_NEON else '☀ Klassisch')
        self.theme_combo.setCurrentText('🎨 Neon' if theme == THEME_NEON else '☀ Klassisch')
        target = self.parent()
        if not isinstance(target, Window):
            from PySide6.QtWidgets import QApplication
            target = QApplication.activeWindow()
            if not isinstance(target, Window):
                # Dialog may be created without a parent/show; find the open window.
                for widget in QApplication.topLevelWidgets():
                    if isinstance(widget, Window):
                        target = widget
                        break
        if isinstance(target, Window):
            target.apply_theme(theme)
            target.save_theme()
            target.theme_button.setText('🎨 Neon' if theme == THEME_NEON else '☀ Klassisch')

    def _connect_onedrive(self):
        from .onedrive import connect_cloud, is_connected
        
        if not is_connected():
            msg = QMessageBox.information(
                self, 'OneDrive-Verbindung',
                'Bitte öffne den Browser und gib der Anmeldung:\n\n' +
                'https://login.microsoftonline.com/common/oauth2/v2.0/authorize?'
                'client_id=35d4c261-70f9-474b-b46c-8ffadcd81a75&response_type=code'
            )
            
            if msg.exec() == QMessageBox.StandardButton.Yes:
                # Wartezeit für Browser-Oeffnen
                import time
                for i in range(30):
                    time.sleep(1)
                    if connect_cloud():
                        self.connect_onedrive_btn.setEnabled(False)
                        self.disconnect_onedrive_btn.setEnabled(True)
                        QMessageBox.information(
                            self, 'Verbindung hergestellt',
                            'Du bist nun mit deinem OneDrive-Konto verbunden.\n'
                            'Cloud-Backups können jetzt hochgeladen werden.'
                        )
                        return
        
        # Verbindung bereits hergestellt
        self.connect_onedrive_btn.setEnabled(False)
        self.disconnect_onedrive_btn.setEnabled(True)
    
    def _disconnect_onedrive(self):
        answer = QMessageBox.question(
            self, 'OneDrive trennen',
            'Gespeicherte Anmeldung entfernen?\nCloud-Backups bleiben erhalten.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if answer == QMessageBox.StandardButton.Yes:
            from .onedrive import disconnect_cloud
            if disconnect_cloud():
                self.connect_onedrive_btn.setEnabled(True)
                self.disconnect_onedrive_btn.setEnabled(False)
                QMessageBox.information(
                    self, 'Verbindung getrennt',
                    'Die OneDrive-Verbindung wurde beendet.\n'
                    'Cloud-Backups sind aber weiterhin gültig.'
                )
    
    def _on_reset_clicked(self):
        answer = QMessageBox.question(
            self, 'Einstellungen zurücksetzen',
            'Dies entfernt manuelle Spielstandquellen. Cloud-Backups bleiben.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if answer == QMessageBox.StandardButton.Yes:
            import shutil
            
            # Backup von bestehenden Daten erstellen (falls vorhanden)
            backup_dir = self.config_dir / '.backup'
            backup_dir.mkdir(exist_ok=True)
            
            existing_backup = False
            try:
                if self.sources_file.exists():
                    shutil.copy2(self.sources_file, backup_dir / 'manual-sources.json')
                    existing_backup = True
            except Exception as e:
                print(f"Warnung beim Backup von Config: {e}")
            
            # Neue leere Liste schreiben
            try:
                with open(self.sources_file, 'w') as f:
                    json.dump([], f)
            except Exception as e:
                QMessageBox.critical(self, 'Fehler', f'Konnte Config nicht schreiben:\n{e}')
        
        # Nutzer kann auch einfach schließen ohne Reset - nichts zu tun


def main():
    """Debug-Einstellungen-Dialog (außerhalb der App)."""
    from PySide6.QtWidgets import QApplication
    
    app = QApplication([])
    
    # Temp-Config für Testing erstellen
    config_dir = Path.home() / '.config' / 'mysavebackup_test'
    config_dir.mkdir(parents=True, exist_ok=True)
    
    dialog = SettingsDialog(config_dir)
    dialog.show()
    app.exec()


if __name__ == '__main__':
    main()
