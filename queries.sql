-- ============================================================
-- Step 3B: SQL Queries for World Bank Health Indicators
-- ============================================================
--
-- HOW TO RUN:
--   psql -U postgres -d world_health_db -f queries.sql
--
-- DESIGN DECISIONS:
--   - Region = WHO region (Africa = AFR, Europe = EUR, etc.)
--   - Each query uses the most recent available year per country
--     per indicator, unless stated otherwise.
--   - 5 selected countries: Mexico, Brazil, South Africa,
--     Egypt, Jordan.
-- ============================================================


-- ============================================================
-- SQL1: Total number of records and distinct countries
-- ============================================================
SELECT
    COUNT(*)                     AS total_records,
    COUNT(DISTINCT country_code) AS distinct_countries
FROM fact_health_measurement;


-- ============================================================
-- SQL2: Average life expectancy by WHO region
-- Uses the most recent available year per country
-- ============================================================
SELECT
    r.who_region_name                    AS region,
    ROUND(AVG(f.value)::numeric, 2)      AS avg_life_expectancy,
    COUNT(*)                              AS num_countries
FROM fact_health_measurement f
JOIN dim_country c    ON f.country_code  = c.country_code
JOIN dim_who_region r ON c.who_region_code = r.who_region_code
WHERE f.indicator_code = 'SP.DYN.LE00.IN'
  AND f.year = (
      SELECT MAX(f2.year)
      FROM fact_health_measurement f2
      WHERE f2.country_code    = f.country_code
        AND f2.indicator_code  = 'SP.DYN.LE00.IN'
  )
GROUP BY r.who_region_code, r.who_region_name
ORDER BY avg_life_expectancy DESC;


-- ============================================================
-- SQL3: Health indicator data for 5 selected countries
-- Countries: Mexico, Brazil, South Africa, Egypt, Jordan
-- Shows the most recent available value per indicator
-- ============================================================
SELECT
    c.country_name,
    i.indicator_name,
    f.year,
    ROUND(f.value::numeric, 2) AS value
FROM fact_health_measurement f
JOIN dim_country c   ON f.country_code   = c.country_code
JOIN dim_indicator i ON f.indicator_code  = i.indicator_code
WHERE f.country_code IN ('MEX', 'BRA', 'ZAF', 'EGY', 'JOR')
  AND f.year = (
      SELECT MAX(f2.year)
      FROM fact_health_measurement f2
      WHERE f2.country_code   = f.country_code
        AND f2.indicator_code = f.indicator_code
  )
ORDER BY c.country_name, i.indicator_name;


-- ============================================================
-- SQL4: Correlation between per capita health expenditure
--       and infant mortality rate
-- Uses matched country-year pairs (most recent year per country
-- where both indicators have data)
-- ============================================================
SELECT
    ROUND(CORR(exp_val, mort_val)::numeric, 4) AS correlation_coefficient,
    COUNT(*)                                    AS paired_observations
FROM (
    SELECT
        exp.country_code,
        exp.value AS exp_val,
        mort.value AS mort_val
    FROM fact_health_measurement exp
    JOIN fact_health_measurement mort
        ON  exp.country_code = mort.country_code
        AND exp.year         = mort.year
    WHERE exp.indicator_code  = 'SH.XPD.CHEX.PC.CD'
      AND mort.indicator_code = 'SP.DYN.IMRT.IN'
      AND exp.year = (
          SELECT MAX(e2.year)
          FROM fact_health_measurement e2
          JOIN fact_health_measurement m2
              ON  e2.country_code = m2.country_code
              AND e2.year         = m2.year
          WHERE e2.country_code   = exp.country_code
            AND e2.indicator_code = 'SH.XPD.CHEX.PC.CD'
            AND m2.indicator_code = 'SP.DYN.IMRT.IN'
      )
) AS paired;


-- ============================================================
-- SQL5: Top 5 countries with the highest life expectancy
-- Uses the most recent available year per country
-- ============================================================
SELECT
    c.country_name,
    f.year,
    ROUND(f.value::numeric, 2) AS life_expectancy
FROM fact_health_measurement f
JOIN dim_country c ON f.country_code = c.country_code
WHERE f.indicator_code = 'SP.DYN.LE00.IN'
  AND f.year = (
      SELECT MAX(f2.year)
      FROM fact_health_measurement f2
      WHERE f2.country_code   = f.country_code
        AND f2.indicator_code = 'SP.DYN.LE00.IN'
  )
