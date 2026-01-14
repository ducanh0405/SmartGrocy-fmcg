"""Feature dataset quality evaluation (pre-model).

This script evaluates a feature dataset stored in Parquet and produces a
JSON + Markdown report with checks that matter before model training:
- schema and dtypes
- missing / infinite values
- duplicate keys on (date, store_id, sku_id) when present
- target distribution & range checks
- scaled feature sanity (mean/std)
- multicollinearity scan (numeric-only)
- leakage heuristics via column-name patterns
- baseline model trainability + MAPE on a temporal split

The goal is to provide a quick "go / no-go" decision before training.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Final, Iterable, Optional

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field
from sklearn.metrics import mean_absolute_percentage_error
from sklearn.preprocessing import LabelEncoder


class FeatureDatasetEvalConfig(BaseModel):
    """Configuration for feature dataset evaluation."""

    input_path: str = Field(
        default="data/3_features/final_selected_features_cleaned.parquet",
        description="Path to Parquet file to evaluate.",
    )
    output_json_path: str = Field(
        default="reports/feature_dataset_quality_final_selected_features_cleaned.json",
        description="Path to write JSON report.",
    )
    output_md_path: str = Field(
        default="reports/feature_dataset_quality_final_selected_features_cleaned.md",
        description="Path to write Markdown report.",
    )
    target_col: str = Field(default="units_sold", description="Target column name.")
    key_cols: list[str] = Field(
        default_factory=lambda: ["date", "store_id", "sku_id"],
        description="Primary key columns used to check duplicates when present.",
    )
    max_target: int = Field(
        default=500, description="Upper bound sanity check for target."
    )
    min_target: int = Field(
        default=0, description="Lower bound sanity check for target."
    )
    temporal_validation_fraction: float = Field(
        default=0.2,
        ge=0.05,
        le=0.5,
        description="Fraction of latest dates used for validation in baseline model.",
    )
    baseline_model_n_estimators: int = Field(
        default=300,
        ge=50,
        le=2000,
        description="Trees for baseline model when xgboost is available.",
    )
    baseline_model_max_depth: int = Field(
        default=8,
        ge=2,
        le=20,
        description="Max depth for baseline model trees.",
    )
    random_seed: int = Field(default=42, description="Random seed for reproducibility.")
    mape_epsilon: float = Field(
        default=1.0,
        ge=0.0,
        description="Epsilon used in safe MAPE to avoid division by zero when y_true == 0.",
    )


@dataclass(frozen=True)
class _DuplicateCheckResult:
    total_rows: int
    duplicate_rows: int
    duplicate_ratio: float


def _safe_mkdir(path: str) -> None:
    """Create parent directories for a path if needed."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def _json_default(obj: Any) -> Any:
    """JSON serializer for non-serializable objects."""
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.ndarray,)):
        return obj.tolist()
    if isinstance(obj, (pd.Timestamp, datetime)):
        return obj.isoformat()
    return str(obj)


def _memory_mb(df: pd.DataFrame) -> float:
    """Estimate memory usage in MB.

    Time Complexity: O(C) for column metadata.
    Space Complexity: O(1).
    """
    return float(df.memory_usage(deep=True).sum() / (1024**2))


def _duplicate_check(
    df: pd.DataFrame, key_cols: list[str]
) -> Optional[_DuplicateCheckResult]:
    """Check duplicate rows on a key if all key columns exist.

    Time Complexity: O(N) average-case hash-based duplicate detection.
    Space Complexity: O(N) for hashing keys.
    """
    if not set(key_cols).issubset(df.columns):
        return None
    dup_mask = df.duplicated(subset=key_cols, keep=False)
    dup_rows = int(dup_mask.sum())
    total = int(len(df))
    ratio = float(dup_rows / total) if total > 0 else 0.0
    return _DuplicateCheckResult(
        total_rows=total, duplicate_rows=dup_rows, duplicate_ratio=ratio
    )


