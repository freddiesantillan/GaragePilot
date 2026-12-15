WITH opening_summary AS (
    SELECT
        trigger_source,
        COUNT(*) AS total_openings
    FROM events
    WHERE event_type = 'open'
        AND status = 'success'
    GROUP BY trigger_source
),

adoption_metrics AS (
    SELECT
        trigger_source,
        total_openings,
        SUM(total_openings) OVER () AS all_openings
    FROM opening_summary
)

SELECT
    CASE
        WHEN trigger_source = 'manual'
            THEN 'Manual'
        WHEN trigger_source = 'simulated_arrival'
            THEN 'Automated'
        ELSE 'Other'
    END AS opening_method,

    total_openings,

    ROUND(
        100.0 * total_openings /
        NULLIF(all_openings, 0),
        2
    ) AS adoption_percentage,

    RANK() OVER (
        ORDER BY total_openings DESC
    ) AS usage_rank

FROM adoption_metrics
ORDER BY usage_rank;
