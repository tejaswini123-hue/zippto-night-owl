-- 1. Standardise: IST timestamps (legacy_pos is UTC, app is IST) and canonical city names.
CREATE TABLE std AS
SELECT order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city))
    WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN source_system='legacy_pos'
       THEN datetime(replace(replace(created_at,'T',' '),'Z',''), '+330 minutes')
       ELSE datetime(created_at) END AS ist,
  status, CAST(gmv AS REAL) gmv, CAST(discount AS REAL) discount, CAST(delivery_fee AS REAL) delivery_fee,
  promo_code, CAST(promised_minutes AS INT) promised_minutes,
  CAST(NULLIF(delivered_minutes,'') AS REAL) delivered_minutes, is_test
FROM raw_orders;

-- 2. Remove duplicates (identical once standardised), then test orders.
CREATE TABLE dedup AS SELECT DISTINCT * FROM std;
CREATE TABLE clean AS SELECT * FROM dedup WHERE is_test <> 'True';

-- 3. Refunds: collapse negative rows onto their original order (<order_id>-R).
CREATE TABLE refunds AS
SELECT replace(order_id,'-R','') AS order_id, -SUM(gmv) AS refund
FROM clean WHERE status='REFUNDED' GROUP BY 1;
CREATE INDEX ix_ref ON refunds(order_id);

-- 4. One row per delivered order, with derived fields and costs.
CREATE TABLE orders AS
SELECT c.order_id, c.customer_id, c.store_id, c.city, c.ist, date(c.ist) AS order_date,
  CAST(strftime('%H',c.ist) AS INT) AS hour,
  CASE WHEN CAST(strftime('%H',c.ist) AS INT) < 4 THEN 'night' ELSE 'day' END AS period,
  c.ist >= '2026-09-28 00:00:00' AS since_launch,
  CAST((julianday(date(c.ist)) - julianday('2026-08-03'))/7 AS INT) + 1 AS week,
  c.gmv, c.discount, c.delivery_fee, c.promo_code,
  c.delivered_minutes <= c.promised_minutes AS on_time,
  COALESCE(r.refund,0) AS refund,
  e.experiment_group,
  0.22*(c.gmv-c.discount) + c.delivery_fee AS net_revenue,
  CAST(k.rider_cost_per_order AS REAL) AS rider_cost, 7.0 AS packaging_cost
FROM clean c
LEFT JOIN refunds r USING(order_id)
LEFT JOIN experiment e USING(customer_id)
JOIN rider_cost k ON CAST(k.hour AS INT) = CAST(strftime('%H',c.ist) AS INT)
WHERE c.status='DELIVERED';

-- 5. Night store cost: every night-enabled store x every night since launch, orders or not.
CREATE TABLE store_nights AS
WITH RECURSIVE nights(d) AS (
  SELECT '2026-09-28' UNION ALL
  SELECT date(d,'+1 day') FROM nights WHERE d < (SELECT MAX(order_date) FROM orders))
SELECT s.store_id, s.city, n.d AS order_date, 2300.0 AS store_cost,
  (SELECT COUNT(*) FROM orders o WHERE o.period='night' AND o.store_id=s.store_id AND o.order_date=n.d) AS orders
FROM stores s CROSS JOIN nights n WHERE s.night_enabled='True';
