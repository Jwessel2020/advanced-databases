-- ============================================================
-- Step 3A: Create Database, Schema, and Load Data
-- World Bank Health Indicators Database
-- ============================================================
--
-- HOW TO RUN:
--   1. Open a terminal in the project root directory
--   2. Run: psql -U postgres -f load_data.sql
--
-- NOTE: \COPY uses relative paths from the current directory.
--       Make sure psql is launched from the project root where
--       the output/ folder is located.
--
-- For pgAdmin users: create the database manually, then use
-- the Import/Export Data feature for each table (load in the
-- order shown below).
-- ============================================================

-- 1. Create the database
DROP DATABASE IF EXISTS world_health_db;
CREATE DATABASE world_health_db;
\c world_health_db

-- ============================================================
-- 2. Create Tables (from E-R model designed in Step 2)
-- ============================================================

-- Drop tables in reverse dependency order (safe for re-runs)
DROP TABLE IF EXISTS fact_health_measurement CASCADE;
DROP TABLE IF EXISTS dim_country CASCADE;
DROP TABLE IF EXISTS dim_wb_region CASCADE;
DROP TABLE IF EXISTS dim_who_region CASCADE;
DROP TABLE IF EXISTS dim_income_group CASCADE;
DROP TABLE IF EXISTS dim_indicator CASCADE;

-- Dimension: World Bank Regions
CREATE TABLE dim_wb_region (
    wb_region_code VARCHAR(10) PRIMARY KEY,
    wb_region_name VARCHAR(60) NOT NULL UNIQUE
);

-- Dimension: WHO Regions
CREATE TABLE dim_who_region (
    who_region_code CHAR(4) PRIMARY KEY,
    who_region_name VARCHAR(30) NOT NULL UNIQUE
);

-- Dimension: Income Groups
CREATE TABLE dim_income_group (
    income_group_code VARCHAR(5) PRIMARY KEY,
    income_group_name VARCHAR(30) NOT NULL UNIQUE
);

-- Dimension: Health Indicators
CREATE TABLE dim_indicator (
    indicator_code VARCHAR(25) PRIMARY KEY,
    indicator_name VARCHAR(100) NOT NULL,
    source_note TEXT,
    source_organization TEXT
);

-- Dimension: Countries (central dimension)
CREATE TABLE dim_country (
    country_code CHAR(3) PRIMARY KEY,
    country_name VARCHAR(100) NOT NULL,
    wb_region_code VARCHAR(10) NOT NULL REFERENCES dim_wb_region(wb_region_code),
    income_group_code VARCHAR(5) REFERENCES dim_income_group(income_group_code),
    who_region_code CHAR(4) REFERENCES dim_who_region(who_region_code)
);

-- Fact Table: Health Measurements
CREATE TABLE fact_health_measurement (
    country_code CHAR(3) NOT NULL REFERENCES dim_country(country_code),
    indicator_code VARCHAR(25) NOT NULL REFERENCES dim_indicator(indicator_code),
    year SMALLINT NOT NULL CHECK (year BETWEEN 1960 AND 2025),
    value DECIMAL(15,6) NOT NULL,
    PRIMARY KEY (country_code, indicator_code, year)
);

-- Indexes for common query patterns
CREATE INDEX idx_fact_indicator_year ON fact_health_measurement(indicator_code, year);
CREATE INDEX idx_fact_country ON fact_health_measurement(country_code);

-- ============================================================
-- 3. Load Data from CSVs (in FK-dependency order)
-- ============================================================

-- 3.1 dim_wb_region (7 rows, no foreign keys)
\COPY dim_wb_region FROM 'output/dim_wb_region.csv' WITH (FORMAT csv, HEADER true);

-- 3.2 dim_who_region (6 rows, no foreign keys)
\COPY dim_who_region FROM 'output/dim_who_region.csv' WITH (FORMAT csv, HEADER true);

-- 3.3 dim_income_group (4 rows, no foreign keys)
\COPY dim_income_group FROM 'output/dim_income_group.csv' WITH (FORMAT csv, HEADER true);

-- 3.4 dim_indicator (5 rows, no foreign keys)
--     NOTE: This CSV has multiline quoted fields in source_organization.
--     PostgreSQL COPY with FORMAT csv handles this correctly.
\COPY dim_indicator FROM 'output/dim_indicator.csv' WITH (FORMAT csv, HEADER true);

-- 3.5 dim_country (217 rows, FKs to wb_region, who_region, income_group)
--     NOTE: Some countries have empty who_region_code or income_group_code.
--     FORCE_NULL ensures empty strings are treated as NULL (matching FK schema).
\COPY dim_country FROM 'output/dim_country.csv' WITH (FORMAT csv, HEADER true, FORCE_NULL (income_group_code, who_region_code));

-- 3.6 fact_health_measurement (48,421 rows, FKs to country and indicator)
\COPY fact_health_measurement FROM 'output/fact_health_measurement.csv' WITH (FORMAT csv, HEADER true);

-- ============================================================
-- 4. Verify Row Counts
-- ============================================================
SELECT 'dim_wb_region'           AS table_name, COUNT(*) AS row_count FROM dim_wb_region
UNION ALL
SELECT 'dim_who_region',          COUNT(*) FROM dim_who_region
UNION ALL
SELECT 'dim_income_group',        COUNT(*) FROM dim_income_group
UNION ALL
SELECT 'dim_indicator',           COUNT(*) FROM dim_indicator
UNION ALL
SELECT 'dim_country',             COUNT(*) FROM dim_country
UNION ALL
SELECT 'fact_health_measurement', COUNT(*) FROM fact_health_measurement
ORDER BY table_name;

-- Expected output:
-- dim_country             | 217
-- dim_income_group        |   4
-- dim_indicator           |   5
-- dim_wb_region           |   7
-- dim_who_region          |   6
-- fact_health_measurement | 48421
