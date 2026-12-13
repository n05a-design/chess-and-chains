# GitHub-Projektseite und spätere Veröffentlichung

## Entscheidung des Inhabers (20.11.2026)

Auf GitHub wird entwickelt und erklärt, wie die fertige App funktionieren soll. [Englische README](../../README.md) und [deutsche README](../../README.de.md) zeigen Zielbild und aktuellen Entwicklungsstand. Nach Fertigstellung und Freigabe erscheint die App auf GitHub sowie im hauseigenen Software-Katalog kostenlos neben den anderen Programmen. Launch-Materialien werden erst zu einem späteren Zeitpunkt beauftragt. [Vertriebsentscheidung](../decisions/ADR-006_DISTRIBUTION.md)

## Aktive Entwicklungskommunikation (PQ12)

Die Kurzbeschreibung in Deutsch und Englisch steht im [Presskit](../../marketing/presskit/README.md).
Sie beschreibt den tatsächlich verfügbaren Funktionsumfang von V.0.4.1 und
der vollständigen privaten Offline-Pakete. Logo 03 und echte PQ12-Aufnahmen
bilden die aktuelle [Marketing-Grundlage](../../marketing/README.md).
Die nachfolgenden Entwürfe dokumentieren die Historie.

## GitHub About (EN) – ursprünglicher Vorschlag, für öffentliche Nutzung zu konkret

`Chess & Chains — a planned free, offline-first desktop chess and tactical puzzle app with customizable SVG boards and local engines.`

Der Entwurf beschreibt den damaligen Zielzustand. Die spätere Entscheidung zum
kostenlosen offiziellen Vertrieb ist oben dokumentiert.

## GitHub About, Topics und SEO (W04-Vorschlag)

**GitHub About (EN):** `An early-stage Python desktop project exploring focused chess and tactical practice. No playable app or downloads yet.`

**Topics:** `chess`, `python`, `desktop-app`, `game-development`. Keine
Engine-, GUI-Toolkit- oder Offline-Funktions-Tags, bevor diese im Produkt
implementiert und belegt sind.

**SEO-Titel:** `Chess & Chains — Python Desktop Chess Project`

**SEO-Beschreibung (EN):** `An early-stage project exploring focused desktop chess and tactical practice. The repository currently contains planning documents, not a playable app.`

**SEO-Beschreibung (DE):** `Ein frühes Python-Desktop-Projekt für fokussiertes Schach und Taktiktraining. Das Repository enthält derzeit Planungsdokumente, noch keine spielbare App.`

## Frühere Topics-Ideen (nicht als Produktfakten verwenden)

`chess`, `offline-first`, `python`, `desktop-app`, `uci`, `stockfish`, `chess-puzzles`, `open-source`, `svg`, `tkinter` – `stockfish` / `tkinter` erst nach tatsächlicher Nutzung als aktives Feature ggf. setzen.

## Frühere Kurzbeschreibung (DE; noch zu konkret)

**Chess & Chains** entsteht als kostenloses Open-Source-Schachprojekt: individuelle SVG-Gestaltung, lokale Computergegner und anspruchsvolle Offline-Schachrätsel. Die Entwicklung befindet sich noch in der Planungsphase.

Auch diese Vorabfassung verspricht Verfügbarkeit/Vertriebsmerkmale, die
Lizenz- und Umsetzungs-Gates vorerst offen lassen. Die neue W04-Kurzfassung
steht im W04-Vorabtext unten.

## Claim-Optionen (noch offen)

1. `Play. Think. Connect.`
2. `Every move has a story.`
3. `Your board. Your challenge.`

Keine Claims als markenrechtlich freigegeben betrachten. Für Webseite vorbereiten: Hero, Featureübersicht mit Status, Screenshots ausschließlich eigener realer Builds, FAQ zur echten Offlinefähigkeit, eindeutige Download- und Lizenzpfade, Credits/Impressum-Daten nach Owner-Rechtsträgerentscheidung.

## Launch-Gate

