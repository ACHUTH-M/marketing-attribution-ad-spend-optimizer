-- Creates a cleaned marketing touchpoint table from raw_campaign_events.
-- Compatible with SQLite after loading the raw CSV into raw_campaign_events.

DROP TABLE IF EXISTS cleaned_campaign_events;

CREATE TABLE cleaned_campaign_events AS
SELECT
    CAST(user_id AS TEXT) AS user_id,
    TRIM(channel) AS channel,
    datetime(timestamp) AS timestamp,
    ROUND(CAST(cost AS REAL), 2) AS cost,
    CASE WHEN CAST(conversion_flag AS INTEGER) = 1 THEN 1 ELSE 0 END AS conversion_flag,
    CASE WHEN CAST(revenue AS REAL) < 0 THEN 0 ELSE ROUND(CAST(revenue AS REAL), 2) END AS revenue
FROM raw_campaign_events
WHERE user_id IS NOT NULL
  AND channel IN ('Paid Search', 'Social', 'Email', 'Affiliate', 'Direct')
  AND CAST(cost AS REAL) >= 0;
