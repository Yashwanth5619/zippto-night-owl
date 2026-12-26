-- DuckDB. Raw CSVs are expected in data/raw/
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/raw/orders.csv', header=true, types={'created_at':'VARCHAR'});
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('data/raw/stores.csv', header=true);
CREATE OR REPLACE TABLE assignment AS SELECT * FROM read_csv('data/raw/experiment_assignment.csv', header=true);
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv('data/raw/cost_rider_by_hour.csv', header=true);

-- Fix 1: UTC (legacy_pos, ends in Z) -> IST. Fix 2: city spellings.
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
    + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts_ist,
  CASE lower(trim(city))
    WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city
FROM raw;

-- Fix 3: duplicates (same order_id + status, after time and city are standardised)
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system) = 1;

-- Fix 4: test orders
CREATE OR REPLACE TABLE no_test AS SELECT * FROM dedup WHERE NOT is_test;

-- Fix 5: refunds are negative rows with id '<order_id>-R'; attach them to the original order
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
FROM no_test WHERE status='REFUNDED' GROUP BY 1;

CREATE OR REPLACE TABLE orders_clean AS
WITH o AS (
  SELECT d.order_id, d.customer_id, d.store_id, d.city, d.ts_ist, d.gmv, d.discount, d.delivery_fee,
    d.promised_minutes, d.delivered_minutes, coalesce(r.refund,0) AS refund,
    hour(d.ts_ist) AS hr, hour(d.ts_ist) < 4 AS night,
    d.ts_ist >= TIMESTAMP '2026-09-28' AS since_launch,
    CAST(date_trunc('week', d.ts_ist) AS DATE) AS week, a.experiment_group AS grp
  FROM no_test d LEFT JOIN refunds r USING (order_id) LEFT JOIN assignment a USING (customer_id)
  WHERE d.status='DELIVERED'),
nights AS (SELECT count(DISTINCT CAST(ts_ist AS DATE)) n FROM o WHERE night AND since_launch),
sn AS (SELECT store_id, CAST(ts_ist AS DATE) d, count(*) k FROM o WHERE night AND since_launch GROUP BY 1,2),
-- night store cost: every night-enabled store x every night, including empty store-nights,
-- spread over all night orders of that city (so empty nights are not lost)
pool AS (
  SELECT s.city, 2300.0 * count(*) * (SELECT n FROM nights) / 
    (SELECT count(*) FROM o WHERE night AND since_launch AND o.city=s.city) AS store_per_order
  FROM stores s WHERE night_enabled GROUP BY s.city)
SELECT o.*,
  CASE WHEN hr<4 THEN '00-04 Night' WHEN hr<12 THEN '04-12 Morning' WHEN hr<17 THEN '12-17 Afternoon'
       WHEN hr<22 THEN '17-22 Evening' ELSE '22-24 Late' END AS hour_band,
  0.22*(gmv-discount)+delivery_fee AS net_revenue,
  rc.rider_cost_per_order AS rider_cost, 7.0 AS packaging,
  CASE WHEN night AND since_launch THEN p.store_per_order ELSE 0 END AS store_cost
FROM o JOIN rider_cost rc ON rc.hour=o.hr LEFT JOIN pool p USING (city);
ALTER TABLE orders_clean ADD COLUMN cm DOUBLE;
UPDATE orders_clean SET cm = net_revenue - rider_cost - packaging - store_cost;
