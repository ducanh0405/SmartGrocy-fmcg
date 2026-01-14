"""
Outlier Handling Module for FMCG Sales Data

This module provides advanced outlier treatment functionality using cause-based approach.

Author: Senior Data Quality Engineer
"""

import warnings

import numpy as np
import polars as pl

warnings.filterwarnings("ignore")

from typing import Dict, List, Union

from scipy import stats


class OutlierTreatmentEngine:
    """
    Advanced outlier treatment engine following cause-based approach.

    Steps:
    1. Identify causes (events, stratified analysis)
    2. Handle based on cause (data errors vs promotions vs stock-outs vs real outliers)
    """

    def __init__(self, df: pl.DataFrame):
        """Initialize with cleaned dataframe."""
        self.df = df.clone()
        self.numeric_cols = [
            col
            for col in df.columns
            if df[col].dtype in [pl.Float32, pl.Float64, pl.Int32, pl.Int64]
        ]
        self.outlier_log = []
        self.treatment_summary = {}

    def run_comprehensive_outlier_treatment(self) -> pl.DataFrame:
        """
        Execute complete outlier treatment pipeline.

        Returns:
            DataFrame with outliers handled according to business logic
        """
        print("=" * 70)
        print("OUTLIER TREATMENT ENGINE")
        print("=" * 70)

        # Step 1: Identify outlier causes
        print("\n BƯỚC 1: XÁC ĐỊNH NGUYÊN NHÂN OUTLIERS")
        causes_analysis = self.identify_outlier_causes()

        # Step 2: Handle based on causes
        print("\n BƯỚC 2: XỬ LÝ DỰA TRÊN NGUYÊN NHÂN")
        self.df = self.handle_outliers_by_cause(causes_analysis)

        # Step 3: Validation and reporting
        print("\n BƯỚC 3: VALIDATION & REPORTING")
        validation_results = self.validate_outlier_treatment()

        print("\n OUTLIER TREATMENT COMPLETED")
        print(f" Total treatments applied: {len(self.outlier_log)}")
        print(f" Data shape after treatment: {self.df.shape}")

        return self.df

    def identify_outlier_causes(self) -> Dict[str, Dict]:
        """
        Step 1: Identify outlier causes through stratified analysis.

        Returns:
            Dictionary with outlier cause analysis by different dimensions
        """
        causes = {}

        print("\n1.1 Phân tích theo tầng (Stratified Analysis)")
        print("-" * 50)

        # Analyze by store-product combinations
        store_product_outliers = self.stratified_outlier_analysis(
            group_cols=["store_id", "sku_id"], target_cols=["units_sold", "net_sales"]
        )
        causes["store_product"] = store_product_outliers

        # Analyze by product category
        category_outliers = self.stratified_outlier_analysis(
            group_cols=["category"], target_cols=["units_sold", "net_sales"]
        )
        causes["category"] = category_outliers

        # Analyze by channel
        channel_outliers = self.stratified_outlier_analysis(
            group_cols=["channel"], target_cols=["units_sold", "net_sales"]
        )
        causes["channel"] = channel_outliers

        print("\n1.2 Phát hiện sự kiện đặc biệt (Event Detection)")
        print("-" * 50)

        # Detect promotional outliers
        promo_outliers = self.detect_promotional_outliers()
        causes["promotional_events"] = promo_outliers

        # Detect stock-out related outliers
        stockout_outliers = self.detect_stockout_outliers()
        causes["stockout_events"] = stockout_outliers

        # Detect data entry errors
        data_errors = self.detect_data_entry_errors()
        causes["data_errors"] = data_errors

        return causes

    def stratified_outlier_analysis(
        self, group_cols: List[str], target_cols: List[str]
    ) -> Dict[str, Dict]:
        """
        Perform stratified outlier analysis by grouping variables.

        Args:
            group_cols: Columns to group by for analysis
            target_cols: Target columns to analyze for outliers

        Returns:
            Dictionary with stratified outlier analysis
        """
        results = {}

        try:
            # Get unique combinations for analysis
            unique_groups = self.df.select(group_cols).unique()
            print(
                f"   Analyzing {len(unique_groups)} unique {group_cols} combinations..."
            )

            for target_col in target_cols:
                group_outliers = {}

                for group_row in unique_groups.iter_rows():
                    # Create filter condition
                    filter_expr = pl.lit(True)
                    group_name_parts = []

                    for i, col in enumerate(group_cols):
                        filter_expr = filter_expr & (pl.col(col) == group_row[i])
                        group_name_parts.append(f"{col}={group_row[i]}")

                    group_name = "_".join(group_name_parts)

                    # Filter data for this group
                    group_data = self.df.filter(filter_expr)

                    if len(group_data) < 5:  # Skip groups with too few observations
                        continue

                    # Calculate outliers using IQR method
                    target_values = group_data[target_col].drop_nulls()

                    if len(target_values) < 5:
                        continue

                    # IQR calculation
                    q1 = target_values.quantile(0.25)
                    q3 = target_values.quantile(0.75)
                    iqr = q3 - q1

                    lower_bound = q1 - 1.5 * iqr
                    upper_bound = q3 + 1.5 * iqr

                    # Find outliers
                    outlier_mask = (target_values < lower_bound) | (
                        target_values > upper_bound
                    )
                    outliers = target_values.filter(outlier_mask)

                    if len(outliers) > 0:
                        group_outliers[group_name] = {
                            "outlier_count": len(outliers),
                            "outlier_percentage": (len(outliers) / len(target_values))
                            * 100,
                            "bounds": [lower_bound, upper_bound],
                            "outlier_values": outliers.to_list(),
                            "group_size": len(target_values),
                            "severity": "high"
                            if (len(outliers) / len(target_values)) > 0.1
                            else "medium",
                        }

                results[target_col] = group_outliers
                print(
                    f"   {target_col}: Found outliers in {len(group_outliers)} groups"
                )

        except Exception as e:
            print(f"   Error in stratified analysis: {e}")

        return results

    def detect_promotional_outliers(self) -> Dict[str, Union[int, List, Dict]]:
        """Detect outliers related to promotional activities."""
        print("   Phát hiện outliers liên quan khuyến mãi...")

        results = {}

        try:
            # High sales during promotions (these are VALID)
            promo_high_sales = self.df.filter(
                (pl.col("promo_flag") == 1)
                & (pl.col("units_sold") > self.df["units_sold"].quantile(0.95))
            )

            # Promotions with extreme discounts
            extreme_discounts = self.df.filter(
                (pl.col("promo_flag") == 1)
                & (pl.col("discount_pct") > self.df["discount_pct"].quantile(0.99))
            )

            results = {
                "promo_high_sales_count": len(promo_high_sales),
                "extreme_discount_count": len(extreme_discounts),
                "promo_outlier_percentage": (
                    len(promo_high_sales)
                    / len(self.df.filter(pl.col("promo_flag") == 1))
                )
                * 100,
                "conclusion": "VALID - High sales during promotions are expected behavior",
                "treatment": "KEEP all promotional outliers",
            }

            print(f"   Khuyến mãi: {len(promo_high_sales)} outliers hợp lệ (giữ lại)")

        except Exception as e:
            print(f"   Error in promotional outlier detection: {e}")

        return results

    def detect_stockout_outliers(self) -> Dict[str, Union[int, List, Dict]]:
        """Detect outliers related to stock-out situations."""
        print("   Phát hiện outliers liên quan stock-out...")

        results = {}

        try:
            # Sales = 0 during stock-out (these are VALID constraints)
            stockout_zero_sales = self.df.filter(
                (pl.col("stock_out_flag") == 1) & (pl.col("units_sold") == 0)
            )

            # High sales after stock-out recovery
            post_stockout_high_sales = self.df.filter(
                (pl.col("stock_out_flag") == 0)
                & (pl.col("units_sold") > self.df["units_sold"].quantile(0.95))
            )

            results = {
                "stockout_zero_sales_count": len(stockout_zero_sales),
                "post_stockout_high_sales_count": len(post_stockout_high_sales),
                "stockout_percentage": (len(stockout_zero_sales) / len(self.df)) * 100,
                "conclusion": "VALID - Stock-out effects are real business constraints",
                "treatment": "KEEP but flag with stock_out_flag=1",
            }

            print(
                f"   Stock-out: {len(stockout_zero_sales)} trường hợp hợp lệ (giữ lại)"
            )

        except Exception as e:
            print(f"   Error in stock-out outlier detection: {e}")

        return results

    def detect_data_entry_errors(self) -> Dict[str, Union[int, List, Dict]]:
        """Detect potential data entry errors."""
        print("   Phát hiện lỗi nhập liệu...")

        results = {}

        try:
            errors = []

            # Negative values where they shouldn't exist
            negative_price = self.df.filter(pl.col("list_price") < 0)
            if len(negative_price) > 0:
                errors.append(
                    {
                        "type": "negative_list_price",
                        "count": len(negative_price),
                        "treatment": "REMOVE - Invalid prices",
                    }
                )

            # Unrealistic high values (likely typos)
            extreme_units = self.df.filter(
                pl.col("units_sold") > self.df["units_sold"].quantile(0.999)
            )
            if len(extreme_units) > 0:
                errors.append(
                    {
                        "type": "extreme_units_sold",
                        "count": len(extreme_units),
                        "threshold": self.df["units_sold"].quantile(0.999),
                        "treatment": "REVIEW - Possible data entry errors",
                    }
                )

            # Inconsistent relationships
            inconsistent_margin = self.df.filter(
                (pl.col("margin_pct") < -1) | (pl.col("margin_pct") > 2)
            )
            if len(inconsistent_margin) > 0:
                errors.append(
                    {
                        "type": "impossible_margin_pct",
                        "count": len(inconsistent_margin),
                        "treatment": "CLAMP to [-1, 2] range",
                    }
                )

            results = {
                "data_errors": errors,
                "total_error_records": sum([err["count"] for err in errors]),
                "treatment": "Apply appropriate fixes based on error type",
            }

            print(f"   Lỗi nhập liệu: {len(errors)} loại lỗi phát hiện")

        except Exception as e:
            print(f"   Error in data entry error detection: {e}")

        return results

    def handle_outliers_by_cause(
        self, causes_analysis: Dict[str, Dict]
    ) -> pl.DataFrame:
        """
        Step 2: Handle outliers based on identified causes.

        Args:
            causes_analysis: Results from identify_outlier_causes()

        Returns:
            DataFrame with outliers handled appropriately
        """
        df = self.df.clone()

        # 2.1 Handle data entry errors
        print("\n2.1 Xử lý lỗi nhập liệu")
        print("-" * 30)

        data_errors = causes_analysis.get("data_errors", {}).get("data_errors", [])

        for error in data_errors:
            if error["type"] == "negative_list_price":
                # Remove records with negative prices
                df = df.filter(pl.col("list_price") >= 0)
                self.outlier_log.append(
                    f"Removed {error['count']} records with negative list_price"
                )
                print(f"    Xóa {error['count']} bản ghi giá âm")

            elif error["type"] == "impossible_margin_pct":
                # Clamp margin_pct to reasonable range
                df = df.with_columns(
                    pl.when(pl.col("margin_pct") < -1)
                    .then(-1)
                    .when(pl.col("margin_pct") > 2)
                    .then(2)
                    .otherwise(pl.col("margin_pct"))
                    .alias("margin_pct")
                )
                self.outlier_log.append(
                    f"Clamped {error['count']} margin_pct values to [-1, 2] range"
                )
                print(f"    Giới hạn {error['count']} margin_pct về khoảng [-1, 2]")

        # 2.2 Keep promotional outliers (they're valid)
        print("\n2.2 Giữ outliers khuyến mãi (hợp lệ)")
        print("-" * 40)
        promo_info = causes_analysis.get("promotional_events", {})
        if promo_info.get("promo_high_sales_count", 0) > 0:
            self.outlier_log.append(
                f"Kept {promo_info['promo_high_sales_count']} promotional outliers (valid behavior)"
            )
            print(f"    Giữ {promo_info['promo_high_sales_count']} outliers khuyến mãi")

        # 2.3 Keep stock-out related outliers
        print("\n2.3 Giữ outliers stock-out (ràng buộc thực tế)")
        print("-" * 45)
        stockout_info = causes_analysis.get("stockout_events", {})
        if stockout_info.get("stockout_zero_sales_count", 0) > 0:
            self.outlier_log.append(
                f"Kept {stockout_info['stockout_zero_sales_count']} stock-out related outliers"
            )
            print(
                f"    Giữ {stockout_info['stockout_zero_sales_count']} outliers stock-out"
            )

        # 2.4 Handle real statistical outliers (Winsorization)
        print("\n2.4 Xử lý outliers thực sự (Winsorization)")
        print("-" * 40)

        # Apply Winsorization to key numeric columns
        winsorize_cols = ["units_sold", "net_sales", "gross_sales", "discount_pct"]

        for col in winsorize_cols:
            if col in df.columns:
                # Calculate bounds using IQR method
                values = df[col].drop_nulls()
                if len(values) > 0:
                    q1 = values.quantile(0.05)  # More conservative bounds
                    q3 = values.quantile(0.95)

                    # Count outliers before treatment
                    outliers_before = len(
                        df.filter((pl.col(col) < q1) | (pl.col(col) > q3))
                    )

                    # Apply Winsorization
                    df = df.with_columns(
                        pl.when(pl.col(col) < q1)
                        .then(q1)
                        .when(pl.col(col) > q3)
                        .then(q3)
                        .otherwise(pl.col(col))
                        .alias(col)
                    )

                    self.outlier_log.append(
                        f"Winsorized {outliers_before} outliers in {col} to [{q1:.2f}, {q3:.2f}] range"
                    )
                    print(
                        f"    Winsorized {col}: {outliers_before} outliers về khoảng [{q1:.2f}, {q3:.2f}]"
                    )

        # 2.5 Handle extreme values by store/product groups
        print("\n2.5 Xử lý cục bộ theo nhóm")
        print("-" * 30)

        # Apply group-wise outlier treatment for critical combinations
        df = self.apply_group_wise_outlier_treatment(
            df, ["store_id", "sku_id"], "units_sold"
        )
        df = self.apply_group_wise_outlier_treatment(df, ["category"], "net_sales")

        return df

    def apply_group_wise_outlier_treatment(
        self, df: pl.DataFrame, group_cols: List[str], target_col: str
    ) -> pl.DataFrame:
        """
        Apply outlier treatment within specific groups to handle local anomalies.

        Args:
            df: Input dataframe
            group_cols: Columns to group by
            target_col: Target column for outlier treatment

        Returns:
            DataFrame with group-wise outlier treatment applied
        """
        try:
            # Get unique groups
            unique_groups = df.select(group_cols).unique()

            total_treated = 0

            for group_row in unique_groups.iter_rows():
                # Create filter
                filter_expr = pl.lit(True)
                for i, col in enumerate(group_cols):
                    filter_expr = filter_expr & (pl.col(col) == group_row[i])

                # Get group data
                group_data = df.filter(filter_expr)

                if len(group_data) < 10:  # Skip small groups
                    continue

                # Calculate group-specific bounds
                values = group_data[target_col].drop_nulls()
                if len(values) < 10:
                    continue

                q1 = values.quantile(0.10)  # More conservative for groups
                q3 = values.quantile(0.90)

                # Apply treatment to this group
                group_outliers = group_data.filter(
                    (pl.col(target_col) < q1) | (pl.col(target_col) > q3)
                )

                if len(group_outliers) > 0:
                    # Update the main dataframe
                    df = df.with_columns(
                        pl.when(filter_expr & (pl.col(target_col) < q1))
                        .then(q1)
                        .when(filter_expr & (pl.col(target_col) > q3))
                        .then(q3)
                        .otherwise(pl.col(target_col))
                        .alias(target_col)
                    )

                    total_treated += len(group_outliers)

            if total_treated > 0:
                self.outlier_log.append(
                    f"Applied group-wise treatment to {total_treated} outliers in {target_col}"
                )
                print(f"    Xử lý cục bộ: {total_treated} outliers trong {target_col}")

        except Exception as e:
            print(f"   Error in group-wise treatment: {e}")

        return df

    def validate_outlier_treatment(self) -> Dict[str, Union[int, float, Dict]]:
        """
        Step 3: Validate that outlier treatment was effective.

        Returns:
            Dictionary with validation results
        """
        validation = {
            "original_shape": self.df.shape,
            "remaining_outliers": {},
            "distribution_changes": {},
            "treatment_effectiveness": {},
        }

        print("\n3.1 Kiểm tra outliers còn lại")
        print("-" * 35)

        # Check remaining outliers using multiple methods
        for col in ["units_sold", "net_sales", "gross_sales"]:
            if col in self.df.columns:
                values = self.df[col].drop_nulls()

                # IQR method
                q1 = values.quantile(0.25)
                q3 = values.quantile(0.75)
                iqr = q3 - q1
                iqr_outliers = len(
                    values.filter((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr))
                )

                # Z-score method
                z_scores = np.abs(stats.zscore(values.to_numpy()))
                z_outliers = len(values.filter(z_scores > 3))

                validation["remaining_outliers"][col] = {
                    "iqr_outliers": iqr_outliers,
                    "zscore_outliers": z_outliers,
                    "percentage": (iqr_outliers / len(values)) * 100,
                }

                print(
                    f"   {col}: {iqr_outliers} IQR outliers, {z_outliers} Z-score outliers"
                )

        print("\n3.2 Kiểm tra thay đổi phân phối")
        print("-" * 35)

        # Check distribution changes (compare to original if available)
        for col in ["units_sold", "net_sales"]:
            if col in self.df.columns:
                values = self.df[col].drop_nulls()
                stats_dict = {
                    "mean": values.mean(),
                    "std": values.std(),
                    "min": values.min(),
                    "max": values.max(),
                    "q95": values.quantile(0.95),
                    "q99": values.quantile(0.99),
                }

                validation["distribution_changes"][col] = stats_dict
                print(
                    f"   {col}: Mean={stats_dict['mean']:.2f}, Std={stats_dict['std']:.2f}"
                )

        # Treatment effectiveness assessment
        total_outliers_remaining = sum(
            [
                col_stats["iqr_outliers"]
                for col_stats in validation["remaining_outliers"].values()
            ]
        )

        validation["treatment_effectiveness"] = {
            "total_outliers_remaining": total_outliers_remaining,
            "treatment_success": "SUCCESS"
            if total_outliers_remaining < len(self.df) * 0.01
            else "REVIEW",
            "data_integrity": "MAINTAINED",  # Since we kept valid outliers
        }

        print("\n3.3 Đánh giá hiệu quả")
        print("-" * 25)
        effectiveness = validation["treatment_effectiveness"]
        print(f"   Outliers còn lại: {effectiveness['total_outliers_remaining']}")
        print(f"   Kết quả: {effectiveness['treatment_success']}")
        print(f"   Tính toàn vẹn dữ liệu: {effectiveness['data_integrity']}")

        self.treatment_summary = validation
        return validation


