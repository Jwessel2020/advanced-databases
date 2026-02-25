"""Generate a detailed E-R diagram for the World Bank Health Indicators database."""

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

fig, ax = plt.subplots(1, 1, figsize=(20, 14))
ax.set_xlim(0, 20)
ax.set_ylim(0, 14)
ax.set_aspect("equal")
ax.axis("off")
fig.patch.set_facecolor("white")

# ── Colors ────────────────────────────────────────────────────────────────
HEADER_DIM = "#2C3E50"      # dark blue-grey for dimension headers
HEADER_FACT = "#C0392B"     # red for fact table header
BODY_DIM = "#ECF0F1"        # light grey for dimension body
BODY_FACT = "#FADBD8"       # light red for fact body
PK_COLOR = "#F39C12"        # gold for PK icon
FK_COLOR = "#3498DB"        # blue for FK icon
TEXT_WHITE = "white"
TEXT_DARK = "#2C3E50"
LINE_COLOR = "#7F8C8D"


def draw_entity(ax, x, y, w, h, title, columns, is_fact=False):
    """
    Draw an entity box with header and columns.
    columns: list of (name, type, tags) where tags is a string like "PK", "FK", "PK,FK", ""
    """
    header_h = 0.45
    row_h = 0.35
    total_h = header_h + row_h * len(columns) + 0.1

    # Shadow
    shadow = mpatches.FancyBboxPatch(
        (x + 0.05, y - total_h + 0.05 - 0.05), w, total_h,
        boxstyle="round,pad=0.05", facecolor="#BDC3C7", edgecolor="none", alpha=0.4
    )
    ax.add_patch(shadow)

    # Body background
    body = mpatches.FancyBboxPatch(
        (x, y - total_h + 0.05), w, total_h,
        boxstyle="round,pad=0.05", facecolor=BODY_FACT if is_fact else BODY_DIM,
        edgecolor="#95A5A6", linewidth=1.5
    )
    ax.add_patch(body)

    # Header
    header = mpatches.FancyBboxPatch(
        (x, y - header_h + 0.05), w, header_h,
        boxstyle="round,pad=0.05", facecolor=HEADER_FACT if is_fact else HEADER_DIM,
        edgecolor="none"
    )
    ax.add_patch(header)

    # Title
    ax.text(x + w / 2, y - header_h / 2 + 0.05, title,
            ha="center", va="center", fontsize=11, fontweight="bold",
            color=TEXT_WHITE, fontfamily="monospace")

    # Columns
    for i, (col_name, col_type, tags) in enumerate(columns):
        cy = y - header_h - row_h * i - row_h / 2 + 0.05
        # Separator line
        ax.plot([x + 0.1, x + w - 0.1], [cy + row_h / 2, cy + row_h / 2],
                color="#BDC3C7", linewidth=0.5)

        # PK/FK markers
        marker_x = x + 0.2
        if "PK" in tags:
            ax.text(marker_x, cy, "PK", ha="center", va="center", fontsize=6.5,
                    fontweight="bold", color="white",
                    bbox=dict(boxstyle="round,pad=0.15", facecolor=PK_COLOR, edgecolor="none"))
            marker_x += 0.35
        if "FK" in tags:
            ax.text(marker_x, cy, "FK", ha="center", va="center", fontsize=6.5,
                    fontweight="bold", color="white",
                    bbox=dict(boxstyle="round,pad=0.15", facecolor=FK_COLOR, edgecolor="none"))

        # Column name (bold if PK)
        name_x = x + 0.7
        ax.text(name_x, cy, col_name, ha="left", va="center",
                fontsize=9, fontfamily="monospace",
                fontweight="bold" if "PK" in tags else "normal", color=TEXT_DARK)

        # Column type
        ax.text(x + w - 0.15, cy, col_type, ha="right", va="center",
                fontsize=8, fontfamily="monospace", color="#7F8C8D")

    return total_h


def draw_relationship(ax, x1, y1, x2, y2, label_1, label_n, color=LINE_COLOR):
    """Draw a relationship line with cardinality labels."""
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="-", color=color, lw=2))
    # Cardinality near start
    mid_x = (x1 + x2) / 2
    mid_y = (y1 + y2) / 2
    # Place labels near endpoints
    t1_x = x1 + (x2 - x1) * 0.12
    t1_y = y1 + (y2 - y1) * 0.12
    t2_x = x1 + (x2 - x1) * 0.88
    t2_y = y1 + (y2 - y1) * 0.88

    ax.text(t1_x, t1_y, label_1, ha="center", va="center", fontsize=10,
            fontweight="bold", color=color,
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor=color, linewidth=1))
    ax.text(t2_x, t2_y, label_n, ha="center", va="center", fontsize=10,
            fontweight="bold", color=color,
            bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor=color, linewidth=1))


# ── Entity Definitions ────────────────────────────────────────────────────

