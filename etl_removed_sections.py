"""
Generate 5 separate images, one per ETL documentation section.
All text sized for readability when embedded in a document.
"""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Colors ────────────────────────────────────────────────────────────────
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

# ── Font sizes (document-friendly) ────────────────────────────────────────
FS_TITLE = 28
FS_SUBTITLE = 17
FS_HEADER = 20
FS_CELL = 14
FS_CELL_BOLD = 14
FS_LEGEND = 14
FS_NOTE = 14
FS_BULLET = 13

# ── Row spacing ───────────────────────────────────────────────────────────
ROW_H = 0.7       # single row height
LINE_SP = 0.55     # multiline line spacing
BLOCK_GAP = 0.6    # gap between blocks

# ── Gather data ───────────────────────────────────────────────────────────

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
countries_kept = meta[(meta["Region"].notna()) & (meta["Region"].str.strip() != "")]
n_countries = len(countries_kept)

INDICATORS = {
    "health_exp_per_capita": "SH.XPD.CHEX.PC.CD",
    "health_exp_gdp": "SH.XPD.CHEX.GD.ZS",
    "infant_mortality": "SP.DYN.IMRT.IN",
    "life_expectancy": "SP.DYN.LE00.IN",
    "birth_rate": "SP.DYN.CBRT.IN",
}
year_cols = [str(y) for y in range(1960, 2025)]

null_stats = {}
for folder, code in INDICATORS.items():
    folder_path = os.path.join(DATA_DIR, folder)
    for f in os.listdir(folder_path):
        if f.startswith("API_") and f.endswith(".csv"):
            df = pd.read_csv(os.path.join(folder_path, f), skiprows=4, encoding="utf-8-sig")
            df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
            df = df[df["Country Code"].isin(countries_kept["Country Code"])]
            existing = [c for c in year_cols if c in df.columns]
            total_cells = len(df) * len(existing)
            null_cells = df[existing].isna().sum().sum()
            empty_cells = (df[existing] == "").sum().sum()
            null_stats[folder] = {
                "total_cells": total_cells,
                "null_cells": int(null_cells + empty_cells),
                "pct": (null_cells + empty_cells) / total_cells * 100 if total_cells > 0 else 0,
            }

special_notes_filled = meta["SpecialNotes"].notna() & (meta["SpecialNotes"].str.strip() != "")
avg_note_len = meta.loc[special_notes_filled, "SpecialNotes"].str.len().mean()

indicator_names = {
    "health_exp_per_capita": "Health Exp. per Capita (US$)",
    "health_exp_gdp": "Health Exp. (% of GDP)",
    "infant_mortality": "Infant Mortality Rate",
    "life_expectancy": "Life Expectancy (years)",
    "birth_rate": "Birth Rate (per 1,000)",
}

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
code_to_cat = {}
for cat, codes in categories.items():
    for c in codes:
        code_to_cat[c] = cat

row_colors_agg = {
    "Regional Aggregate": LIGHT_RED,
    "Income Group Aggregate": LIGHT_ORANGE,
    "Lending Group Aggregate": LIGHT_BLUE,
    "Institutional Aggregate": LIGHT_GREEN,
    "Demographic Aggregate": "#F5EEF8",
    "Small States Aggregate": "#FEF9E7",
    "IDA & IBRD Aggregate": "#EBF5FB",
    "World Total": "#FDEDEC",
}


# ── Drawing helpers ───────────────────────────────────────────────────────

def draw_section_header(ax, y, title, color):
    w = ax.get_xlim()[1] - 1.0
    ax.add_patch(mpatches.FancyBboxPatch(
        (0.5, y - 0.55), w, 1.1,
        boxstyle="round,pad=0.12", facecolor=color, edgecolor="none", alpha=0.9
    ))
    ax.text(1.4, y, title, fontsize=FS_HEADER, fontweight="bold", color="white", va="center")


