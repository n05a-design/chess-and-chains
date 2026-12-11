---
name: glide-bento
description: Bento-Komponenten, Startseite, Diagramme und responsive Karten im Tk-Host.
---

# glide-bento

Nutze [Bento-Designvertrag](../../../src/glide_bento/BENTO_DESIGN_CONTRACT.md),
[Bento-Anleitung](../../../src/glide_bento/README.de.md) und das
[Glide-Bento-Konzept](https://github.com/n05a-design/glide-to-do/blob/40529200a4e745931581c1f9fbef0f59b57c31e9/01_Repository/Glide/docs/GLIDE_BENTO_SYSTEM_KONZEPT.md).
Plane Karten mit BentoGrid, BentoLayoutPlanner und BentoContext. Prüfe Spans bei 616 und 932 px
Inhaltsbreite, echte Daten, fehlende Werte und die vollständige Tastaturbedienung.
Seit Bento 0.5.6 färbt `BentoCard.fill_key` Außenfläche und Innenbereich gemeinsam und
`ProductAboutView` (`include_current_in_family=False`) bildet die gemeinsame Über- und Produktfamilienansicht; die
Kopfkarte ist keine Bento-Karte. Für die Startseite gilt der verbindliche Startseitenvertrag
im Glide-Bento-Konzept.
Führe python -B -m glide_bento.selftest und die Chess-&-Chains-Oberflächentests aus.

[Kanonischer Glide-Skill](https://github.com/n05a-design/glide-to-do/blob/40529200a4e745931581c1f9fbef0f59b57c31e9/.agents/skills/glide-bento/SKILL.md)
