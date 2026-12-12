# GaragePilot

[![GaragePilot tests](https://github.com/freddiesantillan/GaragePilot/actions/workflows/tests.yml/badge.svg)](https://github.com/freddiesantillan/GaragePilot/actions/workflows/tests.yml)

A local garage simulator that explores a practical question. How can a phone trigger one opening when its owner arrives home, even if it reconnects to Wi-Fi several times?

The prototype models one door and works independently of the vehicle. It simulates arrivals and permissions. Phone detection, device authentication and physical door control are future work.

![GaragePilot dashboard showing a simulated open door, daily event chart and recent activity](docs/dashboard.webp)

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

## Try a duplicate arrival

Choose **Close** if the door is open, then **Leave** to start away from home.

| Action | Expected behavior |
| --- | --- |
| Arrive | Door opens and presence changes to Home |
| Close | Door closes while presence stays Home |
| Arrive again | Door stays closed and the duplicate appears in history |
| Guest | Access is denied and the denied count increases |
| Leave, then Arrive | A new arrival can open the door |

The simulator records departure separately from door position. Leaving never closes the door automatically.

## How the dashboard works

```mermaid
flowchart TD
  A[Browser] -->|GET or POST| B[Flask API]
  B -->|Arrival decision| C[Python rule]
  B -->|Read and write| D[(SQLite)]
  B -->|JSON| A
```

The browser refreshes every five seconds. Flask stores dashboard state and event history in SQLite. The chart counts events by local calendar day over 7 or 30 days. Open requests count manual open and successful simulated arrival messages. They cannot confirm physical door movement.

The command-line simulator shares event history with the dashboard and keeps its own door and presence state in memory. Only the command-line simulator writes activity.log.

## Test and analyze

Run these commands from the project root. Record a few events before running analytics.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe simulator/analytics.py
```

The rule tests check individual decisions. The API tests use temporary databases to check sequences of events without changing local history. GitHub Actions runs both suites on pushes and pull requests.

## Scope

Keep the server on localhost. Anyone who can use the simulator can choose Arrive or operate its manual controls. The next experiment is to measure missed and duplicate phone arrivals in notification-only mode. Keep device identifiers, home coordinates, logs and databases out of public commits.
