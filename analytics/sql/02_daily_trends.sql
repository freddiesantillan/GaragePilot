SELECT
    DATE(timestamp) AS activity_date,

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

    COUNT(CASE
        WHEN status = 'denied'
        THEN 1 END) AS denied,

    COUNT(CASE
        WHEN status = 'ignored'
        THEN 1 END) AS ignored,

    ROUND(
        100.0 * COUNT(CASE
            WHEN trigger_source = 'simulated_arrival'
            AND event_type = 'open'
            AND status = 'success'
            THEN 1 END)
        / NULLIF(COUNT(CASE
            WHEN event_type = 'open'
            AND status = 'success'
            THEN 1 END), 0),
        2
    ) AS automation_pct

FROM events
GROUP BY DATE(timestamp)
ORDER BY activity_date DESC;
