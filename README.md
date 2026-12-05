# MySaveBackup

<img src="assets/icon.png" alt="MySaveBackup Neon-Panda-Icon mit transparentem Hintergrund" width="160">

Die App wurde mit KI erstellt.

Eine erste Desktop-App für Spielstand-Backups unter Arch Linux. Python erledigt die Dateiarbeit, PySide6 stellt die Oberfläche bereit.

## Direkt von GitHub installieren oder aktualisieren (Arch Linux)

Einmalig die benötigten Pakete installieren:

```bash
sudo pacman -S --needed git python python-pyside6
```

Das Repository ist öffentlich. Eine GitHub-Anmeldung und die GitHub CLI sind nicht erforderlich.

Danach installiert dieser Befehl den aktuellen Stand von `main`. Derselbe Befehl aktualisiert eine vorhandene Installation; die App vorher schließen:

```bash
bash -c 'set -e; msb_tmp=$(mktemp -d); cleanup() { rm -rf -- "$msb_tmp"; }; trap cleanup EXIT; git clone --depth 1 --branch main https://github.com/aggropanda26/MySaveBackup.git "$msb_tmp/repo"; bash "$msb_tmp/repo/install.sh"'
```

Der Befehl lädt das Repository in einen temporären Ordner, führt den vorhandenen Benutzer-Installer aus und entfernt danach nur diesen temporären Download. Die App erscheint im Anwendungsmenü und startet auch über `~/.local/bin/mysavebackup`. Einstellungen und vorhandene Backups bleiben erhalten. Spielstände und lokale Pfadlisten werden nicht aus GitHub geladen; auf einem neuen Rechner zuerst **Spiele suchen** verwenden und fehlende Ordner ergänzen.

Nur die Paketinstallation benötigt sudo. Den Installationsbefehl selbst als normaler Benutzer ausführen. Schlägt der Download fehl, startet der Installer nicht.

## OneDrive direkt verbinden (optional)

MySaveBackup unterstützt persönliche Microsoft-/OneDrive-Konten. Die Anmeldung erfolgt im Systembrowser mit Microsofts MSAL-Bibliothek und PKCE. Ein eigener Cloud-Synchronisationsclient ist nicht nötig. Google Drive, Dropbox und geschäftliche Microsoft-Konten sind in dieser Version noch nicht angebunden.

Im Projektordner installieren oder aktualisieren:

```bash
./install.sh --with-onedrive
```

Beim oben gezeigten GitHub-Installationsbefehl entsprechend am Ende `bash "$msb_tmp/repo/install.sh" --with-onedrive` verwenden. Der Zusatz lädt MSAL, keyring, SecretStorage und requests von PyPI in `~/.local/share/mysavebackup/cloud-venv`. System-Python-Pakete werden dabei nicht überschrieben. Die vorhandene Cloud-Umgebung wird bei normalen App-Updates weiterverwendet. Nach einem System-Python-Upgrade bei Bedarf erneut mit `--with-onedrive` installieren.

Für die sichere Anmeldung muss im Desktop ein entsperrbarer Secret-Service-Schlüsselbund laufen, beispielsweise KWallet oder GNOME Keyring. Es gibt keinen Rückfall auf unverschlüsselte Token-Dateien. Ohne Schlüsselbund bleiben lokale Backups nutzbar. Beim Start aus dem Quellcode statt der installierten App die optionalen Pakete in der Projektumgebung installieren: `.venv/bin/python -m pip install '.[onedrive]'` (nach dem ersten `./start.sh`).

