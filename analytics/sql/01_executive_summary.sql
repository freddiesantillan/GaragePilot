SELECT
    COUNT(*) AS total_events,

    COUNT(CASE
        WHEN event_type = 'open'
        AND status = 'success'
        THEN 1 END) AS total_openings,

    COUNT(CASE
        WHEN trigger_source = 'manual'
        AND event_type = 'open'
        AND status = 'success'
        THEN 1 END) AS manual_openings,

    COUNT(CASE
        WHEN trigger_source = 'simulated_arrival'
        AND event_type = 'open'
        AND status = 'success'
        THEN 1 END) AS automated_openings,

    COUNT(CASE
        WHEN status = 'denied'
        THEN 1 END) AS denied_events,

    COUNT(CASE
        WHEN message = 'Duplicate arrival ignored.'
        THEN 1 END) AS duplicate_arrivals,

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
    ) AS automation_percentage

FROM events;
