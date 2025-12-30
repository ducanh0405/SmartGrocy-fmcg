"""
Statistical Analyzer for FMCG Sales Data

This module provides comprehensive statistical analysis capabilities including:
- Basic statistical analysis (distributions, skewness, kurtosis, correlations)
- Hierarchical analysis (multi-level aggregation and consistency checks)
- Time series analysis (trends, seasonality, ACF/PACF)
- Outlier detection (IQR, Z-score methods)
- Exogenous factor analysis (weather, promotions, stock-outs)
"""

import polars as pl
import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import skew, kurtosis
import statsmodels.api as sm
from statsmodels.tsa.stattools import acf, pacf
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.holtwinters import ExponentialSmoothing
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import seaborn as sns
import matplotlib.pyplot as plt
from typing import Dict, List, Tuple, Optional, Union
import warnings

warnings.filterwarnings("ignore")

# Import centralized configuration
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "..", "src"))
try:
    from utils.config import get_config
except ImportError:
    # Fallback for config
    def get_config():
        return {"analysis": {"default_output_dir": "reports"}}


class FMCGStatisticalAnalyzer:
    """
    Comprehensive statistical analyzer for FMCG sales data.

    This class provides methods for:
    1. Basic statistical analysis
    2. Hierarchical analysis
    3. Time series analysis
    4. Outlier detection
    5. Exogenous factor analysis
    """

    def __init__(self, df: pl.DataFrame):
        """
        Initialize the analyzer with a Polars DataFrame.

        Args:
            df: Input Polars DataFrame containing FMCG sales data
        """
        self.df = df
        self.numeric_cols = self._get_numeric_columns()
        self.categorical_cols = self._get_categorical_columns()
        self.datetime_cols = self._get_datetime_columns()
        self.config = get_config()

    def _get_numeric_columns(self) -> List[str]:
        """Get list of numeric columns."""
        return [
            col
            for col in self.df.columns
            if self.df[col].dtype
            in [pl.Float32, pl.Float64, pl.Int8, pl.Int16, pl.Int32, pl.Int64]
        ]

    def _get_categorical_columns(self) -> List[str]:
        """Get list of categorical columns."""
        return [
            col
            for col in self.df.columns
            if self.df[col].dtype == pl.Utf8
            or "category" in str(self.df[col].dtype).lower()
        ]

    def _get_datetime_columns(self) -> List[str]:
        """Get list of datetime columns."""
        return [
            col
            for col in self.df.columns
            if "date" in col.lower()
            or self.df[col].dtype == pl.Date
            or self.df[col].dtype == pl.Datetime
        ]


