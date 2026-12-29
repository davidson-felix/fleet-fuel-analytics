-- Named analytical queries for fleet_fuel_analytics.database.execute_query.
-- Each query begins with `-- name: <identifier>` and ends at the next marker or EOF.

-- name: vessel_fuel_summary
SELECT
    v.vessel_id,
    v.vessel_name,
    v.vessel_class,
    v.tank_capacity_liters,
    COUNT(f.record_id) AS month_count,
    ROUND(SUM(f.quota_liters), 2) AS total_quota_liters,
    ROUND(SUM(f.consumed_liters), 2) AS total_consumed_liters,
    ROUND(AVG(f.consumed_liters), 2) AS avg_monthly_liters,
    ROUND(
        (SUM(f.consumed_liters) - SUM(f.quota_liters)) * 100.0 / NULLIF(SUM(f.quota_liters), 0),
        2
    ) AS quota_variance_pct,
    SUM(CASE WHEN f.consumed_liters > f.quota_liters THEN 1 ELSE 0 END) AS overrun_months
FROM dim_vessels AS v
INNER JOIN fact_fuel_consumption AS f ON f.vessel_id = v.vessel_id
GROUP BY v.vessel_id, v.vessel_name, v.vessel_class, v.tank_capacity_liters
ORDER BY total_consumed_liters DESC;

-- name: monthly_fleet_totals
SELECT
    period_month,
    ROUND(SUM(quota_liters), 2) AS total_quota_liters,
    ROUND(SUM(consumed_liters), 2) AS total_consumed_liters,
    ROUND(
        (SUM(consumed_liters) - SUM(quota_liters)) * 100.0 / NULLIF(SUM(quota_liters), 0),
        2
    ) AS variance_pct,
    SUM(CASE WHEN consumed_liters > quota_liters THEN 1 ELSE 0 END) AS vessels_over_quota
FROM fact_fuel_consumption
GROUP BY period_month
ORDER BY period_month ASC;

-- name: overruns_by_operation_category
SELECT
    operation_category,
    COUNT(*) AS total_records,
    SUM(CASE WHEN consumed_liters > quota_liters THEN 1 ELSE 0 END) AS overrun_count,
    ROUND(
        SUM(CASE WHEN consumed_liters > quota_liters THEN 1.0 ELSE 0.0 END) * 100.0 / COUNT(*),
        2
    ) AS overrun_rate_pct
FROM fact_fuel_consumption
GROUP BY operation_category
ORDER BY overrun_count DESC, operation_category ASC;

-- name: quota_status_detail
SELECT
    f.period_month,
    v.vessel_id,
    v.vessel_name,
    f.operation_category,
    ROUND(f.quota_liters, 2) AS quota_liters,
    ROUND(f.consumed_liters, 2) AS consumed_liters,
    ROUND(f.consumed_liters * 100.0 / NULLIF(f.quota_liters, 0), 2) AS utilization_pct,
    CASE
        WHEN f.consumed_liters > f.quota_liters THEN 'Overrun'
        WHEN f.consumed_liters >= f.quota_liters * 0.95 THEN 'Near Limit'
        ELSE 'Within Quota'
    END AS quota_status
FROM fact_fuel_consumption AS f
INNER JOIN dim_vessels AS v ON v.vessel_id = f.vessel_id
ORDER BY f.period_month ASC, v.vessel_id ASC;

-- name: missing_fuel_budget_records
SELECT
    f.vessel_id,
    f.period_month
FROM fact_fuel_consumption AS f
LEFT JOIN fact_budget AS b
    ON b.vessel_id = f.vessel_id
    AND b.period_month = f.period_month
    AND b.expense_category = 'Fuel'
WHERE b.record_id IS NULL
ORDER BY f.period_month ASC, f.vessel_id ASC;

-- name: vessel_budget_variance
WITH vessel_totals AS (
    SELECT
        vessel_id,
        SUM(budget_allocated_usd) AS allocated_usd,
        SUM(budget_spent_usd) AS spent_usd
    FROM fact_budget
    GROUP BY vessel_id
)
SELECT
    v.vessel_id,
    v.vessel_name,
    v.vessel_class,
    ROUND(t.allocated_usd, 2) AS allocated_usd,
    ROUND(t.spent_usd, 2) AS spent_usd,
    ROUND(t.spent_usd - t.allocated_usd, 2) AS variance_usd,
    ROUND(
        (t.spent_usd - t.allocated_usd) * 100.0 / NULLIF(t.allocated_usd, 0),
        2
    ) AS variance_pct
