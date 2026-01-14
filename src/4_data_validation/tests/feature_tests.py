"""
Feature Tests - Tests for feature completeness, temporal, and promotional features.
"""

import os
import sys

import numpy as np
import pandas as pd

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


@register_test_category("📦 FEATURE COMPLETENESS TESTS")
class FeatureTests(BaseTestCategory):
    """Feature completeness and quality tests."""

    @property
    def category_name(self) -> str:
        return "Feature Tests"

    def run_tests(self) -> None:
        """Run all feature tests."""
        self._test_feature_calculations()
        self._test_temporal_features()
        self._test_temporal_features_complete()
        self._test_promotional_features()
        self._test_core_features()
        self._test_feature_quantity()
        self._test_feature_coverage()

    def _test_feature_calculations(self):
        """Test feature calculations are correct."""
        try:
            features_ok = True
            issues = []

            # Check for NaN or infinite values
            numerical_cols = self.df.select_dtypes(include=[np.number]).columns
            for col in numerical_cols:
                if col != "units_sold":
                    nan_count = self.df[col].isnull().sum()
                    inf_count = np.isinf(self.df[col]).sum()
                    if nan_count > 0:
                        features_ok = False
                        issues.append(f"{col}: {nan_count} NaN values")
                    if inf_count > 0:
                        features_ok = False
                        issues.append(f"{col}: {inf_count} infinite values")

            # Check categorical encoding
            categorical_cols = self.df.select_dtypes(
                include=["category", "object"]
            ).columns
            id_cols = ["sku_id", "store_id"]
            categorical_cols = [col for col in categorical_cols if col not in id_cols]

            if len(categorical_cols) > 0:
                for col in categorical_cols:
                    unique_vals = self.df[col].nunique()
                    if unique_vals > 50:
                        features_ok = False
                        issues.append(
                            f"{col}: {unique_vals} unique values (high cardinality)"
                        )

            status = (
                "All features calculated correctly"
                if features_ok
                else f"Issues found: {', '.join(issues[:3])}"
            )
            self._record_test_result(
                "feature_calculations",
                features_ok,
                status,
                "No NaN/inf values, reasonable categories",
            )

        except Exception as e:
            self._record_test_failure("feature_calculations", str(e))

    def _test_temporal_features(self):
        """Test temporal features are valid."""
        try:
            temporal_ok = True
            issues = []

            if "date" not in self.df.columns:
                temporal_ok = False
                issues.append("No date column found")
            else:
                date_col = pd.to_datetime(self.df["date"])
                max_date = date_col.max()
                min_date = date_col.min()
                date_span_days = (max_date - min_date).days

                # Check for future dates
                future_dates = (
                    date_col > pd.Timestamp.now() + pd.Timedelta(days=30)
                ).sum()
                if future_dates > 0:
                    temporal_ok = False
                    issues.append(f"{future_dates} future dates found")

                # Check date span
                if date_span_days < 180:
                    temporal_ok = False
                    issues.append(f"Date span too short: {date_span_days} days")
                elif date_span_days > 1825:
                    temporal_ok = False
                    issues.append(f"Date span too long: {date_span_days} days")

            # Check temporal feature patterns
            temporal_patterns = [
                "lag",
                "rolling",
                "ewm",
                "expanding",
                "diff",
                "pct_change",
                "seasonal",
                "trend",
                "cycle",
                "temporal",
                "time_based",
            ]
            temporal_features = [
                col
                for col in self.df.columns
                if any(pattern in col.lower() for pattern in temporal_patterns)
            ]

            if len(temporal_features) < 10:
                temporal_ok = False
                issues.append(
                    f"Only {len(temporal_features)} temporal features found (expected >10)"
                )

            status = (
                "Temporal features valid"
                if temporal_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "temporal_features",
                temporal_ok,
                status,
                "Valid dates, temporal features present",
            )

        except Exception as e:
            self._record_test_failure("temporal_features", str(e))

    def _test_temporal_features_complete(self):
        """Test temporal features are complete."""
        try:
            temporal_ok = True
            issues = []

            # Core temporal patterns (required)
            core_patterns = {
                "lag": ["lag_7", "lag_14", "lag_28", "lag_1", "lag_3", "_lag"],
                "rolling_mean": ["_7d", "_14d", "_28d", "rolling", "moving_avg"],
            }

            # Optional patterns (nice to have)
            optional_patterns = {
                "rolling_std": ["_7d", "_14d", "std", "volatility"],
                "expanding": ["expanding", "cumulative", "cumsum"],
                "ewm": ["ewm", "exponential", "ema"],
                "diff": ["diff_1", "diff_7", "diff", "change"],
                "pct_change": ["pct_change", "pct", "growth_rate"],
                "seasonal": [
                    "season",
                    "month",
                    "quarter",
                    "weekday",
                    "dayofweek",
                    "is_weekend",
                    "week",
                ],
            }

            found_core = {pattern: [] for pattern in core_patterns}
            found_optional = {pattern: [] for pattern in optional_patterns}

            for col in self.df.columns:
                col_lower = col.lower()
                for pattern, examples in core_patterns.items():
                    if any(example in col_lower for example in examples):
                        found_core[pattern].append(col)
                for pattern, examples in optional_patterns.items():
                    if any(example in col_lower for example in examples):
                        found_optional[pattern].append(col)

            # Core patterns are required
            missing_core = [p for p, found in found_core.items() if len(found) == 0]
            if missing_core:
                temporal_ok = False
                issues.append(f"Missing core temporal patterns: {missing_core}")

            # Optional patterns - just informational
            missing_optional = [
                p for p, found in found_optional.items() if len(found) == 0
            ]

            # Count total temporal features
            temporal_features = [
                col
                for col in self.df.columns
                if any(
                    x in col.lower()
                    for x in [
                        "lag",
                        "rolling",
                        "ewm",
                        "expanding",
                        "diff",
                        "pct_change",
                        "_7d",
                        "_14d",
                        "_28d",
                    ]
                )
            ]

            if len(temporal_features) < 5:
                temporal_ok = False
                issues.append(f"Only {len(temporal_features)} temporal features found")

            status = (
                "Temporal features complete"
                if temporal_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "temporal_features_complete",
                temporal_ok,
                status,
                "Complete temporal feature set",
            )

        except Exception as e:
            self._record_test_failure("temporal_features_complete", str(e))

    def _test_promotional_features(self):
        """Test promotional features exist."""
        try:
            promo_ok = True
            issues = []

            # Expanded patterns to include price-related promotional features
            promo_patterns = [
                "promo",
                "discount",
                "promotion",
                "offer",
                "deal",
                "price",
            ]
            promo_features = [
                col
                for col in self.df.columns
                if any(pattern in col.lower() for pattern in promo_patterns)
            ]

            # Require at least 3 promotional features (realistic threshold for most datasets)
            if len(promo_features) < 3:
                promo_ok = False
                issues.append(f"Only {len(promo_features)} promotional features found")

            # Check key promotional patterns (require 2 of these)
            key_promo_patterns = [
                "promo_flag",
                "discount",
                "price",
                "promo_frequency",
                "days_since_promo",
                "promo_lift",
            ]
            found_key = [
                p
                for p in key_promo_patterns
                if any(p in col.lower() for col in promo_features)
            ]

            if len(found_key) < 2:
                promo_ok = False
                issues.append("Missing key promotional features")

            # Check if promotional features are not all constant
            if promo_features:
                constant_cols = [
                    col for col in promo_features if self.df[col].nunique() <= 1
                ]
                if len(constant_cols) > len(promo_features) * 0.5:
                    promo_ok = False
                    issues.append("Too many constant promotional features")

            status = (
                "Promotional features adequate"
                if promo_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "promotional_features",
                promo_ok,
                status,
                "Comprehensive promotional feature set",
            )

        except Exception as e:
            self._record_test_failure("promotional_features", str(e))

    def _test_core_features(self):
        """Test core features are present."""
        try:
            core_ok = True
            issues = []

            essential_features = {
                "store": ["store_id"],
                "product": ["sku_id"],
                "temporal": ["date"],
                "pricing": ["price", "cost", "margin"],
                "inventory": ["stock", "inventory"],
                "sales": ["units_sold", "sales", "revenue"],
                "category": ["category", "brand", "segment"],
            }

            missing_categories = []
            for category, patterns in essential_features.items():
                found = any(
                    any(pattern in col.lower() for pattern in patterns)
                    for col in self.df.columns
                )
                if not found:
                    missing_categories.append(category)
                    core_ok = False

            if missing_categories:
                issues.append(f"Missing core feature categories: {missing_categories}")

            total_features = len(self.df.columns)
            if total_features < 30:
                core_ok = False
                issues.append(f"Only {total_features} total features (expected >30)")

            status = (
                "Core features present" if core_ok else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "core_features", core_ok, status, "Essential features available"
            )

        except Exception as e:
            self._record_test_failure("core_features", str(e))

    def _test_feature_quantity(self):
        """Test feature count is reasonable."""
        try:
            quantity_ok = True
            issues = []

            total_features = len(self.df.columns)
            feature_cols = [
                col
                for col in self.df.columns
                if col not in ["date", "store_id", "sku_id", "units_sold"]
            ]

            if total_features < 20:
                quantity_ok = False
                issues.append(f"Too few total features: {total_features}")
            elif total_features > 200:
                quantity_ok = False
                issues.append(f"Too many total features: {total_features}")

            numeric_count = len(self.df.select_dtypes(include=[np.number]).columns)
            if numeric_count < 10:
                quantity_ok = False
                issues.append(f"Too few numeric features: {numeric_count}")

            status = (
                "Feature quantity appropriate"
                if quantity_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "feature_quantity",
                quantity_ok,
                status,
                f"{len(feature_cols)} engineered features",
            )

        except Exception as e:
            self._record_test_failure("feature_quantity", str(e))

    def _test_feature_coverage(self):
        """Test feature coverage is good."""
        try:
            coverage_ok = True
            issues = []

            feature_categories = {
                "temporal": ["lag", "rolling", "ewm", "expanding", "diff"],
                "promotional": ["promo", "discount", "promotion"],
                "pricing": ["price", "cost", "margin", "profit"],
                "inventory": ["stock", "inventory", "supply"],
                "store": ["store", "location", "region"],
                "product": ["sku", "product", "category", "brand"],
                "seasonal": ["season", "month", "quarter", "weekend", "holiday"],
            }

            found_categories = 0
            missing_categories = []

            for category, patterns in feature_categories.items():
                category_found = any(
                    any(pattern in col.lower() for pattern in patterns)
                    for col in self.df.columns
                )
                if category_found:
                    found_categories += 1
                else:
                    missing_categories.append(category)

            if found_categories < 4:
                coverage_ok = False
                issues.append(f"Only {found_categories} feature categories covered")

            if missing_categories:
                issues.append(f"Missing categories: {missing_categories}")

            status = (
                "Good feature coverage"
                if coverage_ok
                else f"Issues: {', '.join(issues)}"
            )
            self._record_test_result(
                "feature_coverage",
                coverage_ok,
                status,
                f"{found_categories}/7 categories covered",
            )

        except Exception as e:
            self._record_test_failure("feature_coverage", str(e))
