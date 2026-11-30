-- What changed in the current quarter's pipeline since last week
WITH cur AS (SELECT * FROM opportunities WHERE quarter = (SELECT MAX(quarter) FROM opportunities))
SELECT 'Pushed out to next quarter' AS change, COUNT(*) AS deals, SUM(amount) AS value
FROM cur WHERE outcome = 'Pushed out this week'
UNION ALL
SELECT 'Moved up a stage', COUNT(*), SUM(amount)
FROM cur WHERE stage <> stage_last_week
UNION ALL
SELECT 'New to this quarter', COUNT(*), SUM(amount)
FROM cur WHERE NOT in_quarter_last_week;
