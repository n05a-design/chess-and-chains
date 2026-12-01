# Lokales Marmorbrett in 3D

Der Browser-Prototyp stellt eine Partie für zwei Personen mit der vorhandenen
Schachdomäne und dem vorhandenen `GameController` dar. Das separate
Startskript öffnet einen Browser mit WebGL. Der Python-Prozess lauscht
ausschließlich auf `127.0.0.1` und hält die laufende Partie im Speicher.

## Start

Aus der Wurzel des Checkouts mit Python 3.11 oder neuer starten.

```powershell
python app/marble_3d/server.py --assets "C:/Users/Timvo/Documents/Chess-and-Chains-Figurensatz/Marmor-3D/SVG"
```

Der Windows-Starter `Start-Marmor-3D.cmd` im Materialordner verwendet
denselben Befehl. Beim Schließen des Python-Prozesses endet die lokale
Partie. Mit `--no-browser` wird die Adresse nur ausgegeben. Mit
`--fen` ist eine vom Regelkern validierte Startstellung möglich.

Eine eigene ziehbare Platte mit der Maus greifen, über das markierte
Zielfeld führen und loslassen. Beim Halten zeigt der Mauszeiger eine
geschlossene Hand. Escape sowie Loslassen außerhalb des Bretts beenden
das Halten ohne Zug. Wer klicken oder die Tastatur verwenden möchte,
wählt Figur und Zielfeld nacheinander.

Ziehen auf einem freien Feld dreht das Brett mit festem Abbildungsmaßstab.
Draufsicht und Seitenwechsel gehen fließend in die gewünschte Ansicht
über. Die Systemeinstellung für reduzierte Bewegung verkürzt den Übergang
auf ein Bild. Während eine Platte gehalten wird, pausiert die Kamera.
Die Zugliste folgt dem lokalen Spielzustand. Umwandlungen und
beanspruchbare Remisoptionen werden vom Regelkern geliefert.

## Editierbare Grafik

`Brett.svg` enthält 64 einzelne Feldgruppen mit eigenständigen
Haupt- und Nebenadern in zwei kühlen Marmorpaletten. Grundfläche, Wolken
und Adern sind pro Feld editierbar. Die zwölf SVGs unter `Figuren/` enthalten Ring,
Figur und Marmorgruppen. Der 3D-Renderer erzeugt seine Texturen beim Start
aus diesen Dateien. Nach einer Bearbeitung genügt ein Neuladen der
Browseransicht, um den Grafikstand zu übernehmen. Läuft derselbe lokale
Server weiter, bleibt dabei die Partie erhalten.

Für neue Ableitungen aus dem hellen Master einen neuen Zielordner verwenden.

```powershell
python app/marble_3d/build_art.py "C:/Users/Timvo/Documents/Chess-and-Chains-Figurensatz/Marmor-Kuehl" "C:/Users/Timvo/Documents/Marmor-SVG-Neu"
```

Die Vorschau verwendet eine eigene lokale Browser-Ansicht. Bot-Modus,
Partiebibliothek und Puzzle-Lab gehören zur Tk-App. Für die öffentliche
Auslieferung gelten [Q-003](../../docs/questions/OPEN_QUESTIONS.md) und
[ADR-005](../../docs/decisions/ADR-005_BRAND_ASSETS.md).
