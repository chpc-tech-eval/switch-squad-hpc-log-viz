# Pipeline tests

## Run the complete suite

Use the Python 3.13 environment from [workflow.md](workflow.md). Install the
development dependencies, then run pytest from the repository root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest tests -q
```

Linux uses `.venv/bin/python`. Pytest collects both unittest-style cleaning
cases and function-based loader, utility and integration tests. Without an
explicit `TEST_DATABASE_DSN`, the two real-database tests skip. A skip does not
establish that database behaviour passed. The result reports the current count.

`python -m unittest discover -s tests -p "test_*.py" -v` is the historical
21-test cleaning-only subset. It does not collect the complete pytest suite.

## Real database integration

Initialize credentials and start the database as described in
[database.md](database.md), then run:

```powershell
.\.venv\Scripts\python.exe -m scripts.project integration
```

The helper connects using the local project credentials, creates a uniquely
named disposable database, runs pytest with its DSN and drops that database
afterward. The account must have database-creation permission. Never point
`TEST_DATABASE_DSN` at the historical dataset. The helper does not truncate it.

## Coverage

| Area | Behaviour checked |
|---|---|
| Cleaning | Both formats; timestamp context; required/optional fields; NULL versus zero; sorted output |
| Quality accounting | Duplicates; quarantine of all conflicting variants; warnings; rejected-row source details |
| Loader | Header/row validation; BIGINT ranges; identical reimports; differing-row conflicts |
| Real transactions | Constraints, rollback recovery and batch/row retries with TimescaleDB |
| Inventory | Missing, empty or unreadable input preserves saved reports; valid input produces results |
| Audit utility | Collection timestamp and source revision are saved without real network/credential access in the test |

Tests use generated fixtures and temporary outputs. Full-archive counts and
the complete database comparison are separate [recorded evidence](evidence/).

## Continuous integration

[tests.yml](../.github/workflows/tests.yml) installs `requirements-dev.txt` on
Python 3.13 and runs three jobs on pushes, pull requests or manual dispatch:

- **Unit tests:** pytest without a database DSN; real-database tests skip.
- **database-integration:** pytest with a disposable TimescaleDB service.
- **historical-dashboard:** environment initialization, schema/reader-role setup,
  full cleaning, ingestion, CSV/database verification and Grafana panel checks.

[materials.yml](../.github/workflows/materials.yml) separately rebuilds and
validates PDFs, source figures and presentation exports on Ubuntu 24.04 for
pull requests or manual dispatch. The pinned browser exporter uses that runner.

## Document checks

After [rebuilding the submission materials](../submission/README.md#rebuild):

```powershell
.\.venv\Scripts\python.exe -m scripts.validate_materials
```

This checks document sizes and text, figure-source text bounds, local references
and PPTX contents. It does not replace visual inspection or native PowerPoint
rendering. [Materials validation](evidence/materials-validation.md) distinguishes
dated historical evidence from newly executed checks.
