-- Normalized SQLite schema for commercial maritime fleet fuel and budget analytics.
-- Enforces referential integrity and domain bounds at the storage layer.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS dim_vessels (
    vessel_id TEXT PRIMARY KEY CHECK (length(vessel_id) > 0),
    vessel_name TEXT NOT NULL UNIQUE CHECK (length(vessel_name) > 0),
    vessel_class TEXT NOT NULL CHECK (vessel_class IN ('Cargo Vessel', 'Support Vessel')),
    tank_capacity_liters INTEGER NOT NULL CHECK (tank_capacity_liters > 0)
);

CREATE TABLE IF NOT EXISTS fact_fuel_consumption (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    vessel_id TEXT NOT NULL,
    period_month TEXT NOT NULL CHECK (period_month GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-01'),
    operation_category TEXT NOT NULL CHECK (operation_category IN ('Transit', 'Maintenance', 'Training')),
    quota_liters REAL NOT NULL CHECK (quota_liters > 0),
    consumed_liters REAL NOT NULL CHECK (consumed_liters >= 0),
    UNIQUE (vessel_id, period_month),
    FOREIGN KEY (vessel_id) REFERENCES dim_vessels (vessel_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS fact_budget (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    vessel_id TEXT NOT NULL,
    period_month TEXT NOT NULL CHECK (period_month GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-01'),
    expense_category TEXT NOT NULL CHECK (
        expense_category IN ('Fuel', 'Maintenance', 'Supplies', 'Crew Overtime')
    ),
    budget_allocated_usd REAL NOT NULL CHECK (budget_allocated_usd >= 0),
    budget_spent_usd REAL NOT NULL CHECK (budget_spent_usd >= 0),
    UNIQUE (vessel_id, period_month, expense_category),
    FOREIGN KEY (vessel_id) REFERENCES dim_vessels (vessel_id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_fuel_vessel_period
    ON fact_fuel_consumption (vessel_id, period_month);

CREATE INDEX IF NOT EXISTS idx_fuel_period
    ON fact_fuel_consumption (period_month);

CREATE INDEX IF NOT EXISTS idx_budget_vessel_period
    ON fact_budget (vessel_id, period_month);

CREATE INDEX IF NOT EXISTS idx_budget_category
    ON fact_budget (expense_category);
