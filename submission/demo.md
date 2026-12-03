# Historical dashboard demonstration

The dashboard explores aggregate cluster snapshots, not individual job histories.
Python validates and cleans the archive; TimescaleDB stores accepted rows; SQL
groups observations; Grafana queries them through a SELECT-only account.
See [deployment and service connections](../docs/deployment.md).

## Start the local services

After the [workflow](../docs/workflow.md) has loaded and verified the dataset:

```powershell
docker --context desktop-linux compose up -d --wait db grafana
.\.venv\Scripts\python.exe -m scripts.check_dashboard
```

On Linux, use `docker compose` and `.venv/bin/python`. The recorded dashboard
check baseline is 36 panel/bucket queries, 903,522 snapshots over the full range
and zero for an empty future range. A newly executed check reports its own result.

## Explore historical data

1. Open the [full historical range with daily buckets](http://127.0.0.1:3000/d/switch-squad-hpc?from=1485073500000&to=1759504200000&var-bucket=1%20day).
2. Inspect accepted snapshot count, missing CPU values and observation coverage.
3. Use the date picker and Bucket selector to compare hourly, daily and weekly views.
4. Open [26 June 2025 with hourly buckets](http://127.0.0.1:3000/d/switch-squad-hpc?from=1750896000000&to=1750982400000&var-bucket=1%20hour) and hover CPU and job-count series.
5. Compare the displayed results with [analysis definitions](../docs/analysis.md)
   and [CSV/database verification](../docs/evidence/database-verification.json).

The full accepted range is January 2017 to October 2025. Current-date ranges
contain no source observations. The inclusive end filter can include the next
midnight snapshot: the June selection can contain 289 observations, while the
daily SQL bucket for 26 June contains 288.

Missing measurements remain distinct from zero. Queued counts measure backlog;
running counts measure occupancy. They do not measure queue waiting time or
completed-job throughput. Reported CPU is snapshot-weighted, and the dashboard's
UTC display is a plotting convention because the source timezone is unknown.

[Overview](assets/dashboard-overview.png), [trends](assets/dashboard-trends.png)
and [filtered view](assets/dashboard-filtered.png) are actual screenshots recorded
on 16 November 2026, separate from a running dashboard session.
