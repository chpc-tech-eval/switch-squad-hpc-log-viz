# HPC Cluster Log Pipeline
with Time-Series Data and Visualization

Edwin Ngobeni  |  Jurry Tsoka  |  Tsholofelo Mokapu  |  Katleho Tsotetsi

Switch Squad - Tshwane University of Technology - CHPC SCC 2026

**Abstract.** Historical PBS monitoring snapshots can reveal cluster activity, but inconsistent formats, missing measurements and conflicting timestamps complicate interpretation. We implemented a reproducible pipeline that cleans the supplied logs, stores accepted snapshots in TimescaleDB and exposes SQL analyses through Grafana. From 3,169 files and 917,919 nonblank source rows, the cleaner produced 903,522 accepted snapshots spanning January 2017 to October 2025. Recorded verification matched every database row and all 12 fields to the cleaned CSV. Mean reported CPU was 70.97%; annual means increased from 49.73% in 2023 to 87.11% in 2024. The dashboard supports date filtering and hourly, daily and weekly exploration. Results support investigation of capacity and scheduling, while unconfirmed CPU semantics, changing capacity and absent job-level records limit causal interpretation.

**Keywords:** HPC monitoring; PBS snapshots; data quality; time-series analysis; TimescaleDB; Grafana.

## 1. Problem, objectives and dataset

The approved project brief asks for preparation of real HPC monitoring data, efficient storage and querying, CPU trend and peak analysis, and interactive visualisation [1]. Our contribution is a traceable raw-to-dashboard workflow that presents supported measurements together with their quality limitations. It is a historical analysis system; continuous collection and forecasting are extensions.

The archive contains two log formats and aggregate cluster observations, usually about five minutes apart. Accepted records run from 22 January 2017 at 08:25 to 3 October 2025 at 15:10. The 12-field schema covers timestamps, job-state counts, node counts and reported CPU measurements [2]. The archive does not provide individual job or node identifiers, memory measurements, or job arrival, start and completion events.

## 2. Implementation

| Component | Implemented role |
|---|---|
| Python and Pandas | Python parses and validates logs and loads rows; Pandas supports exploratory analysis. Companion CSVs retain source references and quality reasons. |
| PostgreSQL / TimescaleDB | A timestamp-keyed hypertable stores canonical snapshots. A psycopg2 loader validates rows and handles repeat imports. |
| SQL | Time buckets, counts and averages produce CPU trends, peak rankings, running/queued-job series and coverage measures. |
| Grafana | A provisioned dashboard offers absolute date ranges, hour/day/week buckets and CPU, job, node and coverage panels. |
| Docker Compose and Git | Linux containers run database, dashboard and optional Python tooling. Git tracks implementation and documentation; pytest and CI exercise the pipeline. |

The recorded host was Windows with Linux containers. Grafana queries the database service using a SELECT-only role; the browser connects to Grafana. A named volume persists database storage. The Python tools also ran in a Linux tooling container [5].

<!-- page break -->

## 3. Data preparation and analysis methods

### 3.1 Parsing, quality and conflicting timestamps

The cleaner requires a valid timestamp and mandatory running/queued-job and node counts. Optional missing values remain empty in CSV and become SQL NULL. Integer counts must be nonnegative and percentages finite and nonnegative. Reported CPU values above 100% are preserved with warnings. A time-only record uses an established explicit date in the same file only when time does not move backwards; ambiguous rollovers are rejected rather than guessed [2].

Equal timestamps with identical normalised values produce one representative and separately counted extra duplicates. Every distinct variant at a conflicting timestamp is quarantined. The accepted dataset therefore has at most one snapshot per timestamp. Exclusive row categories account for the entire nonblank input [2,3].

| Source-row category | Rows |
|---|---|
| Accepted snapshots | 903,522 |
| Extra identical duplicates | 12,489 |
| Quarantined distinct variants at 937 timestamps | 1,907 |
| Rejected row | 1 |
| Total nonblank input | 917,919 |

Table 1. Row accounting: 903,522 + 12,489 + 1,907 + 1 = 917,919. Warning events are separate and can overlap these row categories.

### 3.2 Storage and reliable ingestion

