-- Q1
SELECT COUNT(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, ROUND(SUM(gmv)-SUM(refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT ROUND(100.0*AVG(period='night'),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT period, ROUND(AVG(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY period;
-- Q5
SELECT period, ROUND(100.0*AVG(on_time),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY period;
-- Q6
WITH v AS (SELECT period, COUNT(*) n, SUM(net_revenue-rider_cost-packaging_cost) cm FROM orders WHERE since_launch GROUP BY period)
SELECT period, ROUND((cm - CASE WHEN period='night' THEN (SELECT SUM(store_cost) FROM store_nights) ELSE 0 END)/n,2) AS cm_per_order FROM v;
-- Q7
WITH v AS (SELECT city, COUNT(*) n, SUM(net_revenue-rider_cost-packaging_cost) cm FROM orders WHERE since_launch AND period='night' GROUP BY city),
     s AS (SELECT city, SUM(store_cost) sc FROM store_nights GROUP BY city)
SELECT city, ROUND((cm-sc)/n,2) AS night_cm_per_order FROM v JOIN s USING(city) ORDER BY night_cm_per_order;
-- Q8
WITH c AS (SELECT customer_id, COUNT(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1)
SELECT ROUND(100.0*AVG(n>=2),2) AS night_repeat_pct, COUNT(*) AS night_customers FROM c;
-- Q9
SELECT period, ROUND(100.0*SUM(refund)/SUM(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY period;
-- Q10
SELECT (SELECT COUNT(*) FROM std)-(SELECT COUNT(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT COUNT(*) AS raw_utc_rows FROM raw_orders WHERE source_system='legacy_pos';
-- Q12
WITH u AS (SELECT experiment_group g, COUNT(*) users FROM experiment GROUP BY 1),
     n AS (SELECT experiment_group g, COUNT(*) orders FROM orders WHERE since_launch AND period='night' GROUP BY 1),
     r AS (SELECT g, 1.0*orders/users AS per_user FROM u JOIN n USING(g))
SELECT ROUND(f.per_user,4) AS free_delivery, ROUND(c.per_user,4) AS control, ROUND(100*(f.per_user/c.per_user-1),2) AS lift_pct
FROM r f, r c WHERE f.g='free_delivery' AND c.g='control';
