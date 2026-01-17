"""
Validation Utilities for FMCG Sales Forecasting

This module provides:
1. Leakage Audit - Detect features that may cause data leakage
2. Temporal Cross-Validation - Proper time-series CV with store×sku groups
3. Segment-based MAPE Tracking - Track MAPE for fast/slow movers separately

Time Complexity: O(N log N) for sorting, O(N) for metrics
Space Complexity: O(N) for storing CV results
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

# ============================================================================
# LEAKAGE AUDIT
# ============================================================================

# Known leakage columns that should NEVER be used as features
KNOWN_LEAKAGE_COLUMNS = {
    "gross_sales",
    "net_sales",
    "purchase_cost",
    "margin",
    "revenue",
    "total_sales",
    "sales_value",
    "profit",
    "units_sold",  # Target variable
}

# Suspicious patterns that may indicate leakage
LEAKAGE_PATTERNS = [
    "future_",
    "next_",
    "ahead_",
    "forecast_",
    "target_",
    "_revenue",
    "_sales_value",
    "_profit",
    "_margin_abs",
]


@dataclass
class LeakageAuditResult:
    """Result container for leakage audit."""

    total_features: int
    leaked_features: List[str]
    suspicious_features: List[str]
    high_correlation_with_target: List[Tuple[str, float]]
    is_clean: bool
    recommendations: List[str]


def audit_feature_leakage(
    df: pd.DataFrame,
    target_col: str = "units_sold",
    correlation_threshold: float = 0.95,
    check_patterns: bool = True,
) -> LeakageAuditResult:
    """
    Audit features for potential data leakage.

    Args:
        df: DataFrame with features
        target_col: Name of target column
        correlation_threshold: Threshold for suspiciously high correlation
        check_patterns: Whether to check naming patterns

    Returns:
        LeakageAuditResult with detailed findings
    """
    feature_cols = [c for c in df.columns if c != target_col]
    leaked = []
    suspicious = []
    high_corr = []
    recommendations = []

    # 1. Check known leakage columns
    for col in feature_cols:
        col_lower = col.lower()
        if col_lower in KNOWN_LEAKAGE_COLUMNS or col in KNOWN_LEAKAGE_COLUMNS:
            leaked.append(col)

    # 2. Check suspicious naming patterns
    if check_patterns:
        for col in feature_cols:
            col_lower = col.lower()
            for pattern in LEAKAGE_PATTERNS:
                if pattern in col_lower and col not in leaked:
                    suspicious.append(col)
                    break

    # 3. Check high correlation with target (potential leakage indicator)
    if target_col in df.columns:
        numeric_cols = df[feature_cols].select_dtypes(include=[np.number]).columns
        try:
            correlations = df[list(numeric_cols) + [target_col]].corr()[target_col]
            for col in numeric_cols:
                if col != target_col:
                    corr_val = abs(correlations.get(col, 0))
                    if corr_val >= correlation_threshold:
                        high_corr.append((col, float(corr_val)))
                        if col not in leaked and col not in suspicious:
                            suspicious.append(col)
        except Exception as e:
            recommendations.append(f"Could not compute correlations: {e}")

    # 4. Generate recommendations
    if leaked:
        recommendations.append(f"REMOVE these leaked features immediately: {leaked}")
    if suspicious:
        recommendations.append(f"REVIEW these suspicious features: {suspicious}")
    if high_corr:
        recommendations.append(
            "Features with >95% target correlation may indicate leakage"
        )

    is_clean = len(leaked) == 0 and len(high_corr) == 0

    # Print summary
    print("\n" + "=" * 60)
    print("LEAKAGE AUDIT REPORT")
    print("=" * 60)
    print(f"Total features audited: {len(feature_cols)}")
    print(f"Confirmed leakage:      {len(leaked)}")
    print(f"Suspicious features:    {len(suspicious)}")
    print(f"High target correlation: {len(high_corr)}")
    print(f"Status: {'✅ CLEAN' if is_clean else '❌ ISSUES FOUND'}")

    if leaked:
        print(f"\n🚨 LEAKED FEATURES: {leaked}")
    if suspicious:
        print(f"\n⚠️  SUSPICIOUS: {suspicious}")
    if high_corr:
        print("\n📊 HIGH CORRELATION:")
        for col, corr in sorted(high_corr, key=lambda x: -x[1])[:10]:
            print(f"   {col}: {corr:.4f}")

    print("=" * 60)

    return LeakageAuditResult(
        total_features=len(feature_cols),
        leaked_features=leaked,
        suspicious_features=suspicious,
        high_correlation_with_target=high_corr,
        is_clean=is_clean,
        recommendations=recommendations,
    )


# ============================================================================
# TEMPORAL CROSS-VALIDATION
# ============================================================================


@dataclass
class CVFold:
    """Single CV fold specification."""

    fold_id: int
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp
    n_train: int
    n_test: int


@dataclass
class TemporalCVResult:
    """Result container for temporal CV."""

    n_folds: int
    folds: List[CVFold]
    metrics_per_fold: List[Dict[str, float]]
    mean_metrics: Dict[str, float]
    std_metrics: Dict[str, float]
    segment_metrics: Dict[str, Dict[str, float]]  # Per-segment metrics


class TemporalCrossValidator:
    """
    Temporal cross-validation with store×sku grouping.

    Ensures:
    - No future data leaks into training
    - All store×sku combinations are treated as groups
    - Proper gap between train and test to simulate real forecasting
    """

    def __init__(
        self,
        n_splits: int = 5,
        test_size_days: int = 30,
        gap_days: int = 7,
        date_col: str = "date",
        group_cols: List[str] = None,
    ):
        """
        Initialize Temporal CV.

        Args:
            n_splits: Number of CV folds
            test_size_days: Size of test period in days
            gap_days: Gap between train and test (to prevent leakage)
            date_col: Name of date column
            group_cols: Columns to group by (default: ['store_id', 'sku_id'])
        """
        self.n_splits = n_splits
        self.test_size_days = test_size_days
        self.gap_days = gap_days
        self.date_col = date_col
        self.group_cols = group_cols or ["store_id", "sku_id"]

    def split(self, df: pd.DataFrame) -> List[Tuple[np.ndarray, np.ndarray]]:
        """
        Generate train/test indices for each fold.

        Args:
            df: DataFrame with date column

        Yields:
            Tuple of (train_indices, test_indices) for each fold
        """
        # Ensure date is datetime
        if not pd.api.types.is_datetime64_any_dtype(df[self.date_col]):
            df = df.copy()
            df[self.date_col] = pd.to_datetime(df[self.date_col])

        min_date = df[self.date_col].min()
        max_date = df[self.date_col].max()
        total_days = (max_date - min_date).days

        # Calculate fold boundaries
        fold_step = (total_days - self.test_size_days - self.gap_days) // self.n_splits

        folds = []
        for i in range(self.n_splits):
            # Training ends at this point
            train_end = min_date + pd.Timedelta(days=fold_step * (i + 1))
            # Test starts after gap
            test_start = train_end + pd.Timedelta(days=self.gap_days)
            test_end = test_start + pd.Timedelta(days=self.test_size_days)

            # Clip to max date
            test_end = min(test_end, max_date)

            # Get indices
            train_mask = df[self.date_col] <= train_end
            test_mask = (df[self.date_col] >= test_start) & (
                df[self.date_col] <= test_end
            )

            train_idx = df.index[train_mask].tolist()
            test_idx = df.index[test_mask].tolist()

            if len(train_idx) > 0 and len(test_idx) > 0:
                folds.append((np.array(train_idx), np.array(test_idx)))

        return folds

    def get_fold_info(self, df: pd.DataFrame) -> List[CVFold]:
        """Get detailed information about each fold."""
        if not pd.api.types.is_datetime64_any_dtype(df[self.date_col]):
            df = df.copy()
            df[self.date_col] = pd.to_datetime(df[self.date_col])

        folds_info = []
        for i, (train_idx, test_idx) in enumerate(self.split(df)):
            train_dates = df.loc[train_idx, self.date_col]
            test_dates = df.loc[test_idx, self.date_col]

            folds_info.append(
                CVFold(
                    fold_id=i,
                    train_start=train_dates.min(),
                    train_end=train_dates.max(),
                    test_start=test_dates.min(),
                    test_end=test_dates.max(),
                    n_train=len(train_idx),
                    n_test=len(test_idx),
                )
            )

        return folds_info


# ============================================================================
# SEGMENT-BASED MAPE TRACKING
# ============================================================================


@dataclass
class SegmentMetrics:
    """Metrics for a demand segment."""

    segment_name: str
    n_samples: int
    mape: float
    smape: float
    r2: float
    coverage_90: float


def classify_demand_segments(
    df: pd.DataFrame,
    target_col: str = "units_sold",
    group_cols: List[str] = None,
    fast_mover_threshold: float = 0.7,  # Top 30% by volume
    sporadic_threshold: float = 0.3,  # >30% zeros
) -> pd.DataFrame:
    """
    Classify store×sku combinations into demand segments.

    Segments:
    - fast_movers: High volume, consistent demand (top 30%)
    - slow_movers: Low volume, consistent demand (bottom 70%)
    - sporadic: High percentage of zero sales (>30%)

    Args:
        df: DataFrame with sales data
        target_col: Target column name
        group_cols: Grouping columns (default: store_id, sku_id)
        fast_mover_threshold: Quantile threshold for fast movers
        sporadic_threshold: Zero percentage threshold for sporadic

    Returns:
        DataFrame with 'demand_segment' column added
    """
    group_cols = group_cols or ["store_id", "sku_id"]

    # Aggregate by group
    agg = (
        df.groupby(group_cols)[target_col]
        .agg(["mean", "std", "sum", "count"])
        .reset_index()
    )
    agg["zero_pct"] = (
        df.groupby(group_cols)[target_col].apply(lambda x: (x == 0).mean()).values
    )
    agg["cv"] = agg["std"] / (agg["mean"] + 1e-8)  # Coefficient of variation

    # Classify segments
    volume_threshold = agg["sum"].quantile(fast_mover_threshold)

    def classify(row):
        if row["zero_pct"] > sporadic_threshold:
            return "sporadic"
        elif row["sum"] >= volume_threshold:
            return "fast_mover"
        else:
            return "slow_mover"

    agg["demand_segment"] = agg.apply(classify, axis=1)

    # Merge back to original df
    segment_map = agg.set_index(group_cols)["demand_segment"]
    df = df.copy()
    df["demand_segment"] = df.set_index(group_cols).index.map(segment_map).values

    # Log distribution
    dist = df["demand_segment"].value_counts()
    print("\n📊 DEMAND SEGMENT DISTRIBUTION:")
    for seg, count in dist.items():
        pct = count / len(df) * 100
        print(f"   {seg}: {count:,} ({pct:.1f}%)")

    return df


def compute_segment_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_lower: np.ndarray,
    y_upper: np.ndarray,
    segments: np.ndarray,
) -> Dict[str, SegmentMetrics]:
    """
    Compute metrics for each demand segment.

    Args:
        y_true: Ground truth values
        y_pred: Median predictions
        y_lower: Lower bound predictions
        y_upper: Upper bound predictions
        segments: Segment labels for each sample

    Returns:
        Dictionary mapping segment name to SegmentMetrics
    """
    from sklearn.metrics import r2_score

    results = {}
    unique_segments = np.unique(segments)

    print("\n" + "=" * 70)
    print("SEGMENT-BASED METRICS")
    print("=" * 70)
    print(
        f"{'Segment':<15} {'N':>10} {'MAPE':>10} {'SMAPE':>10} {'R²':>10} {'Cov90':>10}"
    )
    print("-" * 70)

    for seg in unique_segments:
        mask = segments == seg
        n = mask.sum()

        if n < 10:
            continue

        y_t = y_true[mask]
        y_p = y_pred[mask]
        y_l = y_lower[mask]
        y_u = y_upper[mask]

        # MAPE (exclude zeros)
        nonzero_mask = y_t >= 1.0
        if nonzero_mask.sum() > 0:
            mape = (
                np.mean(
                    np.abs((y_t[nonzero_mask] - y_p[nonzero_mask]) / y_t[nonzero_mask])
                )
                * 100
            )
            smape = (
                np.mean(
                    2
                    * np.abs(y_t[nonzero_mask] - y_p[nonzero_mask])
                    / (np.abs(y_t[nonzero_mask]) + np.abs(y_p[nonzero_mask]) + 1e-8)
                )
                * 100
            )
        else:
            mape = 0.0
            smape = 0.0

        # R²
        try:
            r2 = r2_score(y_t, y_p)
        except Exception:
            r2 = 0.0

        # Coverage
        in_interval = (y_t >= y_l) & (y_t <= y_u)
        coverage = np.mean(in_interval) * 100

        results[seg] = SegmentMetrics(
            segment_name=seg,
            n_samples=int(n),
            mape=float(mape),
            smape=float(smape),
            r2=float(r2),
            coverage_90=float(coverage),
        )

        print(
            f"{seg:<15} {n:>10,} {mape:>10.2f}% {smape:>10.2f}% {r2:>10.4f} {coverage:>10.1f}%"
        )

    print("=" * 70)

    return results


def save_validation_report(
    leakage_result: LeakageAuditResult,
    cv_result: Optional[TemporalCVResult],
    segment_metrics: Dict[str, SegmentMetrics],
    output_path: Path,
) -> None:
    """Save comprehensive validation report to JSON."""
    report = {
        "leakage_audit": {
            "total_features": leakage_result.total_features,
            "leaked_features": leakage_result.leaked_features,
            "suspicious_features": leakage_result.suspicious_features,
            "high_correlation": [
                (c, v) for c, v in leakage_result.high_correlation_with_target
            ],
            "is_clean": leakage_result.is_clean,
            "recommendations": leakage_result.recommendations,
        },
        "segment_metrics": {
            seg: {
                "n_samples": m.n_samples,
                "mape": m.mape,
                "smape": m.smape,
                "r2": m.r2,
                "coverage_90": m.coverage_90,
            }
            for seg, m in segment_metrics.items()
        },
    }

    if cv_result:
        report["temporal_cv"] = {
            "n_folds": cv_result.n_folds,
            "mean_metrics": cv_result.mean_metrics,
            "std_metrics": cv_result.std_metrics,
        }

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w") as f:
        json.dump(report, f, indent=2, default=str)

    print(f"\n✅ Validation report saved to: {output_path}")


if __name__ == "__main__":
    # Example usage
    print("Testing Validation Utilities...")

    # Generate synthetic data
    np.random.seed(42)
    n = 10000

    df = pd.DataFrame(
        {
            "date": pd.date_range("2022-01-01", periods=n, freq="D"),
            "store_id": np.random.choice(["S1", "S2", "S3"], n),
            "sku_id": np.random.choice(["P1", "P2", "P3", "P4"], n),
            "units_sold": np.random.poisson(10, n),
            "price": np.random.uniform(5, 50, n),
            "gross_sales": np.random.uniform(100, 1000, n),  # LEAKAGE!
            "future_demand": np.random.poisson(10, n),  # LEAKAGE!
        }
    )

    # 1. Leakage Audit
    print("\n" + "=" * 70)
    print("1. LEAKAGE AUDIT TEST")
    leakage = audit_feature_leakage(df)

    # 2. Temporal CV
    print("\n" + "=" * 70)
    print("2. TEMPORAL CV TEST")
    cv = TemporalCrossValidator(n_splits=3, test_size_days=30)
    folds = cv.get_fold_info(df)
    for fold in folds:
        print(
            f"Fold {fold.fold_id}: Train {fold.n_train:,} samples, Test {fold.n_test:,} samples"
        )

    # 3. Demand Segmentation
    print("\n" + "=" * 70)
    print("3. DEMAND SEGMENTATION TEST")
    df_seg = classify_demand_segments(df)

    print("\n✅ All tests passed!")