def draw_table_row(ax, y, cells, widths, bold=False, bg_color=None, text_color=DARK, mono_first=False):
    xmax = ax.get_xlim()[1]
    x = 1.0
    if bg_color:
        ax.add_patch(mpatches.Rectangle(
            (0.6, y - ROW_H / 2), xmax - 1.2, ROW_H,
            facecolor=bg_color, edgecolor="none"
        ))
    for i, (cell, w) in enumerate(zip(cells, widths)):
        ax.text(x, y, str(cell), fontsize=FS_CELL_BOLD if bold else FS_CELL,
                va="center", ha="left",
                fontweight="bold" if bold else "normal", color=text_color,
                fontfamily="monospace" if (mono_first and i == 0 and not bold) else "sans-serif")
        x += w
    ax.plot([0.6, xmax - 0.6], [y - ROW_H / 2, y - ROW_H / 2], color="#D5D8DC", linewidth=0.5)


def draw_legend_row(ax, y, items):
    x = 1.0
    for color, label in items:
        ax.add_patch(mpatches.FancyBboxPatch(
            (x, y - 0.2), 0.4, 0.4,
            boxstyle="round,pad=0.04", facecolor=color, edgecolor="#BDC3C7", linewidth=0.5
        ))
        ax.text(x + 0.55, y, label, fontsize=FS_LEGEND, va="center", color=DARK)
        x += 3.2


# ═══════════════════════════════════════════════════════════════════════════
# Section 1: Aggregate Rows Removed
# ═══════════════════════════════════════════════════════════════════════════

sorted_aggs = sorted(zip(agg_codes, agg_names), key=lambda x: code_to_cat.get(x[0], "ZZZ"))
n_agg = len(sorted_aggs)
fig_h = 6.5 + n_agg * ROW_H
fig1, ax1 = plt.subplots(figsize=(24, fig_h))
ax1.set_xlim(0, 24)
ax1.set_ylim(0, fig_h)
ax1.axis("off")
fig1.patch.set_facecolor("white")

y = fig_h - 0.8
ax1.text(12, y, "Section 1: Aggregate Rows Removed", ha="center",
         fontsize=FS_TITLE, fontweight="bold", color=DARK)
y -= 0.7
ax1.text(12, y, f"{n_agg} non-country rows removed from each of the 5 indicator data CSVs",
         ha="center", fontsize=FS_SUBTITLE, color=GREY)
y -= 0.4
ax1.plot([1, 23], [y, y], color=GREY, linewidth=0.5)

y -= 0.8
draw_section_header(ax1, y, "Rows filtered out: identified by empty Region AND IncomeGroup in Metadata_Country", RED)

y -= 1.0
widths_agg = [2.5, 9.0, 6.5, 5.5]
draw_table_row(ax1, y, ["Code", "Name", "Category", "Removal Criterion"], widths_agg, bold=True, bg_color="#D5D8DC")

for code, name in sorted_aggs:
    y -= ROW_H
    cat = code_to_cat.get(code, "Other")
    bg = row_colors_agg.get(cat, LIGHT_GREY)
    draw_table_row(ax1, y, [code, name, cat, "Empty Region & IncomeGroup"], widths_agg, bg_color=bg, mono_first=True)

# Legend
y -= 1.0
legend_items = [
    (LIGHT_RED, "Regional"), (LIGHT_ORANGE, "Income Group"), (LIGHT_BLUE, "Lending Group"),
    (LIGHT_GREEN, "Institutional"), ("#F5EEF8", "Demographic"), ("#FEF9E7", "Small States"),
]
draw_legend_row(ax1, y, legend_items)

y -= 0.7
ax1.text(1.0, y, f"Impact: These {n_agg} aggregate entities would distort aggregation queries (double-counting).",
         fontsize=FS_NOTE, fontstyle="italic", color=GREY)
y -= 0.5
ax1.text(1.0, y, "Users can compute their own aggregates via GROUP BY on dim_wb_region or dim_who_region.",
         fontsize=FS_NOTE, fontstyle="italic", color=GREY)

plt.tight_layout()
path1 = os.path.join(OUTPUT_DIR, "section1_aggregate_rows_removed.png")
fig1.savefig(path1, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig1)
print(f"Saved: {path1}")


# ═══════════════════════════════════════════════════════════════════════════
# Section 2: Columns / Fields Removed
# ═══════════════════════════════════════════════════════════════════════════

