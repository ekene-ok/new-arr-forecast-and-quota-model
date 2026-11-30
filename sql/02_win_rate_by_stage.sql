-- How often open deals at each stage in week 9 actually closed that quarter, against HubSpot's default probability
SELECT stage,
       CASE stage WHEN 'Appointment scheduled' THEN 0.2 WHEN 'Qualified to buy' THEN 0.4
                  WHEN 'Presentation scheduled' THEN 0.6 WHEN 'Decision maker bought-in' THEN 0.8
                  ELSE 0.9 END                                                             AS hubspot_probability,
       COUNT(*)                                                                            AS deals,
       ROUND(AVG(CASE WHEN outcome = 'Won' THEN 1.0 ELSE 0 END), 3)                        AS won_this_quarter,
       ROUND(AVG(CASE WHEN outcome = 'Slipped' THEN 1.0 ELSE 0 END), 3)                    AS slipped,
       ROUND(AVG(CASE WHEN outcome = 'Lost' THEN 1.0 ELSE 0 END), 3)                       AS lost
FROM opportunities
WHERE outcome IN ('Won', 'Slipped', 'Lost')
  AND forecast_category IN ('Commit', 'Best case', 'Pipeline')
GROUP BY stage
ORDER BY hubspot_probability;