class BasicStatisticalAnalyzer(FMCGStatisticalAnalyzer):
    """
    Basic statistical analysis methods.
    """

    def analyze_distributions(self) -> Dict[str, Dict[str, float]]:
        """
        Analyze distributions of all numeric variables.

        Returns:
            Dictionary with distribution statistics for each numeric column
        """
        print("\n" + "=" * 60)
        print("BASIC STATISTICAL ANALYSIS - DISTRIBUTIONS")
        print("=" * 60)

        results = {}

        for col in self.numeric_cols:
            try:
                # Convert to pandas for statistical calculations
                series = self.df[col].to_pandas()

                # Basic statistics
                stats_dict = {
                    "count": len(series),
                    "missing": series.isnull().sum(),
                    "missing_pct": (series.isnull().sum() / len(series)) * 100,
                    "min": series.min(),
                    "max": series.max(),
                    "mean": series.mean(),
                    "median": series.median(),
                    "std": series.std(),
                    "skewness": skew(series.dropna()),
                    "kurtosis": kurtosis(series.dropna()),
                    "q25": series.quantile(0.25),
                    "q75": series.quantile(0.75),
                    "iqr": series.quantile(0.75) - series.quantile(0.25),
                }

                results[col] = stats_dict

                # Print results
                print(f"\n{col.upper()}:")
                print("-" * (len(col) + 1))
                print(f"  Count: {stats_dict['count']:,}")
                print(
                    f"  Missing: {stats_dict['missing']:,} ({stats_dict['missing_pct']:.2f}%)"
                )
                print(f"  Min: {stats_dict['min']:.4f}")
                print(f"  Max: {stats_dict['max']:.4f}")
                print(f"  Mean: {stats_dict['mean']:.4f}")
                print(f"  Median: {stats_dict['median']:.4f}")
                print(f"  Std: {stats_dict['std']:.4f}")
                print(f"  Skewness: {stats_dict['skewness']:.4f}")
                print(f"  Kurtosis: {stats_dict['kurtosis']:.4f}")
                print(f"  Q25: {stats_dict['q25']:.4f}")
                print(f"  Q75: {stats_dict['q75']:.4f}")
                print(f"  IQR: {stats_dict['iqr']:.4f}")

            except Exception as e:
                print(f"Error analyzing {col}: {e}")
                continue

        return results

    def analyze_missing_values(self) -> Dict[str, Dict[str, Union[int, float]]]:
        """
        Analyze missing value patterns across all columns.

        Returns:
            Dictionary with missing value statistics
        """
        print("\n" + "=" * 60)
        print("MISSING VALUES ANALYSIS")
        print("=" * 60)

        missing_stats = {}

        for col in self.df.columns:
            try:
                total_rows = len(self.df)
                missing_count = self.df[col].null_count()
                missing_pct = (missing_count / total_rows) * 100

                missing_stats[col] = {
                    "total_rows": total_rows,
                    "missing_count": missing_count,
                    "missing_percentage": missing_pct,
                    "data_type": str(self.df[col].dtype),
                }

                print(
                    f"{col:25} | {missing_count:8,} | {missing_pct:6.2f}% | {str(self.df[col].dtype)}"
                )

            except Exception as e:
                print(f"Error analyzing missing values for {col}: {e}")
                continue

        return missing_stats

    def analyze_correlations(self, method: str = "both") -> Dict[str, pd.DataFrame]:
        """
        Analyze correlations between numeric variables.

        Args:
            method: 'pearson', 'spearman', or 'both'

        Returns:
            Dictionary containing correlation matrices
        """
        print("\n" + "=" * 60)
        print("CORRELATION ANALYSIS")
        print("=" * 60)

        # Convert to pandas for correlation analysis
        df_numeric = self.df.select(self.numeric_cols).to_pandas()

        results = {}

        if method in ["pearson", "both"]:
            print("\nPearson Correlation (Linear Relationships):")
            pearson_corr = df_numeric.corr(method="pearson")
            results["pearson"] = pearson_corr

            # Display top correlations
            print("\nTop 10 Strongest Correlations (|ρ| > 0.5):")
            corr_pairs = []
            for i in range(len(pearson_corr.columns)):
                for j in range(i + 1, len(pearson_corr.columns)):
                    corr_val = pearson_corr.iloc[i, j]
                    if abs(corr_val) > 0.5:
                        corr_pairs.append(
                            (pearson_corr.columns[i], pearson_corr.columns[j], corr_val)
                        )

            corr_pairs.sort(key=lambda x: abs(x[2]), reverse=True)
            for var1, var2, corr_val in corr_pairs[:10]:
                print("30")

        if method in ["spearman", "both"]:
            print("\nSpearman Correlation (Monotonic Relationships):")
            spearman_corr = df_numeric.corr(method="spearman")
            results["spearman"] = spearman_corr

            # Display top correlations
            print("\nTop 10 Strongest Correlations (|ρ| > 0.5):")
            corr_pairs = []
            for i in range(len(spearman_corr.columns)):
                for j in range(i + 1, len(spearman_corr.columns)):
                    corr_val = spearman_corr.iloc[i, j]
                    if abs(corr_val) > 0.5:
                        corr_pairs.append(
                            (
                                spearman_corr.columns[i],
                                spearman_corr.columns[j],
                                corr_val,
                            )
                        )

            corr_pairs.sort(key=lambda x: abs(x[2]), reverse=True)
            for var1, var2, corr_val in corr_pairs[:10]:
                print("30")

        return results

    def create_distribution_plots(self, output_path: Optional[str] = None) -> None:
        """
        Create distribution plots for numeric variables.

        Args:
            output_path: Path to save the plots (optional)
        """
        print("\nCreating distribution plots...")

        # Create subplots for all numeric columns
        n_cols = 3
        n_rows = (len(self.numeric_cols) + n_cols - 1) // n_cols

        fig = make_subplots(
            rows=n_rows,
            cols=n_cols,
            subplot_titles=self.numeric_cols,
            specs=[[{"secondary_y": False}] * n_cols] * n_rows,
        )

        for i, col in enumerate(self.numeric_cols):
            row = (i // n_cols) + 1
            col_pos = (i % n_cols) + 1

            # Get data
            data = self.df[col].drop_nulls().to_pandas()

            # Create histogram
            fig.add_trace(
                go.Histogram(x=data, name=col, showlegend=False), row=row, col=col_pos
            )

        fig.update_layout(
            height=300 * n_rows,
            title_text="Distribution of Numeric Variables",
            showlegend=False,
        )

        if output_path:
            fig.write_html(output_path)
            print(f"Distribution plots saved to: {output_path}")
        else:
            fig.show()


class HierarchicalAnalyzer(FMCGStatisticalAnalyzer):
    """
    Hierarchical analysis methods for multi-level FMCG data.
    """

    def __init__(self, df: pl.DataFrame):
        super().__init__(df)
        self.hierarchy_levels = {
            "total": [],
            "country": ["country"],
            "city": ["country", "city"],
            "store": ["country", "city", "store_id"],
            "store_product": ["country", "city", "store_id", "product_id"],
            "store_product_date": ["country", "city", "store_id", "product_id", "date"],
        }

    def analyze_hierarchy_consistency(self) -> Dict[str, Dict[str, float]]:
        """
        Analyze hierarchical consistency and data density at different levels.

        Returns:
            Dictionary with consistency and density metrics
        """
        print("\n" + "=" * 60)
        print("HIERARCHICAL ANALYSIS")
        print("=" * 60)

        results = {}

        for level_name, group_cols in self.hierarchy_levels.items():
            print(f"\nAnalyzing {level_name.upper()} level:")
            print("-" * (len(level_name) + 12))

            try:
                if not group_cols:
                    # Total level
                    total_sales = self.df["net_sales"].sum()
                    total_units = self.df["units_sold"].sum()
                    record_count = len(self.df)

                    results[level_name] = {
                        "total_sales": total_sales,
                        "total_units": total_units,
                        "record_count": record_count,
                        "avg_sales_per_record": total_sales / record_count
                        if record_count > 0
                        else 0,
                        "avg_units_per_record": total_units / record_count
                        if record_count > 0
                        else 0,
                    }

                    print(f"  Records: {record_count:,}")
                    print(",.2f")
                    print(",.0f")

                else:
                    # Grouped analysis
                    grouped = self.df.group_by(group_cols).agg(
                        [
                            pl.col("net_sales").sum().alias("total_sales"),
                            pl.col("units_sold").sum().alias("total_units"),
                            pl.len().alias("record_count"),
                        ]
                    )

                    # Calculate metrics
                    sales_sum = grouped["total_sales"].sum()
                    units_sum = grouped["total_units"].sum()
                    total_records = grouped["record_count"].sum()
                    group_count = len(grouped)

                    results[level_name] = {
                        "total_sales": sales_sum,
                        "total_units": units_sum,
                        "record_count": total_records,
                        "group_count": group_count,
                        "avg_sales_per_group": sales_sum / group_count
                        if group_count > 0
                        else 0,
                        "avg_units_per_group": units_sum / group_count
                        if group_count > 0
                        else 0,
                        "avg_records_per_group": total_records / group_count
                        if group_count > 0
                        else 0,
                        "data_density": total_records / group_count
                        if group_count > 0
                        else 0,
                    }

                    print(f"  Groups: {group_count:,}")
                    print(f"  Records: {total_records:,}")
                    print(",.2f")
                    print(",.0f")
                    print(",.1f")

            except Exception as e:
                print(f"  Error analyzing {level_name}: {e}")
                continue

        # Consistency check: Store sales should equal sum of store-product sales
        print("\nConsistency Check:")
        print("-" * 18)

        try:
            store_sales = results.get("store", {}).get("total_sales", 0)
            store_product_sales = results.get("store_product", {}).get("total_sales", 0)

            if store_product_sales > 0:
                consistency_ratio = store_sales / store_product_sales
                print(f"Store vs Store-Product Sales Ratio: {consistency_ratio:.4f}")
                if abs(consistency_ratio - 1.0) < 0.01:
                    print("   Sales figures are consistent")
                else:
                    print("   Sales figures show inconsistency")

        except Exception as e:
            print(f"  Error in consistency check: {e}")

        return results

    def analyze_data_density(self) -> Dict[str, pd.DataFrame]:
        """
        Analyze data density and completeness at different hierarchical levels.

        Returns:
            Dictionary with density analysis results
        """
        print("\n" + "=" * 60)
        print("DATA DENSITY ANALYSIS")
        print("=" * 60)

        density_results = {}

        for level_name, group_cols in self.hierarchy_levels.items():
            if not group_cols:
                continue

            print(f"\n{level_name.upper()} Level Density:")

            try:
                # Group by level and count records
                grouped = self.df.group_by(group_cols).agg(
                    [
                        pl.len().alias("record_count"),
                        pl.col("net_sales").sum().alias("total_sales"),
                        pl.col("units_sold").sum().alias("total_units"),
                    ]
                )

                # Convert to pandas for easier analysis
                density_df = grouped.to_pandas()

                # Calculate density metrics
                density_df["sales_per_record"] = (
                    density_df["total_sales"] / density_df["record_count"]
                )
                density_df["units_per_record"] = (
                    density_df["total_units"] / density_df["record_count"]
                )

                # Summary statistics
                summary = {
                    "total_groups": len(density_df),
                    "avg_records_per_group": density_df["record_count"].mean(),
                    "median_records_per_group": density_df["record_count"].median(),
                    "min_records_per_group": density_df["record_count"].min(),
                    "max_records_per_group": density_df["record_count"].max(),
                    "std_records_per_group": density_df["record_count"].std(),
                    "data_completeness": (density_df["record_count"] > 0).mean() * 100,
                }

                density_results[level_name] = {
                    "summary": summary,
                    "detailed_data": density_df,
                }

                print(f"  Total groups: {summary['total_groups']:,}")
                print(f"  Avg records/group: {summary['avg_records_per_group']:.1f}")
                print(
                    f"  Median records/group: {summary['median_records_per_group']:.1f}"
                )
                print(f"  Data completeness: {summary['data_completeness']:.1f}%")

            except Exception as e:
                print(f"  Error analyzing {level_name} density: {e}")
                continue

        return density_results


class TimeSeriesAnalyzer(FMCGStatisticalAnalyzer):
    """
    Time series analysis methods for FMCG sales data.
    """

    def analyze_time_series_patterns(self, top_n_products: int = 10) -> Dict[str, Dict]:
        """
        Analyze time series patterns for top-selling products.

        Args:
            top_n_products: Number of top products to analyze

        Returns:
            Dictionary with time series analysis results
        """
        print("\n" + "=" * 60)
        print("TIME SERIES ANALYSIS")
        print("=" * 60)

        results = {}

        # Identify top-selling products
        try:
            top_products = (
                self.df.group_by("product_id")
                .agg(pl.col("net_sales").sum().alias("total_sales"))
                .sort("total_sales", descending=True)
                .limit(top_n_products)
                .select("product_id")
                .to_series()
                .to_list()
            )

            print(f"\nAnalyzing top {len(top_products)} products by sales...")

            for product_id in top_products:
                print(f"\nAnalyzing Product {product_id}:")

                # Filter data for this product
                product_data = self.df.filter(pl.col("product_id") == product_id)

                # Aggregate by date
                if "date" in product_data.columns:
                    ts_data = (
                        product_data.group_by("date")
                        .agg(
                            [
                                pl.col("net_sales").sum().alias("daily_sales"),
                                pl.col("units_sold").sum().alias("daily_units"),
                            ]
                        )
                        .sort("date")
                        .to_pandas()
                    )

                    ts_data["date"] = pd.to_datetime(ts_data["date"])
                    ts_data = ts_data.set_index("date")

                    # Analyze trends
                    trend_analysis = self._analyze_trends(ts_data)

                    # Analyze seasonality
                    seasonality_analysis = self._analyze_seasonality(ts_data)

                    # Calculate ACF/PACF
                    acf_pacf_analysis = self._calculate_acf_pacf(ts_data)

                    results[f"product_{product_id}"] = {
                        "trend_analysis": trend_analysis,
                        "seasonality_analysis": seasonality_analysis,
                        "acf_pacf": acf_pacf_analysis,
                        "time_series_data": ts_data,
                    }

                else:
                    print(f"  No date column found for Product {product_id}")
                    continue

        except Exception as e:
            print(f"Error in time series analysis: {e}")

        return results

    def _analyze_trends(self, ts_data: pd.DataFrame) -> Dict[str, Union[str, float]]:
        """Analyze trends in time series data."""
        try:
            # Linear trend
            x = np.arange(len(ts_data))
            y = ts_data["daily_sales"].values

            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)

            # Quadratic trend
            x_quad = np.column_stack([x, x**2])
            model_quad = sm.OLS(y, sm.add_constant(x_quad)).fit()
            quad_r_squared = model_quad.rsquared

            # Determine trend type
            if abs(r_value) > 0.7:
                trend_type = "Strong Linear"
            elif abs(r_value) > 0.5:
                trend_type = "Moderate Linear"
            elif quad_r_squared > model_quad.rsquared:
                trend_type = "Quadratic"
            else:
                trend_type = "No Clear Trend"

            trend_analysis = {
                "trend_type": trend_type,
                "linear_slope": slope,
                "linear_r_squared": r_value**2,
                "linear_p_value": p_value,
                "quadratic_r_squared": quad_r_squared,
                "avg_daily_sales": y.mean(),
                "sales_volatility": y.std() / y.mean() if y.mean() > 0 else 0,
            }

            print(f"  Trend: {trend_type}")
            print(f"  Linear R²: {r_value**2:.3f}")
            print(f"  Quadratic R²: {quad_r_squared:.3f}")

            return trend_analysis

        except Exception as e:
            print(f"  Error in trend analysis: {e}")
            return {"error": str(e)}

    def _analyze_seasonality(
        self, ts_data: pd.DataFrame
    ) -> Dict[str, Union[str, float]]:
        """Analyze seasonality in time series data."""
        try:
            # Try different seasonal periods
            seasonal_periods = [7, 30, 365]  # Daily, monthly, yearly patterns
            seasonality_results = {}

            for period in seasonal_periods:
                if len(ts_data) >= period * 2:  # Need at least 2 full cycles
                    try:
                        decomposition = seasonal_decompose(
                            ts_data["daily_sales"], model="additive", period=period
                        )
                        seasonal_strength = np.std(decomposition.seasonal) / np.std(
                            decomposition.resid
                        )

                        seasonality_results[f"period_{period}"] = {
                            "seasonal_strength": seasonal_strength,
                            "trend_strength": np.std(decomposition.trend.dropna())
                            / np.std(decomposition.resid),
                            "noise_ratio": np.std(decomposition.resid)
                            / np.std(ts_data["daily_sales"]),
                        }
                    except Exception:
                        continue

            # Determine primary seasonality
            if seasonality_results:
                best_period = max(
                    seasonality_results.keys(),
                    key=lambda x: seasonality_results[x]["seasonal_strength"],
                )

                period_num = int(best_period.split("_")[1])
                if period_num == 7:
                    seasonality_type = "Weekly"
                elif period_num == 30:
                    seasonality_type = "Monthly"
                elif period_num == 365:
                    seasonality_type = "Yearly"
                else:
                    seasonality_type = f"Period {period_num}"

                print(f"  Primary Seasonality: {seasonality_type}")
                print(
                    f"  Seasonal Strength: {seasonality_results[best_period]['seasonal_strength']:.3f}"
                )

            return seasonality_results

        except Exception as e:
            print(f"  Error in seasonality analysis: {e}")
            return {"error": str(e)}

    def _calculate_acf_pacf(
        self, ts_data: pd.DataFrame, max_lags: int = 30
    ) -> Dict[str, np.ndarray]:
        """Calculate Autocorrelation and Partial Autocorrelation Functions."""
        try:
            # Ensure we don't exceed available data
            max_lags = min(max_lags, len(ts_data) - 1)

            # Calculate ACF and PACF
            acf_values = acf(ts_data["daily_sales"].dropna(), nlags=max_lags)
            pacf_values = pacf(ts_data["daily_sales"].dropna(), nlags=max_lags)

            # Find significant lags (above 95% confidence interval)
            conf_interval = 1.96 / np.sqrt(len(ts_data))
            significant_acf_lags = (
                np.where(np.abs(acf_values[1:]) > conf_interval)[0] + 1
            )
            significant_pacf_lags = (
                np.where(np.abs(pacf_values[1:]) > conf_interval)[0] + 1
            )

            acf_pacf_results = {
                "acf_values": acf_values,
                "pacf_values": pacf_values,
                "significant_acf_lags": significant_acf_lags,
                "significant_pacf_lags": significant_pacf_lags,
                "confidence_interval": conf_interval,
                "max_lags": max_lags,
            }

            print(f"  Significant ACF lags: {significant_acf_lags[:5]}")  # Show first 5
            print(
                f"  Significant PACF lags: {significant_pacf_lags[:5]}"
            )  # Show first 5

            return acf_pacf_results

        except Exception as e:
            print(f"  Error in ACF/PACF calculation: {e}")
            return {"error": str(e)}

    def create_time_series_plots(
        self, results: Dict, output_path: Optional[str] = None
    ) -> None:
        """
        Create time series plots for top products.

        Args:
            results: Results from analyze_time_series_patterns
            output_path: Path to save plots
        """
        print("\nCreating time series plots...")

        # Create subplots for top products
        n_products = len([k for k in results.keys() if not k.startswith("error")])
        if n_products == 0:
            print("No valid time series data to plot")
            return

        fig = make_subplots(
            rows=n_products,
            cols=1,
            subplot_titles=[
                f"Product {k.split('_')[1]}"
                for k in results.keys()
                if not k.startswith("error")
            ],
            shared_xaxes=True,
        )

        for i, (product_key, product_data) in enumerate(results.items()):
            if product_key.startswith("error"):
                continue

            ts_data = product_data.get("time_series_data")
            if ts_data is not None:
                fig.add_trace(
                    go.Scatter(
                        x=ts_data.index,
                        y=ts_data["daily_sales"],
                        mode="lines",
                        name=f'Product {product_key.split("_")[1]}',
                    ),
                    row=i + 1,
                    col=1,
                )

        fig.update_layout(
            height=300 * n_products,
            title_text="Time Series Analysis - Top Products Daily Sales",
            showlegend=False,
        )

        if output_path:
            fig.write_html(output_path)
            print(f"Time series plots saved to: {output_path}")
        else:
            fig.show()