removed_columns = [
    ("SpecialNotes", "Metadata_Country CSV\n(all 5 identical)", f"TEXT\n(avg {avg_note_len:.0f} chars)",
     "Long free-text about fiscal years, exchange rate policies,\nand accounting notes. Provides no value for health\nindicator analytical queries."),
    ("Country Name", "5x Data CSVs\n(API_*.csv)", "VARCHAR\n(text)",
     "Redundant after normalization into dim_country.\nStored once via the TableName field from the\nMetadata_Country file."),
    ("Indicator Name", "5x Data CSVs\n(API_*.csv)", "VARCHAR\n(text)",
     "Redundant after normalization. Each indicator's name\nis stored once in dim_indicator.indicator_name."),
    ("Indicator Code", "5x Data CSVs\n(API_*.csv)", "VARCHAR\n(text)",
     "Redundant. Used during ETL to identify which indicator\na row belongs to, then discarded. Stored once in\ndim_indicator.indicator_code."),
    ("Trailing Empty Column", "5x Data CSVs\n(API_*.csv)", "N/A\n(empty)",
     "Artifact of a trailing comma at the end of each line\nin the CSV. Column contains no data."),
    ("Rows 1-4\n(File Headers)", "5x Data CSVs\n(API_*.csv)", "Metadata\ntext",
     'File-level metadata lines:\n  Row 1: "Data Source","World Development Indicators"\n  Row 3: "Last Updated Date","2026-01-28"'),
]

fig2, ax2 = plt.subplots(figsize=(24, 17))
ax2.set_xlim(0, 24)
ax2.set_ylim(0, 17)
ax2.axis("off")
fig2.patch.set_facecolor("white")

y = 16.5
ax2.text(12, y, "Section 2: Columns & Fields Removed", ha="center",
         fontsize=FS_TITLE, fontweight="bold", color=DARK)
y -= 0.7
ax2.text(12, y, "6 fields/elements removed or discarded during the ETL transformation",
         ha="center", fontsize=FS_SUBTITLE, color=GREY)
y -= 0.4
ax2.plot([1, 23], [y, y], color=GREY, linewidth=0.5)

y -= 0.8
draw_section_header(ax2, y, "Fields removed to reduce redundancy, eliminate noise, and normalize the schema", ORANGE)

y -= 1.0
col_w = [4.0, 4.0, 3.5, 11.5]
draw_table_row(ax2, y, ["Field Removed", "Source File(s)", "Original Type", "Reason for Removal"], col_w, bold=True, bg_color="#D5D8DC")

for col_name, source, dtype, reason in removed_columns:
    lines_reason = reason.split("\n")
    lines_source = source.split("\n")
    lines_dtype = dtype.split("\n")
    lines_name = col_name.split("\n")
    n_lines = max(len(lines_reason), len(lines_source), len(lines_dtype), len(lines_name))
    block_h = n_lines * LINE_SP

    y -= BLOCK_GAP
    top_y = y
    ax2.add_patch(mpatches.Rectangle(
        (0.6, y - block_h + 0.2), 22.8, block_h + 0.15,
        facecolor=LIGHT_ORANGE, edgecolor="none"
    ))

    for j, nl in enumerate(lines_name):
        ax2.text(1.0, top_y - j * LINE_SP, nl, fontsize=FS_CELL, va="top", ha="left",
                 fontweight="bold", color=DARK, fontfamily="monospace")
    for j, sl in enumerate(lines_source):
        ax2.text(1.0 + col_w[0], top_y - j * LINE_SP, sl, fontsize=FS_CELL, va="top", ha="left", color=DARK)
    for j, dl in enumerate(lines_dtype):
        ax2.text(1.0 + col_w[0] + col_w[1], top_y - j * LINE_SP, dl, fontsize=FS_CELL, va="top", ha="left", color=DARK)
    for j, rl in enumerate(lines_reason):
        ax2.text(1.0 + col_w[0] + col_w[1] + col_w[2], top_y - j * LINE_SP, rl,
                 fontsize=FS_CELL, va="top", ha="left", color=DARK)

    y -= block_h
    ax2.plot([0.6, 23.4], [y + 0.2, y + 0.2], color="#D5D8DC", linewidth=0.5)

plt.tight_layout()
path2 = os.path.join(OUTPUT_DIR, "section2_columns_removed.png")
fig2.savefig(path2, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig2)
print(f"Saved: {path2}")


# ═══════════════════════════════════════════════════════════════════════════
# Section 3: NULL / Empty Measurement Cells
# ═══════════════════════════════════════════════════════════════════════════