def _find_infinite_counts(df: pd.DataFrame) -> dict[str, int]:
    """Count +/-inf occurrences for numeric columns.

    Time Complexity: O(N * C_num).
    Space Complexity: O(C_num).
    """
    num_df = df.select_dtypes(include=[np.number])
    if num_df.empty:
        return {}
    is_inf = np.isinf(num_df.to_numpy(dtype=np.float64, copy=False))
    counts = is_inf.sum(axis=0)
    return {col: int(cnt) for col, cnt in zip(num_df.columns, counts, strict=False) if int(cnt) > 0}


def _null_pct(df: pd.DataFrame) -> dict[str, float]:
    """Compute null percentage per column.

    Time Complexity: O(N * C).
    Space Complexity: O(C).
    """
    pct = df.isna().mean() * 100.0
    return {c: float(pct[c]) for c in df.columns}


def _constant_columns(df: pd.DataFrame) -> list[str]:
    """Find constant columns (nunique <= 1, including all-null).

    Time Complexity: O(N * C).
    Space Complexity: O(C).
    """
    constants: list[str] = []
    for col in df.columns:
        nun = df[col].nunique(dropna=True)
        if nun <= 1:
            constants.append(col)
    return constants


def _scaled_feature_sanity(df: pd.DataFrame) -> dict[str, Any]:
    """Compute mean/std ranges for *_scaled columns."""
    scaled_cols = [c for c in df.columns if c.endswith("_scaled")]
    if not scaled_cols:
        return {"scaled_cols_count": 0}
    means = df[scaled_cols].mean(numeric_only=True)
    stds = df[scaled_cols].std(numeric_only=True)
    return {
        "scaled_cols_count": len(scaled_cols),
        "mean_min": float(means.min()),
        "mean_max": float(means.max()),
        "std_min": float(stds.min()),
        "std_max": float(stds.max()),
    }


def _leakage_name_heuristics(
    columns: Iterable[str], target_col: str
) -> dict[str, list[str]]:
    """Flag suspicious columns by naming heuristics.

    This is NOT a proof of leakage, only a triage mechanism.
    """
    target_token = target_col.lower()
    cols = list(columns)

    # Any column exactly equal to target but not the target itself is impossible; this is for completeness.
    suspicious_exact_target = [
        c for c in cols if c.lower() == target_token and c != target_col
    ]

    # Columns that mention the target but do not look like lag/rolling/ewm/expanding/diff/pct_change.
    allow_tokens: Final[tuple[str, ...]] = (
        "lag",
        "rolling",
        "ewm",
        "ewma",
        "expanding",
        "diff",
        "pct",
        "change",
        "momentum",
        "trend",
    )
    suspicious_target_derived: list[str] = []
    for c in cols:
        cl = c.lower()
        if target_token in cl and c != target_col:
            if not any(t in cl for t in allow_tokens):
                suspicious_target_derived.append(c)

    return {
        "suspicious_exact_target": suspicious_exact_target,
        "suspicious_target_derived": sorted(set(suspicious_target_derived)),
    }


def _top_correlations(
    df: pd.DataFrame, target_col: str, top_k: int = 12
) -> list[dict[str, Any]]:
    """Compute top absolute Pearson correlations with target (numeric-only).

    Time Complexity: O(N * C_num).
    Space Complexity: O(C_num).
    """
    if target_col not in df.columns:
        return []
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if target_col not in num_cols:
        return []
    feature_cols = [c for c in num_cols if c != target_col]
    if not feature_cols:
        return []
    corr = df[feature_cols].corrwith(df[target_col]).abs().sort_values(ascending=False)
    top = corr.head(top_k)
    return [{"feature": idx, "abs_corr": float(val)} for idx, val in top.items()]


