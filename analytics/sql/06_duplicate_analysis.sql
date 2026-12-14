WITH arrival_events AS (
    SELECT
        id,
        timestamp,
        message,
        status,
        event_type,
        LAG(timestamp) OVER (
            ORDER BY timestamp, id
        ) AS previous_arrival
    FROM events
    WHERE trigger_source = 'simulated_arrival'
),

arrival_metrics AS (
    SELECT
        *,
        ROUND(
            (JULIANDAY(timestamp) -
             JULIANDAY(previous_arrival)) * 86400,
            2
        ) AS seconds_since_previous
    FROM arrival_events
)

SELECT
    COUNT(*) AS total_arrivals,

    COUNT(CASE
        WHEN message = 'Duplicate arrival ignored.'
        THEN 1 END) AS duplicate_arrivals,

    COUNT(CASE
        WHEN status = 'success'
        AND event_type = 'open'
        THEN 1 END) AS successful_openings,

    ROUND(
        100.0 * COUNT(CASE
            WHEN message = 'Duplicate arrival ignored.'
            THEN 1 END)
        / NULLIF(COUNT(*), 0),
        2
    ) AS duplicate_rate_pct,

    ROUND(
        AVG(CASE
            WHEN message = 'Duplicate arrival ignored.'
            THEN seconds_since_previous END),
        2
    ) AS avg_duplicate_interval_sec

FROM arrival_metrics;
