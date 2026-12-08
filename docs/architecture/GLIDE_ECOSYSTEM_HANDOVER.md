# Glide-Integration · Historische Übergabe für Auftrag VIII

## Aktueller Integrationsstand

Aktive Kombination seit PR #74: Glide Shell 0.13.3 und Glide Bento 0.5.6 (zuvor E07-B/P1.3: 0.13.0 / 0.5.2); die Pins und Herkunft stehen im [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json) und der Umsetzung im [E07-B-Bericht](../reports/2026-11-30_E07B-glide-integration.md). Das Konsolidierungsaudit begann auf `main` `8b4ae29932b7` mit V.0.4.0; PR #46 integrierte V.0.4.1. Der Dokumentations-Follow-up PR #47 ist in `main` bei `ae8cd3796ef3d96ae4838056337ada8f284acdfc` integriert; Main-CI bestand 20/20 Jobs. PR #40 und die späteren Main-Läufe sind in der [Roadmap](../roadmap/ROADMAP.md) und im [Konsolidierungsbericht](../reports/2026-12-04_W00-W12-consolidation-audit.md) verzeichnet. Automatisierte CI ist kein Ersatz für Owner-, native UI-, Barrierefreiheits- oder Releaseabnahme.

Die folgenden Architektur- und Upstream-Notizen halten den **historischen
Planungsstand vom 30.11.2026** fest. Shell 0.6.2, die damals nicht
integrierte Bento-Runtime und Auftrag VIII als künftige Migration sind
überholt; sie beschreiben nicht den aktuellen Projektstand und begründen
keinen neuen Framework-Änderungsauftrag.

## Historischer Planungsstand und Freigabe (30.11.2026)

Chess & Chains war zum damaligen Zeitpunkt der unveröffentlichte Entwicklungsstand **V.0.3.0** mit SQLite V15 und der integrierten **Glide Shell 0.6.2** aus Glide v1.0.2, Commit 7dcd8dc04366f88943fa17827882cef4d81421b8; Bento war noch nicht eingebunden. Die produktiven Ports und Nachweise aus VII+ waren seit Merge von PR #33 auf Chess-&-Chains-main bei 415c0d6 verfügbar. Produkt- und Release-Freigaben folgen ihren eigenen Gates. [PR #33](https://github.com/n05a-design/chess-and-chains/pull/33)

Beim lesenden GitHub-Abgleich am 30.11.2026 war Glide PR #201 in c2ffc358125b0596d9b89dc4bb6269dc136f30d9 gemergt. In diesem Commit stehen Shell 0.11.0 und Bento 0.4.1 mit Mindest-Shell 0.11.0. Der beobachtete Glide-main-Commit 93bd1124a8d5e275edbe3d09365154b9ce327049 enthält bereits Shell 0.12.0 und Bento 0.5.0 mit Mindest-Shell 0.12.0. Das direkt sichtbare neueste Glide-Release war v1.0.3 als Pre-Release. Versionskonstanten eines Commits belegen die Quellstände. Die Wahl der freigegebenen Kombination einschließlich Artefakt- und Prüfnachweis bleibt Gate für Auftrag VIII. [Glide PR #201](https://github.com/n05a-design/glide-to-do/pull/201) · [Beobachteter Glide-main-Commit](https://github.com/n05a-design/glide-to-do/commit/93bd1124a8d5e275edbe3d09365154b9ce327049) · [Glide-Releases](https://github.com/n05a-design/glide-to-do/releases)

## Integrationsmatrix

Shell- und Bento-Spalten beschreiben Zielverantwortungen für den Adapter. Die konkreten Framework-Aufrufe werden aus der freigegebenen Schnittstelle abgeleitet.

