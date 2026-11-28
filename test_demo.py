#!/usr/bin/env python3
"""Schnell-Test für MySaveBackup v0.3.1 - zeigt verfügbare Features."""

import sys
from pathlib import Path

def main():
    repo = Path(__file__).parent
    
    print("=" * 60)
    print("MySaveBackup Demo - Version 0.3.1")
    print("=" * 60)
    print()
    
    # 1. Versions-Info
    from mysavebackup import __version__
    print(f"📦 Version: {__version__}")
    print()
    
    # 2. Imports prüfen
    from mysavebackup.core import Game, discover, backup, inspect_backup
    from mysavebackup.restore import backup_games, prepare_restore, execute_restore, plain_path
    from mysavebackup.covers import CoverLoader, cover_app_id, valid_app_id
    print("✅ Core-Module: Verfügbar")
    print()
    
    # 3. Settings-Dialog testen (ohne GUI)
    try:
        from mysavebackup.settings import SettingsDialog
        print("✅ Settings-Dialog: Import erfolgreich")
        
        config = Path.home() / '.config' / 'mysavebackup'
        sources_file = config / 'manual-sources.json'
        cover_file = config / 'cover-ids.json'
        
        # Config laden (falls vorhanden)
        try:
            if sources_file.exists():
                import json
                manual_sources = json.loads(sources_file.read_text())
                print(f"   Manuelle Quellen: {len(manual_sources)} Einträge")
            else:
                print("   Manuelle Quellen: Noch keine (kann im Settings-Dialog hinzugefügt werden)")
        except:
            pass
        
        # OneDrive-Token prüfen
        tokens_file = config / 'tokens.json'
        if tokens_file.exists() and tokens_file.stat().st_size > 0:
            print(f"   OneDrive-Token: Gespeichert ({tokens_file.stat().st_size} Bytes)")
        else:
            print(f"   OneDrive-Token: Nicht gespeichert (Normal bei erstem Start)")
        
        print("✅ Settings-Dialog: Test OK")
        
    except Exception as e:
        print(f"❌ Settings-Dialog: Fehler - {e}")
    
    print()
    
    # 4. README/CHANGELOG Sync prüfen
    with open(repo / 'CHANGELOG.txt') as f:
        changelog = f.read()
    has_031 = 'Version 0.3.1' in changelog
    
    with open(repo / 'README.md') as f:
        readme = f.read()
    readme_has_031 = 'Version 0.3.1' in readme
    
    sync_status = "✅ Synchronisiert" if has_031 and readme_has_031 else "❌ Nicht synchronisiert"
    print(f"📚 README/CHANGELOG Sync: {sync_status}")
    print()
    
    # 5. GitHub-Status
    import subprocess
    result = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], 
                           cwd=repo, capture_output=True, text=True)
    commit_id = result.stdout.strip()
    
    remote_result = subprocess.run(['git', 'rev-parse', '--short', 'origin/main'],
                                  cwd=repo, capture_output=True, text=True)
    remote_commit = remote_result.stdout.strip() if remote_result.returncode == 0 else None
    
    sync_status = "✅ Identisch mit origin/main" if commit_id == remote_commit else f"⚠️ Lokaler Commit: {commit_id}"
    print(f"📤 GitHub Status:")
    print(f"   Commit-ID: {commit_id}")
    print(f"   Origin/main: {remote_commit}")
    print(f"   Sync-Status: {sync_status}")
    print()
    
    # 6. Verfügbare Features auflisten
    print("🎯 Verfügbare Features:")
    features = [
        "• Steam-Bibliothek-Suche",
        "• Manuelle Spielstandordner hinzufügen",
        "• Backup-Erstellung und Prüfung",
        "• Wiederherstellung von Backups",
        "• OneDrive Cloud-Backup (optional)",
        "• Cover-Cache mit Leeren-Funktion",
        "• Einstellungsdialog (Einstellungen-Button)",
        "• Manuelle Ordnerverwaltung in Settings",
    ]
    
    for feature in features:
        print(f"   {feature}")
    
    print()
    print("=" * 60)
    print("Demo abgeschlossen! MySaveBackup ist bereit.")
    print("=" * 60)
    print()
    print("Um die App zu starten:")
    print(f"   mysavebackup       # im Terminal")
    print("   ./start.sh         # Alternative Start-Script")
    print()
    print("Einstellungen öffnen:")
    print("   Einstellungen-Button in der Hauptleiste klicken")
    print("   oder Strg+, drücken (falls konfiguriert)")

if __name__ == '__main__':
    main()
