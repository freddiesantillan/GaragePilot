# When does ignoring an arrival count as correct behavior?

[GaragePilot](../README.md) · Freddie Santillan · December 2026

## Decision

Should the team treat every arrival that leaves the garage closed as an automation failure? A second arrival after a manual close could reopen the door against the user's intent. The simulator therefore requires a departure before another arrival can trigger an opening.

## Method

Each row represents a simulator event. The migration retained the original ID, timestamp and message and added event type, trigger source, status and two door states. Historical fields remained empty where the message alone could not establish a value. A repeat migration test on a copy verified that all 29 original records survived unchanged and that a second run did not change the migrated rows.

The analysis uses a later snapshot of 30 events from December 12–13. The screenshot in the README includes two additional manual actions on December 14. They raised the opening count from 10 to 11.

## Six questions, six queries

| Query | What it measures | Finding |
| --- | --- | --- |
| [Executive summary](../analytics/sql/01_executive_summary.sql) | Conditional counts | 30 events, 10 openings, one denial |
| [Daily trends](../analytics/sql/02_daily_trends.sql) | Counts by calendar day | 15 events and five openings each day |
| [Peak hours](../analytics/sql/03_peak_hours.sql) | Hourly volume ranked with RANK | 15 events at 20:00 and 14 at 10:00, consistent with concentrated testing |
| [Opening method](../analytics/sql/04_automation_adoption.sql) | Share of successful openings by source | Six manual and four simulated arrivals |
| [Monthly comparison](../analytics/sql/05_monthly_performance.sql) | Change from the previous calendar month using LAG | No November baseline, so December growth is unavailable |
| [Duplicate analysis](../analytics/sql/06_duplicate_analysis.sql) | Time from the previous arrival signal to each labeled duplicate | Five duplicates, mean interval 208.4 seconds |

## Why the denominator matters

Four automated openings divided by **10 successful openings** gives a 40% automation share. Five duplicate signals divided by **nine simulated arrivals** gives a 55.56% duplicate share. Those percentages answer different questions. Neither measures real-world system reliability.

The simulator deliberately generates duplicate and guest scenarios. The duplicate query relies on the exact history message, so a future wording change could alter the metric. A stable reason code would distinguish repeat arrivals from an already-open door without parsing display text.

## Next experiment

Record independent arrival times during a notification-only trial. Match at most one signal to each observed arrival within a predefined time window. Report missed arrivals, extra signals and the time to the first matched signal separately. Review unmatched cases before adjusting the rule. Keep device identities and location records outside the repository.