| Funktion | Chess & Chains | Shell | Bento | Schnittstelle | Status |
| --- | --- | --- | --- | --- | --- |
| Fenster, Lebensdauer, Dialoge, Benachrichtigungen | Partiestatus und Fehler, UCI-Shutdown | App-Host, Modalität, Fokus, Meldung | Statusdarstellung in Karten | AppHost, AfterScope, ApplicationError und SHUTDOWN_SEQUENCE | Legacy-Host eingebunden |
| Navigation, Menüs, Kontextaktionen, Tastatur | Routen, Entitäts-IDs, Verfügbarkeit, Aktionen | Navigation, Fokus, Menü und Kürzel | Aktionen auf Karten und Tabellen | ApplicationBus, CommandId, AppRoute, NavigationState | 32 registrierte Commands, produktive Zuordnung einzeln prüfen |
| Einstellungen | Partiemodus, Uhr, Engine, Profile, Brettpräferenzen | gemeinsame Fenster-, Darstellungs- und Spracheinstellungen | konsumiert Darstellung | Settings, DataLayout, vorhandene Shell-Geometrie | Legacy vorhanden, Feldzuordnung offen |
| Themes, Layout, Symbole und Ressourcen | Chess-&-Chains-Brand, Figurensätze, Provenienz | Tokens, Layoutregeln, Icon-Katalog und Ressourcenauflösung | Darstellung mit Shell-Tokens | Assetregister, Renderer, Designvertrag | freigegebene Masters vorhanden, Adapter offen |
| Rendering und Cache | Brettgeometrie, Figuren, Markierungen, fachlicher Analyse-Cache | Rendering-Infrastruktur und allgemeine Cache-Grenzen | Karten- und Diagramm-Rendering | immutable Ansichtsdaten, BoardCanvas, PositionPath-Identität | Messung über Ziel-API offen |
| Brett, Auswahl, letzter Zug, Schach | GameController, legale Züge, Promotion, Auswahl und Orientierung im Präsentationsadapter | Fokus und alternative Eingabe | Einbettung der Brettkomponente prüfen | GameView, Move, Brettadapter, Textbrett | Fachpfad vorhanden |
| Zugliste, Schlagfiguren, Uhr, Spieler und Verlauf | Historie, CapturedMaterial, ClockTimeline, Replay | Navigation und Eingabegesten | Zug- und Status-Komponenten | GameView, GameSessionSnapshot, GameTimeline | Fachpfad vorhanden |
| Engine und Analyse | UCI-Prozess, Cancel, Ergebnisse, Cache, Stellungspfad | Lifecycle und Fehlermeldung | Analyseverlauf und Varianten | AnalysisService und AnalysisReport | Protokolltests vorhanden, Zieladapter offen |
| Chains, Training, Studien und Bibliothek | Lernregeln, Revisionen, Suche, Checkpoint, CAS | Routen, Navigation und Dialoge | Tabellen, Karten, Kennzahlen und Diagramme | TrainingSessionView, LearningStatistics, DashboardView, StudyTreeView, LibraryPage | DTOs vorhanden, Bento-Abnahme offen |

Die Maßgabe für Anwendung, Storage und UCI steht in der [Architektur](ARCHITECTURE.md). Fachdaten für Darstellungen stehen im [Bento-Vertrag](BENTO_INTEGRATION_READINESS.md). Der VII+-Stand dokumentiert Produkt- und Adapterabdeckung in der [Original-Traceability](../qa/PRODUCT_INTEGRITY_MATRIX.md) und der [Workflow-Abnahme](../qa/PRODUCT_WORKFLOW_ACCEPTANCE.md).

## Integrationsroadmap

Aufwand ist eine grobe Planungsschätzung. K bedeutet höchstens ein Arbeitstag, M ein bis drei Tage und L mehrere Tage oder plattformabhängige Abnahme.

| Schritt | Voraussetzung und Abhängigkeit | Komponenten | Risiko und Aufwand | Prüfung und Abnahme |
| --- | --- | --- | --- | --- |
| 1. Shell auswählen | Freigabe des Inhabers, ADR-002 fortschreiben | Upstream-Tag, Commit, Manifest, Importwerkzeug | Drift oder nicht reproduzierbare Ressourcen, K | Herkunft, Hashes und Selftest dokumentieren |
| 2. Bento auswählen | Schritt 1 und freigegebene Releasebasis | Bento-Paket, Lizenz und Mindest-Shell | Versionsmismatch, K | Version und Lizenz aus konkretem Quellstand, Kompatibilitätscheck ausführen |
| 3. Kompatibilität prüfen | 1–2 | Python/Tk-Matrix, öffentliche Ports und Imports | verschwundene Aufrufe und leise Fallbacks, M | Bestand gegen dokumentierte öffentliche API prüfen, Liste belegter API-Gaps |
| 4. Gemeinsame Architektur integrieren | 3 | AppHost, Lifecycle-Adapter, ApplicationBus | zweiter Tk-Root, hängende Engine oder Dialoge, L | ein Root, deterministisches Schließen, Headless-Domänentests und Fixtures grün |
| 5. Designsystem anbinden | 4 und freigegebene Tokens | Theme, Typografie, Spacing, Brett/Marke | Kontrast und Skalierungsregression, M | Theme-/Kontrastmatrix und Sichtprüfung |
| 6. Navigation anbinden | 4 | AppRoute, Entitäts-ID, Zurück-/Abbruchverhalten, Menüs | falsche Entität oder stale Revision, M | Deep Link, Escape, Zurück und CAS-Konflikt nativ belegen |
| 7. Einstellungen übernehmen | 4, konkrete Datenmigration | Settings, DataLayout, Optionen nach Profil | Präferenzverlust oder Datenpfadwechsel, M | wiederholbare Migration und Rollback mit anonymen Altprofil-Fixtures |
| 8. Symbolbibliothek anbinden | 5 | Menü-, Status- und Aktionssymbole, eigene Master | schwache Erkennbarkeit und Lizenzdrift, K | Kontrast, DPI, Assets und Provenienz prüfen |
| 9. Fachkomponenten verbinden | 5–8 | Brett, Uhr, Zugliste, Analyse, Training, Studien und Bibliothek | veraltete DTOs und Aktionen, L | produktive Zuordnung pro Action, Keyboard-/Maus-Parität und Revisionsprüfung |
| 10. Rendering/Cache anbinden | 9 und freigegebene Rendering-API | Brett, Figuren, Diagramme und Ressourcen | falsche Cache-Invalidierung, M | Theme-/DPI-/Ausrichtung-/Stellungswechsel messen und testen |
| 11. Ersetzte Adapter bereinigen | 9–10 und funktionale Parität | Tk-Widgets und Datentransformationen | gelöschter Fallback, M | alte Referenzen prüfen und rollbackfähige Commits erstellen |
| 12. Funktional prüfen | 11 | Regeln, UCI, Datenformate, Migration, 32 Commands | Regression oder Datenverlust, L | vollständige CI, Strict-Workflows mit genehmigten Artefakten und Altprofil-Restore |
| 13. Visuell prüfen | 11–12 | Shell-Navigation, fachliche Bento-Ansichten und Assets | Clipping, Fokus, falsche Farbe, M | Screenshots und native Interaktion in Light/Dark bei 100/150/200 % |
| 14. Plattformen prüfen | 12–13 | Windows, macOS und Linux gemäß Zielmatrix | Tk-, IME-, Screenreader-, Datei- und Standby-Unterschiede, L | automatisierte und menschliche Zielgerätetests mit Versionen, Rollen und Nachweisen |
| 15. Softwarekatalog vorbereiten | 14 und Katalogintegration freigegeben | Name, Metadaten, Kanal, Prüfsummen | widersprüchliche Downloadinformationen, K | Katalogeintrag gegen getestetes Artefakt prüfen, Veröffentlichung separat freigeben |
| 16. Versionen konsolidieren | 12–15 | Laufzeit, Paket, Manifest, SBOM und technische Verträge | auseinanderlaufende Versionen, K | Foundation-Prüfung, Wheel-Metadaten und eingefrorene Release-Stückliste |
| 17. Release vorbereiten | 14–16 und ADR-001/005/006 | Installer, Signatur, Lizenzen, Quellen und Wiederherstellung | unzulässige Engine-Distribution oder unbrauchbares Update, L | Install-/Update-/Uninstall-/Offline-Beleg, Lizenzprüfung und Inhaberfreigabe |