FROM dim_vessels AS v
INNER JOIN vessel_totals AS t ON t.vessel_id = v.vessel_id
ORDER BY spent_usd DESC;

-- name: budget_by_expense_category
SELECT
    expense_category,
    ROUND(SUM(budget_allocated_usd), 2) AS allocated_usd,
    ROUND(SUM(budget_spent_usd), 2) AS spent_usd,
    ROUND(SUM(budget_spent_usd) - SUM(budget_allocated_usd), 2) AS variance_usd,
    ROUND(
        (SUM(budget_spent_usd) - SUM(budget_allocated_usd)) * 100.0
        / NULLIF(SUM(budget_allocated_usd), 0),
        2
    ) AS variance_pct
FROM fact_budget
GROUP BY expense_category
ORDER BY spent_usd DESC;

-- name: peak_month_per_vessel
WITH ranked AS (
    SELECT
        v.vessel_id,
        v.vessel_name,
        f.period_month,
        ROUND(f.consumed_liters, 2) AS consumed_liters,
        ROW_NUMBER() OVER (
            PARTITION BY v.vessel_id
            ORDER BY f.consumed_liters DESC, f.period_month ASC
        ) AS rn
    FROM fact_fuel_consumption AS f
    INNER JOIN dim_vessels AS v ON v.vessel_id = f.vessel_id
)
SELECT
    vessel_id,
    vessel_name,
    period_month AS peak_month,
    consumed_liters AS peak_liters
FROM ranked
WHERE rn = 1
ORDER BY peak_liters DESC;

-- name: fuel_spend_rank
WITH fuel_spend AS (
    SELECT
        v.vessel_id,
        v.vessel_name,
        v.vessel_class,
        ROUND(SUM(b.budget_spent_usd), 2) AS fuel_spent_usd
    FROM fact_budget AS b
    INNER JOIN dim_vessels AS v ON v.vessel_id = b.vessel_id
    WHERE b.expense_category = 'Fuel'
    GROUP BY v.vessel_id, v.vessel_name, v.vessel_class
)
SELECT
    RANK() OVER (ORDER BY fuel_spent_usd DESC) AS spend_rank,
    vessel_id,
    vessel_name,
    vessel_class,
    fuel_spent_usd
FROM fuel_spend
ORDER BY spend_rank ASC, vessel_id ASC;

-- name: monthly_mom_delta
WITH monthly AS (
    SELECT
        period_month,
        ROUND(SUM(consumed_liters), 2) AS total_consumed_liters
    FROM fact_fuel_consumption
    GROUP BY period_month
)
SELECT
    period_month,
    total_consumed_liters,
    ROUND(
        total_consumed_liters - LAG(total_consumed_liters) OVER (ORDER BY period_month ASC),
        2
    ) AS mom_delta_liters
FROM monthly
ORDER BY period_month ASC;

-- name: quarterly_fleet_totals
SELECT
    strftime('%Y', period_month) AS year,
    'Q' || CAST(((CAST(strftime('%m', period_month) AS INTEGER) - 1) / 3) + 1 AS TEXT) AS quarter,
    ROUND(SUM(quota_liters), 2) AS total_quota_liters,
    ROUND(SUM(consumed_liters), 2) AS total_consumed_liters
FROM fact_fuel_consumption
GROUP BY year, quarter
ORDER BY year ASC, quarter ASC;

-- name: high_consumption_vessels
SELECT
    v.vessel_id,
    v.vessel_name,
    v.vessel_class,
    ROUND(AVG(f.consumed_liters), 2) AS avg_monthly_liters
FROM dim_vessels AS v
INNER JOIN fact_fuel_consumption AS f ON f.vessel_id = v.vessel_id
GROUP BY v.vessel_id, v.vessel_name, v.vessel_class
HAVING AVG(f.consumed_liters) > (
    SELECT AVG(consumed_liters) FROM fact_fuel_consumption
)
ORDER BY avg_monthly_liters DESC;
