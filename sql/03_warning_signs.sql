-- Commit deals in past quarters: how often they closed, by warning sign
WITH c AS (
    SELECT *,
           CASE WHEN days_since_activity >= 21 AND close_date_pushes >= 2 THEN '4. Both'
                WHEN days_since_activity >= 21 THEN '2. No activity for 3+ weeks'
                WHEN close_date_pushes >= 2 THEN '3. Close date moved 2+ times'
                ELSE '1. No warning sign' END AS warning
    FROM opportunities
    WHERE outcome IN ('Won', 'Slipped', 'Lost') AND forecast_category = 'Commit'
)
SELECT warning,
       COUNT(*)                                                       AS deals,
       SUM(amount)                                                    AS value,
       ROUND(AVG(CASE WHEN outcome = 'Won' THEN 1.0 ELSE 0 END), 3)   AS won_this_quarter
FROM c
GROUP BY warning
ORDER BY warning, deals DESC;
