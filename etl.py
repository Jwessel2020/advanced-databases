"""
ETL Script for World Bank Health Indicators
Reads raw World Bank CSV/JSON files, cleanses, transforms, and outputs
normalized tables ready for PostgreSQL import.
"""

import pandas as pd
import json
import os

# ── Configuration ──────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

# Indicator folders and their codes
INDICATORS = {
    "health_exp_per_capita": "SH.XPD.CHEX.PC.CD",
    "health_exp_gdp":       "SH.XPD.CHEX.GD.ZS",
    "infant_mortality":     "SP.DYN.IMRT.IN",
    "life_expectancy":      "SP.DYN.LE00.IN",
    "birth_rate":           "SP.DYN.CBRT.IN",
}

# World Bank region name -> code mapping
WB_REGION_MAP = {
    "Sub-Saharan Africa":        "SSA",
    "Middle East & North Africa": "MENA",
    "East Asia & Pacific":       "EAP",
    "Europe & Central Asia":     "ECA",
    "Latin America & Caribbean": "LAC",
    "South Asia":                "SAS",
    "North America":             "NAC",
}

# Income group name -> code mapping
INCOME_GROUP_MAP = {
    "High income":          "HIC",
    "Upper middle income":  "UMC",
    "Lower middle income":  "LMC",
    "Low income":           "LIC",
}


def find_data_csv(folder_path):
    """Find the main API data CSV in a folder (starts with 'API_')."""
    for f in os.listdir(folder_path):
        if f.startswith("API_") and f.endswith(".csv"):
            return os.path.join(folder_path, f)
    raise FileNotFoundError(f"No API CSV found in {folder_path}")


def find_metadata_indicator_csv(folder_path):
    """Find the Metadata_Indicator CSV in a folder."""
    for f in os.listdir(folder_path):
        if f.startswith("Metadata_Indicator") and f.endswith(".csv"):
            return os.path.join(folder_path, f)
    raise FileNotFoundError(f"No Metadata_Indicator CSV found in {folder_path}")


def find_metadata_country_csv(folder_path):
    """Find the Metadata_Country CSV in a folder."""
    for f in os.listdir(folder_path):
        if f.startswith("Metadata_Country") and f.endswith(".csv"):
            return os.path.join(folder_path, f)
    raise FileNotFoundError(f"No Metadata_Country CSV found in {folder_path}")


# ── Step 1: Extract ───────────────────────────────────────────────────────

def load_metadata_country():
    """Load country metadata from one of the indicator folders."""
    first_folder = os.path.join(DATA_DIR, list(INDICATORS.keys())[0])
    csv_path = find_metadata_country_csv(first_folder)
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    # Drop trailing empty columns
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    return df


def load_metadata_indicators():
    """Load indicator metadata from all 5 Metadata_Indicator CSVs."""
    rows = []
    for folder_name in INDICATORS:
        folder_path = os.path.join(DATA_DIR, folder_name)
        csv_path = find_metadata_indicator_csv(folder_path)
        df = pd.read_csv(csv_path, encoding="utf-8-sig")
        df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
        rows.append(df.iloc[0])
    return pd.DataFrame(rows).reset_index(drop=True)


def load_who_regions():
    """Load WHO region mappings from JSON."""
    json_path = os.path.join(DATA_DIR, "who_regions.json")
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    records = [
        {"country_code": item["Code"], "who_region_code": item["ParentCode"], "who_region_name": item["ParentTitle"]}
        for item in data["value"]
    ]
    return pd.DataFrame(records)


def load_indicator_data(folder_name):
    """Load and unpivot a single indicator's wide-format CSV."""
    folder_path = os.path.join(DATA_DIR, folder_name)
    csv_path = find_data_csv(folder_path)

    # Skip first 4 rows (metadata headers), row 5 = column headers
    df = pd.read_csv(csv_path, skiprows=4, encoding="utf-8-sig")
    # Drop trailing empty columns
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    return df


# ── Step 2: Build Dimension Tables ────────────────────────────────────────

def build_dim_wb_region():
    """Build the World Bank regions dimension table."""
    rows = [
        {"wb_region_code": code, "wb_region_name": name}
        for name, code in WB_REGION_MAP.items()
    ]
    return pd.DataFrame(rows)


