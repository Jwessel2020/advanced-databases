-- ============================================================
-- PostgreSQL DDL for World Bank Health Indicators Database
-- ============================================================

-- Drop tables in reverse dependency order (if re-running)
DROP TABLE IF EXISTS fact_health_measurement CASCADE;
DROP TABLE IF EXISTS dim_country CASCADE;
DROP TABLE IF EXISTS dim_wb_region CASCADE;
DROP TABLE IF EXISTS dim_who_region CASCADE;
DROP TABLE IF EXISTS dim_income_group CASCADE;
DROP TABLE IF EXISTS dim_indicator CASCADE;

-- -----------------------------------------------------------
-- Dimension: World Bank Regions
-- -----------------------------------------------------------
CREATE TABLE dim_wb_region (
    wb_region_code VARCHAR(10) PRIMARY KEY,
    wb_region_name VARCHAR(60) NOT NULL UNIQUE
);

-- -----------------------------------------------------------
-- Dimension: WHO Regions
-- -----------------------------------------------------------
CREATE TABLE dim_who_region (
    who_region_code CHAR(4) PRIMARY KEY,
    who_region_name VARCHAR(30) NOT NULL UNIQUE
);

-- -----------------------------------------------------------
-- Dimension: Income Groups
-- -----------------------------------------------------------
CREATE TABLE dim_income_group (
    income_group_code VARCHAR(5) PRIMARY KEY,
    income_group_name VARCHAR(30) NOT NULL UNIQUE
);

-- -----------------------------------------------------------
-- Dimension: Health Indicators
-- -----------------------------------------------------------
CREATE TABLE dim_indicator (
    indicator_code VARCHAR(25) PRIMARY KEY,
    indicator_name VARCHAR(100) NOT NULL,
    source_note TEXT,
    source_organization TEXT
);

-- -----------------------------------------------------------
-- Dimension: Countries (central dimension)
-- -----------------------------------------------------------
CREATE TABLE dim_country (
    country_code CHAR(3) PRIMARY KEY,
    country_name VARCHAR(100) NOT NULL,
    wb_region_code VARCHAR(10) NOT NULL REFERENCES dim_wb_region(wb_region_code),
    income_group_code VARCHAR(5) REFERENCES dim_income_group(income_group_code),
    who_region_code CHAR(4) REFERENCES dim_who_region(who_region_code)
);

-- -----------------------------------------------------------
-- Fact Table: Health Measurements (unpivoted from wide CSVs)
-- -----------------------------------------------------------
CREATE TABLE fact_health_measurement (
    country_code CHAR(3) NOT NULL REFERENCES dim_country(country_code),
    indicator_code VARCHAR(25) NOT NULL REFERENCES dim_indicator(indicator_code),
    year SMALLINT NOT NULL CHECK (year BETWEEN 1960 AND 2025),
    value DECIMAL(15,6) NOT NULL,
    PRIMARY KEY (country_code, indicator_code, year)
);

-- -----------------------------------------------------------
-- Indexes for common query patterns
-- -----------------------------------------------------------
CREATE INDEX idx_fact_indicator_year ON fact_health_measurement(indicator_code, year);
CREATE INDEX idx_fact_country ON fact_health_measurement(country_code);
