## Summary

<!-- Briefly describe what this pull request changes and why. -->

## Type of Change

- [ ] Bug fix
- [ ] New metric, SQL query, or chart
- [ ] Refactor or performance improvement
- [ ] Documentation / CI / maintenance

## Verification

- [ ] `ruff check .` passes
- [ ] `ruff format --check .` passes
- [ ] `mypy src tests` passes
- [ ] `pytest --cov=fleet_fuel_analytics --cov-fail-under=85` passes

## Compliance Checklist

- [ ] Synthetic data only (`2025-01-01` through `2026-12-01`); no real operational or personal records
- [ ] No local file paths, credentials, tokens, or personal information committed
- [ ] Any new runtime dependency uses a permissive license and is documented in `THIRD_PARTY_NOTICES.md`
