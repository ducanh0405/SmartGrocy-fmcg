"""
Data Quality Tests - Tests for data completeness, types, and target distribution.
"""


import os
import sys

# Support running from different contexts
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

try:
    from base import BaseTestCategory
    from registry import register_test_category
except ImportError:
    from ..base import BaseTestCategory
    from ..registry import register_test_category


@register_test_category("📊 DATA QUALITY TESTS")
class DataQualityTests(BaseTestCategory):
    """Data quality validation tests."""

    @property
    def category_name(self) -> str:
        return "Data Quality Tests"

    def run_tests(self) -> None:
        """Run all data quality tests."""
        self._test_completeness()
        self._test_data_types()
        self._test_column_names()
        self._test_target_distribution()
        self._test_target_outliers()

    def _test_completeness(self):
        """Test data completeness."""
        missing_total = self.df.isnull().sum().sum()
        missing_pct = missing_total / (self.df.shape[0] * self.df.shape[1]) * 100
        success = missing_pct < 5
        self._record_test_result(
            "data_completeness",
            success,
            f"{missing_pct:.2f}% missing",
            "< 5% missing values",
        )

    def _test_data_types(self):
        """Test data types are correct."""
        try:
            dtypes_ok = True
            issues = []

            # Check object columns that should be numeric
            suspicious_cols = []
            for col in self.df.select_dtypes(include=["object"]).columns:
                sample_values = self.df[col].dropna().head(10)
                numeric_like = 0
                for val in sample_values:
                    try:
                        float(val)
                        numeric_like += 1
                    except (ValueError, TypeError):
                        pass
                if numeric_like > len(sample_values) * 0.8:
                    suspicious_cols.append(col)

            if suspicious_cols:
                dtypes_ok = False
                issues.append(f"Object columns that appear numeric: {suspicious_cols}")

            # Check for mixed types
            mixed_type_cols = []
            for col in self.df.columns:
                unique_types = self.df[col].dropna().apply(type).unique()
                if len(unique_types) > 1:
                    mixed_type_cols.append(col)

            if mixed_type_cols:
                dtypes_ok = False
                issues.append(f"Columns with mixed types: {mixed_type_cols}")

            # Check categorical cardinality
            cat_cols = self.df.select_dtypes(include=["category"]).columns
            cat_cols = [col for col in cat_cols if col not in ["sku_id", "store_id"]]

            high_cardinality = []
            for col in cat_cols:
                unique_count = self.df[col].nunique()
                if unique_count > 20:
                    high_cardinality.append(f"{col}({unique_count})")

            if high_cardinality:
                dtypes_ok = False
                issues.append(f"High cardinality categoricals: {high_cardinality}")

            status = (
                "Data types appropriate"
                if dtypes_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "data_types", dtypes_ok, status, "Appropriate dtypes, no mixed types"
            )

        except Exception as e:
            self._record_test_failure("data_types", str(e))

    def _test_column_names(self):
        """Test column names are clean."""
        try:
            names_ok = True
            issues = []

            # Check for problematic characters
            problematic_chars = [
                " ",
                "-",
                ".",
                ",",
                ";",
                ":",
                "|",
                "/",
                "\\",
                "*",
                "?",
                '"',
                "'",
                "<",
                ">",
                "|",
            ]
            bad_name_cols = []

            for col in self.df.columns:
                for char in problematic_chars:
                    if char in col:
                        bad_name_cols.append(col)
                        break

            if bad_name_cols:
                names_ok = False
                issues.append(f"Columns with problematic characters: {bad_name_cols}")

            # Check for duplicates
            if len(self.df.columns) != len(set(self.df.columns)):
                duplicates = set(
                    [
                        col
                        for col in self.df.columns
                        if list(self.df.columns).count(col) > 1
                    ]
                )
                names_ok = False
                issues.append(f"Duplicate column names: {list(duplicates)}")

            # Check column name length
            long_names = [col for col in self.df.columns if len(col) > 50]
            short_names = [col for col in self.df.columns if len(col) < 2]

            if long_names:
                names_ok = False
                issues.append(f"Column names too long: {long_names}")

            if short_names and len(short_names) > 3:
                names_ok = False
                issues.append(f"Column names too short: {short_names}")

            # Check for non-ASCII
            non_ascii_cols = [
                col for col in self.df.columns if not all(ord(c) < 128 for c in col)
            ]
            if non_ascii_cols:
                names_ok = False
                issues.append(f"Columns with non-ASCII characters: {non_ascii_cols}")

            status = (
                "Column names clean" if names_ok else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "column_names", names_ok, status, "No special chars, unique names"
            )

        except Exception as e:
            self._record_test_failure("column_names", str(e))

    def _test_target_distribution(self):
        """Test target variable distribution."""
        target = self.df["units_sold"]
        target_mean = target.mean()
        target_min = target.min()
        zeros_pct = (target == 0).mean() * 100

        success = 50 <= target_mean <= 150 and target_min >= 0 and zeros_pct < 5

        self._record_test_result(
            "target_distribution",
            success,
            f"Mean={target_mean:.1f}, Min={target_min}, Zeros={zeros_pct:.1f}%",
            "Reasonable distribution",
        )

    def _test_target_outliers(self):
        """Test target has reasonable outliers."""
        try:
            outliers_ok = True
            issues = []

            target = self.df["units_sold"]

            # Check for negative values
            negative_count = (target < 0).sum()
            if negative_count > 0:
                outliers_ok = False
                issues.append(f"{negative_count} negative sales values")

            # Check for extreme outliers using IQR
            Q1 = target.quantile(0.25)
            Q3 = target.quantile(0.75)
            IQR = Q3 - Q1

            lower_bound = Q1 - 3 * IQR
            upper_bound = Q3 + 3 * IQR

            extreme_outliers = ((target < lower_bound) | (target > upper_bound)).sum()
            extreme_pct = extreme_outliers / len(target) * 100

            if extreme_pct > 5:
                outliers_ok = False
                issues.append(f"{extreme_pct:.1f}% extreme outliers")

            # Check for zeros
            zero_count = (target == 0).sum()
            zero_pct = zero_count / len(target) * 100

            if zero_pct > 20:
                outliers_ok = False
                issues.append(f"{zero_pct:.1f}% zeros")

            # Check unique values
            unique_values = target.nunique()
            if unique_values < 10:
                outliers_ok = False
                issues.append(f"Target has only {unique_values} unique values")

            status = (
                "Target outliers reasonable"
                if outliers_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "target_outliers",
                outliers_ok,
                status,
                "No negative values, reasonable outliers",
            )

        except Exception as e:
            self._record_test_failure("target_outliers", str(e))