def _multicollinearity(
    df: pd.DataFrame, target_col: str, threshold: float = 0.95
) -> dict[str, Any]:
    """Scan for highly correlated feature pairs (numeric-only).

    Time Complexity: O(N * C_num^2) due to correlation matrix.
    Space Complexity: O(C_num^2).
    """
    num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cols = [c for c in num_cols if c != target_col]
    if len(cols) < 2:
        return {"pairs_over_threshold": 0, "threshold": threshold, "top_pairs": []}

    corr = df[cols].corr().abs()
    # Upper triangle only
    upper = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool))
    pairs = upper.stack().sort_values(ascending=False)
    high = pairs[pairs >= threshold]

    top_pairs = []
    for (c1, c2), v in high.head(20).items():
        top_pairs.append({"feature_1": c1, "feature_2": c2, "abs_corr": float(v)})

    return {
        "threshold": threshold,
        "pairs_over_threshold": int(len(high)),
        "top_pairs": top_pairs,
    }


def _encode_categoricals(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, LabelEncoder]]:
    """Encode object/category columns using LabelEncoder (train-time approach used in model trainer).

    Time Complexity: O(N * C_cat).
    Space Complexity: O(N) for encoded arrays.
    """
    encoders: dict[str, LabelEncoder] = {}
    df_out = df.copy()

    cat_cols = df_out.select_dtypes(include=["object", "category"]).columns.tolist()
    for col in cat_cols:
        encoder = LabelEncoder()
        series = df_out[col].astype(str).fillna("MISSING")
        df_out[col] = encoder.fit_transform(series).astype(np.int32)
        encoders[col] = encoder

    return df_out, encoders


def _encode_datetimes(df: pd.DataFrame) -> pd.DataFrame:
    """Encode datetime columns into int64 nanoseconds since epoch.

    Notes:
        - XGBoost/sklearn estimators generally do not accept datetime64 columns.
        - This encoding is only for a baseline trainability check, not a final
          feature engineering recommendation.

    Time Complexity: O(N * C_dt).
    Space Complexity: O(N * C_dt) for converted columns.
    """
    dt_cols = df.select_dtypes(
        include=["datetime64[ns]", "datetime64[ns, UTC]"]
    ).columns.tolist()
    if not dt_cols:
        return df

    out = df.copy()
    for col in dt_cols:
        # Convert to int64 nanoseconds; coerce errors to NaT then fill with 0.
        s = pd.to_datetime(out[col], errors="coerce")
        out[col] = s.astype("int64").fillna(0).astype(np.int64)
    return out


def _safe_mape(y_true: np.ndarray, y_pred: np.ndarray, epsilon: float) -> float:
    """Compute a safe MAPE with epsilon in denominator.

    This avoids exploding errors when y_true contains zeros.

    Time Complexity: O(N).
    Space Complexity: O(1) additional.
    """
    denom = np.maximum(np.abs(y_true), float(epsilon))
    return float(np.mean(np.abs(y_true - y_pred) / denom))


def _smape(y_true: np.ndarray, y_pred: np.ndarray, epsilon: float) -> float:
    """Compute symmetric MAPE (SMAPE).

    Time Complexity: O(N).
    Space Complexity: O(1) additional.
    """
    denom = np.maximum(np.abs(y_true) + np.abs(y_pred), float(epsilon))
    return float(np.mean(2.0 * np.abs(y_true - y_pred) / denom))


