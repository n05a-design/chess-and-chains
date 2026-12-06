# README

Ziel: getesteter Windows-x64-Installer, uninstall/upgrade, UCI-Engine-Bundling nur nach Lizenzentscheidung, WinGet-Manifest danach.

## Programmsymbol (vorbereitet)

Logo 03 ([Logo-Vertrag](../../design/01_Logo/README.md)) liegt als Mehrfachauflösungs-ICO vor:

| Datei | Inhalt | Verwendung |
| --- | --- | --- |
| [`assets/branding/icons/chess-and-chains.ico`](../../assets/branding/icons/chess-and-chains.ico) | 16, 24, 32, 48, 64, 128, 256 px (32-Bit-Alpha, 256 px als PNG) | künftige EXE-Ressource, Installer, Deinstallation, Desktop- und Startmenü-Verknüpfung |
| `src/chess_and_chains/ui/brand_assets/app-icon.ico` | dieselben Bilder im Python-Paket | Laufzeit: `root.iconbitmap(default=…)` für Taskleiste und Alt-Tab |

Die laufende Tk-App setzt Logo 03 bereits über `branding.apply_window_icon()` als Fenster-, Dialog-, Taskleisten- und Alt-Tab-Symbol. Befund 26.11.2026 (Windows 11, Quellstart): Titelleiste und Alt-Tab zeigen Logo 03, die Taskleiste gruppiert das Fenster aber unter `python.exe` und zeigt dessen Symbol, weil keine AppUserModelID gesetzt ist. Lösung nach Inhaberentscheidung: eine eigene ID (z. B. per `SetCurrentProcessExplicitAppUserModelID` vor dem ersten Fenster) oder die künftige EXE mit ICO-Ressource. Systembenachrichtigungen gibt es nicht.

Status: ICO IMPLEMENTED. EXE-Ressource, Inno-Setup-Installer (per Benutzer, optional per Maschine), Startmenü- und Desktopverknüpfung: IMPLEMENTED als interner Build über [`packaging/build_native.py`](../build_native.py) und [`chess-and-chains.iss`](chess-and-chains.iss) (Paket 4.1). Installation, Upgrade und Deinstallation auf echtem Windows: NOT TESTED bis zur Owner-Abnahme. Signierung: OPEN (Owner-Gate).

## Reversible Offline-Prüfumgebung

Die [Windows-Sandbox-Vorlage](offline-acceptance.wsb.example) ist eine lokale
Konfigurationsvorlage. Kopiere sie mit Endung .wsb und setze HostFolder auf
einen frisch angelegten, ausschließlich für diese Abnahme befüllten Ordner.
Verwende das getestete Wheel, eine geeignete lokale Python-/Tk-Runtime
und nur ausdrücklich freigegebene Engine- und Puzzle-Artefakte.
Die Vorlage deaktiviert Netzwerk, Zwischenablage, Audio-/Videoeingang und
vGPU und gibt den Eingabeordner im Gast schreibgeschützt frei.

Im laufenden Gast die Netzwerkgeräte und -routen erfassen und ein
isoliertes Gastprofil verwenden. Führe zunächst den Python-Smoke, dann den
Install-/Spiel-/Trainings-/Restore-Pfad aus. Eine kontrollierte Gegenprobe
für einen externen Testendpunkt muss den Unterschied zwischen erreichbarem
Dienst und isoliertem Gast belegen. Loopback kann im Gast unabhängig davon
funktionieren. Der bisherige Strict-Runner erwartet eine ausdrückliche
Verweigerung am Socket und ist für die Windows-Gegenprobe separat
anzupassen. Artefakt-Hashes, Systemdaten, Netzschalter und Gastprozessbaum
mit dem Prüfprotokoll festhalten. Die Auswahl der Staging-Dateien und das
Starten der Sandbox erfolgen bewusst durch die prüfende Person.
[Microsoft-Konfiguration](https://learn.microsoft.com/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file)