class OutlierAnalyzer(FMCGStatisticalAnalyzer):
    """
    Outlier detection and analysis methods.
    """

    def detect_outliers_iqr(self, multiplier: float = 1.5) -> Dict[str, pd.DataFrame]:
        """
        Detect outliers using IQR method.

        Args:
            multiplier: IQR multiplier for outlier detection (default 1.5)

        Returns:
            Dictionary with outlier detection results
        """
        print("\n" + "=" * 60)
        print("OUTLIER DETECTION - IQR METHOD")
        print("=" * 60)

        results = {}

        for col in self.numeric_cols:
            try:
                # Convert to pandas
                data = self.df[col].drop_nulls().to_pandas()

                # Calculate IQR
                Q1 = data.quantile(0.25)
                Q3 = data.quantile(0.75)
                IQR = Q3 - Q1

                # Define bounds
                lower_bound = Q1 - multiplier * IQR
                upper_bound = Q3 + multiplier * IQR

                # Find outliers
                outliers = data[(data < lower_bound) | (data > upper_bound)]
                outlier_indices = outliers.index.tolist()

                # Get full rows for outliers
                outlier_rows = self.df.filter(
                    (pl.col(col) < lower_bound) | (pl.col(col) > upper_bound)
                ).to_pandas()

                results[col] = {
                    "outlier_count": len(outliers),
                    "outlier_percentage": (len(outliers) / len(data)) * 100,
                    "Q1": Q1,
                    "Q3": Q3,
                    "IQR": IQR,
                    "lower_bound": lower_bound,
                    "upper_bound": upper_bound,
                    "outlier_values": outliers.tolist(),
                    "outlier_rows": outlier_rows,
                }

                print(f"\n{col}:")
                print(
                    f"  Outliers: {len(outliers):,} ({(len(outliers)/len(data))*100:.2f}%)"
                )
                print(f"  Bounds: [{lower_bound:.4f}, {upper_bound:.4f}]")

            except Exception as e:
                print(f"Error detecting outliers for {col}: {e}")
                continue

        return results

    def detect_outliers_zscore(self, threshold: float = 3.0) -> Dict[str, pd.DataFrame]:
        """
        Detect outliers using Z-score method.

        Args:
            threshold: Z-score threshold (default 3.0)

        Returns:
            Dictionary with outlier detection results
        """
        print("\n" + "=" * 60)
        print("OUTLIER DETECTION - Z-SCORE METHOD")
        print("=" * 60)

        results = {}

        for col in self.numeric_cols:
            try:
                # Convert to pandas
                data = self.df[col].drop_nulls().to_pandas()

                # Calculate Z-scores
                z_scores = np.abs(stats.zscore(data))

                # Find outliers
                outliers = data[z_scores > threshold]
                outlier_indices = outliers.index.tolist()

                # Get full rows for outliers
                outlier_mask = z_scores > threshold
                outlier_rows = self.df.filter(outlier_mask).to_pandas()

                results[col] = {
                    "outlier_count": len(outliers),
                    "outlier_percentage": (len(outliers) / len(data)) * 100,
                    "threshold": threshold,
                    "outlier_values": outliers.tolist(),
                    "outlier_rows": outlier_rows,
                    "z_scores": z_scores[outlier_mask],
                }

                print(f"\n{col}:")
                print(
                    f"  Outliers: {len(outliers):,} ({(len(outliers)/len(data))*100:.2f}%)"
                )
                print(f"  Z-score threshold: {threshold}")

            except Exception as e:
                print(f"Error detecting outliers for {col}: {e}")
                continue

        return results

    def stratified_outlier_analysis(
        self, group_cols: List[str], target_col: str = "net_sales"
    ) -> Dict[str, Dict]:
        """
        Perform stratified outlier analysis by store, product category, etc.

        Args:
            group_cols: Columns to group by for stratified analysis
            target_col: Target column for outlier detection

        Returns:
            Dictionary with stratified outlier analysis
        """
        print("\n" + "=" * 60)
        print("STRATIFIED OUTLIER ANALYSIS")
        print("=" * 60)

        results = {}

        try:
            # Group data and analyze outliers within each group
            grouped_data = self.df.group_by(group_cols)

            for group_keys, group_df in grouped_data:
                group_name = "_".join([str(k) for k in group_keys])

                print(f"\nAnalyzing {group_name}:")

                # Convert to pandas for analysis
                group_pandas = group_df.to_pandas()
                data = group_pandas[target_col].dropna()

                if len(data) < 10:  # Skip groups with too few observations
                    print(f"  Skipping - insufficient data ({len(data)} observations)")
                    continue

                # IQR method for this group
                Q1 = data.quantile(0.25)
                Q3 = data.quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR

                outliers = data[(data < lower_bound) | (data > upper_bound)]

                # Z-score method for this group
                z_scores = np.abs(stats.zscore(data))
                z_outliers = data[z_scores > 3.0]

                group_results = {
                    "group_size": len(data),
                    "iqr_outliers": len(outliers),
                    "zscore_outliers": len(z_outliers),
                    "iqr_bounds": [lower_bound, upper_bound],
                    "outlier_percentage_iqr": (len(outliers) / len(data)) * 100,
                    "outlier_percentage_zscore": (len(z_outliers) / len(data)) * 100,
                    "outlier_values": outliers.tolist(),
                    "group_data": group_pandas,
                }

                results[group_name] = group_results

                print(f"  Group size: {len(data)}")
                print(
                    f"  IQR outliers: {len(outliers)} ({(len(outliers)/len(data))*100:.2f}%)"
                )
                print(
                    f"  Z-score outliers: {len(z_outliers)} ({(len(z_outliers)/len(data))*100:.2f}%)"
                )

        except Exception as e:
            print(f"Error in stratified outlier analysis: {e}")

        return results

    def analyze_outlier_causes(
        self, outlier_data: pd.DataFrame
    ) -> Dict[str, Dict[str, Union[int, float]]]:
        """
        Analyze potential causes of outliers (promotions, stock-outs, data errors).

        Args:
            outlier_data: DataFrame containing outlier observations

        Returns:
            Dictionary with root cause analysis
        """
        print("\n" + "=" * 60)
        print("OUTLIER ROOT CAUSE ANALYSIS")
        print("=" * 60)

        causes = {}

        try:
            # Analyze promotion-related outliers
            if "promo_flag" in outlier_data.columns:
                promo_outliers = outlier_data[outlier_data["promo_flag"] == True]
                non_promo_outliers = outlier_data[outlier_data["promo_flag"] == False]

                causes["promotion_impact"] = {
                    "promo_outliers": len(promo_outliers),
                    "non_promo_outliers": len(non_promo_outliers),
                    "promo_percentage": (len(promo_outliers) / len(outlier_data)) * 100,
                    "avg_discount_promo": promo_outliers.get(
                        "discount_pct", pd.Series()
                    ).mean(),
                    "avg_discount_non_promo": non_promo_outliers.get(
                        "discount_pct", pd.Series()
                    ).mean(),
                }

                print(
                    f"Promotion-related outliers: {len(promo_outliers)} ({(len(promo_outliers)/len(outlier_data))*100:.1f}%)"
                )

            # Analyze stock-out related outliers
            if "stock_out_flag" in outlier_data.columns:
                stockout_outliers = outlier_data[outlier_data["stock_out_flag"] == True]
                normal_stock_outliers = outlier_data[
                    outlier_data["stock_out_flag"] == False
                ]

                causes["stockout_impact"] = {
                    "stockout_outliers": len(stockout_outliers),
                    "normal_stock_outliers": len(normal_stock_outliers),
                    "stockout_percentage": (len(stockout_outliers) / len(outlier_data))
                    * 100,
                }

                print(
                    f"Stock-out related outliers: {len(stockout_outliers)} ({(len(stockout_outliers)/len(outlier_data))*100:.1f}%)"
                )

            # Analyze by product/store categories
            category_analysis = {}
            for category_col in ["product_category", "store_type", "country"]:
                if category_col in outlier_data.columns:
                    category_counts = outlier_data[category_col].value_counts()
                    category_analysis[category_col] = category_counts.to_dict()

                    print(f"\n{category_col.upper()} distribution in outliers:")
                    for cat, count in category_counts.head().items():
                        print(f"  {cat}: {count}")

            causes["category_distribution"] = category_analysis

            # Analyze extreme values
            if "net_sales" in outlier_data.columns:
                sales_stats = outlier_data["net_sales"].describe()
                causes["sales_characteristics"] = {
                    "min_sales": sales_stats["min"],
                    "max_sales": sales_stats["max"],
                    "mean_sales": sales_stats["mean"],
                    "median_sales": sales_stats["50%"],
                    "std_sales": sales_stats["std"],
                }

                print(f"\nSales characteristics of outliers:")
                print(f"  Range: {sales_stats['min']:.2f} - {sales_stats['max']:.2f}")
                print(
                    f"  Mean: {sales_stats['mean']:.2f}, Median: {sales_stats['50%']:.2f}"
                )

        except Exception as e:
            print(f"Error in root cause analysis: {e}")

        return causes


