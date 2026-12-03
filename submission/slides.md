# Switch Squad presentation

Project presentation source.

## 1. From cluster logs to evidence

- Switch Squad · SCC 2026
- A reproducible historical HPC dashboard
- Edwin Ngobeni; Jurry Tsoka; Tsholofelo Mokapu; Katleho Tsotetsi
- Tshwane University of Technology

## 2. Start with what the data supports

- 3,169 files; 917,919 nonblank source rows
- January 2017 to October 2025; roughly five-minute observations
- Reported CPU, node counts and aggregate job-state counts
- No node IDs, memory, job arrivals or completions

## 3. One traceable pipeline

- Validate both log formats; preserve NULLs
- Deduplicate identical rows; quarantine every conflicting timestamp
- Store accepted rows; analyse with SQL; explore in Grafana

## 4. Where the services run

- Windows: browser and optional Python tools
- Linux containers: Grafana, TimescaleDB and optional Python runner
- Browser → localhost:3000 → Grafana
- Grafana and runner → db:5432; Windows loader → localhost:5433
- Grafana reads with a restricted account; database data persists in a volume

## 5. Quality is part of the result

- 903,522 accepted snapshots
- 12,489 extra identical duplicates
- 937 conflicting timestamps → 1,907 quarantined variants
- 1 rejected row; row accounting passes
- 9,084 missing CPU values; 212 reported CPU values above 100%

## 6. Explore the working dashboard

- Absolute date range + hour/day/week buckets
- CPU, job backlog, nodes and observation coverage
- Actual Grafana screenshot · 16 November 2026

## 7. Observed findings, with context

- 70.97% mean reported CPU, across 894,438 CPU-present snapshots
- 98.63% highest daily mean with ≥200 CPU samples: 26 June 2025
- 2,536 maximum observed queued-job count
- Largest accepted-snapshot gap: 4 days, 5 minutes
- Snapshot-weighted results; changing capacity limits comparisons

## 8. Trust comes from comparison

- All 903,522 rows and all 12 database fields match the clean CSV
- Repeat import: 0 inserted; 903,522 identical rows skipped
- 43 tests + 13 subtests pass with real TimescaleDB
- 36 panel-query checks; Chrome UI and bucket-click checks
- Linux tooling container independently verifies the stored data

## 9. An honest boundary

- CPU percentage semantics and source timezone remain unconfirmed
- No per-node usage, memory, throughput or individual wait time
- Missing buckets stay empty; no artificial snapshot records
- Mentor accepted the container deployment and alternative metrics on 17 November

## 10. A closer historical view

- 26 June 2025; one-hour buckets
- Reported CPU and job-count series
- Date filters and observation coverage
- Actual historical dashboard screenshot

## 11. What we accomplished

- Raw logs → validated storage → supported analysis → interactive dashboard
- Reproducible Linux/Windows workflow and real-database tests
- Evidence-backed poster, journal, slides and demo guide
- Future work: confirm source semantics and extend job/node records
- Repository: github.com/chpc-tech-eval/switch-squad-hpc-log-viz