def _baseline_model_mape(
    df: pd.DataFrame,
    target_col: str,
    validation_fraction: float,
    n_estimators: int,
    max_depth: int,
    seed: int,
    mape_epsilon: float,
) -> dict[str, Any]:
    """Train a quick baseline model on temporal split and compute MAPE.

    Time Complexity: O(N log N) for sort + O(T) for model training (depends on estimator).
    Space Complexity: O(N).
    """
    if target_col not in df.columns:
        return {"status": "skip", "reason": f"Missing target column: {target_col}"}
    if "date" not in df.columns:
        return {"status": "skip", "reason": "Missing date column for temporal split"}

    df_sorted = df.sort_values("date").reset_index(drop=True)
    n = len(df_sorted)
    if n < 200:
        return {"status": "skip", "reason": f"Not enough rows for baseline model: {n}"}

    split_idx = int((1.0 - validation_fraction) * n)
    if split_idx <= 0 or split_idx >= n:
        return {
            "status": "skip",
            "reason": f"Invalid split index: {split_idx} for n={n}",
        }

    train_df = df_sorted.iloc[:split_idx].copy()
    val_df = df_sorted.iloc[split_idx:].copy()

    X_train = train_df.drop(columns=[target_col])  # noqa: N806
    y_train = train_df[target_col].astype(float)
    X_val = val_df.drop(columns=[target_col])  # noqa: N806
    y_val = val_df[target_col].astype(float)

    X_train = _encode_datetimes(X_train)  # noqa: N806
    X_val = _encode_datetimes(X_val)  # noqa: N806

    X_train_enc, encoders = _encode_categoricals(X_train)  # noqa: N806
    X_val_enc = X_val.copy()  # noqa: N806
    for col, enc in encoders.items():
        series = X_val_enc[col].astype(str).fillna("MISSING")
        # handle unseen labels
        known = set(enc.classes_)
        mapped = series.where(series.isin(known), "MISSING")
        if "MISSING" not in known:
            enc.classes_ = np.append(enc.classes_, "MISSING")
        X_val_enc[col] = enc.transform(mapped).astype(np.int32)

    # Prefer XGBoost if available; fallback to RandomForest.
    try:
        import xgboost as xgb  # type: ignore

        model = xgb.XGBRegressor(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_lambda=1.0,
            random_state=seed,
            tree_method="hist",
            n_jobs=4,
        )
    except Exception:
        from sklearn.ensemble import RandomForestRegressor

        model = RandomForestRegressor(
            n_estimators=min(400, n_estimators),
            max_depth=max_depth,
            random_state=seed,
            n_jobs=4,
        )

    model.fit(X_train_enc, y_train)
    preds = model.predict(X_val_enc)
    preds = np.clip(
        preds,
        0.0,
        float(np.nanmax(y_train) if np.isfinite(np.nanmax(y_train)) else 500.0),
    )

    y_val_np = y_val.to_numpy(dtype=np.float64, copy=False)
    preds_np = np.asarray(preds, dtype=np.float64)

    # Reference MAPE (may explode when y_true has zeros)
    try:
        mape_sklearn = float(mean_absolute_percentage_error(y_val_np, preds_np))
    except Exception:
        mape_sklearn = float("nan")

    # Safe metrics
    mape_safe = _safe_mape(y_val_np, preds_np, epsilon=mape_epsilon)
    smape = _smape(y_val_np, preds_np, epsilon=mape_epsilon)

    nonzero_mask = y_val_np > 0
    mape_nonzero = (
        _safe_mape(y_val_np[nonzero_mask], preds_np[nonzero_mask], epsilon=mape_epsilon)
        if bool(nonzero_mask.any())
        else float("nan")
    )

    return {
        "status": "ok",
        "rows_train": int(len(train_df)),
        "rows_val": int(len(val_df)),
        "mape_sklearn": mape_sklearn,
        "mape_safe_eps": float(mape_safe),
        "mape_nonzero_eps": float(mape_nonzero),
        "smape_eps": float(smape),
        "mape_epsilon": float(mape_epsilon),
    }


