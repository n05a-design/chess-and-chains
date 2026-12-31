---
name: chess-design-system
description: Design system for Chess & Chains combining Connected System brand identity with the portable Glide Shell design contract (P1-P6, B15, B11, Light/Dark themes, WCAG 2.2 AA contrast, SVG piece assets). Use when editing UI layouts, colors, themes, typography, SVG pieces, or board views.
---

# Chess & Chains Design System

Produktarbeit auf dem festgelegten Framework-Stand fortsetzen. Für die Entwicklung gelten [Q1–Q5](../../../GLIDE_DEVELOPMENT_CONTRACT.md#produktentwicklung-und-prüfstufen) nach Risiko. Vollprüfungen bündeln, Pflichtgates erhalten.

Combines the **Connected System** brand identity with the portable **Glide Shell Design Contract**.

## References

- Portable Glide Design Contract: [DESIGN_RICHTLINIEN.md](../../../src/glide_shell/DESIGN_RICHTLINIEN.md)
- Chess & Chains Design Contract: [GLIDE_DESIGN_CONTRACT.md](../../../docs/design/GLIDE_DESIGN_CONTRACT.md)
- Connected System Brand Guide: [CONNECTED_SYSTEM.md](../../../docs/design/CONNECTED_SYSTEM.md)
- Brand Tokens: [brand-tokens.json](../../../docs/design/brand-tokens.json)
- Runtime Theme System: [theme.py](../../../src/chess_and_chains/ui/theme.py)

## Rules

- Preserve pixel-equivalent PNG size bands when replacing generated figures. Run the atlas generator against the authorized exports and check RGBA and package hashes through the [rendering contract](../../../docs/development/PIECE_RENDERING.md).

- Apply P1–P6, B15 (button protection across 860×700 and 1280×800), B11 (hierarchy over metadata), B01/B16 (immediate feedback), B03 (interruptible ≤ 150 ms transitions via `motion.Transitions`), and WCAG 2.2 AA contrast (`>= 4.5:1` body text) in both Light and Dark themes.
- Preserve **Connected System** assets (Manufacturing Consent wordmark, the three registered piece sets, Puzzle Atlas, 3D marble board). Never import Glide's application branding outside the approved software catalog, mascots, or Glide purple (`#9E4AC8`).
- Manufacturing Consent is a display face only for the wordmark and other explicitly approved brand roles. The large dashboard headline (“Dein nächster Zug.” / “Your next move.”, owner decision E1 revision 2026-12-14 in `docs/decisions/ADR-008_DASHBOARD_OWNER_DECISIONS.md`) uses Rubik Bold (700) in the contrast-checked brand blue role (`ThemePalette.view_title`) as the first element inside the Hero card. Never use display faces for body text, tables, inputs or ordinary controls; render from local SVG path assets without runtime downloads. The daily-puzzle card shows no catalogue rating (E2).
- **Logos (contract: [design/01_Logo/README.md](../../../design/01_Logo/README.md)).** Three owner masters in `design/01_Logo/svg/`, never edited: Logo 01 `in_app` (header signet, tinted with `ThemePalette.view_title`, white separator bands become transparent cut-outs), Logo 02 `internal_brand` (full-colour internal emblem and optional presskit variant), Logo 03 `app_icon` (About, product information, catalogue, product-family cards, active marketing, window/taskbar/Dock and favicon; never tinted). Follow the PQ12 owner decision in [ADR-005](../../../docs/decisions/ADR-005_BRAND_ASSETS.md). Access logos only through `ui/branding.py` (`apply_window_icon`, `about_icon_image`, `draw_signet_canvas`, `in_app_logo_photo`). Regenerate every derived file with `python3 -B scripts/build_brand_assets.py`, verify with `--check` and `tests.test_brand_assets`; update only the affected `BRAND-*` rows in `ASSET_REGISTER.csv`. The former orthogonal signet and dark-tile icon are historical and must not return. Do not hand-edit derived PNG/ICO/ICNS files or add logos decoratively to dialogs and cards.

The [Glide development contract](../../../GLIDE_DEVELOPMENT_CONTRACT.md) governs shared components and the 22-point closeout.