Keine Downloadbuttons zu nicht vorhandenen Artefakten, keine 100%-Offline-/Rating-/Performance-Claims ohne Tests, keine Produktfotos als angebliche echte Anwendung solange nur Mockups vorliegen. AI-Unterstützung nach Transparenzpolitik dokumentieren.

## W04-Vorabtext (2026-11-20; nur Vorschlag)

**EN:** Chess & Chains is an early Python desktop project exploring focused
chess, tactical practice and customizable boards. The repository currently
contains a planning scaffold, not a playable app or a download.

**DE:** Chess & Chains ist ein frühes Python-Desktop-Projekt für fokussiertes
Schach, Taktiktraining und anpassbare Bretter. Das Repository enthält derzeit
ein Planungs-Grundgerüst, noch keine spielbare App und keinen Download.

Diese Formulierungen behaupten weder bereits verfügbare Offline-Funktionen noch
Engine-/Ratingqualität oder Markenfreigabe. Erst nach realen Tests und
Owner-Freigabe an den Implementierungsstand anpassen.

## Entwicklungskommunikation · Entwurf vom 30.11.2026

**DE · Kurztext:** Chess & Chains ist ein Desktop-Projekt für lokales Schach und Taktiktraining. Spiele zu zweit am selben Rechner, untersuche Stellungen und setze deine Lernkette nach einer Pause fort. Partien und Lernfortschritt werden lokal gespeichert. Der aktuelle Stand dient der Entwicklung und Prüfung.

**EN · Short copy:** Chess & Chains is a desktop project for local chess and tactical practice. Play together on one computer, explore positions and pick up a training chain after a break. Games and progress are stored locally. The current build is for development and testing.

**Web-Metadaten:** Titel „Chess & Chains – Schach und Training am Desktop“ / “Chess & Chains – Desktop chess and tactical practice”. Die jeweiligen Kurztexte dienen als Entwurf für die Description. Verweise führen zum [Quellprojekt](https://github.com/n05a-design/chess-and-chains) und seiner Dokumentation.

### Website und FAQ

- **Wo liegen meine Partien?** Die Anwendung speichert Partien und Fortschritt in einem lokalen Profil. Hauptvarianten lassen sich über PGN austauschen, kommentierte Varianten über die Studienbibliothek.
- **Kann ich gegen einen Computer spielen?** Der Entwicklungsstand unterstützt eine lokal zugelassene UCI-Engine. Ein sofort spielbereiter Offline-Gegner nach vollständiger Installation ist ein Release-Ziel mit separatem Engine-Vertriebsgate.
- **Welche Systeme sind vorgesehen?** Windows und macOS sind Zielplattformen. Linux wird im Entwicklungsprozess geprüft. Installations- und Freigabestatus je Plattform folgen den veröffentlichten Release-Nachweisen.
- **Wie melde ich einen Fehler?** Im Quellprojekt den reproduzierbaren Ablauf, Betriebssystem und Versionsnummer angeben. Nur selbst erstellte oder bereinigte PGNs anhängen.

### Entwurf für spätere Kommunikation

| Material | Inhalt | Freigabegrundlage |
| --- | --- | --- |
| Changelog-/Release-Kopie | Bereitgestellte Funktionen, geprüfte Plattformen, Migration, bekannte Grenzen | Exakte getestete Version und öffentliche Release-Freigabe |
| Katalogseite | Kurztexte, Datenhaltung, Dokumentation und Hilfe | [Neutraler Katalogdatensatz](CATALOG_DRAFT.json), Zielvertrag, Asset- und Produktfreigabe |
| Screenshots | Eigenes Brett im Licht-/Dunkeltheme, eigene Analyse und reale Lernkette | Laufender freigegebener Build, Version, Plattform, UI-Skalierung und Rechte im Assetregister |
| Support-Vorlage | Fehlerpfad, erwartetes Ergebnis, Dateiformat, keine privaten Profildaten | Bestehende GitHub-Issue-Vorlage |
