-- Did the April 2026 price increase change how often late-stage deals close? By company size
SELECT segment,
       CASE WHEN quarter >= '2026Q2' THEN '2. After price increase' ELSE '1. Before' END   AS period,
       COUNT(*)                                                                            AS deals,
       ROUND(AVG(CASE WHEN outcome = 'Won' THEN 1.0 ELSE 0 END), 3)                        AS won_this_quarter
FROM opportunities
WHERE outcome IN ('Won', 'Slipped', 'Lost')
  AND stage IN ('Decision maker bought-in', 'Contract sent')
GROUP BY segment, period
ORDER BY segment, period;
