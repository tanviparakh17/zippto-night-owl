-- Q1
SELECT count(*) delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100*avg(is_night::INT),2) night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT is_night, round(avg(gmv),2) aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q5
SELECT is_night, round(100*avg(on_time::INT),2) on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q6 (night store cost: every night-enabled store x every night since launch)
WITH n AS (SELECT (max(ist)::DATE - DATE '2026-09-28')+1 nights FROM orders),
c AS (SELECT 2300.0*nights*(SELECT count(*) FROM stores WHERE night_enabled) AS store_cost, nights FROM n)
SELECT is_night, round((sum(margin_before_store) - CASE WHEN is_night THEN any_value(store_cost) ELSE 0 END)/count(*),2) cm_per_order, any_value(nights) nights
FROM orders, c WHERE since_launch GROUP BY is_night ORDER BY 1;
-- Q7
WITH n AS (SELECT (max(ist)::DATE - DATE '2026-09-28')+1 nights FROM orders),
c AS (SELECT city, 2300.0*count(*)*any_value(nights) AS store_cost FROM stores, n WHERE night_enabled GROUP BY city)
SELECT city, round((sum(margin_before_store)-any_value(store_cost))/count(*),2) night_cm_per_order, count(*) night_orders
FROM orders JOIN c USING(city) WHERE since_launch AND is_night GROUP BY city ORDER BY 2;
-- Q8
SELECT round(100*avg((k>=2)::INT),2) repeat_pct, count(*) night_customers FROM
 (SELECT customer_id, count(*) k FROM orders WHERE since_launch AND is_night GROUP BY 1);
-- Q9
SELECT is_night, round(100*sum(refund)/sum(gmv),3) refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q10
SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) duplicate_rows_removed;
-- Q11
SELECT count(*) utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT experiment_group, count(*) users FROM 'experiment_assignment.csv' GROUP BY 1),
o AS (SELECT experiment_group, count(*) night_orders FROM orders WHERE since_launch AND is_night GROUP BY 1),
x AS (SELECT experiment_group, night_orders*1.0/users per_user FROM u JOIN o USING(experiment_group))
SELECT *, round(100*(per_user/(SELECT per_user FROM x WHERE experiment_group='control')-1),2) lift_pct FROM x ORDER BY 1;
