# Third-Party Notices

This repository (`fleet-fuel-analytics`) is licensed under the MIT License (see `LICENSE`).

All **11** runtime packages (direct and transitive) are permissively licensed. One transitive development-only dependency (`pathspec`, pulled in by `mypy`) uses `MPL-2.0`; it is not installed with the runtime package or bundled in distributed wheels.

## License Audit Summary

- **Runtime dependencies (direct + transitive):** 11 (0 GPL/AGPL/LGPL/MPL/SSPL)
- **Development/tooling-only dependencies:** 14 (13 permissive, 1 `MPL-2.0` dev-only via `mypy`)
- **Total inspected packages:** 25

## Runtime Dependencies

| Package | Version | License | Role |
| --- | --- | --- | --- |
| `matplotlib` | `3.11.2` | `PSF` | Direct runtime |
| `contourpy` | `1.4.0` | `BSD-3-Clause` | Transitive (`matplotlib`) |
| `cycler` | `0.12.1` | `BSD` | Transitive (`matplotlib`) |
| `fonttools` | `4.69.1` | `MIT` | Transitive (`matplotlib`) |
| `kiwisolver` | `1.5.1` | `BSD` | Transitive (`matplotlib`) |
| `numpy` | `2.6.0` | `BSD-3-Clause AND 0BSD AND MIT AND CC0-1.0` | Transitive (`matplotlib`) |
| `packaging` | `26.4` | `Apache-2.0 OR BSD-2-Clause` | Transitive (`matplotlib`) |
| `pillow` | `13.0.0` | `MIT-CMU` | Transitive (`matplotlib`) |
| `pyparsing` | `3.3.4` | `MIT` | Transitive (`matplotlib`) |
| `python-dateutil` | `4.0.0` | `BSD-3-Clause` | Transitive (`matplotlib`) |
| `tzdata` | `2026.6` | `Apache-2.0` | Transitive (`python-dateutil`) |

## Development and Tooling Dependencies (Not Shipped at Runtime)

| Package | Version | License | Notes |
| --- | --- | --- | --- |
| `ast_serialize` | `0.13.1` | `MIT` | Transitive dev dependency |
| `colorama` | `0.4.6` | `BSD` | Transitive dev dependency (`pytest` on Windows) |
| `coverage` | `7.18.1` | `Apache-2.0` | Transitive dev dependency (`pytest-cov`) |
| `iniconfig` | `2.3.1` | `MIT` | Transitive dev dependency (`pytest`) |
| `librt` | `0.17.0` | `MIT` | Transitive dev dependency (`mypy`) |
| `mypy` | `2.5.0` | `MIT` | Direct `[dev]` extra |
| `mypy_extensions` | `1.2.0` | `MIT` | Transitive dev dependency (`mypy`) |
| `pathspec` | `1.1.1` | `MPL-2.0` | Transitive dev-only dependency (`mypy`); not shipped in runtime |
| `pluggy` | `1.7.0` | `MIT` | Transitive dev dependency (`pytest`) |
| `Pygments` | `2.21.1` | `BSD-2-Clause` | Transitive dev dependency (`pytest`) |
| `pytest` | `9.2.0` | `MIT` | Direct `[dev]` extra |
| `pytest-cov` | `7.1.0` | `MIT` | Direct `[dev]` extra |
| `ruff` | `0.17.8` | `MIT` | Direct `[dev]` extra |
| `typing_extensions` | `4.16.0` | `PSF-2.0` | Transitive dev dependency (`mypy`) |

## Original Repository Assets

All generated sample charts (`docs/screenshots/*.png`), SQL schemas/queries (`sql/*.sql`), and synthetic datasets produced by `fleet_fuel_analytics.generator` contain 100% synthetic data and are released under the repository MIT License.
