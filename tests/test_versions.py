#!/usr/bin/env python3
"""Test für Versionsinkonsistenzen in MySaveBackup."""

import re
from pathlib import Path


def extract_version_from_file(file_path: Path) -> str | None:
    """Version aus Datei extrahieren."""
    if not file_path.exists():
        return None
    
    with open(file_path) as f:
        content = f.read()
    
    for line in content.split("\n"):
        # Für __version__, suche " = '"-Muster
        match = re.search(rf'__version__\s*=\s*[\'"]([^\'"]+)[\'"]', line)
        if match:
            return match.group(1)
        
        # Für pyproject.toml, suche "version = '"-Muster
        match = re.search(r'^version\s*=\s*[\'"]([^\'"]+)[\'"]', line, re.MULTILINE)
        if match:
            return match.group(1)
    
    return None


def main():
    """Alle Versionstests ausführen."""
    project_root = Path(__file__).parent.parent
    
    files_to_check = [
        ("pyproject.toml", extract_version_from_file(project_root / "pyproject.toml"), "__version__ in pyproject.toml"),
        ("mysavebackup/__init__.py", extract_version_from_file(project_root / "mysavebackup/__init__.py"), "__version__ in __init__.py"),
    ]
    
    expected_version = None
    
    # Erhalte erwartete Version aus pyproject.toml (falls vorhanden)
    if "pyproject.toml" in [f[0] for f in files_to_check]:
        version_values = [f[2] for f in files_to_check]
        if any("pyproject.toml" in v for v in version_values):
            for _, ver, _ in files_to_check:
                if "pyproject.toml" in str(ver):
                    expected_version = extract_version_from_file(project_root / "pyproject.toml")
                    break
    
    # Einfachere Logik: Alle Versionen mit pyproject.toml vergleichen
    version_map = {}
    for file_path, full_path in [("pyproject.toml", project_root / "pyproject.toml"), 
                                  ("mysavebackup/__init__.py", project_root / "mysavebackup/__init__.py")]:
        if not full_path.exists():
            print(f"⚠ {file_path} nicht gefunden (übersprungen)")
            continue
        
        ver = extract_version_from_file(full_path)
        version_map[file_path] = ver
    
    # Wenn pyproject.toml eine Version hat, ist das der erwartete Wert
    expected_version = version_map.get("pyproject.toml")
    
    if expected_version is None:
        print("⚠ Keine Version in pyproject.toml gefunden!")
        return 1
    
    print(f"Erwartete Version (aus pyproject.toml): {expected_version}\n")
    
    tests_passed = 0
    tests_failed = 0
    
    for file_name, ver in version_map.items():
        if ver is None:
            run_test_result(
                f"{file_name}",
                False,
                "Keine Version gefunden",
                expected_version
            )
            continue
        
        passed = (ver == expected_version)
        run_test_result(f"{file_name}", passed, ver, expected_version)
        
        if passed:
            tests_passed += 1
        else:
            tests_failed += 1
    
    print(f"\n{'='*50}")
    print(f"Tests abgeschlossen: {tests_passed} bestanden, {tests_failed} fehlgeschlagen")
    
    if tests_failed > 0:
        print("\n⚠ Versioninkonsistenzen wurden gefunden!")
        return 1
    
    print("\n✓ Alle Versionstests erfolgreich.")
    return 0


def run_test_result(file_name: str, passed: bool, actual: str = None, expected: str = None) -> None:
    """Testergebnis ausgeben."""
    if passed:
        print(f"✓ {file_name}: {actual or 'VERSION' == expected}")
    else:
        msg = f"Aktuell: {actual}, Erwartet: {expected}" if actual and expected else ""
        print(f"✗ {file_name}: {actual} == {expected} → Falsch")
        if msg:
            print(f"  Hinweis: {msg}")


if __name__ == "__main__":
    import sys
    sys.exit(main())