# Positions: (x, y_top) for each entity
# Layout:
#   Top row:    dim_wb_region    dim_who_region    dim_income_group
#   Middle:                  dim_country
#   Bottom:     dim_indicator        fact_health_measurement

# dim_wb_region (top-left)
draw_entity(ax, 0.5, 13.5, 4.2, 0, "dim_wb_region", [
    ("wb_region_code", "VARCHAR(10)", "PK"),
    ("wb_region_name", "VARCHAR(60)", ""),
])

# dim_who_region (top-center)
draw_entity(ax, 7.9, 13.5, 4.2, 0, "dim_who_region", [
    ("who_region_code", "CHAR(4)", "PK"),
    ("who_region_name", "VARCHAR(30)", ""),
])

# dim_income_group (top-right)
draw_entity(ax, 15.3, 13.5, 4.2, 0, "dim_income_group", [
    ("income_group_code", "VARCHAR(5)", "PK"),
    ("income_group_name", "VARCHAR(30)", ""),
])

# dim_country (center)
draw_entity(ax, 7.0, 10.0, 5.8, 0, "dim_country", [
    ("country_code", "CHAR(3)", "PK"),
    ("country_name", "VARCHAR(100)", ""),
    ("wb_region_code", "VARCHAR(10)", "FK"),
    ("income_group_code", "VARCHAR(5)", "FK"),
    ("who_region_code", "CHAR(4)", "FK"),
])

# dim_indicator (bottom-left)
draw_entity(ax, 0.5, 5.5, 5.0, 0, "dim_indicator", [
    ("indicator_code", "VARCHAR(25)", "PK"),
    ("indicator_name", "VARCHAR(100)", ""),
    ("source_note", "TEXT", ""),
    ("source_organization", "VARCHAR(300)", ""),
])

# fact_health_measurement (bottom-right) - FACT TABLE
draw_entity(ax, 10.5, 5.5, 5.5, 0, "fact_health_measurement", [
    ("country_code", "CHAR(3)", "PK,FK"),
    ("indicator_code", "VARCHAR(25)", "PK,FK"),
    ("year", "SMALLINT", "PK"),
    ("value", "DECIMAL(15,6)", ""),
], is_fact=True)

# ── Relationships ─────────────────────────────────────────────────────────

# dim_wb_region (1) -> (N) dim_country
draw_relationship(ax, 2.6, 12.2, 7.8, 10.0, "1", "N", "#2980B9")

# dim_who_region (1) -> (N) dim_country
draw_relationship(ax, 10.0, 12.2, 10.0, 10.0, "1", "N", "#27AE60")

# dim_income_group (1) -> (N) dim_country
draw_relationship(ax, 17.4, 12.2, 12.0, 10.0, "1", "N", "#8E44AD")

# dim_country (1) -> (N) fact_health_measurement
draw_relationship(ax, 11.5, 7.6, 12.5, 5.5, "1", "N", "#E67E22")

# dim_indicator (1) -> (N) fact_health_measurement
draw_relationship(ax, 5.5, 4.2, 10.5, 4.5, "1", "N", "#C0392B")

# ── Title & Legend ────────────────────────────────────────────────────────

ax.text(10, 0.8, "E-R Model: World Bank Health Indicators Database",
        ha="center", va="center", fontsize=16, fontweight="bold", color=TEXT_DARK)
ax.text(10, 0.3, "Star Schema  |  6 Entities  |  5 Relationships  |  PostgreSQL",
        ha="center", va="center", fontsize=10, color="#7F8C8D")

# Legend
legend_y = 1.7
legend_items = [
    (PK_COLOR, "PK = Primary Key"),
    (FK_COLOR, "FK = Foreign Key"),
    (HEADER_DIM, "Dimension Table"),
    (HEADER_FACT, "Fact Table"),
]
for i, (color, label) in enumerate(legend_items):
    lx = 2.5 + i * 4.0
    ax.add_patch(mpatches.FancyBboxPatch(
        (lx, legend_y - 0.15), 0.3, 0.3,
        boxstyle="round,pad=0.05", facecolor=color, edgecolor="none"
    ))
    ax.text(lx + 0.45, legend_y, label, ha="left", va="center",
            fontsize=9, color=TEXT_DARK)

# Row counts annotation
counts = [
    (2.6, 11.6, "7 rows"),
    (10.0, 11.6, "6 rows"),
    (17.4, 11.6, "4 rows"),
    (9.9, 7.1, "217 rows"),
    (3.0, 3.4, "5 rows"),
    (13.2, 3.4, "48,421 rows"),
]
for cx, cy, txt in counts:
    ax.text(cx, cy, txt, ha="center", va="center", fontsize=8,
            fontstyle="italic", color="#95A5A6")

plt.tight_layout()
output_path = r"c:\Users\Julia\OneDrive\Documents\IE\DBA\year_3\S2\Advanced data\er_diagram.png"
plt.savefig(output_path, dpi=200, bbox_inches="tight", facecolor="white")
print(f"E-R diagram saved to: {output_path}")
plt.close()
