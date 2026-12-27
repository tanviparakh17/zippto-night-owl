# Bonus: do night users order more during the day too?
b = con.sql("""
WITH c AS (
 SELECT customer_id,
  count(*) FILTER (WHERE is_night AND since_launch) > 0 AS night_user,
  count(*) FILTER (WHERE NOT is_night AND NOT since_launch) AS day_before,
  count(*) FILTER (WHERE NOT is_night AND since_launch) AS day_after
 FROM orders GROUP BY 1)
SELECT night_user, count(*) AS customers, avg(day_before) AS day_before,
  avg(day_after) AS day_after, avg(day_after-day_before) AS change,
  1.96*stddev(day_after-day_before)/sqrt(count(*)) AS ci_half
FROM c GROUP BY 1 ORDER BY 1
""").df()
print(b.round(3).to_string(index=False))
