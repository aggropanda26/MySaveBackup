# Test-Suite für MySaveBackup

## Versionstest

```bash
python3 test_versions.py
```

Prüft, ob die Versionsnummer in allen relevanten Dateien konsistent ist.

## Alle Tests ausführen

Für manuelles Ausführen aller Tests:

```bash
python3 test_changelog.py    # CHANGELOG-Tests
python3 test_core.py         # Kernfunktionalität
python3 test_covers.py       # Cover-Funktionalität
python3 test_gui.py          # GUI-Tests
python3 test_installer.py    # Installer-Tests
python3 test_onedrive.py     # OneDrive-Integration
python3 test_restore.py      # Wiederherstellungs-Tests
python3 test_versions.py     # Versionstests
```

## Automatisiertes Ausführen aller Tests

```bash
for f in tests/*.py; do python3 "$f"; done
```
