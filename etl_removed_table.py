"""
Generate a detailed table image documenting all data removed during the ETL process.
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

# ── Gather actual removal statistics ──────────────────────────────────────

# 1. Count aggregate rows removed
meta_path = None
for f in os.listdir(os.path.join(DATA_DIR, "health_exp_per_capita")):
    if f.startswith("Metadata_Country"):
        meta_path = os.path.join(DATA_DIR, "health_exp_per_capita", f)
        break

meta = pd.read_csv(meta_path, encoding="utf-8-sig")
meta = meta.loc[:, ~meta.columns.str.startswith("Unnamed")]
aggregates = meta[(meta["Region"].isna()) | (meta["Region"].str.strip() == "")]
agg_codes = aggregates["Country Code"].tolist()
agg_names = aggregates["TableName"].tolist()

# 2. Count NULL cells across all indicators
INDICATORS = {
    "health_exp_per_capita": "SH.XPD.CHEX.PC.CD",
    "health_exp_gdp":       "SH.XPD.CHEX.GD.ZS",
    "infant_mortality":     "SP.DYN.IMRT.IN",
    "life_expectancy":      "SP.DYN.LE00.IN",
    "birth_rate":           "SP.DYN.CBRT.IN",
}

countries_kept = meta[(meta["Region"].notna()) & (meta["Region"].str.strip() != "")]
n_countries = len(countries_kept)

null_stats = {}
year_cols = [str(y) for y in range(1960, 2025)]

for folder, code in INDICATORS.items():
    folder_path = os.path.join(DATA_DIR, folder)
    for f in os.listdir(folder_path):
        if f.startswith("API_") and f.endswith(".csv"):
            df = pd.read_csv(os.path.join(folder_path, f), skiprows=4, encoding="utf-8-sig")
            df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
            # Filter to kept countries only
            df = df[df["Country Code"].isin(countries_kept["Country Code"])]
            existing = [c for c in year_cols if c in df.columns]
            total_cells = len(df) * len(existing)
            null_cells = df[existing].isna().sum().sum()
            # Also count empty strings
            empty_cells = (df[existing] == "").sum().sum()
            null_stats[folder] = {
                "total_cells": total_cells,
                "null_cells": int(null_cells + empty_cells),
                "pct": (null_cells + empty_cells) / total_cells * 100 if total_cells > 0 else 0,
            }

# 3. Count SpecialNotes non-empty entries
special_notes_filled = meta["SpecialNotes"].notna() & (meta["SpecialNotes"].str.strip() != "")
avg_note_len = meta.loc[special_notes_filled, "SpecialNotes"].str.len().mean()

# ── Draw the image ────────────────────────────────────────────────────────

fig, ax = plt.subplots(figsize=(22, 28))
ax.set_xlim(0, 22)
ax.set_ylim(0, 28)
ax.axis("off")
fig.patch.set_facecolor("white")

# Colors
DARK = "#2C3E50"
RED = "#C0392B"
ORANGE = "#E67E22"
BLUE = "#2980B9"
GREEN = "#27AE60"
GREY = "#95A5A6"
LIGHT_GREY = "#ECF0F1"
LIGHT_RED = "#FADBD8"
LIGHT_ORANGE = "#FDEBD0"
LIGHT_BLUE = "#D6EAF8"
LIGHT_GREEN = "#D5F5E3"


def draw_section_header(y, title, color, icon=""):
    """Draw a colored section header bar."""
    ax.add_patch(mpatches.FancyBboxPatch(
        (0.5, y - 0.35), 21, 0.7,
        boxstyle="round,pad=0.1", facecolor=color, edgecolor="none", alpha=0.9
    ))
    ax.text(1.2, y, f"{icon}  {title}" if icon else title,
            fontsize=14, fontweight="bold", color="white", va="center")


def draw_table_row(y, cells, widths, bold=False, bg_color=None, text_color=DARK):
    """Draw a table row with cells."""
    x = 0.8
    if bg_color:
        ax.add_patch(mpatches.Rectangle(
            (0.6, y - 0.22), 20.8, 0.44,
            facecolor=bg_color, edgecolor="none"
        ))
    for i, (cell, w) in enumerate(zip(cells, widths)):
        ax.text(x, y, str(cell), fontsize=9, va="center", ha="left",
                fontweight="bold" if bold else "normal", color=text_color,
                fontfamily="monospace" if i == 0 and not bold else "sans-serif")
        x += w
    # Bottom border
    ax.plot([0.6, 21.4], [y - 0.22, y - 0.22], color="#D5D8DC", linewidth=0.5)


# ── Title ─────────────────────────────────────────────────────────────────

ax.text(11, 27.4, "ETL Process: Data Removed & Cleansed", ha="center",
        fontsize=20, fontweight="bold", color=DARK)
ax.text(11, 26.9, "World Bank Health Indicators Database  |  Detailed Documentation",
        ha="center", fontsize=11, color=GREY)
ax.plot([2, 20], [26.6, 26.6], color=GREY, linewidth=1)

# ── Section 1: Aggregate Rows Removed ─────────────────────────────────────
y = 26.1
draw_section_header(y, f"1. AGGREGATE ROWS REMOVED ({len(agg_codes)} rows removed from each of 5 indicator CSVs)", RED)

y -= 0.7
widths_agg = [2.5, 6.0, 7.0, 5.0]
draw_table_row(y, ["Code", "Name", "Type", "Reason"], widths_agg, bold=True, bg_color="#D5D8DC")

# Categorize aggregates
categories = {
    "Regional Aggregate": ["AFE", "AFW", "EAS", "ECS", "LCN", "MEA", "NAC", "SAS", "SSF", "EAP", "ECA", "LAC", "SSA", "MNA", "CEB", "ARB"],
    "Income Group Aggregate": ["HIC", "LIC", "LMC", "UMC", "LMY", "MIC", "INX"],
    "Lending Group Aggregate": ["IBD", "IBT", "IDA", "IDB", "IDX"],
    "Institutional Aggregate": ["EMU", "EUU", "OED", "FCS", "HPC", "LDC"],
    "Demographic Aggregate": ["EAR", "LTE", "PRE", "PST"],
    "Small States Aggregate": ["CSS", "OSS", "PSS", "SST"],
    "IDA & IBRD Aggregate": ["TEA", "TEC", "TLA", "TMN", "TSA", "TSS"],
    "World Total": ["WLD"],
}

# Build a code-to-category map
code_to_cat = {}
for cat, codes in categories.items():
    for c in codes:
        code_to_cat[c] = cat

row_colors = {
    "Regional Aggregate": LIGHT_RED,
    "Income Group Aggregate": LIGHT_ORANGE,
    "Lending Group Aggregate": LIGHT_BLUE,
    "Institutional Aggregate": LIGHT_GREEN,
    "Demographic Aggregate": "#F5EEF8",
    "Small States Aggregate": "#FEF9E7",
    "IDA & IBRD Aggregate": "#EBF5FB",
    "World Total": "#FDEDEC",
}

shown = 0
for code, name in sorted(zip(agg_codes, agg_names), key=lambda x: code_to_cat.get(x[0], "ZZZ")):
    y -= 0.4
    if y < 14.5:
        break
    cat = code_to_cat.get(code, "Other")
    bg = row_colors.get(cat, LIGHT_GREY)
    draw_table_row(y, [code, name[:38], cat, "Empty Region & IncomeGroup"], widths_agg, bg_color=bg)
    shown += 1

if shown < len(agg_codes):
    y -= 0.4
    remaining = len(agg_codes) - shown
    ax.text(1.0, y, f"... and {remaining} more aggregate rows (total: {len(agg_codes)} removed)",
            fontsize=9, fontstyle="italic", color=GREY)

# ── Section 2: Columns Removed ────────────────────────────────────────────
y -= 0.7
draw_section_header(y, "2. COLUMNS / FIELDS REMOVED", ORANGE)

y -= 0.65
widths_col = [4.5, 3.5, 4.0, 8.5]
draw_table_row(y, ["Column Removed", "Source File", "Data Type", "Reason for Removal"], widths_col, bold=True, bg_color="#D5D8DC")

removed_columns = [
    ("SpecialNotes", "Metadata_Country CSV", "TEXT (avg ~{:.0f} chars)".format(avg_note_len),
     "Long free-text about fiscal years, exchange rate policies, accounting notes. No analytical value for health indicator queries."),
    ("Country Name", "5x Data CSVs", "VARCHAR",
     "Redundant after normalization. Stored once in dim_country.country_name (from TableName field)."),
    ("Indicator Name", "5x Data CSVs", "VARCHAR",
     "Redundant after normalization. Stored once in dim_indicator.indicator_name."),
    ("Indicator Code", "5x Data CSVs", "VARCHAR",
     "Redundant after normalization. Used only to identify indicator during ETL, then discarded."),
    ("Trailing Empty Col", "5x Data CSVs", "N/A (empty)",
     "Artifact of trailing comma in CSV format. Contains no data."),
    ("Rows 1-4 (headers)", "5x Data CSVs", "Metadata text",
     'File-level metadata: "Data Source: World Development Indicators", "Last Updated: 2026-01-28". Not row data.'),
]

for col_name, source, dtype, reason in removed_columns:
    y -= 0.55
    # Wrap long reason text
    if len(reason) > 85:
        reason_line1 = reason[:85]
        # Find last space before 85 chars
        last_space = reason_line1.rfind(" ")
        if last_space > 60:
            reason_line1 = reason[:last_space]
            reason_line2 = reason[last_space + 1:]
        else:
            reason_line2 = ""
    else:
        reason_line1 = reason
        reason_line2 = ""

    draw_table_row(y, [col_name, source, dtype, reason_line1], widths_col, bg_color=LIGHT_ORANGE)
    if reason_line2:
        y -= 0.35
        draw_table_row(y, ["", "", "", reason_line2], widths_col, bg_color=LIGHT_ORANGE, text_color=GREY)

# ── Section 3: NULL/Empty Values ──────────────────────────────────────────
y -= 0.7
total_nulls = sum(v["null_cells"] for v in null_stats.values())
draw_section_header(y, f"3. NULL / EMPTY MEASUREMENT CELLS DROPPED ({total_nulls:,} cells not loaded)", BLUE)

y -= 0.65
widths_null = [5.5, 3.0, 3.5, 3.5, 5.0]
draw_table_row(y, ["Indicator", "Total Cells", "NULL Cells", "% NULL", "Data Availability"], widths_null, bold=True, bg_color="#D5D8DC")

indicator_names = {
    "health_exp_per_capita": "Health Exp. per Capita (US$)",
    "health_exp_gdp": "Health Exp. (% of GDP)",
    "infant_mortality": "Infant Mortality Rate",
    "life_expectancy": "Life Expectancy (years)",
    "birth_rate": "Birth Rate (per 1,000)",
}

for folder, stats in null_stats.items():
    y -= 0.45
    name = indicator_names.get(folder, folder)
    avail = "~2000-2023 only" if "health_exp" in folder else "~1960-2023"
    pct_str = f"{stats['pct']:.1f}%"
    intensity = min(stats["pct"] / 70, 1.0)
    bg = (1, 1 - intensity * 0.15, 1 - intensity * 0.3)
    ax.add_patch(mpatches.Rectangle((0.6, y - 0.22), 20.8, 0.44, facecolor=bg, edgecolor="none"))
    draw_table_row(y, [name, f"{stats['total_cells']:,}", f"{stats['null_cells']:,}", pct_str, avail], widths_null)

y -= 0.45
ax.text(1.0, y, f"Total: {total_nulls:,} NULL cells skipped out of {sum(v['total_cells'] for v in null_stats.values()):,} possible cells",
        fontsize=9, fontweight="bold", color=BLUE)
ax.text(11, y, "Strategy: Rows with NULL value are NOT inserted into fact_health_measurement (absence = no data).",
        fontsize=9, fontstyle="italic", color=GREY)

# ── Section 4: Data Type Conversions ──────────────────────────────────────
y -= 0.7
draw_section_header(y, "4. DATA TYPE CONVERSIONS APPLIED", GREEN)

y -= 0.65
widths_dt = [4.0, 4.0, 3.5, 3.5, 5.5]
draw_table_row(y, ["Field", "Original Type", "Target Type", "Target Table", "Conversion Notes"], widths_dt, bold=True, bg_color="#D5D8DC")

conversions = [
    ("Year columns", "Column names (str)", "SMALLINT", "fact table", "65 column headers (\"1960\"..\"2024\") become integer year values"),
    ("Measurement values", "CSV text / empty", "DECIMAL(15,6)", "fact table", "Parsed to numeric; empty strings treated as NULL and dropped"),
    ("Country Code", "CSV text", "CHAR(3)", "dim_country", "Trimmed whitespace, validated 3-character ISO codes"),
    ("Region (WB)", "Full name string", "VARCHAR(10) code", "dim_country", "Mapped: \"Sub-Saharan Africa\" -> \"SSA\", etc. (7 mappings)"),
    ("IncomeGroup", "Full name string", "VARCHAR(5) code", "dim_country", "Mapped: \"High income\" -> \"HIC\", etc. (4 mappings)"),
    ("WHO ParentCode", "JSON string/null", "CHAR(4)", "dim_country", "Joined from who_regions.json; NULL for 5 countries"),
]

for field, orig, target, table, notes in conversions:
    y -= 0.45
    draw_table_row(y, [field, orig, target, table, notes], widths_dt, bg_color=LIGHT_GREEN)

# ── Section 5: Summary Stats ─────────────────────────────────────────────
y -= 0.7
draw_section_header(y, "5. SUMMARY: BEFORE vs AFTER ETL", DARK)

y -= 0.65
widths_s = [6.0, 7.0, 7.5]
draw_table_row(y, ["Metric", "Before (Raw Files)", "After (Clean Tables)"], widths_s, bold=True, bg_color="#D5D8DC")

summary_rows = [
    ("Number of files", "16 files (5 data + 5 meta_country + 5 meta_indicator + 1 JSON)",
     "6 tables (4 dimensions + 1 country + 1 fact)"),
    ("Data format", "Wide format (65 year columns per row)",
     "Long format (1 row per measurement)"),
    ("Country/entity rows", f"~266 per CSV (includes {len(agg_codes)} aggregates)",
     f"{n_countries} actual countries only"),
    ("Columns per data CSV", "69 (4 metadata + 65 year cols + trailing empty)",
     "4 columns in fact table (country, indicator, year, value)"),
    ("Total measurement rows", "N/A (wide format)",
     "48,421 non-null measurement rows"),
    ("Redundant text fields", "Country Name + Indicator Name repeated in every CSV",
     "Stored once each in dimension tables"),
    ("SpecialNotes", f"~{int(special_notes_filled.sum())} entries, avg {avg_note_len:.0f} chars each",
     "Removed entirely (no analytical value)"),
]

for metric, before, after in summary_rows:
    y -= 0.5
    draw_table_row(y, [metric, before, after], widths_s, bg_color=LIGHT_GREY)

# ── Footer ────────────────────────────────────────────────────────────────
y -= 0.6
ax.plot([1, 21], [y, y], color=GREY, linewidth=0.5)
ax.text(11, y - 0.3, "Generated by etl.py  |  Source: World Bank Open Data (World Development Indicators)  |  Last Updated: 2026-01-28",
        ha="center", fontsize=9, color=GREY)

plt.tight_layout()
output_path = os.path.join(BASE_DIR, "etl_data_removed.png")
plt.savefig(output_path, dpi=180, bbox_inches="tight", facecolor="white")
print(f"ETL removal documentation saved to: {output_path}")
plt.close()