def build_dim_who_region(who_df):
    """Build the WHO regions dimension table from the JSON data."""
    # Get unique non-null regions
    regions = who_df[who_df["who_region_code"].notna()][["who_region_code", "who_region_name"]].drop_duplicates()
    return regions.reset_index(drop=True)


def build_dim_income_group():
    """Build the income group dimension table."""
    rows = [
        {"income_group_code": code, "income_group_name": name}
        for name, code in INCOME_GROUP_MAP.items()
    ]
    return pd.DataFrame(rows)


def build_dim_indicator(indicator_meta_df):
    """Build the indicator dimension table from Metadata_Indicator CSVs."""
    df = indicator_meta_df.rename(columns={
        "INDICATOR_CODE": "indicator_code",
        "INDICATOR_NAME": "indicator_name",
        "SOURCE_NOTE": "source_note",
        "SOURCE_ORGANIZATION": "source_organization",
    })
    return df[["indicator_code", "indicator_name", "source_note", "source_organization"]]


def build_dim_country(country_meta_df, who_df):
    """
    Build the country dimension table.
    - Filters out aggregate rows (empty Region)
    - Maps region/income names to codes
    - Joins WHO region data
    - Drops SpecialNotes column
    """
    df = country_meta_df.copy()

    # Filter: keep only rows with a non-empty Region (= actual countries)
    df = df[df["Region"].notna() & (df["Region"].str.strip() != "")]
    print(f"  Countries after filtering aggregates: {len(df)}")

    # Map region names to codes
    df["wb_region_code"] = df["Region"].map(WB_REGION_MAP)

    # Map income group names to codes (some countries have empty income group)
    df["income_group_code"] = df["IncomeGroup"].map(INCOME_GROUP_MAP)

    # Join WHO region data
    who_mapping = who_df[who_df["who_region_code"].notna()][["country_code", "who_region_code"]]
    df = df.merge(who_mapping, left_on="Country Code", right_on="country_code", how="left")

    # Select and rename final columns
    result = pd.DataFrame({
        "country_code": df["Country Code"],
        "country_name": df["TableName"],
        "wb_region_code": df["wb_region_code"],
        "income_group_code": df["income_group_code"],
        "who_region_code": df["who_region_code"],
    })

    # Report countries without WHO region
    no_who = result[result["who_region_code"].isna()]
    if len(no_who) > 0:
        print(f"  Countries without WHO region mapping: {len(no_who)}")
        print(f"    {no_who['country_code'].tolist()}")

    # Report countries without income group
    no_income = result[result["income_group_code"].isna()]
    if len(no_income) > 0:
        print(f"  Countries without income group: {len(no_income)}")
        print(f"    {no_income['country_code'].tolist()}")

    return result.reset_index(drop=True)


# ── Step 3: Build Fact Table ──────────────────────────────────────────────

def build_fact_table(valid_country_codes):
    """
    Load all 5 indicator CSVs, unpivot year columns, filter to valid
    countries, and drop NULL values.
    """
    all_facts = []
    year_columns = [str(y) for y in range(1960, 2025)]

    for folder_name, indicator_code in INDICATORS.items():
        print(f"  Processing: {folder_name} ({indicator_code})")
        df = load_indicator_data(folder_name)

        # Keep only Country Code + year columns that exist in the data
        existing_year_cols = [c for c in year_columns if c in df.columns]
        df_subset = df[["Country Code"] + existing_year_cols].copy()

        # Filter to valid countries only
        df_subset = df_subset[df_subset["Country Code"].isin(valid_country_codes)]

        # Unpivot: wide -> long format
        melted = df_subset.melt(
            id_vars=["Country Code"],
            value_vars=existing_year_cols,
            var_name="year",
            value_name="value",
        )

        # Drop rows where value is NaN or empty
        melted["value"] = pd.to_numeric(melted["value"], errors="coerce")
        melted = melted.dropna(subset=["value"])

        # Add indicator code
        melted["indicator_code"] = indicator_code

        # Rename and convert types
        melted = melted.rename(columns={"Country Code": "country_code"})
        melted["year"] = melted["year"].astype(int)

        all_facts.append(melted[["country_code", "indicator_code", "year", "value"]])
        print(f"    Rows: {len(melted)}")

    fact_df = pd.concat(all_facts, ignore_index=True)
    return fact_df


