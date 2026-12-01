# README

Windows/macOS/Linux Verpackung als späteres eigenständiges Gate. Manifeste für Homebrew/WinGet nicht mit fiktiven URLs ausfüllen. Details in `docs/release/RELEASE_STRATEGY.md`.


## E07-B und der Release-Entwurf

Das Wheel erfasst beide verwalteten Framework-Pakete, die Teilmanifeste,
den Katalog sowie sechs SVG- und PNG-Markenressourcen. Der MPL-2.0-Lizenztext
liegt zugleich als Meta-Lizenz und im Shell-Paket vor.

Der lokale Generator scripts/render_release_draft.py rendert das veröffentlichte
SHAYE-Format von [Glide v1.2.1](https://github.com/n05a-design/glide-to-do/releases/tag/v1.2.1)
als Chess-&-Chains-Entwurf. Der Release-Body wurde am 30.11.2026 aus GitHub
abgerufen. Gib den vollständigen Quellcommit, die tatsächlich gebauten Dateien
und deren jeweiligen Signierungsstatus an. Die Prüfsummen ermittelt der Generator
aus den Dateien. Installer und Links auf Artefakte erscheinen entsprechend der
bereitgestellten Paketliste. Die Freigabe und Veröffentlichung bleiben getrennt.
