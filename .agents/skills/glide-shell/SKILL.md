---
name: glide-shell
description: Glide Shell First, Host-Schnittstellen, Aktualisierung und Selbsttests.
---

# glide-shell

Produktarbeit auf dem festgelegten Framework-Stand fortsetzen. Für die Entwicklung gelten [Q1–Q5](../../../GLIDE_DEVELOPMENT_CONTRACT.md#produktentwicklung-und-prüfstufen) nach Risiko. Vollprüfungen bündeln, Pflichtgates erhalten.

Nutze [Shell-Anleitung](../../../src/glide_shell/KI_ANLEITUNG_NEUE_PROJEKTE.md),
[Übernahmevertrag](../../../src/glide_shell/AKTUALISIERUNG.md) und
[KI-Handbuch](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/01_Repository/Glide/docs/GLIDE_SHELL_KI_HANDBUCH.md).
Verwende öffentliche APIs, verwalte Tk-Lebenszeiten über AfterScope und bleibe bei einem Tk-Hauptfenster.
Beide Pakete werden aus dem gemeinsamen Checkpoint (`93c5cccf56c69cf0`, Shell 0.24.1) mit dem Übernahmewerkzeug gepflegt.
Seit Shell 0.13.0 (D112) trägt `controls.HeaderCard` den Chess-Kopfbereich: Logo, Titel,
Modus und Kopfaktionen bleiben Chess-Inhalt im `identity`-Slot; Rollen kommen aus `shell_roles`.
Seit Shell 0.13.3 folgt `HeaderCard` dynamisch wachsendem und schrumpfendem Slot-Inhalt.

[Kanonischer Glide-Skill](https://github.com/n05a-design/glide-to-do/blob/effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643/.agents/skills/glide-shell/SKILL.md)