# ── Step 4: Export ────────────────────────────────────────────────────────

def export_tables(tables):
    """Export all tables as CSV files for PostgreSQL import."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    for name, df in tables.items():
        path = os.path.join(OUTPUT_DIR, f"{name}.csv")
        df.to_csv(path, index=False)
        print(f"  Exported {name}: {len(df)} rows -> {path}")


# ── Main ──────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("ETL: World Bank Health Indicators")
    print("=" * 60)

    # --- Extract ---
    print("\n[1/5] Loading raw data...")
    country_meta = load_metadata_country()
    indicator_meta = load_metadata_indicators()
    who_regions = load_who_regions()
    print(f"  Country metadata rows: {len(country_meta)}")
    print(f"  Indicator metadata rows: {len(indicator_meta)}")
    print(f"  WHO region entries: {len(who_regions)}")

    # --- Build Dimensions ---
    print("\n[2/5] Building dimension tables...")
    dim_wb_region = build_dim_wb_region()
    dim_who_region = build_dim_who_region(who_regions)
    dim_income_group = build_dim_income_group()
    dim_indicator = build_dim_indicator(indicator_meta)
    dim_country = build_dim_country(country_meta, who_regions)

    print(f"\n  dim_wb_region:    {len(dim_wb_region)} rows")
    print(f"  dim_who_region:   {len(dim_who_region)} rows")
    print(f"  dim_income_group: {len(dim_income_group)} rows")
    print(f"  dim_indicator:    {len(dim_indicator)} rows")
    print(f"  dim_country:      {len(dim_country)} rows")

    # --- Build Fact Table ---
    print("\n[3/5] Building fact table (unpivoting)...")
    valid_codes = set(dim_country["country_code"].tolist())
    fact = build_fact_table(valid_codes)
    print(f"\n  Total fact rows: {len(fact)}")

    # --- Summary of removed data ---
    print("\n[4/5] ETL Summary - Data Removed:")
    print("  - ~48 aggregate rows (regional/income/institutional groupings)")
    print("  - SpecialNotes column from country metadata (long free-text, no analytical value)")
    print("  - Country Name, Indicator Name, Indicator Code from data CSVs (redundant after normalization)")
    print("  - Trailing empty columns (CSV artifact)")
    print("  - Header rows 1-4 from data CSVs (file-level metadata)")
    print(f"  - NULL/empty measurement cells (~{217*5*65 - len(fact)} cells skipped)")

    # --- Export ---
    print("\n[5/5] Exporting clean CSVs...")
    tables = {
        "dim_wb_region": dim_wb_region,
        "dim_who_region": dim_who_region,
        "dim_income_group": dim_income_group,
        "dim_indicator": dim_indicator,
        "dim_country": dim_country,
        "fact_health_measurement": fact,
    }
    export_tables(tables)

    # --- Validation ---
    print("\n" + "=" * 60)
    print("Validation Checks:")
    print("=" * 60)

    # Check no orphan country codes
    orphan_countries = set(fact["country_code"]) - valid_codes
    print(f"  Orphan country codes in fact table: {len(orphan_countries)} {'PASS' if len(orphan_countries) == 0 else 'FAIL'}")

    # Check no orphan indicator codes
    valid_indicators = set(dim_indicator["indicator_code"])
    orphan_indicators = set(fact["indicator_code"]) - valid_indicators
    print(f"  Orphan indicator codes in fact table: {len(orphan_indicators)} {'PASS' if len(orphan_indicators) == 0 else 'FAIL'}")

    # Check value ranges
    for ind_code, ind_name in zip(dim_indicator["indicator_code"], dim_indicator["indicator_name"]):
        subset = fact[fact["indicator_code"] == ind_code]["value"]
        print(f"  {ind_name[:50]:50s} min={subset.min():.2f}  max={subset.max():.2f}")

    # Check no duplicates
    dupes = fact.duplicated(subset=["country_code", "indicator_code", "year"]).sum()
    print(f"  Duplicate rows in fact table: {dupes} {'PASS' if dupes == 0 else 'FAIL'}")

    print("\nDone!")


if __name__ == "__main__":
    main()
