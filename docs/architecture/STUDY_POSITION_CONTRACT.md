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

## Grenzen

Der Studienpfad umfasst höchstens 4.096 Halbzüge. Der vorhandene
Analyseeinstieg akzeptiert höchstens 512 Halbzüge pro Request.
Längere Pfade werden bei Analysebedarf ausdrücklich abgelehnt.
Die Parsergrenzen aus VI-C und die tatsächlich verwendeten
Speicherformate werden mit den jeweiligen Arbeitspaketen ergänzt.

## Glide

Der Abgleich bestätigte Glide Main `e8eee591` und den offenen PR #201 bei
`a5662506`. Bento 0.4.0 benötigt Shell 0.11.0. Die vorhandene Desktop-App
verwendet die eingefrorene Shell 0.6.2. Neue Anwendungsbefehle und
Ansichtsdaten erhalten ihre fachlichen Identitäten im Headless-Code.
[Bento-Stand](BENTO_INTEGRATION_READINESS.md) · [Upstream-PR](https://github.com/n05a-design/glide-to-do/pull/201)
