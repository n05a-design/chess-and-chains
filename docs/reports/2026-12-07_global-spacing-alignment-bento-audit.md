# Global Spacing, Alignment & Bento Design Compliance Audit

- **Datum:** 2026-12-07
- **Branch:** `fix/v05-global-spacing-design-compliance` (Basis `main` `71a8c21d89986f503c460a6441231be8108fb76d`)
- **Version:** V0.4.1 (keine Versionsanhebung)
- **Framework-Stand:** Glide Shell 0.13.0, Glide Bento 0.5.2, Glide System V1.116 (PR #221 / Shell 0.13.2 / Bento 0.5.4 ist upstream noch `OPEN` und wird nicht vermischt)
- **Geprüfte Plattform:** macOS Apple Silicon (arm64), Python 3.14.5, Tk 9.0.3 (`tk scaling = 1.335`). **Windows / Linux-Xvfb nativ:** `NOT TESTED` lokal (abgedeckt durch GitHub-CI-Matrix nach Push).

## 1. Produktives Komponenten-Inventar

| Komponente | Herkunft | Produktive Einsatzstellen |
| --- | --- | --- |
| `HeaderCard` | Glide Shell 0.13.0 (kanonisch) | `ui/app.py` (Kopfkarte über allen Workspaces) |
| `BentoGrid`, `BentoCard`, `BentoMetric` | Glide Bento 0.5.2 (kanonisch) | `ui/home.py` (`ChessHome`), `ui/glide_views.py` (`ConnectedLearningWorkspace`, `AnalysisStudio`) |
| `PortfolioView` | Glide Bento 0.5.2 (kanonisch) | `ui/glide_views.py` (`software_view`) |
| `RoundedSurfaceCard` | Chess Host (`ui/theme.py`, Fachfläche) | `ui/app.py` (`_side_slot`, `_board_slot`, `_rail_slot`, `atlas_section`), `ui/appearance_dialog.py` |
| `ScrollPane`, `BoardPreview`, `ChainRoute`, `ActivityHeatmap` | Chess Host (`ui/glide_views.py`, `ui/home.py`) | Startseite, Training, Analyse, Software-Katalog |

## 2. Vorher-Nachher-Messmatrix (native Tk-Geometrie)

| Ansicht | Komponente | Regel/Token | Soll | Ist vorher (`71a8c21d`) | Ist nachher | Abweichung | Status | Nachweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Global (alle Ansichten) | `HeaderCard` + `header_frame` | D112 Einzel-Padding / `card_padding_x` | `18 px` einmalig (`header_frame` 0 px) | `4 + 16 = 20 px` (doppelt) | `18 + 0 = 18 px` (einmalig) | 0 px | Korrigiert (A) | `test_d112_header_card_uses_single_padding_without_nested_double_padding` |
| Global (alle Ansichten) | `HeaderCard` vs. `BentoCard` / `PortfolioView` | D112 gemeinsame Radien (`card_radius`) | Synchron (18/12/6/0 px) | `HeaderCard` 12/6 px, `BentoCard` fest 18 px | Synchron (18/12/6/0 px) | 0 px | Korrigiert (A) | `test_d112_radius_tokens_stay_synchronized_across_header_bento_and_catalog` |
| Dashboard (`ChessHome`) | `headline` vs. `BentoGrid`-Karten | Außenflucht links (1280/1024/860 px) | 0 px Versatz | +20 px (`padx=20` vs. `padx=0`) | 0 px (`WORKSPACE_MARGIN=12`) | 0 px | Korrigiert (A) | `test_home_headline_and_bento_cards_align_flush_and_share_workspace_margin` |
| Training & Analyse | `ConnectedLearningWorkspace` / `AnalysisStudio` `BentoGrid` | Einheitlicher Außenrand (`PANEL_GAP=12`) | 12 px | 20 px hartcodiert | 12 px (`WORKSPACE_MARGIN`) | 0 px | Korrigiert (A) | `test_all_bento_workspaces_and_board_use_consistent_outer_alignment` |
| Dashboard (`ChessHome`) | `BentoCard` (`play`, `daily_puzzle`, …) | `card_padding_x` / `card_padding_y` | 18 px / 15 px (kein Doppel-Padding) | 18 px / 15 px | 18 px / 15 px | 0 px | Konform | `test_home_headline_and_bento_cards_align_flush_and_share_workspace_margin` |
| Spielen (`Board`) | `_board_slot` vs. `HeaderCard` | Rechte Außenflucht (1280×800 & Kompaktmodus) | 0 px Versatz | 0 px | 0 px | 0 px | Konform | `test_all_bento_workspaces_and_board_use_consistent_outer_alignment` |
| Global (1280×800) | Kopfkarte über Inhalt | D32 Flächenökonomie | ≤ 15 % | 91 px (11,38 %) | 91 px (11,38 %) | –3,62 % Reserve | Konform | `test_d32_top_chrome_stays_within_fifteen_percent_at_1280x800` |

## 3. Klassifikation offener Framework-Punkte (B/C)

- **B/C (Glide Shell 0.13.0 / Bento 0.5.2, bereits in Glide PR #221 adressiert):** Dynamische `HeaderCard`-Slot-Höhe, `BentoCard.set_header`-Packreihenfolge und Aktionsknopf-Theme-Wechsel bleiben als hostseitige Workarounds bestehen, bis PR #221 (Shell 0.13.2 / Bento 0.5.4) upstream gemergt und per `shell_uebernehmen.py` übernommen wird. Keine manuellen Änderungen in `src/glide_shell/` oder `src/glide_bento/`.
