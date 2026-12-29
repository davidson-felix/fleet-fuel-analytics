# Security Policy

## Supported Versions

Only the latest release on the `main` branch receives security updates.

| Version | Supported          |
| ------- | ------------------ |
| 1.0.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

Please report security vulnerabilities exclusively through **GitHub Private Vulnerability Reporting**:

1. Open the repository on GitHub.
2. Go to the **Security** tab.
3. Click **Report a vulnerability** (Private Vulnerability Reporting).
4. Include the affected component or version, reproduction steps, and potential impact.

Please **do not** open public issues, pull requests, or discussions for suspected security vulnerabilities.

## Response Expectations

- Initial acknowledgment: best effort within **5 business days**.
- Triage and remediation plan: communicated inside the private security advisory thread.
- Coordinated disclosure: a fix and advisory summary are published after verification.

## Scope

Security-relevant boundaries include:

- SQLite database initialization and query loading (`src/fleet_fuel_analytics/database.py`, `sql/schema.sql`, `sql/queries.sql`): parameterized inserts, named query lookup, and foreign-key enforcement.
- CLI input handling (`src/fleet_fuel_analytics/cli.py`): `--output-dir`, `--charts-dir`, and `--seed` validation.
- Dependency integrity across `pyproject.toml` runtime dependencies.
