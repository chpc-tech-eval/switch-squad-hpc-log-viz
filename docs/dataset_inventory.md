# Historical HPC snapshot dataset inventory

## Source and scope

The supplied `logs.zip` contains **3,169 log files**. Records are aggregate
cluster snapshots, usually five minutes apart. The archive has both
comma-separated dated records and space-separated records, including time-only
timestamps that need date context. Filenames alone do not establish completeness.

`docs/inventory_results.json` is the **historical initial inventory**, produced
by the older comma-format inspection script. Its 290 malformed lines are not
the canonical cleaner's rejection count. The current two-format cleaner accepts
903,522 snapshots from 917,919 nonblank rows, with 12,489 extra identical copies,
1,907 quarantined variants at 937 conflicting timestamps, and one rejected row.
See [cleaning.md](cleaning.md) and [schema.md](schema.md) for the canonical rules.

## Reproduce the legacy inventory

`python -m scripts.inventory` requires extracted `logs/*.log` files under the
repository root. Extract `logs.zip` into that root first. If no logs are found,
or a log cannot be read, it aborts without replacing saved reports.
A successful run replaces `docs/inventory_results.json` and this inventory
summary with results for the supplied extracted files.

For the canonical dataset use `python scripts/clean_logs.py --all`, which reads
the archive directly and writes accepted records and quality reports under
`data/cleaned/`; extraction is not required for that workflow.

## Fields

| Field | Description |
|---|---|
| `timestamp` | Recorded wall-clock time; source timezone is unconfirmed |
| `jobs_running`, `jobs_queued` | Concurrent running jobs and queue backlog |
| `jobs_held`, `jobs_exiting` | Optional additional aggregate job-state counts |
| `nodes_running`, `nodes_offline`, `nodes_total` | Reported cluster node counts |
| `nodes_running_percent` | Reported running-node percentage |
| `cpu_used`, `cpu_total` | Reported CPU counters; counting units are unconfirmed |
| `cpu_percent` | Reported CPU percentage; not independently verified hardware busy time |

## Example record

Exact comma-separated syntax, with literal underscores:

```text
2017-01-22 08:25, jobs_running=60, jobs_queued=2, nodes_running=484, nodes_offline=17, nodes_total=1012, nodes_running_percent=47.83%, cpu_used=3960, cpu_total=24448, cpu_percent=16.20%
```

Optional absent fields become NULL; they are not assumed to be zero. CPU values
above 100% and cross-counter inconsistencies are preserved and flagged by the
canonical cleaner. Running/queued counts describe occupancy/backlog, not
completed-job throughput or individual waiting time. [Observed findings](analysis.md)
and [full reproduction instructions](workflow.md) document the supported analysis.
