# Study & Position Tools

## Basis und Speichergrenzen

VI beginnt bei `bc8879348ed6d7d65b6b33a2c582f075cea59681`
auf `codex/study-position-tools`. PR #29 integriert Connected Learning in
SQLite V11. PR #30 integriert Tk-Ressourcenverwaltung und Laufzeitmessung.
Der Main-Lauf 46217106789 bestand mit 14/14 Jobs und dem Inventar von
505 Tests. Die offenen V-Details bleiben im Funktionsinventar.
[Funktionsinventar](../roadmap/FUNCTIONAL_CORE.md) · [Main-CI](https://github.com/n05a-design/chess-and-chains/actions/runs/46217106789)

Positionen, Studien und Repertoires verwenden die Profildatenbank und deren
bestehenden Lock, Migrations- und Backupablauf. V12 ist für gespeicherte
Positionsentwürfe vorgesehen. Studien erhalten getrennte stabile IDs für
Studie, Partie und Knoten. Die Bibliothek liest zunächst Metadaten, die
Knoten gehören zur geöffneten Partie. Studienänderungen und gespeicherte
Positionen benötigen einen Revisionsvergleich. Der Öffnungsindex ist aus
den autoritativen Quellpartien reproduzierbar. Abgeleitete Lernziele
bleiben als versionierte Übungen über den bestehenden V-Vertrag lösbar.
V12 wird erst mit der Speicherung der Positionsentwürfe eingeführt.
[Datenvertrag](DATA_CONTRACTS.md) · [Connected Learning](CONNECTED_LEARNING_CONTRACT.md)

## Identitäten

- `PositionPath` bindet eine kanonische Start-FEN an die vollständige
  UCI-Folge. Der SHA-256-Fingerabdruck enthält auch die FEN-Zähler.
  Das Replay und die Zugprüfung verwenden `ChessGame`.
- `opening_position_key` serialisiert den Core-Wiederholungsschlüssel.
  Er umfasst Brett, Seite, Rochaderechte und die tatsächlich mögliche
  en-passant-Aufnahme. Zähler und Vorgeschichte gehören zum jeweiligen
  Spielpfad. Transpositionen können denselben Eröffnungsschlüssel teilen.
- `stable_source_key` rahmt Quelltyp, stabile Quell-ID und Anker.
  `PuzzleKey.personal` bleibt die Aufgabenidentität mit Inhaltsrevision.
  Studienknoten haben eigene IDs, einschließlich bei gleichen Stellungen.
- Der Opening Explorer liest ausschließlich lokale Partien, nicht archivierte
  Studien und Repertoirekanten aus ihren bestehenden Repositories. Eine
  Studienquelle enthält stabile Spiel- und Knoten-IDs; `StudyRepository.find_game`
  löst die zugehörige Bibliotheksstudie auf, bevor der vorhandene Editor die
  betreffende Zugfolge lädt. Repertoiretranspositionen bleiben über
  `opening_position_key` verknüpft und speichern Priorität an der jeweiligen
  ausgehenden Kante.

## Grenzen

Der Studienpfad umfasst höchstens 4.096 Halbzüge. Der vorhandene
Analyseeinstieg akzeptiert höchstens 512 Halbzüge pro Request.
Längere Pfade werden bei Analysebedarf ausdrücklich abgelehnt.
Die Parsergrenzen aus VI-C und die tatsächlich verwendeten
Speicherformate werden mit den jeweiligen Arbeitspaketen ergänzt.

## Glide

Die aktive Desktop-Integration verwendet Glide Shell 0.13.0 und Bento 0.5.2
gemäß [Integrationsmanifest](../../GLIDE_INTEGRATION_MANIFEST.json). Neue
Anwendungsbefehle und Ansichtsdaten erhalten ihre fachlichen Identitäten im
Headless-Code; die Präsentation konsumiert diese Verträge ohne eine zweite
Schach- oder Speicherschicht. Frühere Upstream-Vergleiche stehen als
historische Planung in [Bento-Readiness](BENTO_INTEGRATION_READINESS.md).

## Positionseditor und V12

Der Menüpunkt **Positionseditor** öffnet eine Kopie der aktuellen oder
archivierten Stellung. Brettaktionen und Metadaten verwenden die lokale
Entwurfshistorie. Die FEN-Text- und Dateieingabe akzeptiert eine ASCII-Zeile
mit optionalem BOM bis 4 KiB. Der Editor begrenzt Zähler auf 1.000.000 und
meldet Materialgrenzen und widersprüchliche en-passant-Zähler. Regelprüfung,
Terminalität und frühere Erreichbarkeit bleiben getrennt.

`saved_positions` speichert eine kanonische Entwurfszeile, ID, Revision,
Titel, Notiz und optionalen Quellhinweis. Die Zeile kann eine unvollständige
Stellung darstellen. Nur validierte Stellungen verlassen den Editor als
FEN-Datei. CAS schützt Änderungs- und Löschvorgänge. Die Regelprüfung läuft
vor Spiel, Analyse oder Trainingsübergabe.

Neue lokale Mattaufgaben verwenden denselben V-Lösungsspeicher, dessen
Regelbeweis und `PuzzleKey`. Die Quelle trägt eine typisierte Standort-ID
und eine optionale Revision. Archivaufgaben behalten ihr Schema und ihre
IDs. Es gibt keine künstliche Archivpartie für eine lokale Stellung.
Die Sicherungsprüfung validiert auch Entwürfe und die neuen Aufgabenquellen.

## Studien-PGN

Studien-PGN besitzt einen eigenen Lexer mit Spielnummer, Zeile und Spalte
für Diagnose. Mehrere Partien, UTF-8 mit BOM, Varianten und geordnete
Annotationen bleiben erhalten. Der Archivparser bleibt für lineare PGN
zuständig. Ein RAV startet am Parent des vorherigen Zugs. Engine- oder
Uhrdirektiven bleiben PGN-Text. Numerische NAGs bleiben erhalten,
Kurzformen normalisieren zu ihren numerischen Codes.

Das Standardbudget umfasst 16 MiB, 1.000 Partien, 100.000 Knoten gesamt,
20.000 je Partie, 128 verschachtelte Varianten, 750.000 Tokens und
8 MiB Kommentartext. Pro Tag gelten 4 KiB und pro Kommentar 64 KiB.
Der Import liefert vollständig validierte Spiele vor einem Fehler als
Vorschau. Semantischer Export normalisiert Headerreihenfolge, SAN,
Zugnummern und Leerraum. Enthält ein Zeilenkommentar eine schließende
Klammer in geschweifter Form, bleibt er ein Zeilenkommentar. Bei
mehrzeiligen Kommentaren mit demselben Zeichen verlangt der Export
eine Änderung, damit kein Text verloren geht.

## Repertoire-Export und Profilbackup · Auftrag II

Der Repertoire-Export schreibt bis zu 200 begrenzte, zyklensichere Linien
als tatsächliche PGN-Varianten. Der Studien-Parser liest sie mit Titel
und legalen Halbzügen wieder ein. Gemeinsame Präfixe bilden
gemeinsame Baumknoten. Die PGN-Tags verwenden dieselbe
Sonderzeichenbehandlung wie der Studienexport. Das Profilbackup erhält
die graphbasierte Herkunft, Rollen und Notizen. Im PGN kann dieselbe
Stellung unter mehreren Zugfolgen erscheinen. Jeder exportierte Pfad
behält seine lokal erreichbaren Fortsetzungen innerhalb der gemeinsamen
Grenzen von 200 Linien und 20.000 Studienknoten. Bei Erreichen einer
Grenze haben die höher priorisierten Pfade Vorrang. Eine Wiederholung
derselben Position innerhalb eines einzelnen Pfads beendet dessen
Fortsetzung. Der [Rundlauf](../../tests/test_openings.py) deckt sechs
Zugfolgen zur selben Stellung, die Variantengrenze und einen Zyklus ab.

Der Repertoirehinweis steht im ergänzenden PGN-Tag
`RepertoireNotice`. Die Zeilen des Repertoire-Zugtexts haben höchstens
79 Zeichen. Studien-PGN und der daraus berechnete Inhaltsschlüssel
behalten ihre bisherige Darstellung.
