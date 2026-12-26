-- Contribution margin per order since launch by hour band and city.
WITH sn AS (SELECT store_id, order_date, store_cost/orders AS alloc FROM store_nights WHERE orders>0),
x AS (SELECT o.*, CASE WHEN hour<4 THEN '00-04' WHEN hour<8 THEN '04-08' WHEN hour<12 THEN '08-12'
          WHEN hour<16 THEN '12-16' WHEN hour<20 THEN '16-20' ELSE '20-24' END AS band,
        CASE WHEN period='night' THEN sn.alloc ELSE 0 END AS store_cost
      FROM orders o LEFT JOIN sn USING(store_id,order_date) WHERE since_launch)
SELECT city, band, COUNT(*) AS orders, ROUND(AVG(gmv),1) gmv, ROUND(AVG(discount),1) discount,
  ROUND(AVG(net_revenue),2) net_revenue, ROUND(AVG(rider_cost),2) rider, 7.0 AS packaging,
  ROUND(AVG(store_cost),2) store, ROUND(AVG(net_revenue-rider_cost-packaging_cost-store_cost),2) cm_per_order,
  ROUND(AVG(refund),2) refund, ROUND(AVG(net_revenue-rider_cost-packaging_cost-store_cost-refund),2) cm_after_full_refund
FROM x GROUP BY city, band ORDER BY city, band;
