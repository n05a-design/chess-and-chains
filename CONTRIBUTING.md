# Contributing to Chess & Chains

Chess & Chains is a development prototype (V.0.0.1) and has no public release yet. Open an issue to discuss larger changes, using the [issue templates](.github/ISSUE_TEMPLATE/). Licensing, feature scope and brand or design changes need owner approval. Use focused branches from a freshly fetched `origin/main`, include tests and documentation in the same pull request, and follow [AGENTS.md](AGENTS.md). Never contribute code or art copied without permission.

## Checks

```sh
python -m unittest discover -s tests
python scripts/verify_starter.py
python scripts/verify_document_links.py
python scripts/check_policy.py
```

The [pull request template](.github/pull_request_template.md) lists the required evidence. Document tested platforms, behavior, remaining limitations, dependency provenance and new license obligations. Record work evidence under [docs/reports](docs/reports/README.md). Submitted material must not contain secrets, personal information or unlicensed chess art. No contribution implies automatic release approval.

Where to start: [START_HERE.md](START_HERE.md) (German) · [Roadmap](docs/roadmap/ROADMAP.md) · [Work packages](docs/roadmap/WORK_PACKAGES.md).

## Lokale Testumgebung (Windows, reproduzierbar)

Projektlokale, git-ignorierte venv `.venv` (keine globalen Python-Änderungen):

- Python 3.15.1 (`C:\Users\Timvo\AppData\Local\Python\pythoncore-3.15-64`), pytest 9.2.0 (+ iniconfig 2.3.1, packaging 26.4, pluggy 1.7.0, Pygments 2.21.0, colorama 0.4.6). Die Laufzeit hat keine Drittabhängigkeiten.
- Herkunft: **einmalige Internetinstallation von PyPI** am 2026-11-30 (`python -m pip install pytest`, CI pinnt `pytest>=8.4,<10`). Weitere Installationen nur im Rahmen der geltenden Netzwerkfreigaben.
- Anlegen: `python -m venv .venv` und `.venv\Scripts\python -m pip install "pytest>=8.4,<10"`.
- Ausführen (PowerShell): `$env:PYTHONPATH="src"; .venv\Scripts\python -m pytest -q -p no:cacheprovider`
- CI-Inventar: `.venv\Scripts\python scripts/ci_tests.py inventory` (muss jedes `tests/test_*.py` genau einem Runner zuordnen).
- Baseline Commit `710c605`: 613 passed, 2625 subtests passed (316 s).
