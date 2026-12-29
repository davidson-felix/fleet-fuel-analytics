# Contributing

Thank you for contributing to `fleet-fuel-analytics`. Keep changes minimal, reproducible, and strictly based on synthetic data.

## Local Setup

Requires Python **3.11+**.

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
# .\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

## Verification Checks

Run all four checks before opening a pull request:

```bash
ruff check .
ruff format --check .
mypy src tests
pytest --cov=fleet_fuel_analytics --cov-fail-under=85
```

To smoke-test the CLI end to end into a temporary directory:

```bash
python -m fleet_fuel_analytics all --output-dir /tmp/ci-out
```

## Conventions

- **Commit messages:** Follow Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `refactor:`) with an imperative subject line.
- **Data policy:** Never commit real operational data, personal identifiers, local file paths, or dates outside the synthetic fixture range (`2025-01-01` through `2026-12-01`).
- **Dependencies:** Prefer the Python standard library. Any new runtime dependency must use a permissive license and be recorded in `THIRD_PARTY_NOTICES.md`.
- **Charts:** Render PNGs via the headless `Agg` backend and keep metadata empty (`metadata={"Software": None}`).
- **Security:** Do not report vulnerabilities in public issues or pull requests; see `SECURITY.md`.