class ExogenousFactorAnalyzer(FMCGStatisticalAnalyzer):
    """
    Analysis of exogenous factors affecting sales.
    """

    def analyze_weather_impact(
        self,
    ) -> Dict[str, Dict[str, Union[float, pd.DataFrame]]]:
        """
        Analyze correlation between weather variables and sales.

        Returns:
            Dictionary with weather impact analysis
        """
        print("\n" + "=" * 60)
        print("WEATHER IMPACT ANALYSIS")
        print("=" * 60)

        results = {}

        weather_cols = ["temperature", "rain_mm"]
        sales_cols = ["net_sales", "units_sold"]

        try:
            for weather_col in weather_cols:
                if weather_col not in self.df.columns:
                    print(f"Warning: {weather_col} not found in data")
                    continue

                print(f"\nAnalyzing {weather_col} impact:")

                weather_results = {}

                for sales_col in sales_cols:
                    if sales_col not in self.df.columns:
                        continue

                    # Convert to pandas for correlation analysis
                    data = (
                        self.df.select([weather_col, sales_col])
                        .drop_nulls()
                        .to_pandas()
                    )

                    # Calculate correlation
                    pearson_corr = data[weather_col].corr(
                        data[sales_col], method="pearson"
                    )
                    spearman_corr = data[weather_col].corr(
                        data[sales_col], method="spearman"
                    )

                    # Calculate correlation by temperature/rain ranges
                    if weather_col == "temperature":
                        # Temperature bins
                        data["temp_bin"] = pd.cut(
                            data[weather_col],
                            bins=[-float("inf"), 10, 20, 30, float("inf")],
                            labels=["Cold", "Cool", "Warm", "Hot"],
                        )
                        temp_grouped = data.groupby("temp_bin")[sales_col].mean()
                        weather_results[f"{sales_col}_by_temp"] = temp_grouped

                    elif weather_col == "rain_mm":
                        # Rain bins
                        data["rain_bin"] = pd.cut(
                            data[weather_col],
                            bins=[-float("inf"), 0, 5, 15, float("inf")],
                            labels=["No Rain", "Light", "Moderate", "Heavy"],
                        )
                        rain_grouped = data.groupby("rain_bin")[sales_col].mean()
                        weather_results[f"{sales_col}_by_rain"] = rain_grouped

                    weather_results[f"{sales_col}_pearson"] = pearson_corr
                    weather_results[f"{sales_col}_spearman"] = spearman_corr

                    print(
                        f"  {sales_col} - Pearson: {pearson_corr:.3f}, Spearman: {spearman_corr:.3f}"
                    )

                results[weather_col] = weather_results

        except Exception as e:
            print(f"Error in weather impact analysis: {e}")

        return results

    def analyze_promotion_impact(
        self,
    ) -> Dict[str, Dict[str, Union[float, pd.DataFrame]]]:
        """
        Analyze the impact of promotional activities on sales.

        Returns:
            Dictionary with promotion impact analysis
        """
        print("\n" + "=" * 60)
        print("PROMOTION IMPACT ANALYSIS")
        print("=" * 60)

        results = {}

        try:
            if "promo_flag" not in self.df.columns:
                print("Warning: promo_flag not found in data")
                return results

            # Compare sales with/without promotion
            promo_data = self.df.filter(pl.col("promo_flag") == True)
            non_promo_data = self.df.filter(pl.col("promo_flag") == False)

            print("\nSales comparison:")
            print("-" * 20)

            for sales_col in ["net_sales", "units_sold"]:
                if sales_col in self.df.columns:
                    promo_mean = promo_data[sales_col].mean()
                    non_promo_mean = non_promo_data[sales_col].mean()
                    promo_median = promo_data[sales_col].median()
                    non_promo_median = non_promo_data[sales_col].median()

                    uplift_pct = (
                        ((promo_mean - non_promo_mean) / non_promo_mean) * 100
                        if non_promo_mean > 0
                        else 0
                    )

                    results[f"{sales_col}_comparison"] = {
                        "promo_mean": promo_mean,
                        "non_promo_mean": non_promo_mean,
                        "promo_median": promo_median,
                        "non_promo_median": non_promo_median,
                        "uplift_percentage": uplift_pct,
                    }

                    print(f"{sales_col}:")
                    print(f"  Promo mean: {promo_mean:.4f}")
                    print(f"  Non-promo mean: {non_promo_mean:.4f}")
                    print(f"  Uplift: {uplift_pct:.1f}%")

            # Analyze discount impact
            if "discount_pct" in self.df.columns and "units_sold" in self.df.columns:
                print("\nDiscount elasticity analysis:")
                print("-" * 30)

                # Convert to pandas for regression analysis
                discount_data = (
                    self.df.select(["discount_pct", "units_sold"])
                    .drop_nulls()
                    .to_pandas()
                )

                # Simple linear regression
                X = discount_data["discount_pct"].values.reshape(-1, 1)
                y = discount_data["units_sold"].values

                slope, intercept, r_value, p_value, std_err = stats.linregress(
                    X.flatten(), y
                )

                elasticity = slope * (
                    discount_data["discount_pct"].mean()
                    / discount_data["units_sold"].mean()
                )

                results["discount_elasticity"] = {
                    "slope": slope,
                    "intercept": intercept,
                    "r_squared": r_value**2,
                    "p_value": p_value,
                    "elasticity": elasticity,
                    "price_elasticity_interpretation": "Elastic"
                    if abs(elasticity) > 1
                    else "Inelastic",
                }

                print(f"Discount elasticity: {elasticity:.3f}")
                print(
                    f"Interpretation: {'Elastic (>1)' if abs(elasticity) > 1 else 'Inelastic (<1)'}"
                )
                print(f"R²: {r_value**2:.3f}, p-value: {p_value:.4f}")

        except Exception as e:
            print(f"Error in promotion impact analysis: {e}")

        return results

    def analyze_stockout_impact(self) -> Dict[str, Dict[str, Union[int, float]]]:
        """
        Analyze the impact of stock-outs on sales patterns.

        Returns:
            Dictionary with stock-out impact analysis
        """
        print("\n" + "=" * 60)
        print("STOCK-OUT IMPACT ANALYSIS")
        print("=" * 60)

        results = {}

        try:
            if "stock_out_flag" not in self.df.columns:
                print("Warning: stock_out_flag not found in data")
                return results

            # Stock-out statistics
            stockout_count = self.df.filter(pl.col("stock_out_flag") == True).height
            total_count = self.df.height
            stockout_rate = (stockout_count / total_count) * 100

            print(
                f"Stock-out rate: {stockout_rate:.2f}% ({stockout_count:,} out of {total_count:,} records)"
            )

            # Sales impact analysis
            stockout_data = self.df.filter(pl.col("stock_out_flag") == True)
            normal_data = self.df.filter(pl.col("stock_out_flag") == False)

            sales_impact = {}
            for sales_col in ["net_sales", "units_sold"]:
                if sales_col in self.df.columns:
                    stockout_mean = stockout_data[sales_col].mean()
                    normal_mean = normal_data[sales_col].mean()

                    impact_pct = (
                        ((normal_mean - stockout_mean) / normal_mean) * 100
                        if normal_mean > 0
                        else 0
                    )

                    sales_impact[sales_col] = {
                        "stockout_mean": stockout_mean,
                        "normal_mean": normal_mean,
                        "sales_impact_percentage": impact_pct,
                    }

                    print(f"{sales_col} impact:")
                    print(f"  Stock-out mean: {stockout_mean:.4f}")
                    print(f"  Normal mean: {normal_mean:.4f}")
                    print(f"  Sales loss: {impact_pct:.1f}%")

            # Stock-out patterns by product/store
            stockout_patterns = {}

            for group_col in ["product_id", "store_id", "product_category"]:
                if group_col in self.df.columns:
                    stockout_by_group = (
                        self.df.filter(pl.col("stock_out_flag") == True)
                        .group_by(group_col)
                        .len()
                        .sort("len", descending=True)
                        .limit(10)
                        .to_pandas()
                    )

                    stockout_patterns[f"{group_col}_stockouts"] = stockout_by_group

                    print(f"\nTop 10 {group_col} by stock-out frequency:")
                    # Vectorized printing instead of iterrows()
                    output_lines = stockout_by_group.apply(
                        lambda row: f"  {row[group_col]}: {row['len']} stock-outs",
                        axis=1,
                    )
                    print("\n".join(output_lines.tolist()))

            results = {
                "overall_stats": {
                    "stockout_count": stockout_count,
                    "total_records": total_count,
                    "stockout_rate": stockout_rate,
                },
                "sales_impact": sales_impact,
                "patterns": stockout_patterns,
            }

        except Exception as e:
            print(f"Error in stock-out impact analysis: {e}")

        return results