ORDER BY f.value DESC
LIMIT 5;


-- ============================================================
-- SQL6: Average birth rate for countries in the "Africa"
--       (WHO) region
-- Uses the most recent available year per country
-- ============================================================
SELECT
    r.who_region_name                    AS region,
    ROUND(AVG(f.value)::numeric, 2)      AS avg_birth_rate,
    COUNT(*)                              AS num_countries
FROM fact_health_measurement f
JOIN dim_country c    ON f.country_code    = c.country_code
JOIN dim_who_region r ON c.who_region_code = r.who_region_code
WHERE f.indicator_code = 'SP.DYN.CBRT.IN'
  AND r.who_region_code = 'AFR'
  AND f.year = (
      SELECT MAX(f2.year)
      FROM fact_health_measurement f2
      WHERE f2.country_code   = f.country_code
        AND f2.indicator_code = 'SP.DYN.CBRT.IN'
  )
GROUP BY r.who_region_code, r.who_region_name;


-- ============================================================
-- SQL7: Health expenditure for countries with life expectancy
--       greater than 80 years
-- Shows both per-capita (USD) and % of GDP measures
-- ============================================================
WITH high_le_countries AS (
    SELECT f.country_code
    FROM fact_health_measurement f
    WHERE f.indicator_code = 'SP.DYN.LE00.IN'
      AND f.year = (
          SELECT MAX(f2.year)
          FROM fact_health_measurement f2
          WHERE f2.country_code   = f.country_code
            AND f2.indicator_code = 'SP.DYN.LE00.IN'
      )
      AND f.value > 80
)
SELECT
    c.country_name,
    ROUND(le.value::numeric, 2)  AS life_expectancy,
    ROUND(pc.value::numeric, 2)  AS health_exp_per_capita_usd,
    ROUND(gd.value::numeric, 2)  AS health_exp_pct_gdp
FROM high_le_countries h
JOIN dim_country c ON h.country_code = c.country_code
-- Life expectancy (most recent year)
JOIN fact_health_measurement le
    ON  le.country_code   = h.country_code
    AND le.indicator_code = 'SP.DYN.LE00.IN'
    AND le.year = (
        SELECT MAX(x.year) FROM fact_health_measurement x
        WHERE x.country_code = h.country_code
          AND x.indicator_code = 'SP.DYN.LE00.IN'
    )
-- Health expenditure per capita (most recent year)
LEFT JOIN fact_health_measurement pc
    ON  pc.country_code   = h.country_code
    AND pc.indicator_code = 'SH.XPD.CHEX.PC.CD'
    AND pc.year = (
        SELECT MAX(x.year) FROM fact_health_measurement x
        WHERE x.country_code = h.country_code
          AND x.indicator_code = 'SH.XPD.CHEX.PC.CD'
    )
-- Health expenditure % of GDP (most recent year)
LEFT JOIN fact_health_measurement gd
    ON  gd.country_code   = h.country_code
    AND gd.indicator_code = 'SH.XPD.CHEX.GD.ZS'
    AND gd.year = (
        SELECT MAX(x.year) FROM fact_health_measurement x
        WHERE x.country_code = h.country_code
          AND x.indicator_code = 'SH.XPD.CHEX.GD.ZS'
    )
ORDER BY le.value DESC;


-- ============================================================
-- SQL8: Standard deviation of the infant mortality rate
-- Uses the most recent available year per country for a
-- cross-sectional snapshot
-- ============================================================
SELECT
    ROUND(AVG(f.value)::numeric, 4)    AS mean_infant_mortality,
    ROUND(STDDEV(f.value)::numeric, 4) AS stddev_infant_mortality,
    ROUND(MIN(f.value)::numeric, 4)    AS min_value,
    ROUND(MAX(f.value)::numeric, 4)    AS max_value,
    COUNT(*)                            AS num_countries
FROM fact_health_measurement f
WHERE f.indicator_code = 'SP.DYN.IMRT.IN'
  AND f.year = (
      SELECT MAX(f2.year)
      FROM fact_health_measurement f2
      WHERE f2.country_code   = f.country_code
        AND f2.indicator_code = 'SP.DYN.IMRT.IN'
  );
