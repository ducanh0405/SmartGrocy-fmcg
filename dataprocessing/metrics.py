import pandas as pd
import numpy as np

INPUT_PATH = r"D:\datastorm\dataprocessing\data\sample\sample_fmcg_sales_1percent.parquet"
OUTPUT_PATH = r"D:\datastorm\dataprocessing\metrics.csv"

# 1) Load
df = pd.read_parquet(INPUT_PATH)

# 2) Type casting
df["date"] = pd.to_datetime(df["date"], errors="coerce")

num_cols = [
    "units_sold","list_price","discount_pct","gross_sales","net_sales",
    "stock_on_hand","lead_time_days","purchase_cost","margin_pct"
]
for c in num_cols:
    df[c] = pd.to_numeric(df[c], errors="coerce")

# Booleans (data bạn đang là true/false string)
for c in ["promo_flag","stock_out_flag","is_weekend","is_holiday"]:
    df[c] = (
        df[c].astype(str).str.lower()
        .map({"true": True, "false": False, "1": True, "0": False})
        .fillna(False)
    )

# 3) Drop rows thiếu key
df = df.dropna(subset=["date", "store_id", "sku_id", "units_sold"]).copy()

# 4) Naive forecast baseline: lag 7 (theo store_id + sku_id)
df = df.sort_values(["store_id", "sku_id", "date"])
df["forecast_units_lag7"] = df.groupby(["store_id", "sku_id"])["units_sold"].shift(7)

# Forecast errors (chỉ tính khi forecast tồn tại)
mask = df["forecast_units_lag7"].notna()
df.loc[mask, "abs_error"] = (df.loc[mask, "units_sold"] - df.loc[mask, "forecast_units_lag7"]).abs()
df.loc[mask, "sq_error"]  = (df.loc[mask, "units_sold"] - df.loc[mask, "forecast_units_lag7"]) ** 2

# 5) Financials (COGS proxy)
df["cogs"] = df["purchase_cost"].fillna(0) * df["units_sold"].fillna(0)

# 6) Aggregate daily (system-wide)
daily = (
    df.groupby("date")
    .agg(
        total_units_sold=("units_sold", "sum"),
        revenue=("net_sales", "sum"),
        cogs=("cogs", "sum"),
        total_stock_on_hand=("stock_on_hand", "sum"),

        # SKU-day stockout rate: mean của stock_out_flag trên các dòng (store×sku)
        stockout_rate_sku_day=("stock_out_flag", "mean"),
        stockout_count_sku_day=("stock_out_flag", "sum"),

        sum_abs_error=("abs_error", "sum"),
        sum_sq_error=("sq_error", "sum"),
        n_forecast_points=("forecast_units_lag7", "count"),
    )
    .reset_index()
)

# 7) Derived metrics
daily["week"] = daily["date"].dt.strftime("%Y%W")
daily["method"] = "Observed"
daily["forecast_method"] = "naive_lag7"

daily["gross_profit"] = daily["revenue"] - daily["cogs"]
daily["profit_margin"] = np.where(daily["revenue"] > 0, daily["gross_profit"] / daily["revenue"], np.nan)

# Coverage proxy
daily["inventory_days"] = np.where(
    daily["total_units_sold"] > 0,
    daily["total_stock_on_hand"] / daily["total_units_sold"],
    np.nan
)

daily["fill_rate_sku_day"] = 1.0 - daily["stockout_rate_sku_day"]

# Forecast accuracy (khi đã có lag7)
daily["wmape"] = np.where(
    daily["total_units_sold"] > 0,
    daily["sum_abs_error"] / daily["total_units_sold"],
    np.nan
)
daily["mae"] = np.where(
    daily["n_forecast_points"] > 0,
    daily["sum_abs_error"] / daily["n_forecast_points"],
    np.nan
)
daily["rmse"] = np.where(
    daily["n_forecast_points"] > 0,
    np.sqrt(daily["sum_sq_error"] / daily["n_forecast_points"]),
    np.nan
)

# 8) Final columns (giống file metrics đã tạo)
metrics = daily[[
    "date","week","method","forecast_method",
    "revenue","cogs","gross_profit","profit_margin",
    "total_units_sold","total_stock_on_hand","inventory_days",
    "stockout_rate_sku_day","fill_rate_sku_day","stockout_count_sku_day",
    "wmape","mae","rmse","n_forecast_points"
]].sort_values("date")

# 9) Save
metrics.to_csv(OUTPUT_PATH, index=False)
print(f"✅ Saved metrics.csv: {OUTPUT_PATH} | rows={len(metrics)}")
print(metrics.head(10))