The loader checks the canonical header, row width, mandatory fields, integer range and numeric validity. On reimport it compares all measurements: identical rows are skipped, while differing rows are reported without overwriting stored measurements. Batches commit independently. A data/conflict error rolls back its batch and rows are retried individually to identify failures; earlier successful batches remain committed after a later failure. Repeat imports can therefore resume progress, but the complete input is not one atomic transaction [3].

### 3.3 Aggregation, coverage and time

CPU means use available reported cpu_percent values, including flagged values above 100%; missing values and missing periods are not replaced with zero. Annual CPU means weight daily means by their CPU sample counts. Annual job-count means weight daily means by snapshot counts. The displayed annual running-node series instead averages observed daily percentage means, giving each observed day equal weight. These are descriptive measurements with different weighting conventions [4].

Mean CPU in a period = sum of reported CPU values / CPU-present snapshot count.

Daily peak reporting requires at least 200 CPU samples; a usual five-minute day has 288 observations. Weekday/hour means combine available CPU samples across years. Source timezone is unknown: recorded wall-clock timestamps are preserved, and the dashboard UTC axis is only a plotting convention [2,4,5].

## 4. Recorded verification

Validation records dated 16 November 2026 report the following results [3,5]. They demonstrate data preservation and implemented behaviour, rather than establishing the physical meaning of the source counters.

| Check | Recorded result |
|---|---|
| Initial import and complete repeat | 903,522 inserted; then 0 inserted and 903,522 skipped |
| CSV/database comparison | All 903,522 rows and all 12 fields match |
| Disposable TimescaleDB test suite | 43 tests and 13 subtests passed |
| Grafana queries and interaction | 36 panel/bucket checks; Chrome rendering and bucket selection checked |

<!-- page break -->

## 5. Historical findings

### 5.1 Long-term CPU, node use and backlog

Across 894,438 CPU-present snapshots, mean reported CPU was 70.97%. Annual CPU means were 49.73% in 2023, 87.11% in 2024 and 88.72% in the available 2025 period. Mean reported running-node share, averaged over observed daily means, was 82.29%, 88.01% and 89.62% respectively. The difference between CPU and node measures in 2023 motivates closer investigation; node occupancy does not establish CPU busy time [4].

![Historical analysis figure](assets/annual-trends.png)

Figure 1. Annual descriptive measures derived from the saved daily results [4]. CPU and job means are snapshot-weighted; node percentages average daily means. *2017 begins 22 January; 2025 ends 3 October. Capacity and coverage vary.

In 2023, the mean queued-job count was 598.57 despite the lower CPU mean. For 2025 to 3 October, mean queued and running counts were 647.83 and 476.53. Archive-wide means were 334.81 queued and 399.98 running, with a maximum observed queue of 2,536. These counters describe simultaneous backlog and occupancy, not completed-job throughput or individual waiting time.

### 5.2 Peak periods and data coverage

| Window | Mean reported CPU | CPU samples | Interpretation |
|---|---|---|---|
| 26 June 2025 | 98.63% | 288 | Highest qualifying daily mean |
| Week starting 21 July 2025 | 97.02% | 2,016 | Highest reported weekly mean |
| 29 October 2018, 15:00 | 129.27% | 8 | Flagged hourly anomaly; not a physical utilisation peak |

Table 2. Daily and weekly peaks are reported with their observed sample counts. The daily threshold is a coverage rule, not proof of complete recording. Hourly anomalies remain visible rather than being presented as validated hardware saturation [4].

### 5.3 Weekday and source-clock patterns

![Historical analysis figure](assets/weekday-hour.png)

Figure 2. Mean reported CPU for all 168 weekday/hour combinations. Colour represents the observed percentage; source timezone remains unconfirmed [4].

Thursday averaged 73.88% and Sunday 64.87%. By source-clock hour, the highest mean was at 16:00 (73.32%) and the lowest at 07:00 (67.43%). These cross-year aggregates describe the recorded archive; they do not establish recurring causal workload patterns or a forecast.

<!-- page break -->

## 6. Discussion, limitations and future work

### 6.1 Implications for capacity planning

