-- Default rate by credit-limit band. Runs on Athena over the curated table;
-- locally the same SQL runs on SQLite.
SELECT
    CASE
        WHEN LIMIT_BAL < 50000  THEN 'under 50k'
        WHEN LIMIT_BAL < 150000 THEN '50k-150k'
        WHEN LIMIT_BAL < 300000 THEN '150k-300k'
        ELSE 'over 300k'
    END AS band,
    ROUND(100.0 * AVG(defaulted), 2) AS default_rate_pct,
    COUNT(*) AS clients
FROM credit_default
GROUP BY band
ORDER BY MIN(LIMIT_BAL);