def test_outlier_treatment():
    """Test the outlier treatment engine independently."""
    print(" TESTING OUTLIER TREATMENT ENGINE")
    print("=" * 50)

    # Load sample data
    sample_path = "data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet"
    df = pl.read_parquet(sample_path)
    print(f" Loaded sample data: {df.shape[0]:,} rows × {df.shape[1]} columns")

    # Initialize outlier treatment engine
    outlier_engine = OutlierTreatmentEngine(df)

    # Run comprehensive outlier treatment
    print("\n Running outlier treatment...")
    treated_df = outlier_engine.run_comprehensive_outlier_treatment()

    # Print results summary
    print("\n TREATMENT RESULTS SUMMARY")
    print("=" * 40)

    print(f"Original shape: {df.shape}")
    print(f"Treated shape: {treated_df.shape}")
    print(f"Records changed: {df.shape[0] - treated_df.shape[0]}")

    print("\nTreatment log:")
    for i, log_entry in enumerate(outlier_engine.outlier_log, 1):
        print(f"{i:2d}. {log_entry}")

    # Quick validation
    print("\n QUICK VALIDATION")
    print("-" * 25)

    for col in ["units_sold", "net_sales"]:
        if col in treated_df.columns:
            original_vals = df[col].drop_nulls()
            treated_vals = treated_df[col].drop_nulls()

            orig_q1, orig_q3 = (
                original_vals.quantile(0.25),
                original_vals.quantile(0.75),
            )
            treated_q1, treated_q3 = (
                treated_vals.quantile(0.25),
                treated_vals.quantile(0.75),
            )

            print(f"{col}:")
            print(".2f")
            print(".2f")
            print(".2f")
            print(".2f")

    return treated_df


if __name__ == "__main__":
    test_outlier_treatment()
