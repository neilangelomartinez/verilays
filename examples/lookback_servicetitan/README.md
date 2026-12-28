# Try look-back with a ServiceTitan export

A made-up HVAC company, CoolBreeze Heating & Air (Dallas), has a Retell voice agent. Its `book_job` tool
calls a Make.com scenario, which creates the job in ServiceTitan and sends the job number back. This folder
holds a few days of calls and the jobs as ServiceTitan exports them today. Some bookings went wrong on
purpose.

| File | What it is |
|---|---|
| `calls.json` | The agent's calls, as Retell exports them: 7 phone calls, 11 tool calls |
| `jobs.csv` | The jobs, as a ServiceTitan report exports them: US dates, local Dallas time, formatted phones |
| `setup.yaml` | How `book_job` is checked against the jobs |

The column names in `jobs.csv` are a guess. With a real export, change the names in `setup.yaml` to match.

## What happened

| Tool call | Customer | What really happened | The report should say |
|---|---|---|---|
| tc_01b | Maria | booked correctly | verified |
| tc_02a | James | the agent said 2:00 PM, the job is at 3:00 PM | **mismatch** on Start |
| tc_03b | Priya | the tool said "booked", but no job exists | **missing** |
| tc_04a | Tom | booked; the office cancelled it the next day | cancelled later, not the agent's fault |
| tc_05a | Ana | the job has a different phone number than the agent took | **mismatch** on Phone |
| tc_06a, tc_06b | Kevin | the agent called `book_job` twice for one job | **duplicate** |
| tc_07b | Leo | booked correctly | verified |
| 3 × check_availability | | only reads free slots | listed once as "not checked" |

Job 70008 (Rosa) was booked by a dispatcher. The agent never touched it, so the report doesn't mention it.

## Run it

From the repository's root folder:

```bash
uv run verilays lookback --actions examples/lookback_servicetitan/calls.json \
  --records examples/lookback_servicetitan/jobs.csv \
  --setup examples/lookback_servicetitan/setup.yaml --timezone America/Chicago
```

```
8 tool calls in 7 calls checked: 3 verified, 2 mismatch, 1 missing, 1 duplicate, 1 ambiguous.
```

Things worth checking by eye:

- The agent sends times in UTC (`2026-12-08T15:00:00Z`). ServiceTitan writes Dallas time with no zone
  (`12/8/2026 9:00 AM`). `--timezone America/Chicago` says how to read it, so Maria is verified. Run
  without it and every booking is a mismatch.
- The agent sends `+12145550101`, and ServiceTitan writes `(214) 555-0101`. They're the same number.

Try your own: change a `Start` or `Phone` in `jobs.csv`, or delete a row, and run it again.

## On your own agent

Export the jobs from ServiceTitan (Reports, as CSV or Excel), and pull the calls straight from Retell:

```bash
export RETELL_API_KEY=...
uv run verilays lookback --from retell --records jobs.csv --setup setup.yaml --timezone America/Chicago
```

The Make.com scenario has to send ServiceTitan's job number back to Retell (here `job_id`). Without it,
there's nothing to look the job up by.
