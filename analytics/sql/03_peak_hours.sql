SELECT
    STRFTIME('%H', timestamp) AS hour_of_day,

    COUNT(*) AS total_events,

    COUNT(CASE
        WHEN event_type = 'open'
        AND status = 'success'
        THEN 1 END) AS openings,

    COUNT(CASE
        WHEN trigger_source = 'manual'
        AND status = 'success'
        THEN 1 END) AS manual_actions,

    COUNT(CASE
        WHEN trigger_source = 'simulated_arrival'
        AND event_type = 'open'
        AND status = 'success'
        THEN 1 END) AS automated_openings,

    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (),
        2
    ) AS activity_percentage,

    RANK() OVER (
        ORDER BY COUNT(*) DESC
    ) AS usage_rank

FROM events
GROUP BY STRFTIME('%H', timestamp)
ORDER BY usage_rank, hour_of_day;
