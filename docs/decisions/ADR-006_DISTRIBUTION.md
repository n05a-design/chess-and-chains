# ADR-006 – Repository, Ressourcen und Produkt-Releases

**Produktstrategie: DECIDED am 02.12.2026 durch den Inhaber. Zielplattformen und Erstveröffentlichung: separat offen.**

Chess & Chains wird als vollständiges, eigenständiges und kostenloses
Software-Komplettpaket vertrieben. GitHub ist der kanonische Entwicklungs-
und Distributionsort. Der hauseigene Software-Katalog verlinkt später auf
die freigegebenen Produkt-Releases.

## Quellbestand und Build-Ressourcen

- Git enthält den vollständigen App-Quellcode, die Build-Skripte, freigegebene
  editierbare Figuren-, Brett- und Markenmaster und Laufzeitassets sowie
  Lizenztexte, Drittkomponentenhinweise, Ressourcenmanifest und Prüfsummen.
- Große, unveränderlich versionierte Build-Eingaben werden als GitHub Release
  Assets in eigenen Ressourcen-Releases geführt. Sie erhalten Tags nach
  `resources-<revision>`, genaue Dateinamen und SHA-256 im Git-Bestand.
  Dazu zählen die Stockfish-Archive, passende Quellen und NNUE-Ressourcen,
  das vollständige Lichess-20k-Paket und der gepinnte CC0-Snapshot für
  dessen Reproduktion. Ressourcenpublikation unterliegt der jeweiligen
  Lizenz- und Integritätsprüfung. Der Produktkanal verwendet separate Tags.
- OneDrive enthält die vollständige physische Kopie des Build-Bestands
  einschließlich Rechtehinweisen und editierbarer Originale. Die
  Vollständigkeit wird am vorgesehenen Quellstand und anhand der Prüfsummen
  geprüft. Ein für Offline-Builds verwendeter Ordner muss vollständig lokal
  verfügbar sein.
- Git LFS wurde geprüft. Die Abhängigkeit von Speicher-/Bandbreitenbudget
  und LFS-Client ist für diese Build-Eingaben ungünstig. GitHub Release Assets
  haben ein Limit von unter 2 GiB pro Datei. Für veröffentlichte
  Ressourcenversionen sind geschützte, unveränderliche Releases vorgesehen.
  Quellen und Binärdateien bleiben gemeinsam verfügbar, solange die
  Binärdateien angeboten werden.
  [GitHub Release Assets](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) ·
  [Git LFS-Abrechnung](https://docs.github.com/en/billing/concepts/product-billing/git-lfs)

## Produktpakete

Jede freigegebene Kombination aus Betriebssystem und Architektur erhält
ein vollständiges Installationspaket einschließlich App-Laufzeit, Stockfish
19 mit NNUE, `lichess-core-20k`, freigegebenen Originalassets und
Lizenz-/Quellenhinweisen. Auf einem sauberen Zielsystem müssen der Erststart,
Bot-Partie, Analyse, Rätselkatalog und sämtliche regulären Produktfunktionen
ohne Netz, externe Engine, zusätzliche Puzzle-Installation oder
vorhandenes Profil funktionieren. Local Chess Coach mit LM Studio bleibt
optional.

Der Start prüft und registriert die mitgelieferte Engine aus dem aktuellen
Installationsordner asynchron. Ein verschobenes Paket kann eine gespeicherte
Bot-Partie fortsetzen, wenn die freigegebene Binärdatei, die Prüfwerte der
Bewertungsressourcen und die wirksame Konfiguration identisch sind. Die
historische Referenz bleibt für die Herkunft der Partie erhalten. Bei
abweichender Engine gilt der Bestätigungsvertrag der Sitzungswiederherstellung.
Eine bewusst gewählte gültige externe Engine bleibt auswählbar. Das
Produktpaket bietet keinen Entwicklungs-Mock als Ersatz.

Zielplattformen und Paketformate werden je Abnahme festgelegt (Q-007).
WinGet und Homebrew folgen erst auf verifizierte öffentliche
Produktartefakte. Die erste öffentliche Veröffentlichung eines fertigen
Produkt-Releases erfordert eine separate Owner-Freigabe.

[Release-Strategie und Abnahme](../release/RELEASE_STRATEGY.md) ·
[Engine](ADR-001_ENGINE_LICENSE.md) ·
[Rätsel](ADR-003_PUZZLE_POLICY.md) ·
[Assets](ADR-005_BRAND_ASSETS.md)
