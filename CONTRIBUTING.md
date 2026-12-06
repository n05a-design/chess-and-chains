# Contributing to Chess & Chains

Chess & Chains is a development prototype (V.0.4.1) and has no public release yet. Open an issue to discuss larger changes, using the [issue templates](.github/ISSUE_TEMPLATE/). Licensing, feature scope and brand or design changes need owner approval. Use focused branches from a freshly fetched `origin/main`, include tests and documentation in the same pull request, and follow [AGENTS.md](AGENTS.md). Never contribute code or art copied without permission.

## Environment and checks

Set up a clone outside OneDrive/iCloud with the canonical, German-language
[development setup guide](docs/development/DEVELOPMENT_SETUP.md) for macOS and
Windows:

```sh
python3 scripts/dev_environment.py setup   # .venv, editable install with .[dev]
python3 scripts/dev_environment.py check   # read-only diagnosis
.venv/bin/python scripts/ci_tests.py headless
```

The guide lists every CI check with its local command.

The [pull request template](.github/pull_request_template.md) lists the required evidence. Document tested platforms, behavior, remaining limitations, dependency provenance and new license obligations. Record work evidence under [docs/reports](docs/reports/README.md). Submitted material must not contain secrets, personal information or unlicensed chess art. No contribution implies automatic release approval.

Where to start: [START_HERE.md](START_HERE.md) (German) · [Roadmap](docs/roadmap/ROADMAP.md) · [Work packages](docs/roadmap/WORK_PACKAGES.md).

## Historische Windows-Baseline

Am 30.11.2026 lief die Suite in einer projektlokalen `.venv` mit Python
3.15.1 und pytest 9.2.0 (Baseline-Commit `710c605`: 613 passed, 2625
subtests passed, 316 s). Python 3.15 liegt außerhalb der CI-Matrix. Die
aktuelle Einrichtung beschreibt die
[Entwicklungsumgebung](docs/development/DEVELOPMENT_SETUP.md).
