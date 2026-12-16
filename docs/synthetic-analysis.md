# GaragePilot | Comparing activity across months

Across ten simulated garages, October 2026 recorded the highest monthly volume and daily activity. The simulation produced 14,361 events from December 2025 through November 2026.

## Did activity accelerate in March?

March recorded 1,278 events compared with 1,165 in February, a 9.70% increase. March also had three extra days. Dividing by calendar days shows a slight decline from 41.61 to 41.23 events per day (−0.92%).

![Monthly volume and events per calendar day](activity.png)

Use total counts to plan monthly storage and daily rates to compare typical workloads. These rates assume complete coverage across all ten garages. If coverage changes, divide by the number of garage-days observed.

## How often did automation handle a return?

The simulator pairs one manual exit with one return. Of 5,600 openings, 1,546 were automated. That represents 27.61% of all openings and 55.21% of the 2,800 eligible returns.

![Automation as a share of all openings and simulated returns](automation.png)

The generator increases automation probability over time. The trend demonstrates how the reporting pipeline handles changing behavior. It cannot establish real customer adoption. For live data, record eligible returns directly before calculating this rate.

## Reproduce the charts

With pandas and Matplotlib installed, run both scripts from the project root after generating data/processed/monthly_kpis.csv for the same synthetic run.

```bash
python analytics/visualizations/plot_automation.py
python analytics/visualizations/plot_activity.py
```

The charts recalculate on each run. The figures in this write-up describe the original 14,361-event sample.
