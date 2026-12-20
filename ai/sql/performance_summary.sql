SELECT
    model,

    COUNT(*) AS total_requests,

    SUM(
        CASE WHEN fallback_used = 0
        THEN 1 ELSE 0 END
    ) AS successful_reports,

    SUM(fallback_used) AS fallback_requests,

    ROUND(
        100.0 * SUM(fallback_used)
        / NULLIF(COUNT(*), 0),
        2
    ) AS fallback_percentage,

    ROUND(
        AVG(tokens_per_second), 2
    ) AS avg_tokens_per_second,

    ROUND(
        AVG(total_duration_seconds), 3
    ) AS avg_request_seconds,

    ROUND(
        AVG(load_duration_seconds), 3
    ) AS avg_load_seconds,

    ROUND(
        MIN(total_duration_seconds), 3
    ) AS fastest_request_seconds,

    ROUND(
        MAX(total_duration_seconds), 3
    ) AS slowest_request_seconds,

    SUM(input_tokens) AS total_input_tokens,

    SUM(output_tokens) AS total_output_tokens,

    COUNT(DISTINCT DATE(timestamp)) AS active_days

FROM ai_performance

GROUP BY model

ORDER BY total_requests DESC;