High reported CPU and persistent queues in 2024-25 identify periods worth examining at finer resolution. The 2023 combination of a 49.73% CPU mean and approximately 599 queued jobs shows why backlog alone cannot establish a CPU shortage. Annual summaries do not establish that these conditions co-occurred at each instant. A planning study should compare aligned CPU, node and queue series within stable-capacity periods, then obtain resource requests and scheduling information to test explanations. The present evidence supports investigation, not a quantified recommendation to buy a particular number of nodes.

### 6.2 Challenges and limits of the evidence

Two formats, duplicates and conflicting timestamps were handled through a canonical schema, companion quality reports and quarantine. Missing measurements remain distinct from zero, and idempotent imports support recovery without silent overwrites. The source nevertheless contains 9,084 missing CPU values, 212 CPU values above 100% and 71,157 snapshots whose running plus offline nodes exceed total nodes. The largest accepted-snapshot gap is four days and five minutes. These limits are retained in the evidence [2-4].

CPU collection semantics and counting units are unconfirmed; reported percentages are not verified hardware busy time. Node totals and system capacity change over the archive. Missing per-node CPU, job histories and memory data prevent per-node utilisation, completed-job throughput, individual queue waits and detailed job-to-node allocation analysis. Cluster-wide CPU and running/queued counts were accepted as alternatives in the project requirements discussion [6]. Verification covers row equality and selected behaviours; ingestion/query latency and large-scale performance were not benchmarked.

### 6.3 Proposed improvements

First confirm CPU definitions, source timezone and capacity changes with the data provider. Then collect node/job identifiers, core and memory requests, and job arrival/start/completion events to explain allocation and queue behaviour. Future work can add a scheduled collector, operational authentication and backup, alerts, and forecasting evaluated on comparable, well-covered periods. Any forecast should use held-out observations and include uncertainty; no forecasting or automatic capacity recommendation is claimed here.

## 7. Conclusion

The project delivers a reproducible cleaning, time-series storage and interactive visualisation pipeline for 903,522 historical cluster snapshots. Recorded tests, repeat imports and complete CSV/database comparison support the integrity of the implementation. Annual changes, peak periods and clock patterns provide evidence for further capacity investigation, while explicit data-quality and metric limitations constrain interpretation.

## References

[1] CHPC. SCC National Round HPC Student Project Proposal: HPC Cluster Log Pipeline with Time-Series Data and Visualization. 5 June 2026. Project brief supplied to the team.

[2] Switch Squad. Canonical snapshot schema and HPC log cleaning report. docs/schema.md; docs/cleaning.md. [Source](https://github.com/chpc-tech-eval/switch-squad-hpc-log-viz/tree/60b15c6c22cf073108a84289a90db3c82d1c37a4/docs).

[3] Switch Squad. Reliable snapshot ingestion and validation records. docs/ingestion.md; docs/evidence/ingestion-validation.md; database-verification.json. [Source](https://github.com/chpc-tech-eval/switch-squad-hpc-log-viz/tree/60b15c6c22cf073108a84289a90db3c82d1c37a4/docs/evidence).

[4] Switch Squad. Observed utilization trends, complete SQL results and query definitions. docs/analysis.md; docs/evidence/analysis.json; db/queries/. [Source](https://github.com/chpc-tech-eval/switch-squad-hpc-log-viz/blob/60b15c6c22cf073108a84289a90db3c82d1c37a4/docs/evidence/analysis.json).

[5] Switch Squad. Deployment and service communication; dashboard and Linux validation. docs/deployment.md; docs/evidence/dashboard-validation.md. [Source](https://github.com/chpc-tech-eval/switch-squad-hpc-log-viz/blob/60b15c6c22cf073108a84289a90db3c82d1c37a4/docs/evidence/dashboard-validation.md).

[6] Switch Squad. Requirements and evidence map; accepted cluster-wide metric alternatives, issue #9. [Source](https://github.com/chpc-tech-eval/switch-squad-hpc-log-viz/issues/9).

Repository: [https://github.com/chpc-tech-eval/switch-squad-hpc-log-viz](https://github.com/chpc-tech-eval/switch-squad-hpc-log-viz)
All repository evidence is pinned to revision 60b15c6c22cf073108a84289a90db3c82d1c37a4.
