# ADR-001 – Stockfish 19 und Lizenzarchitektur

**Produktentscheidung: DECIDED am 02.12.2026 durch den Inhaber. Konkrete Vertriebsform: Lizenzprüfung offen.**

Chess & Chains wird als kostenloses Komplettpaket mit Stockfish 19 und dem
erforderlichen NNUE ausgeliefert. Die Engine startet lokal als austauschbarer
UCI-Prozess. Ein frisches Profil kann unmittelbar offline gegen die Engine
spielen und mit ihr analysieren. Der Lieferumfang enthält das zur
Zielarchitektur passende Binary. Ein eingebettetes NNUE erfüllt die
Laufzeitanforderung, sofern der Offline-Test seine Nutzung belegt. Das passende
Netz gehört auch zum vollständigen Quell-/Buildbestand.

Gepinnt sind der offizielle Tag `sf_19` und der Quellcommit
`edb0d9db6731067ec50ce619ff372b463bc4dd5d`. Der eigene Regelkern und die
bestehenden MPL-2.0-Hinweise bleiben die Quellcode-Basis. Stockfish wird unter
GPLv3 mit den zugehörigen Lizenz- und Urheberhinweisen geführt.
`python-chess` ist weiterhin keine Runtime-Abhängigkeit.

Der Inhaber gibt Ressourcenintegration und Packaging-Vorbereitung frei.
Push und PR dieses Auftrags sind nach erfolgreicher Lizenz- und
Integritätsprüfung freigegeben. Vor der Weitergabe von Stockfish-Artefakten
ist die konkrete Vertriebsform fachkundig zu prüfen. Das umfasst insbesondere
die Einordnung als Aggregat oder kombinierte Arbeit, gegebenenfalls MPL
§ 3.3, NNUE- und Trainingsdaten-Provenienz, Build-/Installationsinformationen
sowie die Pflichten aus GPLv3 §§ 4–6. UCI allein beantwortet diese Fragen
nicht. Q-001 bleibt für die konkrete lizenzrechtliche Einordnung offen.
Q-002 ist entschieden. Das erste öffentliche Produkt-Release erfordert eine
eigene Owner-Freigabe.

Für jedes online weitergegebene Binary wird der vollständige korrespondierende
Quellbestand an die ausgelieferte Version und Architektur gebunden. Der
Download nennt den kostenfreien, gleichwertigen Quellenzugang gemäß dem
vorgesehenen GPLv3-§-6(d)-Weg und die mitgelieferten Lizenztexte/Notices.
Details stehen in der [Lizenzstrategie](../legal/LICENSE_STRATEGY.md).

## Entscheidungshistorie

- 20.11.2026: Externer UCI-Prozess als Implementierungsrichtung, eigener
  MPL-2.0-Regelkern und Prüfung eines GPL-konformen Gesamtvertriebs.
- 28.11.2026: IV-A erlaubte den isolierten Download und die lokale Prüfung
  von Stockfish 19 auf macOS. [Technische IV-A-Abnahme](../reports/2026-11-28_IV-A-stockfish-integration-compliance.md)
- 02.12.2026: Ein vollständiger Installer je freigegebener Zielplattform ist
  verbindlich. Die früheren Optionen mit separater Engine-Installation oder
  benutzerbereitgestellter Engine erfüllen die Produktabnahme nicht.

[Stockfish 19](https://github.com/official-stockfish/Stockfish/releases/tag/sf_19) ·
[GPLv3](https://www.gnu.org/licenses/gpl-3.0.en.html) ·
[Mozilla zu MPL und GPL](https://www.mozilla.org/en-US/MPL/2.0/combining-mpl-and-gpl/)
