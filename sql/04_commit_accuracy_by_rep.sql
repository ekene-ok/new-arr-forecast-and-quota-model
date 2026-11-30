-- How much of each rep's Commit actually closed in the quarter, across past quarters
SELECT rep,
       COUNT(*) FILTER (WHERE forecast_category = 'Commit')                                      AS commit_deals,
       ROUND(SUM(CASE WHEN forecast_category = 'Commit' AND outcome = 'Won' THEN amount ELSE 0 END)
             / NULLIF(SUM(CASE WHEN forecast_category = 'Commit' THEN amount ELSE 0 END), 0), 3) AS commit_value_won,
       ROUND(SUM(CASE WHEN forecast_category = 'Best case' AND outcome = 'Won' THEN amount ELSE 0 END)
             / NULLIF(SUM(CASE WHEN outcome = 'Won' AND forecast_category IN ('Commit', 'Best case', 'Pipeline')
                               THEN amount ELSE 0 END), 0), 3)                                   AS won_value_from_best_case
FROM opportunities
WHERE outcome IN ('Won', 'Slipped', 'Lost')
  AND forecast_category IN ('Commit', 'Best case', 'Pipeline')
GROUP BY rep
HAVING COUNT(*) FILTER (WHERE forecast_category = 'Commit') >= 10
ORDER BY commit_value_won;
