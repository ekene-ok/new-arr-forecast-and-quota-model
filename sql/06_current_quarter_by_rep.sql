-- The current quarter in week 9, rep by rep
WITH cur AS (
    SELECT * FROM opportunities
    WHERE quarter = (SELECT MAX(quarter) FROM opportunities) AND outcome <> 'Pushed out this week'
)
SELECT t.rep,
       t.target,
       SUM(CASE WHEN stage = 'Closed won' THEN amount ELSE 0 END)                          AS won_to_date,
       SUM(CASE WHEN stage <> 'Closed won' THEN amount ELSE 0 END)                         AS open_pipeline,
       ROUND(SUM(CASE WHEN stage <> 'Closed won' THEN amount ELSE 0 END)
             / NULLIF(t.target - SUM(CASE WHEN stage = 'Closed won' THEN amount ELSE 0 END), 0), 2) AS coverage,
       SUM(CASE WHEN forecast_category = 'Commit' THEN amount ELSE 0 END)                  AS commit,
       COUNT(*) FILTER (WHERE forecast_category = 'Commit' AND days_since_activity >= 21)  AS stalled_commit_deals,
       SUM(CASE WHEN forecast_category = 'Commit' AND days_since_activity >= 21 THEN amount ELSE 0 END) AS stalled_commit_value,
       COUNT(*) FILTER (WHERE stage <> 'Closed won' AND close_date_pushes >= 2)            AS deals_pushed_twice
FROM targets t
LEFT JOIN cur USING (rep)
WHERE t.quarter = (SELECT MAX(quarter) FROM opportunities)
GROUP BY t.rep, t.target
ORDER BY coverage;
