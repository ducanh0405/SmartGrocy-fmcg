"""
Data Cleaning Module for FMCG Sales Data

This module provides comprehensive data cleaning and preprocessing functionality:
- Data type conversion and validation
- Missing value imputation
- Outlier treatment
- Business logic validation
- Data quality assessment

Author: Senior Data Engineer
"""

import warnings
from pathlib import Path

import polars as pl

warnings.filterwarnings("ignore")

from typing import Dict, Optional, Union


class DataCleaner:
    """Comprehensive data cleaning for FMCG sales data."""

    def __init__(self, data_path: Union[str, Path]):
        """Initialize with data path."""
        self.data_path = Path(data_path)
        self.raw_df = None
        self.clean_df = None

    def load_data(self) -> Optional[pl.DataFrame]:
        """Load data from file."""
        print(f"   Attempting to load data from: {self.data_path}")
        print(f"   File exists: {self.data_path.exists()}")
        print(f"   File suffix: {self.data_path.suffix}")

        try:
            if self.data_path.suffix == ".parquet":
                print(f"   [LOADING] Loading Parquet file: {self.data_path}")
                self.raw_df = pl.read_parquet(self.data_path)
            elif self.data_path.suffix == ".csv":
                print(f"   [CSV] Loading CSV file: {self.data_path}")
                self.raw_df = pl.read_csv(self.data_path)
            else:
                raise ValueError(f"Unsupported file format: {self.data_path.suffix}")

            print(
                f"   [OK] Data loaded successfully: {self.raw_df.shape[0]:,} rows × {self.raw_df.shape[1]} columns"
            )
            return self.raw_df

        except Exception as e:
            print(f"   [ERROR] Error loading data: {e}")
            return None

    def profile_data(self) -> Dict:
        """Profile data to understand structure and quality."""
        print("\n   [STATS] DATA PROFILING")
        print("-" * 30)

        if self.raw_df is None:
            print("   [ERROR] No data loaded")
            return {}

        profile = {
            "shape": self.raw_df.shape,
            "columns": self.raw_df.columns,
            "dtypes": {},
            "missing_values": {},
            "cardinality": {},
            "issues": [],
        }

        issues = []

        # Check data types and basic statistics
        for col in self.raw_df.columns:
            dtype = str(self.raw_df[col].dtype)
            profile["dtypes"][col] = dtype

            # Check for date columns
            if "date" in col.lower():
                if dtype != "Date":
                    issues.append(
                        f"[ERROR] Date column '{col.strip()}' is {dtype} type (should be Date)"
                    )

            # Check for boolean columns
            elif col in ["is_weekend", "is_holiday", "promo_flag", "stock_out_flag"]:
                if dtype != "Int32":
                    issues.append(
                        f"[ERROR] Boolean column '{col}' is {dtype} (should be Int32)"
                    )

            # Check cardinality
            try:
                card = self.raw_df[col].n_unique()
                profile["cardinality"][col] = card
                total_rows = self.raw_df.shape[0]

                if card > total_rows * 0.9 and card > 100:
                    issues.append(
                        f"[WARNING] High cardinality column: '{col}' ({card}/{total_rows} = {card / total_rows:.1%})"
                    )
            except Exception:
                pass

            # Check missing values
            try:
                null_count = self.raw_df[col].null_count()
                profile["missing_values"][col] = null_count

                if null_count > 0:
                    null_rate = null_count / total_rows
                    if null_rate > 0.1:
                        issues.append(
                            f"[WARNING] High missing rate: '{col}' ({null_rate:.1%})"
                        )
            except Exception:
                pass

        profile["issues"] = issues

        print("   [REPORT] Data Summary:")
        print(f"   Shape: {profile['shape'][0]:,} rows × {profile['shape'][1]} columns")
        print(
            f"   Columns with issues: {len([i for i in issues if '[ERROR]' in i])} critical, {len([i for i in issues if '[WARNING]' in i])} warnings"
        )

        if issues:
            print("\n   [ERROR] Data Quality Issues Found:")
            for issue in issues:
                print(f"   {issue}")

        return profile

    def clean_data_types(self) -> pl.DataFrame:
        """Clean data types and handle known issues."""
        print("\n   [CLEAN] CLEANING DATA TYPES")
        print("-" * 30)

        if self.raw_df is None:
            print("   [ERROR] No data loaded")
            return None

        df = self.raw_df.clone()
        cleaning_log = []

        # 1. Clean column names (remove trailing spaces)
        print("   Cleaning column names...")
        old_cols = df.columns
        new_cols = [col.strip() for col in old_cols]
        df = df.rename(dict(zip(old_cols, new_cols, strict=False)))
        cleaning_log.append(
            f"[OK] Cleaned {len(new_cols)} column names (removed trailing spaces)"
        )

        # 2. Fix date column
        print("   Converting date column...")
        if "date" in df.columns:
            try:
                # First clean the string values
                df = df.with_columns(pl.col("date").str.strip_chars().alias("date"))
                # Convert to date
                df = df.with_columns(
                    pl.col("date").str.strptime(pl.Date, "%Y-%m-%d").alias("date")
                )
                cleaning_log.append("[OK] Converted 'date' column from String to Date")
            except Exception as e:
                cleaning_log.append(f"[ERROR] Failed to convert date column: {e}")

        # 3. Convert boolean columns to Int32
        print("   Converting boolean columns...")
        bool_columns = ["is_weekend", "is_holiday", "promo_flag", "stock_out_flag"]

        for col in bool_columns:
            if col in df.columns:
                try:
                    # Convert True/False to 1/0
                    df = df.with_columns(
                        pl.when(pl.col(col) == True)
                        .then(1)
                        .when(pl.col(col) == False)
                        .then(0)
                        .otherwise(pl.col(col))
                        .cast(pl.Int32)
                        .alias(col)
                    )
                    cleaning_log.append(f"[OK] Converted '{col}' to Int32 (0/1)")
                except Exception as e:
                    cleaning_log.append(f"[WARNING] Could not convert '{col}': {e}")

        # 4. Convert numeric columns
        print("   Converting numeric columns...")
        numeric_columns = [
            "units_sold",
            "list_price",
            "discount_pct",
            "gross_sales",
            "net_sales",
            "stock_on_hand",
            "stock_out_flag",
            "lead_time_days",
            "purchase_cost",
            "margin_pct",
            "temperature",
            "rain_mm",
            "latitude",
            "longitude",
        ]

        for col in numeric_columns:
            if col in df.columns:
                try:
                    current_dtype = str(df[col].dtype)

                    if current_dtype in ["Utf8", "String"]:
                        # Try to convert string to numeric
                        df = df.with_columns(
                            pl.col(col).str.replace(",", "").cast(pl.Float64).alias(col)
                        )
                        cleaning_log.append(
                            f"[OK] Converted '{col}' from String to Float64"
                        )
                    elif current_dtype in ["Int64", "Int32"]:
                        # Keep as is or convert to Float64 for consistency
                        df = df.with_columns(pl.col(col).cast(pl.Float64).alias(col))
                        cleaning_log.append(
                            f"[OK] Converted '{col}' from {current_dtype} to Float64"
                        )
                    else:
                        cleaning_log.append(f"[INFO] '{col}' already {current_dtype}")

                except Exception as e:
                    cleaning_log.append(
                        f"[WARNING] Could not convert '{col}' to numeric: {e}"
                    )

        # 5. Convert categorical columns
        print("   Converting categorical columns...")
        categorical_columns = [
            "store_id",
            "country",
            "city",
            "channel",
            "sku_id",
            "sku_name",
            "category",
            "subcategory",
            "brand",
            "supplier_id",
        ]

        for col in categorical_columns:
            if col in df.columns:
                try:
                    df = df.with_columns(pl.col(col).cast(pl.Categorical).alias(col))
                    cleaning_log.append(f"[OK] Converted '{col}' to Categorical")
                except Exception as e:
                    cleaning_log.append(
                        f"[WARNING] Could not convert '{col}' to Categorical: {e}"
                    )

        # Handle missing values
        df = self.handle_missing_values(df, cleaning_log)

        # Fix business logic violations
        df = self.fix_business_logic_violations(df)

        # Print cleaning summary
        print("\n   [REPORT] Cleaning Summary:")
        for log in cleaning_log:
            print(f"   {log}")

        self.clean_df = df
        return df

    def handle_missing_values(self, df: pl.DataFrame, cleaning_log) -> pl.DataFrame:
        """Handle missing values according to business logic."""
        print("\n   [IMPUTE] Handling missing values...")

        # 1. Handle stock_on_hand and stock_out_flag missing values
        if "stock_on_hand" in df.columns:
            missing_stock = df.filter(pl.col("stock_on_hand").is_null())
            if len(missing_stock) > 0:
                print(f"   Found {len(missing_stock):,} missing stock_on_hand values")
                # Replace with 0 (no inventory) or forward fill
                df = df.with_columns(
                    pl.col("stock_on_hand").fill_null(0).alias("stock_on_hand")
                )
                cleaning_log.append(
                    f"[OK] Filled {len(missing_stock):,} missing stock_on_hand with 0"
                )

        if "stock_out_flag" in df.columns:
            missing_stock_flag = df.filter(pl.col("stock_out_flag").is_null())
            if len(missing_stock_flag) > 0:
                print(
                    f"   Found {len(missing_stock_flag):,} missing stock_out_flag values"
                )
                # If stock_on_hand is 0, stock_out_flag should be 1, else 0
                df = df.with_columns(
                    pl.when(pl.col("stock_on_hand") == 0)
                    .then(1)
                    .otherwise(0)
                    .alias("stock_out_flag")
                )
                cleaning_log.append(
                    f"[OK] Filled {len(missing_stock_flag):,} missing stock_out_flag with logic"
                )

        # 2. Handle margin_pct missing values
        if all(
            col in df.columns for col in ["margin_pct", "purchase_cost", "list_price"]
        ):
            missing_margin = df.filter(pl.col("margin_pct").is_null())
            if len(missing_margin) > 0:
                print(f"   Found {len(missing_margin):,} missing margin_pct values")
                # Calculate margin_pct = (list_price - purchase_cost) / list_price
                df = df.with_columns(
                    pl.when(pl.col("margin_pct").is_null())
                    .then(
                        (pl.col("list_price") - pl.col("purchase_cost"))
                        / pl.col("list_price")
                    )
                    .otherwise(pl.col("margin_pct"))
                    .alias("margin_pct")
                )
                cleaning_log.append(
                    f"[OK] Calculated {len(missing_margin):,} missing margin_pct from purchase_cost and list_price"
                )

        # 3. Handle weather data missing values (forward fill by store)
        weather_cols = ["temperature", "rain_mm"]
        if "store_id" in df.columns:
            for col in weather_cols:
                if col in df.columns:
                    missing_weather = df.filter(pl.col(col).is_null())
                    if len(missing_weather) > 0:
                        print(f"   Found {len(missing_weather):,} missing {col} values")
                        # Forward fill by store_id
                        df = df.sort(["store_id", "date"])
                        df = df.with_columns(
                            pl.col(col).forward_fill().over("store_id").alias(col)
                        )
                        cleaning_log.append(
                            f"[OK] Forward-filled {len(missing_weather):,} missing {col} by store_id"
                        )

        # 4. Handle units_sold missing values (critical column)
        if "units_sold" in df.columns:
            missing_units = df.filter(pl.col("units_sold").is_null())
            if len(missing_units) > 0:
                missing_rate = len(missing_units) / len(df)
                print(
                    f"   Found {len(missing_units):,} missing units_sold values ({missing_rate:.1%})"
                )

                if missing_rate > 0.05:  # High missing rate
                    # Remove rows with missing target
                    df = df.filter(pl.col("units_sold").is_not_null())
                    cleaning_log.append(
                        f"[OK] Removed {len(missing_units):,} rows with missing units_sold ({missing_rate:.1%})"
                    )
                else:
                    # Fill with 0 for low missing rate
                    df = df.with_columns(
                        pl.col("units_sold").fill_null(0).alias("units_sold")
                    )
                    cleaning_log.append(
                        f"[WARNING] Filled {len(missing_units):,} missing units_sold with 0 (high missing rate)"
                    )

        return df

    def fix_business_logic_violations(self, df: pl.DataFrame) -> pl.DataFrame:
        """Fix business logic violations (stock >= 0, price > 0)."""
        print("\n   [FIX] FIXING BUSINESS LOGIC VIOLATIONS")
        print("-" * 40)

        fixes_applied = []

        # Fix stock values: set negative values to 0
        stock_cols = [col for col in df.columns if "stock" in col.lower()]
        for col in stock_cols:
            try:
                negative_count = (df[col] < 0).sum()
                if negative_count > 0:
                    df = df.with_columns(
                        pl.when(pl.col(col) < 0)
                        .then(0)
                        .otherwise(pl.col(col))
                        .alias(col)
                    )
                    fixes_applied.append(
                        f"[OK] Fixed {negative_count} negative values in '{col}' → set to 0"
                    )
                    print(
                        f"   [OK] Fixed {negative_count} negative stock values in '{col}'"
                    )
            except Exception as e:
                print(f"   [WARNING] Could not fix stock values in '{col}': {e}")

        # Fix price values: set non-positive values to median of positive values
        price_cols = [col for col in df.columns if "price" in col.lower()]
        for col in price_cols:
            try:
                non_positive_count = (df[col] <= 0).sum()
                if non_positive_count > 0:
                    # Calculate median of positive values
                    positive_prices = df.filter(pl.col(col) > 0)[col]
                    if len(positive_prices) > 0:
                        median_price = positive_prices.median()
                        df = df.with_columns(
                            pl.when(pl.col(col) <= 0)
                            .then(median_price)
                            .otherwise(pl.col(col))
                            .alias(col)
                        )
                        fixes_applied.append(
                            f"[OK] Fixed {non_positive_count} non-positive values in '{col}' → set to median {median_price:.2f}"
                        )
                        print(
                            f"   [OK] Fixed {non_positive_count} non-positive price values in '{col}' → median {median_price:.2f}"
                        )
                    else:
                        # Fallback: set to 1.0 if no positive values
                        df = df.with_columns(
                            pl.when(pl.col(col) <= 0)
                            .then(1.0)
                            .otherwise(pl.col(col))
                            .alias(col)
                        )
                        fixes_applied.append(
                            f"[OK] Fixed {non_positive_count} non-positive values in '{col}' → set to 1.0 (fallback)"
                        )
                        print(
                            f"   [OK] Fixed {non_positive_count} non-positive price values in '{col}' → 1.0 (fallback)"
                        )
            except Exception as e:
                print(f"   [WARNING] Could not fix price values in '{col}': {e}")

        if fixes_applied:
            print(f"\n   [OK] Applied {len(fixes_applied)} business logic fixes")
            for fix in fixes_applied:
                print(f"   {fix}")
        else:
            print("   [OK] No business logic violations found")

        return df

    def validate_cleaning(self) -> Dict:
        """Validate cleaning results."""
        print("\n   [VALIDATE] VALIDATING CLEANING RESULTS")
        print("-" * 40)

        if self.clean_df is None:
            print("   [ERROR] No cleaned data to validate")
            return {}

        validation_results = {
            "dtypes_after_cleaning": {},
            "null_counts": {},
            "validation_checks": [],
            "data_distribution": {},
        }

        # Check data types after cleaning
        print("   Checking data types...")
        for col in self.clean_df.columns:
            dtype = str(self.clean_df[col].dtype)
            validation_results["dtypes_after_cleaning"][col] = dtype

            # Specific validations
            if col == "date":
                if dtype == "Date":
                    validation_results["validation_checks"].append(
                        "[OK] Date column is now Date type"
                    )
                else:
                    validation_results["validation_checks"].append(
                        f"[ERROR] Date column still {dtype}"
                    )

            elif col in ["is_weekend", "is_holiday", "promo_flag", "stock_out_flag"]:
                if dtype == "Int32":
                    unique_vals = self.clean_df[col].unique().to_list()
                    if set(unique_vals).issubset({0, 1, None}):
                        validation_results["validation_checks"].append(
                            f"[OK] {col} is Int32 with values {sorted(unique_vals)}"
                        )
                    else:
                        validation_results["validation_checks"].append(
                            f"[ERROR] {col} has unexpected values: {unique_vals}"
                        )
                else:
                    validation_results["validation_checks"].append(
                        f"[ERROR] {col} is still {dtype}"
                    )

        # Check for remaining nulls
        print("   Checking for remaining nulls...")
        for col in self.clean_df.columns:
            null_count = self.clean_df[col].null_count()
            validation_results["null_counts"][col] = null_count

            if null_count > 0:
                null_rate = null_count / len(self.clean_df)
                if null_rate > 0.1:
                    validation_results["validation_checks"].append(
                        f"[WARNING] High null rate in '{col}': {null_rate:.1%}"
                    )
                else:
                    validation_results["validation_checks"].append(
                        f"[INFO] '{col}' has {null_count} nulls ({null_rate:.1%})"
                    )

        # Check target distribution (units_sold)
        if "units_sold" in self.clean_df.columns:
            # Calculate statistics manually for Polars
            target_series = self.clean_df["units_sold"]
            target_stats = {
                "mean": target_series.mean(),
                "std": target_series.std(),
                "min": target_series.min(),
                "max": target_series.max(),
                "count": target_series.len(),
            }
            validation_results["data_distribution"]["target"] = target_stats
            print("\n   [STATS] Target distribution (units_sold):")
            print(
                f"   Count: {target_stats['count']:,}, Mean: {target_stats['mean']:.2f}"
            )
            print(f"   Std: {target_stats['std']:.2f}, Min: {target_stats['min']}")
            print(f"   Max: {target_stats['max']}")

        # Business logic validations
        print("\n   [BIZ] Checking business logic constraints...")

        # Stock validation: stock values should be >= 0
        stock_cols = [col for col in self.clean_df.columns if "stock" in col.lower()]
        stock_issues = 0
        for col in stock_cols:
            try:
                negative_count = (self.clean_df[col] < 0).sum()
                if negative_count > 0:
                    validation_results["validation_checks"].append(
                        f"[ERROR] Stock constraint violation: '{col}' has {negative_count} negative values"
                    )
                    stock_issues += 1
                else:
                    validation_results["validation_checks"].append(
                        f"[OK] Stock constraint OK: '{col}' has no negative values"
                    )
            except Exception as e:
                validation_results["validation_checks"].append(
                    f"[WARNING] Could not validate stock constraint for '{col}': {e}"
                )

        # Price validation: price values should be > 0
        price_cols = [col for col in self.clean_df.columns if "price" in col.lower()]
        price_issues = 0
        for col in price_cols:
            try:
                non_positive_count = (self.clean_df[col] <= 0).sum()
                if non_positive_count > 0:
                    validation_results["validation_checks"].append(
                        f"[ERROR] Price constraint violation: '{col}' has {non_positive_count} non-positive values"
                    )
                    price_issues += 1
                else:
                    validation_results["validation_checks"].append(
                        f"[OK] Price constraint OK: '{col}' has no non-positive values"
                    )
            except Exception as e:
                validation_results["validation_checks"].append(
                    f"[WARNING] Could not validate price constraint for '{col}': {e}"
                )

        # Summary of business logic issues
        if stock_issues == 0 and price_issues == 0:
            validation_results["validation_checks"].append(
                "[OK] All business logic constraints satisfied"
            )
        else:
            validation_results["validation_checks"].append(
                f"[WARNING] Business logic issues: {stock_issues} stock, {price_issues} price violations"
            )

        # Print validation results
        print("\n   [REPORT] Validation Results:")
        for check in validation_results["validation_checks"]:
            print(f"   {check}")

        return validation_results


def test_data_cleaning():
    """Test the data cleaning functionality."""
    print("\n   [TESTING] TESTING DATA CLEANING")
    print("-" * 35)

    # Test with sample data
    cleaner = DataCleaner("data/0_raw/data/fmcg_sales_3years_1M_rows.parquet")

    print("\n   [LOADING] Loading data...")
    raw_df = cleaner.load_data()

    if raw_df is not None:
        print(f"   [OK] Loaded {raw_df.shape[0]:,} rows × {raw_df.shape[1]} columns")

        # Profile data
        profile = cleaner.profile_data()

        # Clean data
        print("\n   [CLEAN] Cleaning data...")
        clean_df = cleaner.clean_data_types()

        if clean_df is not None:
            print(f"   [OK] Data cleaning completed. Shape: {clean_df.shape}")

            # Validate cleaning
            print("\n   [VALIDATE] Validating cleaning results...")
            validation = cleaner.validate_cleaning()

            print(
                f"\n   [STATS] Validation: {len(validation.get('validation_checks', []))} checks performed"
            )

        else:
            print("   [ERROR] Data cleaning failed")
    else:
        print("   [ERROR] Data loading failed")


if __name__ == "__main__":
    test_data_cleaning()
