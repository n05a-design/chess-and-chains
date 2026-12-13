---
name: glide-shell
description: Glide Shell First, Host-Schnittstellen, Aktualisierung und Selbsttests.
---

# glide-shell

Nutze [Shell-Anleitung](../../../src/glide_shell/KI_ANLEITUNG_NEUE_PROJEKTE.md),
[Übernahmevertrag](../../../src/glide_shell/AKTUALISIERUNG.md) und
[KI-Handbuch](https://github.com/n05a-design/glide-to-do/blob/448515ff31ece5361c863aa0130e9a8097bdf7b1/01_Repository/Glide/docs/GLIDE_SHELL_KI_HANDBUCH.md).
Verwende öffentliche APIs, verwalte Tk-Lebenszeiten über AfterScope und bleibe bei einem Tk-Hauptfenster.
Beide Pakete werden aus dem gemeinsamen Checkpoint (`d10a92005e2e2c50`, Shell 0.18.0) mit dem Übernahmewerkzeug gepflegt.
Seit Shell 0.13.0 (D112) trägt `controls.HeaderCard` den Chess-Kopfbereich: Logo, Titel,
Modus und Kopfaktionen bleiben Chess-Inhalt im `identity`-Slot; Rollen kommen aus `shell_roles`.
Seit Shell 0.13.3 folgt `HeaderCard` dynamisch wachsendem und schrumpfendem Slot-Inhalt.

[Kanonischer Glide-Skill](https://github.com/n05a-design/glide-to-do/blob/448515ff31ece5361c863aa0130e9a8097bdf7b1/.agents/skills/glide-shell/SKILL.md)
