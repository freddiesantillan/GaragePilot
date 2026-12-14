# GaragePilot

**Freddie Santillan · Business analytics portfolio**<br>
Python · SQLite · Flask · JavaScript · Docker · GitHub Actions

[![GaragePilot tests](https://github.com/freddiesantillan/GaragePilot/actions/workflows/tests.yml/badge.svg)](https://github.com/freddiesantillan/GaragePilot/actions/workflows/tests.yml)

**Can a simulated arrival open the garage once, even when the same signal repeats?** GaragePilot records each decision and uses SQL to distinguish openings, duplicate signals and denied access. The distinction matters because ignoring a repeated signal can be the correct outcome.

[Read the analysis](docs/case-study.md) · [Explore six SQL reports](analytics/sql/) · [Download the interactive demo](docs/index.html?raw=true)

![Platinum analytics showing 32 simulator events, 11 openings and one denial over three active days](docs/platinum-analytics.webp)

*December 14 dashboard snapshot. The chart shows daily event volume. The earlier SQL analysis below covers December 12–13.*

## What the data showed

| Question | Result from 30 simulator events |
| --- | --- |
| How often did automation open the door? | 4 of 10 successful openings (40%). The other six were manual. |
| What happened to repeated arrivals? | The simulator marked 5 of 9 arrival signals as duplicates (55.56%) and ignored them. |
| Did activity change between days? | Both days recorded 15 events and five openings. Two days of deliberate tests cannot establish a trend. |

**Recommendation:** Track arrival signals separately from door openings. A single success percentage would lump expected denials and duplicate handling together with faults. The next experiment should compare independently recorded arrivals with notification-only signals to measure missed arrivals.

## Try the simulator in a minute

Download [the standalone HTML demo](docs/index.html?raw=true) and open it in a browser. It uses sample data, works offline and resets on reload.

1. Select **Leave**, **Arrive**, then **Close**.
2. Select **Arrive** again. The door stays closed and the history records a duplicate.
3. Go to **Analytics**, switch between 7 and 30 days and export the daily counts as CSV.

## How it works

The [Flask app](dashboard/app.py) applies the [arrival rule](simulator/logic.py), classifies the outcome and saves state and history in SQLite. The dashboard polls every five seconds. The six SQL reports run separately against the event history.

| Component | Evidence |
| --- | --- |
| Data migration | [Backfill and validation](analytics/migrate_events.py) preserved 29 historical records in a backup test. |
| Event classification | [Python classifier](analytics/event_classifier.py) records the trigger, outcome and door state before and after each action. |
| Reporting | [Read-only runner](analytics/run_report.sh) executes SQL against the running Docker database. |
| Quality checks | [Tests](tests/) cover rules and API behavior. [GitHub Actions](.github/workflows/tests.yml) runs the suite on pushes and pull requests. |

## Run locally on Windows

With Python 3.13 and Git installed, open PowerShell. Skip the first two lines if you are already in the project folder.

```powershell
git clone https://github.com/freddiesantillan/GaragePilot.git
Set-Location GaragePilot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m dashboard.app
```

Open [the dashboard](http://127.0.0.1:5000). Keep the terminal open and press Ctrl+C to stop the server.

Run the test suite from the project root.

```powershell
.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v
```

For a local Docker deployment with the included Dockerfile, run these commands in Bash on a Docker host with an unused container name.

```bash
docker build -t garagepilot-local .
docker run -d --name garagepilot -p 127.0.0.1:5000:5000 -v garagepilot_local:/app/data garagepilot-local
```

Visit the dashboard and record a few events before running a report.

```bash
./analytics/run_report.sh analytics/sql/01_executive_summary.sql
```

## Scope

This project simulates one door. It has no physical actuator, phone detection or identity verification. Keep the application local. The standalone demo is the shareable version. Keep databases, logs, device identifiers and deployment configuration private.