total_nulls = sum(v["null_cells"] for v in null_stats.values())
total_cells = sum(v["total_cells"] for v in null_stats.values())

fig3, ax3 = plt.subplots(figsize=(24, 14))
ax3.set_xlim(0, 24)
ax3.set_ylim(0, 14)
ax3.axis("off")
fig3.patch.set_facecolor("white")

y = 13.5
ax3.text(12, y, "Section 3: NULL / Empty Measurement Cells Dropped", ha="center",
         fontsize=FS_TITLE, fontweight="bold", color=DARK)
y -= 0.7
ax3.text(12, y, f"{total_nulls:,} empty cells out of {total_cells:,} total ({total_nulls/total_cells*100:.1f}%) not loaded into fact table",
         ha="center", fontsize=FS_SUBTITLE, color=GREY)
y -= 0.4
ax3.plot([1, 23], [y, y], color=GREY, linewidth=0.5)

y -= 0.8
draw_section_header(ax3, y, "Strategy: rows where value is NULL are NOT inserted (absence of row = no data collected)", BLUE)

y -= 1.0
widths_null = [6.5, 3.5, 3.5, 2.5, 4.0, 3.5]
draw_table_row(ax3, y, ["Indicator", "Total Cells", "NULL Cells", "% NULL", "Data Available", "Rows Loaded"],
               widths_null, bold=True, bg_color="#D5D8DC")

for folder, stats in null_stats.items():
    y -= 0.85
    name = indicator_names[folder]
    avail = "~2000-2023" if "health_exp" in folder else "~1960-2023"
    loaded = stats["total_cells"] - stats["null_cells"]
    pct_str = f"{stats['pct']:.1f}%"

    intensity = min(stats["pct"] / 70, 1.0)
    bg = (1, 1 - intensity * 0.12, 1 - intensity * 0.25)
    ax3.add_patch(mpatches.Rectangle((0.6, y - 0.4), 22.8, 0.8, facecolor=bg, edgecolor="none"))
    draw_table_row(ax3, y, [name, f"{stats['total_cells']:,}", f"{stats['null_cells']:,}",
                            pct_str, avail, f"{loaded:,}"], widths_null)

    # Visual bar
    bar_x = 1.0 + widths_null[0] + widths_null[1] + widths_null[2]
    bar_w = 2.0
    pct_val = stats["pct"] / 100
    ax3.add_patch(mpatches.Rectangle((bar_x + 0.5, y - 0.18), bar_w, 0.36, facecolor="#E8E8E8", edgecolor="none"))
    ax3.add_patch(mpatches.Rectangle((bar_x + 0.5, y - 0.18), bar_w * pct_val, 0.36, facecolor=RED, edgecolor="none", alpha=0.6))

# Totals row
y -= 1.0
draw_table_row(ax3, y, ["TOTAL", f"{total_cells:,}", f"{total_nulls:,}",
                         f"{total_nulls/total_cells*100:.1f}%", "",
                         f"{total_cells - total_nulls:,}"],
               widths_null, bold=True, bg_color="#D5D8DC")

y -= 1.0
ax3.text(1.0, y, "Why drop NULLs instead of keeping them?", fontsize=FS_CELL + 2, fontweight="bold", color=DARK)
y -= 0.65
reasons = [
    "NULLs mean \"no data was collected\" for that country/year/indicator — they are NOT meaningful zeros.",
    "Dropping NULLs reduces the fact table from ~70,525 to 48,421 rows (31% smaller, faster queries).",
    "Every aggregation query (AVG, SUM, CORR) would need WHERE value IS NOT NULL — dropping avoids this.",
    "The absence of a row implicitly means \"no data available\" — same information, cleaner representation.",
]
for r in reasons:
    ax3.text(1.5, y, f"•  {r}", fontsize=FS_BULLET, color=DARK)
    y -= 0.6

plt.tight_layout()
path3 = os.path.join(OUTPUT_DIR, "section3_null_cells_dropped.png")
fig3.savefig(path3, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig3)
print(f"Saved: {path3}")


# ═══════════════════════════════════════════════════════════════════════════
# Section 4: Data Type Conversions
# ═══════════════════════════════════════════════════════════════════════════

