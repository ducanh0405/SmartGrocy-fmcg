"""
Generate a clean, professional pipeline diagram matching the original style
but with white background and no title - suitable for academic reports
"""

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.patches import ArrowStyle, FancyArrowPatch, FancyBboxPatch

# Create figure with white background
fig, ax = plt.subplots(figsize=(16, 10), facecolor="white")
ax.set_xlim(0, 16)
ax.set_ylim(0, 10)
ax.axis("off")
ax.set_facecolor("white")

# Color palette - professional and clean
colors = {
    "data_ingestion": "#3498DB",  # Blue
    "processing": "#2ECC71",  # Green
    "feature_ws": "#9B59B6",  # Purple
    "selection": "#E67E22",  # Orange
    "model": "#E74C3C",  # Red
    "output": "#1ABC9C",  # Teal
    "arrow": "#34495E",  # Dark gray
    "text": "#2C3E50",  # Dark blue-gray
    "box_border": "#7F8C8D",  # Gray border
}


def draw_rounded_box(
    ax, x, y, width, height, label, sublabel="", color="#3498DB", alpha=0.9
):
    """Draw a rounded box with label"""
    box = FancyBboxPatch(
        (x, y),
        width,
        height,
        boxstyle="round,pad=0.02,rounding_size=0.15",
        facecolor=color,
        edgecolor="white",
        linewidth=2,
        alpha=alpha,
        zorder=2,
    )
    ax.add_patch(box)

    # Main label
    if sublabel:
        ax.text(
            x + width / 2,
            y + height / 2 + 0.15,
            label,
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color="white",
            zorder=3,
        )
        ax.text(
            x + width / 2,
            y + height / 2 - 0.2,
            sublabel,
            ha="center",
            va="center",
            fontsize=8,
            color="white",
            zorder=3,
            style="italic",
        )
    else:
        ax.text(
            x + width / 2,
            y + height / 2,
            label,
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color="white",
            zorder=3,
            path_effects=[pe.withStroke(linewidth=2, foreground="black", alpha=0.3)],
        )


def draw_arrow(ax, start, end, color="#34495E", curved=False):
    """Draw arrow between boxes"""
    style = ArrowStyle("->", head_length=0.4, head_width=0.25)
    if curved:
        arrow = FancyArrowPatch(
            start,
            end,
            arrowstyle=style,
            connectionstyle="arc3,rad=0.2",
            linewidth=2.5,
            color=color,
            zorder=1,
        )
    else:
        arrow = FancyArrowPatch(
            start, end, arrowstyle=style, linewidth=2.5, color=color, zorder=1
        )
    ax.add_patch(arrow)


# === ROW 1: Data Ingestion ===
draw_rounded_box(
    ax, 1, 8.2, 2.2, 1.2, "Raw Data", "CSV/Parquet", colors["data_ingestion"]
)
draw_arrow(ax, (3.3, 8.8), (4.5, 8.8), colors["arrow"])
draw_rounded_box(
    ax,
    4.6,
    8.2,
    2.4,
    1.2,
    "Data Ingestion",
    "Validation & Schema",
    colors["data_ingestion"],
)
draw_arrow(ax, (7.1, 8.8), (8.3, 8.8), colors["arrow"])
draw_rounded_box(
    ax, 8.4, 8.2, 2.4, 1.2, "Data Cleaning", "Great Expectations", colors["processing"]
)
draw_arrow(ax, (10.9, 8.8), (12.1, 8.8), colors["arrow"])
draw_rounded_box(
    ax, 12.2, 8.2, 2.4, 1.2, "Processed Data", "880K Records", colors["processing"]
)

# === ROW 2: Feature Engineering Main ===
# Long arrow from Row 1 to Row 2
draw_arrow(ax, (13.4, 8.1), (13.4, 7.2), colors["arrow"])
draw_arrow(ax, (13.4, 7.2), (1.5, 7.2), colors["arrow"])
draw_arrow(ax, (1.5, 7.2), (1.5, 6.6), colors["arrow"])

