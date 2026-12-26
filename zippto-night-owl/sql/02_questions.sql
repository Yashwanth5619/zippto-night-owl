-- Q1 Delivered orders after cleaning
SELECT count(*) AS orders FROM orders_clean;
-- Q2 Net GMV by city since launch
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders_clean WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;
-- Q3 Night share of orders since launch
SELECT round(100.0*avg(night::INT),2) AS night_share_pct FROM orders_clean WHERE since_launch;
-- Q4 AOV night vs day
SELECT night, round(avg(gmv),2) AS aov FROM orders_clean WHERE since_launch GROUP BY night ORDER BY night DESC;
-- Q5 On-time % night vs day
SELECT night, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders_clean WHERE since_launch GROUP BY night ORDER BY night DESC;
-- Q6 Contribution margin per order
SELECT night, round(avg(cm),2) AS cm_per_order FROM orders_clean WHERE since_launch GROUP BY night ORDER BY night DESC;
-- Q7 City with most negative night CM per order
SELECT city, round(avg(cm),2) AS night_cm_per_order FROM orders_clean WHERE since_launch AND night GROUP BY city ORDER BY night_cm_per_order;
-- Q8 Night repeat rate
SELECT round(100.0*avg((n>=2)::INT),2) AS repeat_pct, count(*) AS night_customers FROM (SELECT customer_id, count(*) n FROM orders_clean WHERE since_launch AND night GROUP BY 1);
-- Q9 Refund rate
SELECT night, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders_clean WHERE since_launch GROUP BY night ORDER BY night DESC;
-- Q10 Duplicate rows removed
SELECT (SELECT count(*) FROM std) - (SELECT count(*) FROM dedup) AS duplicate_rows;
-- Q11 Raw rows stamped in UTC
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12 Night orders per assigned user, and lift
WITH g AS (
  SELECT a.experiment_group AS grp, count(o.order_id)*1.0/count(DISTINCT a.customer_id) AS per_user
  FROM assignment a LEFT JOIN orders_clean o ON o.customer_id=a.customer_id AND o.night AND o.since_launch
  GROUP BY 1)
SELECT round(f.per_user,4) AS free_delivery, round(c.per_user,4) AS control, round(100*(f.per_user/c.per_user-1),2) AS lift_pct
FROM g f, g c WHERE f.grp='free_delivery' AND c.grp='control';
