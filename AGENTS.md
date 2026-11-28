# MySaveBackup-Projektregeln

- **Entwicklungsbranch:** main ist der Hauptentwicklungsbranch.
- Bei jeder inhaltlichen Projektänderung CHANGELOG.txt mit Datum (Europe/Vienna) und verständlicher Beschreibung aktualisieren; neueste Einträge zuerst.
- CHANGELOG.txt ist die gemeinsame Quelle. Danach `python3 tools/sync_changelog.py` ausführen, damit die README denselben Verlauf enthält.
- Der Installer muss CHANGELOG.txt bei Installation und Aktualisierung mitliefern.
- Vor einem GitHub-Upload `python3 tools/sync_changelog.py --check` und passende Tests ausführen. Changelog und README zusammen mit den Änderungen hochladen.
- Versionierte Dateien: Versionsnummern müssen in pyproject.toml, mysavebackup/__init__.py und CHANGELOG.txt übereinstimmen.
- Keine lokalen Spielstände, Backups, Zugangsdaten oder local_sources.json auf GitHub hochladen.
- **Push-Regel:** Jeder Push benötigt Ihre ausdrückliche Zustimmung.
- **Commit-Namen:** Versionsnummer und Beschreibung müssen im Commit-Namen enthalten sein (z.B. "Version 0.3.1: Neue Funktion hinzufügen").
- Vor jedem Push müssen die relevanten Tests erfolgreich abgeschlossen sein.
- Erfolgreiche Aktionen dürfen nur nach tatsächlicher Überprüfung gemeldet werden.
- Arbeite selbstständig, effizient und ohne unnötige Wiederholungen.
- **Push-Regel:** Jeder Push benötigt Ihre ausdrückliche Zustimmung.
- **Commit-Namen:** Versionsnummer und Beschreibung müssen im Commit-Namen enthalten sein (z.B. "Version 0.3.1: Neue Funktion hinzufügen").
- Vor jedem Push müssen die relevanten Tests erfolgreich abgeschlossen sein.