conversions = [
    ("Year columns\n(1960..2024)", "Column header\nnames (strings)", "SMALLINT", "fact_health_\nmeasurement.year",
     "65 column headers (\"1960\", \"1961\", ..., \"2024\")\nbecome integer year values in the year column."),
    ("Measurement\nvalues", "CSV text cells\n(or empty string)", "DECIMAL(15,6)", "fact_health_\nmeasurement.value",
     "Parsed from text to numeric. Empty strings are\ntreated as NULL and the row is not inserted."),
    ("Country Code", "CSV text field", "CHAR(3)", "dim_country.\ncountry_code",
     "Trimmed of whitespace. Validated as 3-character\nISO 3166-1 alpha-3 codes."),
    ("Region (WB)", "Full name string\ne.g. \"Sub-Saharan Africa\"", "VARCHAR(10)\nshort code", "dim_country.\nwb_region_code",
     "Mapped to codes: \"Sub-Saharan Africa\" -> SSA,\n\"Europe & Central Asia\" -> ECA, etc. (7 mappings)"),
    ("IncomeGroup", "Full name string\ne.g. \"High income\"", "VARCHAR(5)\nshort code", "dim_country.\nincome_group_code",
     "Mapped: \"High income\" -> HIC, \"Upper middle\nincome\" -> UMC, \"Lower middle income\" -> LMC,\n\"Low income\" -> LIC. (4 mappings)"),
    ("WHO Region", "JSON field\n(ParentCode) or null", "CHAR(4)", "dim_country.\nwho_region_code",
     "Joined from who_regions.json on country code.\nNULL for 5 countries: CHI, HKG, MAC, MAF, XKX."),
]

fig4, ax4 = plt.subplots(figsize=(24, 16))
ax4.set_xlim(0, 24)
ax4.set_ylim(0, 16)
ax4.axis("off")
fig4.patch.set_facecolor("white")

y = 15.5
ax4.text(12, y, "Section 4: Data Type Conversions Applied", ha="center",
         fontsize=FS_TITLE, fontweight="bold", color=DARK)
y -= 0.7
ax4.text(12, y, "6 transformations converting raw CSV/JSON text into typed relational columns",
         ha="center", fontsize=FS_SUBTITLE, color=GREY)
y -= 0.4
ax4.plot([1, 23], [y, y], color=GREY, linewidth=0.5)

y -= 0.8
draw_section_header(ax4, y, "All source data arrives as text (CSV/JSON) and must be cast to proper SQL types", GREEN)

y -= 1.0
conv_w = [3.5, 4.0, 3.0, 3.5, 9.5]
draw_table_row(ax4, y, ["Field", "Original Type", "Target Type", "Target Column", "Conversion Notes"],
               conv_w, bold=True, bg_color="#D5D8DC")

for field, orig, target, col, notes in conversions:
    all_parts = [field, orig, target, col, notes]
    n_lines = max(len(p.split("\n")) for p in all_parts)
    block_h = n_lines * LINE_SP

    y -= BLOCK_GAP
    top_y = y
    ax4.add_patch(mpatches.Rectangle(
        (0.6, y - block_h + 0.2), 22.8, block_h + 0.15,
        facecolor=LIGHT_GREEN, edgecolor="none"
    ))

    for i, (text, w) in enumerate(zip(all_parts, conv_w)):
        x_pos = 1.0 + sum(conv_w[:i])
        for j, line in enumerate(text.split("\n")):
            ax4.text(x_pos, top_y - j * LINE_SP, line, fontsize=FS_CELL, va="top", ha="left",
                     fontweight="bold" if i == 0 else "normal",
                     color=DARK, fontfamily="monospace" if i in [0, 2] else "sans-serif")

    y -= block_h
    ax4.plot([0.6, 23.4], [y + 0.2, y + 0.2], color="#D5D8DC", linewidth=0.5)

plt.tight_layout()
path4 = os.path.join(OUTPUT_DIR, "section4_data_type_conversions.png")
fig4.savefig(path4, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig4)
print(f"Saved: {path4}")


# ═══════════════════════════════════════════════════════════════════════════
# Section 5: Before vs After Summary
# ═══════════════════════════════════════════════════════════════════════════

