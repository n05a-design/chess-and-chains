# Release / WinGet / Homebrew – Arbeitsstrategie

**Produktstrategie seit 02.12.2026 beschlossen. Produktartefakte und öffentliche Erstfreigabe stehen aus.**

**V.0.4.1** ist der versionierte, unveröffentlichte Entwicklungsstand. Die Quell- und Wheel-Version
kann mit `--version` geprüft werden. Die Distribution wartet weiterhin auf die
unten stehenden Gates. [Versionspflege](../governance/GOVERNANCE.md#projektversion)

## Ressourcen für Builds

GitHub verwaltet Quellcode, Build-Skripte, Originalassets und das
[versionierte Ressourcenmanifest](../../packaging/offline-resources.json).
Große Build-Eingaben kommen nach Lizenz- und Integritätsprüfung in
versionierte GitHub-Ressourcen-Releases nach [ADR-006](../decisions/ADR-006_DISTRIBUTION.md).
OneDrive hält die physische Buildkopie des passenden Quellstands und
Ressourcensatzes einschließlich Originalen, Lizenztexten und Prüfsummen.
Die [Packaging-Anleitung](../../packaging/README.md) beschreibt die
lokale Prüfung der bereitgestellten Eingaben. Größe und SHA-256 aller sechs
Build-Eingaben, das Rätselpaket und der macOS-arm64-UCI-Lauf mit separatem
NNUE sind für die Revision `2026-12-02` lokal belegt. Windows-Ausführung,
Installerabnahmen und Veröffentlichung bleiben offen. [Offline-Ressourcenprüfung](../reports/2026-12-04_W02-W08-W12-offline-ressourcenpruefung.md)

## Zielkanal

GitHub Releases mit pro Plattform signierten/validierten Paketen, Hashes, klaren Versionsnummern und nachvollziehbarem Quellstand. Website verlinkt dasselbe Release. Erst *danach* WinGet-Community-Repository und Homebrew-Tap.

## Windows

Installer-Technologie noch zu entscheiden (z. B. MSI/WiX vs. Inno Setup; jeweilige Lizenz gesondert). Unterstützte Architektur x64 zuerst; nachgewiesene Install/Uninstall/Upgrade/AV-Reputation. WinGet-Manifeste mit **realen** `InstallerUrl`, SHA256, Version, Scope, Publisher und Programm-ID erstellen. Keine fiktiven Manifest-URLs committen.

Quelle: https://learn.microsoft.com/en-us/windows/package-manager/package/repository

## macOS

ARM64 und Intel getrennt verifizieren oder Universal-Binary entscheiden; Tk/Python-Runtime und lokale UCI-Binaries benötigen Architekturkompatibilität. Signierung und Notarisierung für vertrauenswürdige Distribution prüfen; Apple-Developer-Program-Kosten berücksichtigen. Eigener Tap als Plan `n05a-design/homebrew-apps`, Cask erst mit realem DMG/ZIP und Hash. Keine automatische Veröffentlichung ohne Freigabe.

Quelle: https://docs.brew.sh/How-to-Create-and-Maintain-a-Tap ; https://developer.apple.com/developer-id/

## Linux

Headless-Core, Quellstart und gegebenenfalls AppImage/Flatpak mit getrenntem Release-Gate; zuerst Kompatibilität nachweisen. Kein gefaktes vollständiges Linux-Paket.

## Release-Gates

- Verifiziertes Tag, Commit, Checksums, Signaturen, Quellen/BOM und Notices.
- Ein vollständiger Installer je freigegebener Zielplattform mit App-Laufzeit, Stockfish 19 und NNUE, exakt 20.000 Lichess-Rätseln sowie freigegebenen Originalassets. Diagnose des Lieferbestands anhand des Artefaktmanifests.
- Saubere Zielmaschine mit deaktiviertem Netz, ohne Vorinstallation und mit leerem Profil. Installation, Erststart, Bot-Partie, Analyse, vollständigen Rätselkatalog und reguläre Funktionen prüfen. Upgrade, Wiederherstellung und Deinstallation separat verifizieren. LM Studio darf fehlen.
- macOS Gatekeeper, Windows SmartScreen / Installer-Sicherheit, Launch der getrennt gelieferten Engine.
- README, Changelog, Release Notes und Screenshot-Belege korrespondieren exakt mit dem Build.
- Schrift-/Grafikrechte, lokale Logs ohne PII, keine unpublizierten OneDrive-Daten.
- Owner bestätigt das erste öffentliche fertige Produkt-Release separat (**PUBLIC RELEASE APPROVED**).

## Kein Packaging in Foundation F0

`packaging/*` enthält Pläne für Installer und Paketmanager. Das separat lokal
baubare Python-Wheel dient der Entwicklerprüfung. Die Reihenfolge der
ausstehenden Abnahmen steht in der [aktuellen Roadmap](../roadmap/ROADMAP.md).

## Lieferkette und Signaturentscheidung · Auftrag II

| Ziel | Technischer Nachweis vor Freigabe | Verantwortung und Kostenhinweis |
| --- | --- | --- |
| Python-Entwicklungsartefakte | Gepinnte Buildumgebung, SHA-256 für sdist/Wheel, Wheel allein aus sdist bauen und in leerer Zielumgebung installieren. Paketmetadaten, Third-Party Notices, Ressourcen und Einstiegspunkte prüfen. | Entwicklung und Review. Der API-/Wheel-Test ersetzt keine native Installation. |
| Windows x64 | Zuerst portable lokale Kandidatur und danach Installer vergleichen. App-, Tk- und freigegebene Engine-Binaries prüfen. Bei Authenticode Zeitstempel, Zertifikatskette, Publisher, Install/Upgrade/Uninstall und SmartScreen auf sauberem Zielgerät belegen. | Owner wählt Vertrieb und Identität. Azure Artifact Signing nennt 9,99 USD/Monat für Basic. Eignung als Privatperson in EU sowie der konkrete Zertifikatstyp sind gesondert zu prüfen. [Microsoft Optionen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) · [Preisstufen](https://learn.microsoft.com/en-us/azure/artifact-signing/how-to-change-sku) |
| macOS | ARM64 und gegebenenfalls Intel. Eingebettete Binaries signieren, passenden Developer-ID-Typ verwenden, notarisieren, Ticket anheften und mit Gatekeeper auf sauberem Rechner prüfen. | Account Holder und Release-Verantwortung. Apple nennt 99 USD/Jahr bzw. regionale Konditionen. [Developer ID](https://developer.apple.com/developer-id/) · [Mitgliedschaft](https://developer.apple.com/help/account/membership/program-enrollment) |
| Linux | Python-/Tk-Matrix, native Graphik und Profilpfad in Zielumgebung. AppImage/Flatpak und deren Berechtigungen erst nach Wahl des Pakets. Prüfsumme und gegebenenfalls Distributionssignatur. | Release-Verantwortung nach Wahl der Zieldistribution. |
| GitHub/Katalog | Pro Artefakt Quelle, Buildwerkzeuge, SHA-256, Lizenzbestandteile und SBOM an exakten Commit binden. Attestierung in getrenntem Release-Workflow mit minimalen Rechten und manueller Freigabe prüfen. WinGet/Homebrew erst mit realen URLs und Hashes. | Owner gibt Version, Veröffentlichungsweg und Identität frei. Signaturschlüssel gehören zum freigegebenen Schutzdienst, Zugriff und Rotation werden separat vergeben. [GitHub-Attestierungen](https://docs.github.com/en/actions/concepts/security/artifact-attestations) |

Für Upgrade-Tests ein älteres anonymisiertes Schema jeweils mit und ohne aktive Partie, freigegebene Engine, Trainingshistorie und abgebrochenen Schreibvorgang vorbereiten. Prüfen: Altprofil sichern, neue Version starten, Migration und Wiederaufnahme belegen, bei Fehler einen dokumentierten Restore durchführen. Danach Uninstall testen und den Verbleib freiwillig erhaltener Profil-/Backupdaten beschreiben. Es gibt derzeit lokale Python-Build-Nachweise. Installer, echte Signaturen, Attestierungen und öffentliche Release-Artefakte stehen aus.
