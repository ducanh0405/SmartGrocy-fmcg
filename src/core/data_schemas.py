"""
Data Schema Validation using Pandera
=====================================

Runtime data quality gates for the FMCG pipeline.
Ensures data integrity at each pipeline step.

Usage:
    from src.core.data_schemas import validate_raw_data, validate_features

    df = pd.read_parquet("data.parquet")
    validated_df = validate_raw_data(df)  # Raises SchemaError if invalid
"""

from typing import Optional
import pandas as pd

try:
    import pandera as pa
    from pandera import Column, Check, DataFrameSchema
    from pandera.typing import DataFrame, Series

    PANDERA_AVAILABLE = True
except ImportError:
    PANDERA_AVAILABLE = False


# ============================================================================
# Raw Data Schema
# ============================================================================

if PANDERA_AVAILABLE:
    RawDataSchema = DataFrameSchema(
        columns={
            "date": Column(
                pa.DateTime, nullable=False, coerce=True, description="Transaction date"
            ),
            "store_id": Column(
                pa.String, nullable=False, description="Store identifier"
            ),
            "sku_id": Column(
                pa.String, nullable=False, description="SKU/Product identifier"
            ),
            "units_sold": Column(
                pa.Int,
                Check.ge(0),
                nullable=False,
                coerce=True,
                description="Number of units sold (non-negative)",
            ),
            "list_price": Column(
                pa.Float,
                Check.ge(0),
                nullable=True,
                coerce=True,
                description="List price (non-negative)",
            ),
            "category": Column(
                pa.String, nullable=True, description="Product category"
            ),
        },
        strict=False,  # Allow extra columns
        coerce=True,
        name="RawDataSchema",
        description="Schema for raw FMCG transaction data",
    )

    # ============================================================================
    # Cleaned Data Schema
    # ============================================================================

    CleanedDataSchema = DataFrameSchema(
        columns={
            "date": Column(pa.DateTime, nullable=False),
            "store_id": Column(pa.String, nullable=False),
            "sku_id": Column(pa.String, nullable=False),
            "units_sold": Column(
                pa.Int,
                Check.ge(0),
                Check.le(10000),  # Reasonable upper bound
                nullable=False,
            ),
            "stock_on_hand": Column(pa.Float, Check.ge(0), nullable=True),
            "list_price": Column(pa.Float, Check.ge(0), nullable=True),
            "gross_sales": Column(pa.Float, Check.ge(0), nullable=True),
            "net_sales": Column(pa.Float, nullable=True),
        },
        strict=False,
        coerce=True,
        name="CleanedDataSchema",
    )

    # ============================================================================
    # Feature Data Schema
    # ============================================================================

    FeatureDataSchema = DataFrameSchema(
        columns={
            "sku_encoded": Column(pa.String, nullable=False),
            "store_encoded": Column(pa.String, nullable=True),
            # Target
            "units_sold": Column(pa.Float, Check.ge(0), nullable=False),
            # Lag features (allow nulls for first rows)
            "lag_1": Column(pa.Float, nullable=True),
            "lag_7": Column(pa.Float, nullable=True),
            "lag_14": Column(pa.Float, nullable=True),
            "lag_30": Column(pa.Float, nullable=True),
            # Rolling features
            "rolling_mean_7": Column(pa.Float, nullable=True),
            "rolling_std_7": Column(pa.Float, nullable=True),
        },
        strict=False,
        coerce=True,
        name="FeatureDataSchema",
    )


# ============================================================================
# Validation Functions
# ============================================================================


def validate_raw_data(df: pd.DataFrame, raise_on_error: bool = True) -> pd.DataFrame:
    """
    Validate raw data against schema.

    Args:
        df: Raw DataFrame to validate
        raise_on_error: Whether to raise exception on validation failure

    Returns:
        Validated DataFrame (with coerced types)

    Raises:
        SchemaError: If validation fails and raise_on_error is True
    """
    if not PANDERA_AVAILABLE:
        print("⚠️ Pandera not installed. Skipping schema validation.")
        return df

    try:
        validated_df = RawDataSchema.validate(df, lazy=True)
        print("✅ Raw data schema validation passed")
        return validated_df
    except pa.errors.SchemaErrors as e:
        print(f"❌ Schema validation failed:")
        print(e.failure_cases.head(10))
        if raise_on_error:
            raise
        return df


def validate_cleaned_data(
    df: pd.DataFrame, raise_on_error: bool = True
) -> pd.DataFrame:
    """Validate cleaned data against schema."""
    if not PANDERA_AVAILABLE:
        return df

    try:
        validated_df = CleanedDataSchema.validate(df, lazy=True)
        print("✅ Cleaned data schema validation passed")
        return validated_df
    except pa.errors.SchemaErrors as e:
        print(f"❌ Cleaned data schema validation failed:")
        print(e.failure_cases.head(10))
        if raise_on_error:
            raise
        return df


def validate_features(df: pd.DataFrame, raise_on_error: bool = True) -> pd.DataFrame:
    """Validate feature data against schema."""
    if not PANDERA_AVAILABLE:
        return df

    try:
        validated_df = FeatureDataSchema.validate(df, lazy=True)
        print("✅ Feature data schema validation passed")
        return validated_df
    except pa.errors.SchemaErrors as e:
        print(f"❌ Feature schema validation failed:")
        print(e.failure_cases.head(10))
        if raise_on_error:
            raise
        return df


def get_schema_summary() -> dict:
    """Get summary of all defined schemas."""
    if not PANDERA_AVAILABLE:
        return {"error": "Pandera not installed"}

    return {
        "raw_data": {
            "columns": list(RawDataSchema.columns.keys()),
            "description": RawDataSchema.description,
        },
        "cleaned_data": {
            "columns": list(CleanedDataSchema.columns.keys()),
            "description": CleanedDataSchema.description,
        },
        "features": {
            "columns": list(FeatureDataSchema.columns.keys()),
            "description": FeatureDataSchema.description,
        },
    }


# Convenience exports
__all__ = [
    "validate_raw_data",
    "validate_cleaned_data",
    "validate_features",
    "get_schema_summary",
    "PANDERA_AVAILABLE",
]

if PANDERA_AVAILABLE:
    __all__.extend(
        [
            "RawDataSchema",
            "CleanedDataSchema",
            "FeatureDataSchema",
        ]
    )