summary_rows = [
    ("Number of source files", "16 files (5 data CSVs + 5 Metadata_Country\n+ 5 Metadata_Indicator + 1 JSON)",
     "6 clean tables (4 dimension tables\n+ 1 country table + 1 fact table)"),
    ("Data format", "Wide format: each row has 65 year columns\n(1960-2024) — one row per country",
     "Long format: one row per measurement\n(country + indicator + year + value)"),
    ("Country/entity rows", f"~266 per data CSV\n(includes {len(agg_codes)} aggregate/non-country rows)",
     f"{n_countries} actual countries only\n({len(agg_codes)} aggregates removed)"),
    ("Columns per data CSV", "69 columns (Country Name, Country Code,\nIndicator Name, Indicator Code + 65 year cols)",
     "4 columns in fact table\n(country_code, indicator_code, year, value)"),
    ("Measurement data points", f"{total_cells:,} total cells\n({total_nulls:,} are NULL/empty = {total_nulls/total_cells*100:.1f}%)",
     f"48,421 non-null rows loaded\ninto fact_health_measurement"),
    ("Redundant text", "Country Name + Indicator Name + Indicator Code\nrepeated in every data CSV row",
     "Stored once each in dim_country and\ndim_indicator (normalized)"),
    ("SpecialNotes field", f"{int(special_notes_filled.sum())} non-empty entries\navg {avg_note_len:.0f} chars of free-text per entry",
     "Removed entirely\n(no analytical value for queries)"),
    ("Regional classification", "World Bank region as free text in\nMetadata_Country (7 distinct values)",
     "Normalized: dim_wb_region (7 rows) +\ndim_who_region (6 rows) with FK links"),
]

n_rows = len(summary_rows)
fig_h5 = 5.5 + n_rows * 1.6
fig5, ax5 = plt.subplots(figsize=(24, fig_h5))
ax5.set_xlim(0, 24)
ax5.set_ylim(0, fig_h5)
ax5.axis("off")
fig5.patch.set_facecolor("white")

y = fig_h5 - 0.8
ax5.text(12, y, "Section 5: Before vs After ETL Summary", ha="center",
         fontsize=FS_TITLE, fontweight="bold", color=DARK)
y -= 0.7
ax5.text(12, y, "Side-by-side comparison of raw source data versus the final normalized database",
         ha="center", fontsize=FS_SUBTITLE, color=GREY)
y -= 0.4
ax5.plot([1, 23], [y, y], color=GREY, linewidth=0.5)

y -= 0.8
draw_section_header(ax5, y, "Transformation from 16 flat files into a 6-table star schema for PostgreSQL", DARK)

y -= 1.0
sum_w = [5.5, 8.5, 8.5]
draw_table_row(ax5, y, ["Metric", "BEFORE (Raw Source Files)", "AFTER (Clean PostgreSQL Tables)"],
               sum_w, bold=True, bg_color="#D5D8DC")

for i, (metric, before, after) in enumerate(summary_rows):
    lines_b = before.split("\n")
    lines_a = after.split("\n")
    n_lines = max(len(lines_b), len(lines_a))
    block_h = n_lines * LINE_SP

    y -= BLOCK_GAP
    top_y = y
    bg = "#FFF5F5" if i % 2 == 0 else "#F5FFF5"
    ax5.add_patch(mpatches.Rectangle(
        (0.6, y - block_h + 0.2), 22.8, block_h + 0.15,
        facecolor=bg, edgecolor="none"
    ))

    # Metric
    ax5.text(1.0, top_y, metric, fontsize=FS_CELL + 1, va="top", fontweight="bold", color=DARK)
    # Before (red)
    for j, bl in enumerate(lines_b):
        ax5.text(1.0 + sum_w[0], top_y - j * LINE_SP, bl, fontsize=FS_CELL, va="top", color=RED)
    # After (green)
    for j, al in enumerate(lines_a):
        ax5.text(1.0 + sum_w[0] + sum_w[1], top_y - j * LINE_SP, al, fontsize=FS_CELL, va="top", color=GREEN)

    y -= block_h
    ax5.plot([0.6, 23.4], [y + 0.2, y + 0.2], color="#D5D8DC", linewidth=0.5)

plt.tight_layout()
path5 = os.path.join(OUTPUT_DIR, "section5_before_after_summary.png")
fig5.savefig(path5, dpi=150, bbox_inches="tight", facecolor="white")
plt.close(fig5)
print(f"Saved: {path5}")

print("\nAll 5 section images generated successfully!")
