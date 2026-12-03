# Switch Squad HPC Log Visualization

This project processes historical PBS cluster snapshots to analyse
resource usage over time and develop an interactive dashboard.

## Run the completed workflow

Follow [the Linux and Windows walkthrough](docs/workflow.md) to clean the archive,
load TimescaleDB, verify every stored value, and open the provisioned Grafana
dashboard at <http://127.0.0.1:3000/d/switch-squad-hpc>.

The verified archive contains **903,522 accepted cluster snapshots**, from
January 2017 to October 2025. These are aggregate historical observations,
not individual job histories. See [requirements and metric limits](docs/requirements.md),
[observed findings](docs/analysis.md), and [validation evidence](docs/evidence/).

## Development setup

Follow the instructions in [docs/setup.md](docs/setup.md).

For database setup, see [docs/database.md](docs/database.md).

Run `python -m pytest -q` for unit tests and
`python -m scripts.project integration` for isolated real-database tests.
The latter creates its own disposable database and preserves historical data.

## Final submission

Switch Squad · Tshwane University of Technology

Edwin Ngobeni; Jurry Tsoka; Tsholofelo Mokapu; Katleho Tsotetsi.

The final requirements are a 2–5-page technical paper and an A0 poster, published
in the team's public repository by **Friday, 4 December 2026**.

- [Technical paper — four A4 pages](submission/technical-paper.pdf)
- [Poster — A0 portrait, 841 × 1189 mm](submission/poster.pdf)
- [Editable sources, exports and reproduction](submission/README.md)

The [development journal](submission/journal.md) records the project history;
it is separate from the technical paper. Supporting slides, actual screenshots
and a public demonstration guide are in [submission/](submission/README.md).

## Project files

- docs/: project documentation.
- requirements.txt: Python packages and their versions.
- logs.zip: supplied historical dataset.