def evaluate(cfg: FeatureDatasetEvalConfig) -> dict[str, Any]:
    """Run evaluation and return a JSON-serializable report."""
    input_path = Path(cfg.input_path)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    df = pd.read_parquet(input_path)

    report: dict[str, Any] = {
        "input_path": str(input_path),
        "generated_at": datetime.now().isoformat(),
        "shape": {"rows": int(df.shape[0]), "cols": int(df.shape[1])},
        "memory_mb": _memory_mb(df),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "dtype_counts": df.dtypes.astype(str).value_counts().to_dict(),
        "object_cols": df.select_dtypes(
            include=["object", "category"]
        ).columns.tolist(),
        "null_pct": _null_pct(df),
        "infinite_counts": _find_infinite_counts(df),
        "constant_columns": _constant_columns(df),
        "duplicate_key_check": None,
        "date_range": None,
        "target_checks": None,
        "scaled_feature_sanity": _scaled_feature_sanity(df),
        "top_abs_correlations_with_target": _top_correlations(
            df, cfg.target_col, top_k=12
        ),
        "multicollinearity": _multicollinearity(df, cfg.target_col, threshold=0.95),
        "leakage_name_heuristics": _leakage_name_heuristics(df.columns, cfg.target_col),
        "baseline_model": None,
    }

    dup = _duplicate_check(df, cfg.key_cols)
    if dup is not None:
        report["duplicate_key_check"] = {
            "key_cols": cfg.key_cols,
            "total_rows": dup.total_rows,
            "duplicate_rows": dup.duplicate_rows,
            "duplicate_ratio": dup.duplicate_ratio,
        }

    if "date" in df.columns:
        d = pd.to_datetime(df["date"])
        report["date_range"] = {"min": d.min(), "max": d.max()}

    if cfg.target_col in df.columns:
        y = df[cfg.target_col].astype(float)
        report["target_checks"] = {
            "min": float(np.nanmin(y)),
            "max": float(np.nanmax(y)),
            "mean": float(np.nanmean(y)),
            "median": float(np.nanmedian(y)),
            "p95": float(np.nanpercentile(y, 95)),
            "p99": float(np.nanpercentile(y, 99)),
            "zero_pct": float((y == 0).mean() * 100.0),
            "neg_count": int((y < 0).sum()),
            "out_of_range_count": int(
                ((y < cfg.min_target) | (y > cfg.max_target)).sum()
            ),
            "range_expected": {
                "min_target": cfg.min_target,
                "max_target": cfg.max_target,
            },
        }

    report["baseline_model"] = _baseline_model_mape(
        df=df,
        target_col=cfg.target_col,
        validation_fraction=cfg.temporal_validation_fraction,
        n_estimators=cfg.baseline_model_n_estimators,
        max_depth=cfg.baseline_model_max_depth,
        seed=cfg.random_seed,
        mape_epsilon=cfg.mape_epsilon,
    )

    return report


