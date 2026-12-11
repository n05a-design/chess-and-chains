# Tk 8.6 / Tk 9 – Kompatibilitätsvertrag

Stand 06.12.2026 · gilt für `src/chess_and_chains` und `app`.

## Welche Paare die Produktion trifft

| Python | Tk (Quelle) | `ttk.Combobox.current()` ohne Auswahl |
| --- | --- | --- |
| 3.11, 3.12 | 8.6 (python.org, setup-python, Linux-Distributionen) | `-1` |
| 3.11, 3.12 | **9.0** (python-build-standalone/uv, Homebrew `python-tk@3.11/3.12`) | **`TclError: expected integer but got ""`** |
| 3.13, 3.14 | 9.0 (python.org macOS/Windows) | `-1` (CPython normalisiert `""` seit 3.13) |

Tk 9 antwortet auf `ttk::combobox current` ohne passenden Wert mit `""`,
Tk 8.6 mit `-1`. Erst CPython 3.13 fängt das in `Lib/tkinter/ttk.py` ab.
Chess & Chains unterstützt Python ab 3.11, also ist das Paar 3.11/3.12 + Tk 9
ein echter Nutzerfall.

## Regel

- Auswahl einer `ttk.Combobox` nur über
  [`ui/tk_compat.py`](../../src/chess_and_chains/ui/tk_compat.py) lesen:
  `combobox_index(box)` liefert `-1` bei fehlender Auswahl,
  `combobox_selection(box, len(items))` liefert `None`, wenn der Index nicht
  in die Folge passt. Für Folgenzugriffe immer `combobox_selection`, weil `-1`
  sonst still das letzte Element wählt.
- Setzen bleibt `box.current(n)`; das ist in beiden Tk-Generationen gleich.
- Nur die dokumentierte Antwort `""` wird übersetzt. Jede andere
  Nicht-Ganzzahl wirft weiter, damit echte Fehler sichtbar bleiben.
- `tests/test_tk_compat.py` verbietet `.current()` ohne Argumente im
  Produktcode (AST-Prüfung).

## CI

| Job | Python | Tk | deckt ab |
| --- | --- | --- | --- |
| `gui-linux` | 3.11, 3.14 | 8.6.17 (Xft) | Tk 8.6 unter Xvfb |
| `gui-native` macOS/Windows | 3.11 | 8.6.13 / 8.6.12 | Tk 8.6 nativ |
| `gui-native` macOS/Windows | 3.14 | 9.0.5 / 9.0.4 | Tk 9 nativ, aber mit CPython-Normalisierung |
| `gui-linux-tk9` (neu) | 3.11, 3.12 | 9.0.x (python-build-standalone) | das gefährdete Paar 3.11/3.12 + Tk 9 |

Der Tk-9-Job prüft vor den Tests, dass wirklich Tk 9 läuft, und bricht sonst
ab. python-build-standalone baut Tk für Linux ohne Xft: Benannte Schriften
fallen auf die Bitmapschrift `fixed` in einer Größe zurück. Deshalb meldet
`test_31_monochrome_header_logo_all_themes_accents_and_font_scales` dort
genau einen Skip für die Schriftgrößen-Proportionalität (`Tk without Xft`);
alle übrigen Prüfungen des Tests laufen. `scripts/ci_tests.py` erlaubt diesen
Skip nur unter Linux; die Xft-Jobs mit Tk 8.6 und alle nativen Jobs führen die
volle Prüfung aus.

## Lokal prüfen

```bash
uv python install 3.11
xvfb-run -a "$(uv python find --managed-python 3.11)" scripts/ci_tests.py gui
```

Die Zeile `[gui:<gruppe>] runtime:` nennt Python- und Tk-Version.
