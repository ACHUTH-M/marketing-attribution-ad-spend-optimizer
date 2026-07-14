-- Channel-level spend and observed conversion aggregation.

SELECT
    channel,
    COUNT(*) AS touchpoints,
    COUNT(DISTINCT user_id) AS users_reached,
    ROUND(SUM(cost), 2) AS spend,
    SUM(conversion_flag) AS observed_last_touch_conversions,
    ROUND(SUM(revenue), 2) AS observed_last_touch_revenue
FROM cleaned_campaign_events
GROUP BY channel
ORDER BY spend DESC;