def _md_summary(report: dict[str, Any]) -> str:
    """Build a concise Markdown summary for humans."""
    shape = report.get("shape", {})
    dup = report.get("duplicate_key_check")
    target = report.get("target_checks")
    scaled = report.get("scaled_feature_sanity", {})
    inf_counts = report.get("infinite_counts", {})
    constants = report.get("constant_columns", [])
    leakage = report.get("leakage_name_heuristics", {})
    baseline = report.get("baseline_model", {})
    date_range = report.get("date_range")

    lines: list[str] = []
    lines.append("## Feature dataset quality report (pre-model)")
    lines.append("")
    lines.append(f"- File: `{report.get('input_path')}`")
    lines.append(f"- Generated at: `{report.get('generated_at')}`")
    lines.append(f"- Shape: **{shape.get('rows')} rows × {shape.get('cols')} cols**")
    lines.append(f"- Memory: **{report.get('memory_mb', 0.0):.2f} MB**")
    if date_range:
        lines.append(
            f"- Date range: **{date_range.get('min')} → {date_range.get('max')}**"
        )
    lines.append("")

    lines.append("### Data integrity")
    if dup:
        lines.append(
            f"- Duplicate keys ({dup.get('key_cols')}): **{dup.get('duplicate_rows')}** "
            f"({dup.get('duplicate_ratio') * 100:.3f}%)"
        )
    else:
        lines.append("- Duplicate keys: key columns not present, skipped")

    max_null = (
        max(report.get("null_pct", {}).values()) if report.get("null_pct") else 0.0
    )
    lines.append(f"- Max null% across columns: **{max_null:.3f}%**")
    lines.append(
        f"- Infinite values: **{sum(inf_counts.values())}** total cells across {len(inf_counts)} columns"
    )
    lines.append(
        f"- Constant columns: **{len(constants)}** ({', '.join(constants[:10])}{'...' if len(constants) > 10 else ''})"
    )
    lines.append("")

    lines.append("### Target sanity")
    if target:
        lines.append(
            f"- `units_sold` range: **{target.get('min')} → {target.get('max')}** "
            f"(out-of-range: {target.get('out_of_range_count')}, negatives: {target.get('neg_count')})"
        )
        lines.append(f"- `units_sold` zero%: **{target.get('zero_pct'):.3f}%**")
        lines.append(
            f"- `units_sold` p95/p99: **{target.get('p95'):.1f} / {target.get('p99'):.1f}**"
        )
    else:
        lines.append("- Target column missing; cannot validate target")
    lines.append("")

    lines.append("### Scaling sanity")
    if scaled.get("scaled_cols_count", 0) > 0:
        lines.append(
            f"- Scaled cols: **{scaled['scaled_cols_count']}**; mean range **[{scaled['mean_min']:.3f}, {scaled['mean_max']:.3f}]**, "
            f"std range **[{scaled['std_min']:.3f}, {scaled['std_max']:.3f}]**"
        )
    else:
        lines.append("- No *_scaled columns detected")
    lines.append("")

    lines.append("### Leakage heuristics (name-based)")
    suspicious = leakage.get("suspicious_target_derived", [])
    lines.append(
        f"- Suspicious target-derived columns (heuristic): **{len(suspicious)}**"
    )
    if suspicious:
        lines.append(
            f"  - Examples: {', '.join(suspicious[:12])}{'...' if len(suspicious) > 12 else ''}"
        )
    lines.append("")

    lines.append("### Baseline trainability (temporal split)")
    if baseline and baseline.get("status") == "ok":
        lines.append(
            f"- Safe MAPE (eps={baseline.get('mape_epsilon')}): **{baseline.get('mape_safe_eps'):.4f}** "
            f"(train rows: {baseline.get('rows_train')}, val rows: {baseline.get('rows_val')})"
        )
        lines.append(
            f"- SMAPE (eps={baseline.get('mape_epsilon')}): **{baseline.get('smape_eps'):.4f}**"
        )
        lines.append(
            f"- Sklearn MAPE (may explode with zeros): **{baseline.get('mape_sklearn'):.4f}**"
        )
    else:
        lines.append(f"- Baseline model skipped: {baseline}")
    lines.append("")

    lines.append("### Recommendation")
    go = True
    reasons: list[str] = []
    if dup and float(dup.get("duplicate_ratio", 0.0)) > 0.0:
        go = False
        reasons.append("Duplicate keys detected on (date, store_id, sku_id).")
    if max_null > 0.0:
        go = False
        reasons.append("Missing values detected (expected 0% for this pipeline stage).")
    if sum(inf_counts.values()) > 0:
        go = False
        reasons.append("Infinite values detected.")
    if target and int(target.get("neg_count", 0)) > 0:
        go = False
        reasons.append("Negative target values detected.")
    if target and int(target.get("out_of_range_count", 0)) > 0:
        reasons.append("Target has out-of-range values; consider clipping.")
    lines.append(f"- Decision: **{'GO' if go else 'NO-GO'}**")
    if reasons:
        for r in reasons:
            lines.append(f"  - {r}")
    else:
        lines.append("  - No blocking data-quality issues found in this report.")

    return "\n".join(lines) + "\n"


def main() -> None:
    """CLI entrypoint."""
    cfg = FeatureDatasetEvalConfig()
    report = evaluate(cfg)

    _safe_mkdir(cfg.output_json_path)
    with open(cfg.output_json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=_json_default)

    _safe_mkdir(cfg.output_md_path)
    with open(cfg.output_md_path, "w", encoding="utf-8") as f:
        f.write(_md_summary(report))

    # Minimal console output
    print(f"Wrote JSON report: {cfg.output_json_path}")
    print(f"Wrote Markdown report: {cfg.output_md_path}")


if __name__ == "__main__":
    main()
