WITH monthly_metrics AS (
    SELECT
        STRFTIME('%Y-%m', timestamp) AS month,
        COUNT(*) AS total_events,

        COUNT(CASE
            WHEN event_type = 'open'
            AND status = 'success'
            THEN 1 END) AS openings,

        COUNT(CASE
            WHEN trigger_source = 'simulated_arrival'
            AND event_type = 'open'
            AND status = 'success'
            THEN 1 END) AS automated_openings,

        COUNT(CASE
            WHEN status = 'denied'
            THEN 1 END) AS denied_events

    FROM events
    GROUP BY STRFTIME('%Y-%m', timestamp)
),

monthly_comparison AS (
    SELECT *,
        LAG(total_events) OVER (
            ORDER BY month
        ) AS previous_events,

        LAG(month) OVER (
            ORDER BY month
        ) AS previous_month

    FROM monthly_metrics
)

SELECT
    month,
    total_events,
    openings,
    automated_openings,
    denied_events,

    ROUND(
        100.0 * automated_openings /
        NULLIF(openings, 0), 2
    ) AS automation_pct,

    CASE WHEN previous_month =
        STRFTIME('%Y-%m', month || '-01', '-1 month')
    THEN ROUND(
        100.0 * (total_events - previous_events)
        / NULLIF(previous_events, 0), 2
    ) END AS monthly_growth_pct

FROM monthly_comparison
ORDER BY month DESC;
