#!/usr/bin/env python3
"""
Deinstallation-Script für MySaveBackup
Entfernt alle App-Konfiguration und Daten.
"""

import shutil
from pathlib import Path
import sys


def uninstall():
    """Entfernt MySaveBackup-Konfiguration."""
    
    print("🗑️  MySaveBackup Deinstallation")
    print("=" * 50)
    print()
    
    # Verzeichnisse und Dateien entfernen
    config_paths = [
        Path.home() / '.local/share/mysavebackup',
        Path.home() / '.config' / 'mysavebackup',
    ]
    
    removed_count = 0
    
    for path in config_paths:
        if path.exists():
            print(f"📁 Entferne: {path}")
            try:
                shutil.rmtree(path)
                removed_count += 1
                print(f"   ✅ Erfolgreich entfernt")
            except Exception as e:
                print(f"   ⚠️  Fehler beim Entfernen: {e}")
        else:
            print(f"ℹ️  Nicht vorhanden (kein Entfernen nötig): {path}")
    
    print()
    print("=" * 50)
    print(f"✅ Deinstallation abgeschlossen! ({removed_count} Verzeichnis entfernt)")
    print()
    print("💡 Hinweis:")
    print("   - Deine Backups sind noch intakt!")
    print("   - Neuinstallation: python3 -m mysavebackup")
    
    return True


def main():
    """Startet Deinstallation."""
    try:
        uninstall()
    except KeyboardInterrupt:
        print("\n⚠️  Abbruch von der Deinstallation")
        return False
    
    return True


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
