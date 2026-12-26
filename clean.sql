-- 1. IST timestamps (values ending in Z are UTC: +5:30), one spelling per city, drop duplicates and test orders
CREATE TABLE raw AS SELECT * FROM read_csv('orders.csv', header=true, all_varchar=true);
CREATE TABLE typed AS SELECT order_id, customer_id, store_id, status, source_system,
  CAST(rtrim(created_at,'Z') AS TIMESTAMP) + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ist,
  CAST(gmv AS DOUBLE) gmv, CAST(discount AS DOUBLE) discount, CAST(delivery_fee AS DOUBLE) delivery_fee,
  CAST(promised_minutes AS DOUBLE) promised, CAST(delivered_minutes AS DOUBLE) delivered,
  lower(is_test)='true' AS is_test FROM raw;
-- the same order can appear once per source system; keep one row per order_id + status
CREATE TABLE dedup AS SELECT * FROM typed
  QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system)=1;
-- city comes from stores.csv, which has one clean spelling
CREATE TABLE stores AS SELECT * FROM 'stores.csv';
CREATE TABLE rider AS SELECT * FROM 'cost_rider_by_hour.csv';
CREATE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund
  FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
CREATE TABLE orders AS SELECT d.order_id, d.customer_id, d.store_id, s.city, d.ist,
  hour(d.ist)<4 AS is_night, d.ist>=TIMESTAMP '2026-09-28' AS since_launch,
  d.gmv, d.discount, d.delivery_fee, d.delivered<=d.promised AS on_time,
  coalesce(f.refund,0) refund, e.experiment_group,
  0.22*(d.gmv-d.discount)+d.delivery_fee-r.rider_cost_per_order-7 AS margin_before_store
  FROM dedup d JOIN stores s USING(store_id) JOIN rider r ON r.hour=hour(d.ist)
  LEFT JOIN refunds f USING(order_id)
  LEFT JOIN 'experiment_assignment.csv' e USING(customer_id)
  WHERE d.status='DELIVERED' AND NOT d.is_test;