# Main analysis function
def run_comprehensive_statistical_analysis(
    df: pl.DataFrame, output_dir: str = "reports"
) -> Dict[str, Dict]:
    """
    Run comprehensive statistical analysis on FMCG sales data.

    Args:
        df: Input Polars DataFrame
        output_dir: Directory to save analysis outputs

    Returns:
        Dictionary containing all analysis results
    """
    print("FMCG SALES DATA - COMPREHENSIVE STATISTICAL ANALYSIS")
    print("=" * 70)

    results = {}

    try:
        # 1. Basic Statistical Analysis
        print("\n" + "=" * 70)
        print("PHASE 1: BASIC STATISTICAL ANALYSIS")
        print("=" * 70)

        basic_analyzer = BasicStatisticalAnalyzer(df)

        # Distributions
        distribution_results = basic_analyzer.analyze_distributions()
        results["distributions"] = distribution_results

        # Missing values
        missing_results = basic_analyzer.analyze_missing_values()
        results["missing_values"] = missing_results

        # Correlations
        correlation_results = basic_analyzer.analyze_correlations()
        results["correlations"] = correlation_results

        # Create distribution plots
        basic_analyzer.create_distribution_plots(
            f"{output_dir}/distribution_plots.html"
        )

        # 2. Hierarchical Analysis
        print("\n" + "=" * 70)
        print("PHASE 2: HIERARCHICAL ANALYSIS")
        print("=" * 70)

        hierarchy_analyzer = HierarchicalAnalyzer(df)

        # Consistency and density analysis
        hierarchy_results = hierarchy_analyzer.analyze_hierarchy_consistency()
        results["hierarchy_consistency"] = hierarchy_results

        density_results = hierarchy_analyzer.analyze_data_density()
        results["data_density"] = density_results

        # 3. Time Series Analysis
        print("\n" + "=" * 70)
        print("PHASE 3: TIME SERIES ANALYSIS")
        print("=" * 70)

        ts_analyzer = TimeSeriesAnalyzer(df)

        # Time series patterns
        ts_results = ts_analyzer.analyze_time_series_patterns()
        results["time_series"] = ts_results

        # Create time series plots
        ts_analyzer.create_time_series_plots(
            ts_results, f"{output_dir}/time_series_plots.html"
        )

        # 4. Outlier Analysis
        print("\n" + "=" * 70)
        print("PHASE 4: OUTLIER ANALYSIS")
        print("=" * 70)

        outlier_analyzer = OutlierAnalyzer(df)

        # IQR method
        iqr_results = outlier_analyzer.detect_outliers_iqr()
        results["outliers_iqr"] = iqr_results

        # Z-score method
        zscore_results = outlier_analyzer.detect_outliers_zscore()
        results["outliers_zscore"] = zscore_results

        # Stratified analysis
        stratified_results = outlier_analyzer.stratified_outlier_analysis(
            ["store_id", "product_category"]
        )
        results["outliers_stratified"] = stratified_results

        # Root cause analysis (using most comprehensive outlier set)
        all_outlier_rows = []
        for col_results in iqr_results.values():
            if "outlier_rows" in col_results:
                all_outlier_rows.append(col_results["outlier_rows"])

        if all_outlier_rows:
            combined_outliers = pd.concat(
                all_outlier_rows, ignore_index=True
            ).drop_duplicates()
            root_cause_results = outlier_analyzer.analyze_outlier_causes(
                combined_outliers
            )
            results["outlier_root_causes"] = root_cause_results

        # 5. Exogenous Factor Analysis
        print("\n" + "=" * 70)
        print("PHASE 5: EXOGENOUS FACTOR ANALYSIS")
        print("=" * 70)

        exogenous_analyzer = ExogenousFactorAnalyzer(df)

        # Weather impact
        weather_results = exogenous_analyzer.analyze_weather_impact()
        results["weather_impact"] = weather_results

        # Promotion impact
        promotion_results = exogenous_analyzer.analyze_promotion_impact()
        results["promotion_impact"] = promotion_results

        # Stock-out impact
        stockout_results = exogenous_analyzer.analyze_stockout_impact()
        results["stockout_impact"] = stockout_results

        print("\n" + "=" * 70)
        print("ANALYSIS COMPLETED!")
        print("=" * 70)
        print(f"All results saved to: {output_dir}/")
        print("Generated plots: distribution_plots.html, time_series_plots.html")

    except Exception as e:
        print(f"Error in comprehensive analysis: {e}")
        results["error"] = str(e)

    return results


if __name__ == "__main__":
    print("FMCG Statistical Analyzer")
    print("Usage: Import and use run_comprehensive_statistical_analysis() function")
    print("Example: results = run_comprehensive_statistical_analysis(df)")