# Feature Engineering Header Box
feature_header = FancyBboxPatch(
    (0.8, 3.8),
    14.4,
    2.7,
    boxstyle="round,pad=0.02,rounding_size=0.2",
    facecolor="#F8F9FA",
    edgecolor="#BDC3C7",
    linewidth=2,
    zorder=0,
)
ax.add_patch(feature_header)
ax.text(
    8,
    6.35,
    "Feature Engineering Pipeline",
    ha="center",
    va="center",
    fontsize=12,
    fontweight="bold",
    color=colors["text"],
)

# === ROW 2: 8 Workstreams ===
ws_data = [
    ("WS1", "Temporal", colors["feature_ws"]),
    ("WS2", "Aggregated", colors["feature_ws"]),
    ("WS3", "Time Series", colors["feature_ws"]),
    ("WS4", "Promotional", colors["feature_ws"]),
    ("WS5", "Interactions", colors["feature_ws"]),
    ("WS6", "Selection", colors["selection"]),
    ("WS7", "Graph", colors["feature_ws"]),
    ("WS8", "Advanced", colors["feature_ws"]),
]

x_start = 1.0
spacing = 1.8
for i, (ws_name, ws_label, color) in enumerate(ws_data):
    x = x_start + i * spacing
    draw_rounded_box(ax, x, 4.0, 1.6, 1.1, ws_name, ws_label, color)
    # Add small connecting lines
    if i < 7:
        draw_arrow(ax, (x + 1.65, 4.55), (x + 1.85, 4.55), "#BDC3C7")

# === ROW 3: Feature Selection & Model Training ===
# Arrow from workstreams to selection
draw_arrow(ax, (8, 3.9), (8, 3.1), colors["arrow"])

# Feature Selection
draw_rounded_box(
    ax, 3, 1.8, 2.6, 1.1, "Feature Selection", "51 Features", colors["selection"]
)

# Arrow to model
draw_arrow(ax, (5.7, 2.35), (6.9, 2.35), colors["arrow"])

# Model Training
draw_rounded_box(
    ax, 7.0, 1.8, 2.6, 1.1, "XGBoost QR", "Quantile Model", colors["model"]
)

# Arrow to calibration
draw_arrow(ax, (9.7, 2.35), (10.9, 2.35), colors["arrow"])

# CQR Calibration
draw_rounded_box(
    ax, 11.0, 1.8, 2.4, 1.1, "CQR Calibration", "90.9% Coverage", colors["model"]
)

# === ROW 4: Output ===
draw_arrow(ax, (8, 1.7), (8, 0.9), colors["arrow"])

# Final output
draw_rounded_box(
    ax,
    5.5,
    0.2,
    5,
    0.65,
    "Probabilistic Forecasts (Q05, Q25, Q50, Q75, Q95)",
    "",
    colors["output"],
)

# === Add performance metrics annotation ===
metrics_text = "R² = 85.87%  |  MAPE = 31.4%  |  Coverage = 90.9%"
ax.text(
    8,
    -0.3,
    metrics_text,
    ha="center",
    va="center",
    fontsize=9,
    color=colors["text"],
    style="italic",
    bbox=dict(
        boxstyle="round,pad=0.3", facecolor="#E8F6F3", edgecolor="#1ABC9C", alpha=0.8
    ),
)

# Save high resolution PNG
plt.tight_layout()
plt.savefig(
    "docs/images/pipeline_diagram_report_v2.png",
    dpi=300,
    bbox_inches="tight",
    facecolor="white",
    edgecolor="none",
    pad_inches=0.2,
)
print("✅ Pipeline diagram v2 saved: docs/images/pipeline_diagram_report_v2.png")

# Save as PDF for vector graphics
plt.savefig(
    "docs/images/pipeline_diagram_report_v2.pdf",
    bbox_inches="tight",
    facecolor="white",
    edgecolor="none",
    pad_inches=0.2,
)
print("✅ Pipeline diagram v2 saved: docs/images/pipeline_diagram_report_v2.pdf")

plt.close()
print("\n🎨 Diagram features:")
print("   - White background (report-ready)")
print("   - No title (use Figure caption instead)")
print("   - 8 workstreams (WS1-WS8) clearly labeled")
print("   - Color-coded stages (ingestion → processing → features → model → output)")
print("   - Performance metrics included")
print("   - 300 DPI for high-quality printing")