Die Schritte 1–11 hängen von der freigegebenen Shell-/Bento-Kombination ab. Unabhängig davon weiter bearbeitbar sind Regelreferenzen, Klassifikation toter Stellungen und Mattmöglichkeiten, produktive Command-Einzelnachweise, native IV-A/IV-B-Abnahme mit freigegebenen Artefakten und gespeicherte Profilmigrationen. Brettmotiv und Distribution benötigen ihre jeweiligen Inhaberentscheidungen. Die Roadmap plant diese Freigaben als Voraussetzungen.

## Konkrete API-Aufrufstellen · Quellabgleich Auftrag II

Der Abgleich bezieht sich auf den oben genannten Glide-main-Commit 93bd1124. Er beruht auf den Quellsignaturen, ohne Laden der Kandidaten zur Laufzeit.

| Aufrufstelle | Gepinnte Nutzung | Kandidat / erforderliche Prüfung |
| --- | --- | --- |
| Start und AppHost in der Tk-Anwendung | AppHost konfiguriert Preflight, Ready- und Fehlerpfade | Kandidat ergänzt den optionalen Parameter on_callback_error. Auf einem freigegebenen Stand Fehlerpfad, Single-Root und Shutdown separat nativ prüfen. |
| storage/paths.py | runtime_paths.platform_data_dir und Auflösung der Profilpfade | Öffentliche Signaturen in runtime_paths gleichen sich. Angelegte Profile, Unicode und Pfadzeiger auf jeder Zielplattform vergleichen. |
| storage/settings.py und ui/app.py | window_geometry.parse, clamp und format_geometry | Gleich benannte öffentliche Signaturen. Negative Koordinaten, zweite Arbeitsfläche und Reset nach Monitorwechsel prüfen. |
| ui/analysis_dialog.py und modale Editorpfade | modal_session.create_dialog und Tk-Owner | Native Fokus- und Modalitätsnachweise bei geschlossenem Elternfenster und Cancel. Ein Signaturvergleich dieser Dialogpfade steht separat aus. |
| application/study_tools.py und application/viewmodels.py | Neutrale DTOs für Messreihen, Zugvarianten und Status | Bento data.py zeigt Point, Series, Node, Edge und Span. Fehlende Messwerte und Reihenfolge vor Adapterbindung mit dokumentierten Kontrakttests absichern. |
| docs/marketing/CATALOG_DRAFT.json | Neutraler Produktdatensatz | Kandidat definiert glide-software-catalog Format 1, Product/Catalog und validierte Assets/URLs. Mapping und Upload erst nach Freigabe des Zielkatalogvertrags. |

Die Kompatibilitätsprüfung setzt einen vollständigen Symbol- und Verhaltenstest für Dialoge, Themes, Token, Icon-Ressourcen, Rendering und Cache voraus. Die Tabelle benennt die bereits eingesehenen APIs und lässt diese Befunde separat offen. [Upstream-Quellen](https://github.com/n05a-design/glide-to-do/tree/93bd1124a8d5e275edbe3d09365154b9ce327049/01_Repository/Glide/src/glide)
