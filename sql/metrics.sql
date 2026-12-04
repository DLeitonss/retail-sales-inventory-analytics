-- Weeks begin on Monday. Missing inventory is never converted into zero stock.
CREATE VIEW sales_weekly AS
SELECT date(sale_date, '-' || ((CAST(strftime('%w', sale_date) AS INTEGER)+6)%7) || ' days') AS week_start,
       store_id, sku, SUM(units) AS units
FROM sales GROUP BY week_start, store_id, sku;

CREATE VIEW inventory_weekly AS
WITH ranked AS (
 SELECT date(observed_date, '-' || ((CAST(strftime('%w', observed_date) AS INTEGER)+6)%7) || ' days') AS week_start,
        store_id, sku, observed_date, stock_units,
        ROW_NUMBER() OVER (
         PARTITION BY date(observed_date, '-' || ((CAST(strftime('%w', observed_date) AS INTEGER)+6)%7) || ' days'), store_id, sku
         ORDER BY observed_date DESC
        ) AS recency
 FROM inventory
)
SELECT week_start, store_id, sku, observed_date, stock_units FROM ranked WHERE recency=1;

CREATE VIEW weekly_detail AS
SELECT s.week_start, s.store_id, s.sku, s.units,
       i.observed_date, i.stock_units,
       CASE WHEN i.observed_date IS NULL THEN NULL
            ELSE CAST(julianday(date(s.week_start,'+6 days'))-julianday(i.observed_date) AS INTEGER)
       END AS age_days
FROM sales_weekly s LEFT JOIN inventory_weekly i
ON s.week_start=i.week_start AND s.store_id=i.store_id AND s.sku=i.sku;

CREATE VIEW store_weekly AS
WITH aggregated AS (
 SELECT d.week_start, d.store_id, st.store_name, st.region,
        SUM(d.units) AS units, COUNT(*) AS expected_pairs,
        COUNT(d.observed_date) AS observed_pairs,
        SUM(CASE WHEN d.stock_units>0 THEN 1 ELSE 0 END) AS available_pairs,
        SUM(CASE WHEN d.stock_units<=1 THEN 1 ELSE 0 END) AS low_stock_pairs,
        SUM(CASE WHEN d.age_days>3 THEN 1 ELSE 0 END) AS stale_pairs
 FROM weekly_detail d JOIN stores st ON d.store_id=st.store_id
 GROUP BY d.week_start, d.store_id, st.store_name, st.region
), compared AS (
 SELECT *, LAG(units) OVER (PARTITION BY store_id ORDER BY week_start) AS previous_units
 FROM aggregated
)
SELECT *, units-previous_units AS gap_units,
       CASE WHEN previous_units>0 THEN 1.0*(units-previous_units)/previous_units END AS growth,
       1.0*observed_pairs/expected_pairs AS coverage,
       CASE WHEN observed_pairs>0 THEN 1.0*available_pairs/observed_pairs END AS observed_availability
FROM compared;
