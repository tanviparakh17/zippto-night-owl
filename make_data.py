import duckdb
con = duckdb.connect()
con.execute(open('clean.sql').read())
con.execute("""COPY (
WITH cost AS (  -- night store cost per night order, by city (includes store-nights with no orders)
 SELECT o.city, 2300.0*s.stores*((SELECT max(ist)::DATE FROM orders)-DATE '2026-09-28'+1)/count(*) AS per_order
 FROM orders o JOIN (SELECT city, count(*) stores FROM stores WHERE night_enabled GROUP BY city) s USING(city)
 WHERE o.is_night AND o.since_launch GROUP BY o.city, s.stores)
SELECT o.city, o.store_id, date_trunc('week', o.ist)::DATE AS week,
 CASE WHEN hour(o.ist)<4 THEN '1. Night 00-04' WHEN hour(o.ist)<12 THEN '2. Morning 04-12'
      WHEN hour(o.ist)<17 THEN '3. Afternoon 12-17' ELSE '4. Evening 17-24' END AS hour_band,
 coalesce(o.experiment_group,'not assigned') AS experiment_group,
 dense_rank() OVER (ORDER BY o.customer_id) AS customer_key,
 o.gmv, o.on_time::INT AS on_time,
 o.margin_before_store - CASE WHEN o.is_night AND o.since_launch THEN c.per_order ELSE 0 END AS margin
FROM orders o LEFT JOIN cost c USING(city)
) TO 'dashboard_data.parquet' (COMPRESSION zstd)""")