1. **Mit OneDrive verbinden** anklicken und im Browser bei Microsoft anmelden. Die Anmeldung endet spätestens nach drei Minuten; ein Browser-Abbruch kann bis dahin auf das Zeitlimit warten. Nach erfolgreicher Anmeldung erscheint das Konto in der App.
2. **Backup hochladen** wählen, einen vollständigen Backup-Ordner auswählen und die Übertragung bestätigen. Es erfolgt kein automatischer Upload beim lokalen Sichern.
3. Die App erstellt ein ZIP nur aus den im Manifest aufgeführten, per SHA-256 geprüften Spielstandkopien und dem Manifest. Originalordner-Verknüpfungen und zusätzliche Dateien werden nicht eingepackt. Das Manifest enthält Spielnamen und ursprüngliche lokale Pfade. Das ZIP wird per HTTPS übertragen und ist nicht zusätzlich passwortverschlüsselt.
4. **Cloud-Backups** listet die von MySaveBackup benannten ZIP-Archive im App-Ordner auf. Ein ausgewähltes Archiv wird in einen neuen lokalen Ordner heruntergeladen, sicher entpackt und geprüft. Danach über **Backup wiederherstellen** die vorhandene Vorschau und Sicherheitskopie verwenden. Ein Download verändert keine Originalspielstände.
5. **Verbindung trennen** entfernt den lokalen MSAL-Cache aus dem Schlüsselbund. Cloud-Backups bleiben erhalten. Die Microsoft-Zustimmung lässt sich zusätzlich unter [Microsoft-Kontoberechtigungen](https://account.live.com/consent/Manage) widerrufen.

Die Zugriffsrechte sind `Files.ReadWrite.AppFolder` (eigener OneDrive-App-Ordner) und `User.Read` (Profil). Die App registriert sich als öffentlicher Desktop-Client ohne Clientschlüssel; die Client-ID im Quellcode ist öffentlich. OAuth-Tokens liegen ausschließlich im Secret-Service-Schlüsselbund unter `MySaveBackup.OneDrive`. Eine lokale Sperrdatei `~/.config/mysavebackup/onedrive.lock` koordiniert gleichzeitige Anmeldungen und enthält keine Tokens.

Uploads erfolgen in Abschnitten mit Fortschrittsanzeige. Vorübergehende Netzwerk-/Serverfehler werden begrenzt erneut versucht. **Transfer abbrechen** beendet den Vorgang zwischen Dateiblöcken bzw. nach einer laufenden Netzwerkanfrage. Nach einem endgültigen Fehler den Upload erneut starten; eine Wiederaufnahme nach App-Neustart wird noch nicht unterstützt. Ein Fehler während der letzten Serverantwort kann trotz Fehlermeldung bereits einen fertigen Cloud-Eintrag hinterlassen; vor einem erneuten Versuch die Cloud-Liste prüfen. Erfolgreiche Uploads werden anhand der OneDrive-Abschlussantwort und Archivgröße bestätigt; eine vollständige Rückleseprüfung erfolgt beim Download.

Limit dieser Version: höchstens 20 GiB Archivgröße und 20 GiB entpackte Daten, maximal 99.999 Spielstanddateien. Packen und Download benötigen zusätzlichen lokalen Speicher. Lokale Backups bleiben bei Cloud-Fehlern erhalten. Temporäre Archive werden nach Abschluss oder behandelten Fehlern entfernt; nach einem Prozess-/Systemabsturz können temporäre Dateien zurückbleiben.

Entwicklerkonfiguration: Client-ID `3aa3a3de-809e-48ac-8bb3-b6b44d618607`, Kontotyp persönliche Microsoft-Konten, Desktop-Umleitungsadresse `http://localhost`, delegierte Graph-Berechtigungen wie oben. Automatisierte Cloud-Tests simulieren Microsoft-Antworten. Am 27.11.2026 wurden Upload, Auflistung und Download mit SHA-256-Prüfung zusätzlich mit einem echten persönlichen OneDrive-Konto und künstlichen Testdaten erfolgreich geprüft.

Quellen: [MSAL-Anmeldung](https://learn.microsoft.com/en-us/entra/msal/python/getting-started/acquiring-tokens), [OneDrive-App-Ordner](https://learn.microsoft.com/graph/onedrive-sharepoint-appfolder), [Upload-Sitzungen](https://learn.microsoft.com/en-us/graph/api/driveitem-createuploadsession?view=graph-rest-1.0).

## Für deinen Benutzer installieren

Uploads erfolgen in Abschnitten mit Fortschrittsanzeige. Vorübergehende Netzwerk-/Serverfehler werden begrenzt erneut versucht. **Transfer abbrechen** beendet den Vorgang zwischen Dateiblöcken bzw. nach einer laufenden Netzwerkanfrage. Nach einem endgültigen Fehler den Upload erneut starten; eine Wiederaufnahme nach App-Neustart wird noch nicht unterstützt. Ein Fehler während der letzten Serverantwort kann trotz Fehlermeldung bereits einen fertigen Cloud-Eintrag hinterlassen; vor einem erneuten Versuch die Cloud-Liste prüfen. Erfolgreiche Uploads werden anhand der OneDrive-Abschlussantwort und Archivgröße bestätigt; eine vollständige Rückleseprüfung erfolgt beim Download.

Limit dieser Version: höchstens 20 GiB Archivgröße und 20 GiB entpackte Daten, maximal 99.999 Spielstanddateien. Packen und Download benötigen zusätzlichen lokalen Speicher. Lokale Backups bleiben bei Cloud-Fehlern erhalten. Temporäre Archive werden nach Abschluss oder behandelten Fehlern entfernt; nach einem Prozess-/Systemabsturz können temporäre Dateien zurückbleiben.

Entwicklerkonfiguration: Client-ID `3aa3a3de-809e-48ac-8bb3-b6b44d618607`, Kontotyp persönliche Microsoft-Konten, Desktop-Umleitungsadresse `http://localhost`, delegierte Graph-Berechtigungen wie oben. Automatisierte Cloud-Tests simulieren Microsoft-Antworten. Am 27.11.2026 wurden Upload, Auflistung und Download mit SHA-256-Prüfung zusätzlich mit einem echten persönlichen OneDrive-Konto und künstlichen Testdaten erfolgreich geprüft.

Quellen: [MSAL-Anmeldung](https://learn.microsoft.com/en-us/entra/msal/python/getting-started/acquiring-tokens), [OneDrive-App-Ordner](https://learn.microsoft.com/graph/onedrive-sharepoint-appfolder), [Upload-Sitzungen](https://learn.microsoft.com/en-us/graph/api/driveitem-createuploadsession?view=graph-rest-1.0).

## Für deinen Benutzer installieren

Im Projektordner ausführen:

```bash
./install.sh
```

Die Standardinstallation braucht kein sudo und lädt nichts herunter. Die optionale OneDrive-Installation lädt Python-Abhängigkeiten von PyPI. Falls PySide6 fehlt, zuerst `sudo pacman -S python python-pyside6` ausführen. Danach findest du **MySaveBackup** im Anwendungsmenü.

Direkt starten:

```bash
~/.local/bin/mysavebackup
```

Wenn `~/.local/bin` in deinem PATH steht, reicht `mysavebackup`. Der Installer ändert keine Shell-Konfiguration.

Die Anwendung liegt unter `~/.local/share/mysavebackup`, der Menüeintrag unter `~/.local/share/applications/mysavebackup.desktop`. Die lokale Spielekonfiguration wird, sofern vorhanden, mitkopiert. Eigene Quellen unter `~/.config/mysavebackup` und vorhandene Backups bleiben erhalten. Nach Quellcode-Änderungen die App schließen und `./install.sh` erneut ausführen, um die installierte Kopie zu aktualisieren.

## Ohne Installation aus dem Projekt starten

Im Projektordner ein Terminal öffnen und ausführen:

```bash
./start.sh
```

Beim ersten Start entsteht eine lokale Python-Umgebung in `.venv`. Dafür müssen `python` und `python-pyside6` installiert sein. Es werden beim Start keine Pakete heruntergeladen.

1. **Spiele suchen** anklicken.
2. Spiele aufklappen und gefundene Speicherorte prüfen. Ein einzelner Klick auf einen unterstrichenen Spielstandpfad öffnet dessen Ordner direkt im Dateimanager. Spiele ohne erkannte Dateien können über **Spielstandordner hinzufügen** ergänzt werden.
3. Zielordner auswählen und **Ausgewählte Spiele sichern** anklicken. Die Auswahl bleibt beim Filtern bestehen.
4. **Letztes Backup öffnen** öffnet die geprüfte Sicherung.
5. **Backup und Duplikate prüfen** liest einen Sicherungsordner mit `manifest.json`. Diese erste Version zeigt Duplikate nur an und löscht nichts.

Während eines Vorgangs kann das Fenster erst nach Abschluss geschlossen werden. Spiele möglichst vor dem Sichern beenden. Änderungen während des Kopierens werden als Fehler gemeldet; ein konsistenter Snapshot eines laufenden Spiels ist nicht garantiert.

Beim ersten Start erscheint „Sorry nur Ki Slop“. Die Einblendung lässt sich sofort über **Schließen** entfernen und blockiert keine Funktionen. Nach dem Schließen erscheint sie für diesen Benutzer nicht erneut; die Auswahl liegt unter `~/.config/mysavebackup/first-start-dismissed`.

## Spielstände wiederherstellen

1. **Spiele suchen** ausführen, damit die lokalen Speicherorte bekannt sind.
2. **Backup wiederherstellen** anklicken, einen vollständigen MySaveBackup-Ordner mit `manifest.json` und das Spiel auswählen.
3. Die Vorschau zeigt jede zu ersetzende oder neu anzulegende Datei mit Originalpfad. Identische Dateien werden ausgelassen; zusätzliche Originaldateien bleiben erhalten.
4. Spiel und Launcher schließen, die Änderungen ausdrücklich bestätigen und **Jetzt wiederherstellen** anklicken. Steam Cloud kann beim nächsten Start einen anderen Stand synchronisieren.

Vor der ersten Änderung kopiert und prüft die App alle betroffenen vorhandenen Spielstände. Die Sicherheitskopie liegt im eingestellten Backup-Ziel unter `Vor-Wiederherstellung/<Zeitstempel-ID>`; der genaue Pfad erscheint im Protokoll. Fehlende oder beschädigte Backup-Dateien sowie unbekannte Zielpfade werden abgelehnt. Für nicht erkannte Spiele den Originalordner unter demselben Spielnamen manuell ergänzen. Alte Sicherungen ohne MySaveBackup-Manifest werden nicht unterstützt.

Über **Wiederherstellung rückgängig** den Sicherheitskopie-Ordner mit `recovery.json` auswählen und die Vorschau bestätigen. Dabei werden zuvor vorhandene Dateien zurückkopiert und nur durch diese Wiederherstellung neu angelegte Dateien entfernt. Auch die Rücknahme erstellt zuerst eine Sicherheitskopie. Wurden Spielstände inzwischen weiter verändert, bricht die Rücknahme ab, damit neuer Fortschritt erhalten bleibt.

Dateien werden einzeln ersetzt. Ein Fehler oder Abbruch kann deshalb einen teilweise wiederhergestellten Stand hinterlassen. Der gemeldete Sicherheitskopie-Ordner ermöglicht die Rücknahme bereits ausgeführter Änderungen. Sicherheitskopien bis zur erfolgreichen Prüfung im Spiel aufbewahren. Die App prüft Dateiinhalte per SHA-256; ob ein Spiel den Stand inhaltlich laden kann, muss im Spiel geprüft werden.

## Spielcover

Nach der Spielsuche lädt die App die Cover automatisch im Hintergrund. Verwendet werden Steams öffentliche Bildserver (`shared.fastly.steamstatic.com`), die auch SteamDB für Bilder einbindet. SteamDB selbst wird nicht automatisiert ausgelesen; [SteamDB verweist dafür auf Steam](https://steamdb.info/faq/#does-steamdb-have-an-api).

Bereits von Steam lokal gespeicherte Cover werden ebenfalls erkannt und ohne Download verwendet. Geladene Cover werden unter `~/.cache/mysavebackup/covers` gespeichert (bei gesetztem `XDG_CACHE_HOME` entsprechend dort) und beim nächsten Start ohne erneuten Download angezeigt. Bei fehlender Internetverbindung bleiben bereits gespeicherte Cover sichtbar. Fehlende Bilder erhalten einen Platzhalter; die App bleibt bedienbar. Wenn das Hochformat-Cover fehlt, wird ein Steam-Headerbild versucht.

Fehlt eine Zuordnung oder ist sie falsch, Spiel auswählen und **Cover zuordnen** anklicken. Dort die Steam-App-ID oder den SteamDB-Link des Spiels eintragen. Die Zuordnung liegt unter `~/.config/mysavebackup/cover-ids.json` und verändert keine Spielstandpfade. Spiele ohne Steam-Eintrag oder ohne bereitgestelltes Bild behalten einen Platzhalter.

An den Bildserver wird nur die jeweilige App-ID im Bildpfad gesendet, keine Spielstände oder lokalen Pfade. Cover und deren Cache werden nicht in Spielstand-Backups aufgenommen. Cover bleiben Eigentum der jeweiligen Rechteinhaber.

## Was schon funktioniert

- Steam-Bibliotheken, einschließlich zusätzlicher Laufwerke und Flatpak, lesen.
- Optionale lokale Spielstandpfade aus `local_sources.json` einbeziehen; diese Datei wird nicht im Repository mitgeliefert.
- Weitere Spielstandordner manuell hinzufügen; gespeichert unter `~/.config/mysavebackup/manual-sources.json`.
- Eigenständige Backup-Kopien pro Spiel und Speicherort erstellen.
- SHA-256-Prüfsummen prüfen, Originalpfade im Manifest dokumentieren.
- Originalordner-Verknüpfungen erstellen; Quellen beim Sichern nur lesen.
- Byte-identische Duplikate innerhalb eines Spiels anzeigen.
- Spielstände mit Dateivorschau, Bestätigung und geprüfter Sicherheitskopie wiederherstellen und die Wiederherstellung rückgängig machen.

## Grenzen dieser ersten Version

Die automatische Suche erkennt noch nicht jedes Spiel oder jeden Launcher. Eine optionale `local_sources.json` kann eigene Spielstandpfade ergänzen. Sie bleibt lokal und gehört nicht zum öffentlichen Repository; sie ist keine allgemeine Spieldatenbank. Nicht eindeutig bestimmbare Begleitdateien bleiben erhalten. Einige klar benannte Einstellungen, Protokolle und Steam-Verwaltungsdateien werden ausgelassen; registrybasierte Spielstände werden noch nicht unterstützt. Prüfe die angezeigten Quellen vor dem Backup.

Symbolische Links innerhalb der Quellordner werden nicht verfolgt. Die Original-Verknüpfungen im Backup führen dagegen zu den echten Ordnern: Änderungen über den Dateimanager wirken dort auf die Originale.

Eine automatische Bereinigung ist noch nicht eingebaut. Bei Fehlern bleibt eine als `incomplete` markierte Sicherung zur Diagnose erhalten. Nur `status: complete` bestätigt einen erfolgreichen Durchlauf. Backups auf derselben Festplatte schützen nicht vor deren Ausfall.

## Projekt verstehen

- `mysavebackup/gui.py`: Fenster, Schaltflächen, Hintergrundaufgaben.
- `mysavebackup/core.py`: Suche, Kopieren, Prüfsummen und Duplikatprüfung; ohne Qt-Abhängigkeit.
- `mysavebackup/restore.py`: Wiederherstellung, Sicherheitskopien und Rücknahme; ohne Qt-Abhängigkeit.
- `tests/test_core.py`: Tests mit künstlichen Spielständen, ohne Änderungen an echten Spielständen.
- `local_sources.json`: lokale Spielnamen und Originalpfade. Nicht öffentlich teilen, ohne private Pfade zu entfernen.

Tests starten:

```bash
python3 -m unittest discover -s tests -v
```

## Später Rust ergänzen

Die Oberfläche ruft klar getrennte Kernfunktionen auf. Das Backup-Manifest verwendet JSON mit `format` und `version`. Ein Rust-Modul oder ein Rust-Kommandozeilenprogramm kann später diese Funktionen ersetzen, während die Qt-Oberfläche erhalten bleibt. Dafür definieren wir bei der Migration eine versionierte JSON-Schnittstelle; Python-Dataclasses selbst sind keine sprachunabhängige Schnittstelle.

Qt-Referenz für die verwendeten Hintergrundaufgaben: https://doc.qt.io/qtforpython-6/PySide6/QtCore/QThread.html

## Änderungsverlauf

`CHANGELOG.txt` wird bei jeder Installation und Aktualisierung nach `~/.local/share/mysavebackup/CHANGELOG.txt` kopiert. Sie ist die gemeinsame Quelle für den folgenden Verlauf. Nach Änderungen `python3 tools/sync_changelog.py` ausführen; `--check` prüft die Übereinstimmung ohne Dateien zu ändern.

## Deinstallation

MySaveBackup kann komplett entfernt werden. Deine **lokale Backup-Speicherung bleibt erhalten** - entferne nur die App-Konfiguration.

### Schnell-Deinstallation (empfohlen)

Wenn die App installiert wurde, kannst du den integrierten Deinstaller verwenden:

```bash
tools/uninstall.py
# Oder direkt aus dem Repository:
python3 tools/uninstall.py
```

Das Skript entfernt:
- ✅ `~/.local/share/mysavebackup/` – App-Daten, Konfiguration, Icon
- ✅ `~/.config/mysavebackup/` – Token (falls vorhanden), Cover-Cache Metadaten

Beim Aufruf siehst du eine Bestätigung mit den entfernten Verzeichnissen. Nach Abschluss findest du **MySaveBackup** nicht mehr im Menü.

### Manuelles Entfernen (Alternative)

Falls das Skript nicht verfügbar ist, kannst du auch manuell löschen:

```bash
# App-Daten entfernen
rm -rf ~/.local/share/mysavebackup

# Config-Verzeichnis entfernen (optional)
rm -rf ~/.config/mysavebackup

# Menü-Shortcut entfernen (falls sichtbar)
rm ~/.local/share/applications/mysavebackup.desktop
```

### Wichtige Hinweise

⚠️ **Deine Backups bleiben erhalten!**  
Die Deinstallation entfernt nur die App, nicht deine Sicherungsdaten. Wenn du `~/.config/mysavebackup` entfernst:

- ✅ Lokale Spielstand-Backups sind noch intakt
- ✅ MySaveBackup-Manifest-Dateien in deinen Backup-Zielen bleiben bestehen
- ❌ OneDrive-Token (falls verbunden) werden gelöscht - Cloud-Backups nicht mehr verfügbar

Wenn du Backups behalten und die App neu installieren möchtest, reicht es also nur `~/.local/share/mysavebackup` zu entfernen. Ein neuer Installations-Lauf kopiert dein Backup-Ziel wiederher.

### Nach der Deinstallation

- **App neu installieren:** Wie oben beschrieben mit `./install.sh`
- **Bestehende Backups prüfen:** Öffne ein Terminal in deinen Backup-Verzeichnissen und prüfe die Ordnerstruktur
- **OneDrive-Reverbinden:** Falls du OneDrive-Cloud verwendet hast, musst du beim nächsten Installationslauf wieder "Mit OneDrive verbinden" wählen

<!-- CHANGELOG:START -->
```text
MySaveBackup – Änderungsverlauf
Neueste Änderungen zuerst. Datumsangaben: Europe/Vienna.

2026-12-05 – Version 0.4.2: Stabile Offscreen-GUI-Tests ohne Qt6-Segfault
- tearDown in tests/test_gui.py schliesst Cover-Loader und Top-Level-Widgets sauber per deleteLater()
- test_background_backup nutzt ein isoliertes temporäres Konfigurationsverzeichnis
- Versionsnummer auf 0.4.2 in pyproject.toml, __init__.py und CHANGELOG.txt

2026-12-05 – Version 0.4.1: Neon-Design exakt nach KI-Monitor-Vorlage
- Keine weißen oder hellgrauen Flächen mehr im Neon-Design
- Spiel-Übersicht (QTreeWidget): leuchtende Neon-Karte #17172d mit Cyan-Rand #00f5ff, Header #11152b mit Cyan-Schrift, ausgewählte Zeilen #1e293b mit Cyan-Akzent
- Eingabefelder (Ziel, Suche) und Infobox (Einführung) mit dunklem Hintergrund #17172d, 1.5px solid #514078 (Fokus #00f5ff), abgerundete Ecken, helle Schrift #f3f0ff
- Log-Feld und Footer-Leiste als leuchtende Neon-Karten mit Lime-Rand #42ff78 und gut lesbarer hellem Schrift
- Alle Buttons im Neon-Modus: Hintergrund #11152b (Hover #17172d), 1.5px solid Neon-Rand (Cyan #00f5ff, Violett #da4bff, Magenta #ff45d4, Lime #42ff78, Orange #ffad42), border-radius 10px, helle Schrift
- Klassisches Design bei Umschalten vollständig wiederhergestellt (Originals-Stylesheet bei Init gefangen)
- Einstellungsdialog: Versionslabel jetzt dynamisch aus __version__ (war hart verdrahteter „Version: 0.3.0“)
- Versionsnummer auf 0.4.1 in pyproject.toml, __init__.py und CHANGELOG.txt

2026-12-04 – Version 0.4.0: Umsetzbares Design (Klassisch/Neon)
- Umschaltbarer Design wie im KI-Monitor: „Klassisch“ oder „Neon“
- Umschalt-Button oben neben dem Einstellungs-Button, umschaltet sofort und speichert
- Design-Auswahl im Einstellungsdialog ergänzt
- ui.json in der Konfigurationsdatei mit Theme, sicher geladen und atomisch gespeichert
- Neongewählte exakt nach KI-Monitor-Palette (#080817/#11152b/#17172d/#514078/#00f5ff/#da4bff/#ff45d4/#42ff78/#ffad42/#f3f0ff)
- Klassisch-Design unverändert

2026-12-04 – Version 0.3.2: Stabilisierung und Bugfix
- Fehlender return in assign_cover-Korrektur (OSError-Handler)
- GUI-Tests auf die neuen Attributnamen des Refactors synchronisiert
- Versionsnummer einheitlich auf 0.3.2 in pyproject.toml, __init__.py und CHANGELOG.txt

2026-11-29 – Version 0.3.1: Einstellungsdialog und Dokumentation (Offline-fähig)
- Neue Einstellungen mit Konfigurationsbutton in der Hauptleiste
- Einblendung für manuelle Spielstandordner im Dialog
- Cover-Cache-Einstellungen und Leeren-Funktion hinzugefügt
- OneDrive-Cloud-Verbindung in den Einstellungen konfigurierbar
- README.md und CHANGELOG.txt synchronisiert
- Dummy-OneDrive-Funktionen für Tests ohne Microsoft-Konto

2026-11-28 – Version 0.3.0: Benennungskonvention für Änderungen
- Übergabe der Entwicklung: Ab diesem Punkt schreibt eine lokale KI-Assistenz den Code statt Codex
- Das Modell ändert sich von Zeit zu Zeit, daher können spätere Entwickler andere Qwen-Varianten nutzen
- Versionsnummer auf 0.2.0 erhöht (Minor-Version-Upgrade zur Verfolgung von Änderungsschritten)
- CHANGELOG.txt ist die gemeinsame Quelle für Änderungsverlauf; README wird synchronisiert

2026-11-28 – Hauptentwicklungsbranch main und AGENTS.md Regeln
- Entwicklung erfolgt auf main, handover-work wurde zusammengeführt
- AGENTS.md enthält neue Projektregeln: Versionskonformität, Testanforderungen, Push-Bestätigung
- Alle Versionstests bestehen (2/2 in test_versions.py)
```
<!-- CHANGELOG:END -->
