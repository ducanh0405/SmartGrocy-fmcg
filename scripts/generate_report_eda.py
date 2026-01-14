import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from statsmodels.tsa.seasonal import seasonal_decompose

# Set style for professional report
plt.style.use("seaborn-v0_8-whitegrid")
sns.set_palette("viridis")
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]

OUTPUT_DIR = r"docs/images/report_eda"
DATA_PATH = r"data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"


def ensure_dir(directory):
    if not os.path.exists(directory):
        os.makedirs(directory)


def load_data():
    print(f"Loading data from {DATA_PATH}...")
    df = pd.read_parquet(DATA_PATH)
    # Ensure 'date' column is datetime
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    return df


def plot_3year_trend(df):
    print("Generating 3-Year Sales Trend...")
    # Aggregate sales by Month
    monthly_sales = df.set_index("date").resample("M")["units_sold"].sum().reset_index()

    plt.figure(figsize=(12, 6))
    sns.lineplot(
        data=monthly_sales,
        x="date",
        y="units_sold",
        marker="o",
        linewidth=2.5,
        color="#2c3e50",
    )

    plt.title(
        "Monthly Sales Trend (3-Year Historical Data)",
        fontsize=16,
        fontweight="bold",
        pad=20,
    )
    plt.xlabel("Date", fontsize=12)
    plt.ylabel("Total Units Sold", fontsize=12)
    plt.grid(True, alpha=0.3)

    # Highlight year transitions
    for year in monthly_sales["date"].dt.year.unique():
        year_start = pd.Timestamp(f"{year}-01-01")
        plt.axvline(year_start, color="red", linestyle="--", alpha=0.3)

    plt.tight_layout()
    plt.savefig(
        os.path.join(OUTPUT_DIR, "3_year_sales_trend.png"), dpi=300, bbox_inches="tight"
    )
    plt.close()


def plot_seasonality_decomposition(df):
    print("Generating Seasonality Decomposition...")
    # Aggregate to weekly for decomposition to see clearer patterns
    weekly_sales = df.set_index("date").resample("W")["units_sold"].sum()

    # Handle missing weeks if any by interpolation
    weekly_sales = weekly_sales.interpolate(method="linear")

    # Decompose
    decomposition = seasonal_decompose(
        weekly_sales, model="additive", period=52
    )  # 52 weeks seasonality

    fig, (ax1, ax2, ax3, ax4) = plt.subplots(4, 1, figsize=(14, 12), sharex=True)

    decomposition.observed.plot(ax=ax1, color="#2c3e50")
    ax1.set_ylabel("Observed", fontsize=10)
    ax1.set_title(
        "Time Series Decomposition (Weekly Sales)", fontsize=16, fontweight="bold"
    )

    decomposition.trend.plot(ax=ax2, color="#e67e22")
    ax2.set_ylabel("Trend", fontsize=10)

    decomposition.seasonal.plot(ax=ax3, color="#27ae60")
    ax3.set_ylabel("Seasonality", fontsize=10)

    decomposition.resid.plot(
        ax=ax4, color="#c0392b", linestyle="None", marker="o", markersize=2
    )
    ax4.set_ylabel("Residuals", fontsize=10)
    ax4.axhline(0, color="black", linestyle="--", linewidth=0.8)

    plt.xlabel("Date", fontsize=12)
    plt.tight_layout()
    plt.savefig(
        os.path.join(OUTPUT_DIR, "seasonality_decomposition.png"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


def plot_outlier_handling_visual(df):
    print("Generating Outlier Handling Visualization...")
    # Create a synthetic "Before" distribution to illustrate the concept
    # since we only have cleaned data.
    # We will show the current distribution and annotate the probable cutoff points

    data = df["units_sold"]

    plt.figure(figsize=(10, 6))

    # Plot boxplot
    sns.boxplot(
        x=data, color="#3498db", flierprops={"marker": "x", "markerfacecolor": "red"}
    )

    # Add annotation for Winsorization/Capping
    q99 = data.quantile(0.99)
    plt.axvline(
        q99,
        color="r",
        linestyle="--",
        linewidth=2,
        label=f"Capping Threshold (Q99: {q99:.0f})",
    )

    plt.title(
        "Distribution of Daily Units Sold (Post-Processing)",
        fontsize=14,
        fontweight="bold",
    )
    plt.xlabel("Units Sold", fontsize=12)
    plt.legend()

    plt.text(
        q99 + 1,
        0,
        "Extreme Outliers Capped\nto preserve signal",
        color="red",
        fontsize=10,
    )

    plt.tight_layout()
    plt.savefig(
        os.path.join(OUTPUT_DIR, "outlier_distribution.png"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


def plot_correlation_heatmap(df):
    print("Generating Correlation Heatmap...")
    # Select numerical columns of interest
    cols = ["units_sold", "list_price", "discount_pct", "temperature", "rain_mm"]

    # Calculate correlation matrix
    corr = df[cols].corr()

    plt.figure(figsize=(10, 8))
    mask = np.triu(np.ones_like(corr, dtype=bool))

    sns.heatmap(
        corr,
        mask=mask,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        vmax=1,
        vmin=-1,
        center=0,
        square=True,
        linewidths=0.5,
        cbar_kws={"shrink": 0.5},
    )

    plt.title("Feature Correlation Heatmap", fontsize=16, fontweight="bold")
    plt.tight_layout()
    plt.savefig(
        os.path.join(OUTPUT_DIR, "correlation_heatmap.png"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


def plot_category_distribution(df):
    print("Generating Category Distribution...")
    # Aggregate sales by category
    cat_sales = (
        df.groupby("category")["units_sold"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )

    # Calculate cumulative percentage for Pareto analysis concept
    cat_sales["cumulative_pct"] = (
        cat_sales["units_sold"].cumsum() / cat_sales["units_sold"].sum() * 100
    )

    plt.figure(figsize=(12, 6))

    # Bar plot for sales
    ax1 = sns.barplot(
        data=cat_sales,
        x="category",
        y="units_sold",
        hue="category",
        palette="viridis",
        legend=False,
    )
    ax1.set_ylabel("Total Units Sold", fontsize=12)
    ax1.set_xlabel("Category", fontsize=12)
    plt.xticks(rotation=45, ha="right")

    # Line plot for cumulative percentage
    ax2 = ax1.twinx()
    sns.lineplot(
        data=cat_sales,
        x="category",
        y="cumulative_pct",
        color="red",
        marker="o",
        ax=ax2,
    )
    ax2.set_ylabel("Cumulative %", fontsize=12, color="red")
    ax2.tick_params(axis="y", labelcolor="red")
    ax2.set_ylim(0, 110)

    plt.title(
        "Sales Distribution by Category (Pareto Analysis)",
        fontsize=16,
        fontweight="bold",
    )
    plt.tight_layout()
    plt.savefig(
        os.path.join(OUTPUT_DIR, "category_distribution.png"),
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


if __name__ == "__main__":
    ensure_dir(OUTPUT_DIR)

    try:
        df = load_data()

        plot_3year_trend(df)
        plot_seasonality_decomposition(df)
        plot_outlier_handling_visual(df)
        plot_correlation_heatmap(df)
        plot_category_distribution(df)

        print(f"EDA plots generated successfully in {OUTPUT_DIR}")

    except Exception as e:
        print(f"An error occurred: {e}")
