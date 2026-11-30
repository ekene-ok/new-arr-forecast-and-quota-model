-- Each quarter as it looked in week 9 and how it ended
SELECT d.quarter,
       t.target,
       SUM(CASE WHEN stage = 'Closed won' THEN amount ELSE 0 END)                               AS won_by_week_9,
       SUM(CASE WHEN forecast_category IN ('Commit', 'Best case', 'Pipeline')
                 AND outcome <> 'Pushed out this week' THEN amount ELSE 0 END)                   AS open_pipeline,
       SUM(CASE WHEN outcome = 'Won' THEN amount ELSE 0 END)                                     AS won_in_quarter,
       SUM(CASE WHEN stage = 'Created after week 9' THEN amount ELSE 0 END)                      AS won_from_late_deals,
       ROUND(SUM(CASE WHEN outcome = 'Won' THEN amount ELSE 0 END) / t.target, 3)                AS share_of_target
FROM opportunities d
JOIN (SELECT quarter, SUM(target) AS target FROM targets GROUP BY quarter) t USING (quarter)
GROUP BY d.quarter, t.target
ORDER BY d.quarter;
