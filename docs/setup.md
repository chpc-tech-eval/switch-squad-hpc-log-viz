# Development setup

Use **Python 3.13**, as used in CI and the Linux tooling container. For database,
cleaning, ingestion and Grafana setup, follow [workflow.md](workflow.md).

## Python environment — Windows PowerShell

Run inside the repository checkout:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -c "import pandas as pd; print('Pandas version:', pd.__version__)"
.\.venv\Scripts\python.exe -m pip check
```

Confirm `python --version` selects Python 3.13 before creating the environment.
On Linux, use `python3.13 -m venv .venv` and `.venv/bin/python` for subsequent
commands. The environment is local and excluded from Git. Runtime dependencies
are pinned in `requirements.txt`; `requirements-dev.txt` adds testing tools.

[testing.md](testing.md) describes the complete suite. Optional PDF/chart
dependencies and export commands are in [submission/README.md](../submission/README.md).

## Historical environment record

The initial Windows development setup recorded Python 3.15.0, PowerShell, Git
and Visual Studio Code. That is a historical observation, not the current
runtime requirement. The verified complete workflow uses Python 3.13 and
Linux containers through Docker Desktop or Docker Engine.
