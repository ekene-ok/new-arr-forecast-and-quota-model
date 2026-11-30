-- Data problems that make the forecast less trustworthy
WITH cur AS (
    SELECT * FROM opportunities
    WHERE quarter = (SELECT MAX(quarter) FROM opportunities)
      AND forecast_category IN ('Commit', 'Best case', 'Pipeline') AND outcome <> 'Pushed out this week'
)
SELECT 'Partner named but not marked partner-sourced (all quarters)' AS issue,
       COUNT(*) AS deals, SUM(amount) AS value
FROM opportunities WHERE partner_name IS NOT NULL AND COALESCE(source, '') <> 'Partner'
UNION ALL
SELECT 'Open this quarter, no activity for 3+ weeks', COUNT(*), SUM(amount)
FROM cur WHERE days_since_activity >= 21
UNION ALL
SELECT 'Open this quarter, close date moved 2+ times', COUNT(*), SUM(amount)
FROM cur WHERE close_date_pushes >= 2;
