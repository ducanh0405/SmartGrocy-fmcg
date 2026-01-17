#!/usr/bin/env python3
"""
STEP 8: POSTGRESQL ETL
======================

This module handles loading data into PostgreSQL database.

Features:
    - Create schema and tables
    - Batch data loading with chunks
    - Support for cleaned and feature data
    - Automatic table creation based on DataFrame schema
"""

import logging
import time
from pathlib import Path

import pandas as pd

from src.core.config import get_config

logger = logging.getLogger(__name__)


def get_postgres_connection(config=None):
    """
    Get PostgreSQL connection using psycopg2 or sqlalchemy.

    Args:
        config: Pipeline configuration

    Returns:
        SQLAlchemy engine or None if connection fails
    """
    if config is None:
        config = get_config()

    try:
        from sqlalchemy import create_engine

        # Build connection string
        host = "127.0.0.1"
        port = getattr(config.database, "postgres_port", 5432)
        user = getattr(config.database, "postgres_user", "postgres")
        password = "Ducanh0405"
        database = getattr(config.database, "postgres_database", "fmcg_sales")

        import urllib.parse

        encoded_password = urllib.parse.quote_plus(password)
        connection_string = (
            f"postgresql://{user}:{encoded_password}@{host}:{port}/{database}"
        )

        engine = create_engine(
            connection_string,
            pool_size=5,
            max_overflow=10,
            pool_timeout=30,
            pool_recycle=1800,
        )

        # Test connection
        from sqlalchemy import text

        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))

        logger.info("Connected to PostgreSQL: %s:%s/%s", host, port, database)
        return engine

    except ImportError:
        logger.error(
            "sqlalchemy not installed. Install with: pip install sqlalchemy psycopg2-binary"
        )
        return None
    except Exception as e:
        logger.error("PostgreSQL connection failed: %s", e)
        return None


def create_tables(engine) -> bool:
    """
    Create required tables in PostgreSQL.

    Args:
        engine: SQLAlchemy engine

    Returns:
        True if successful
    """
    try:
        from sqlalchemy import text

        # SQL for creating tables
        create_sql = """
        -- Create schema if not exists
        CREATE SCHEMA IF NOT EXISTS fmcg;
        
        -- Raw transactions table (original source data - all columns)
        CREATE TABLE IF NOT EXISTS fmcg.raw_transactions (
            id SERIAL PRIMARY KEY,
            date DATE,
            store_id VARCHAR(50),
            sku_id VARCHAR(50),
            sku_name VARCHAR(255),
            category VARCHAR(100),
            subcategory VARCHAR(100),
            brand VARCHAR(100),
            supplier_id VARCHAR(50),
            units_sold INTEGER,
            list_price DECIMAL(10,2),
            purchase_cost DECIMAL(10,2),
            discount_pct DECIMAL(5,2),
            gross_sales DECIMAL(12,2),
            net_sales DECIMAL(12,2),
            margin_pct DECIMAL(5,2),
            stock_on_hand INTEGER,
            lead_time_days INTEGER,
            country VARCHAR(100),
            city VARCHAR(100),
            channel VARCHAR(50),
            latitude DECIMAL(10,6),
            longitude DECIMAL(10,6),
            temperature DECIMAL(5,2),
            rain_mm DECIMAL(5,2),
            is_weekend BOOLEAN,
            is_holiday BOOLEAN,
            promo_flag BOOLEAN,
            stock_out_flag BOOLEAN,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Transactions table (cleaned sales data)
        CREATE TABLE IF NOT EXISTS fmcg.transactions (
            id SERIAL PRIMARY KEY,
            date DATE NOT NULL,
            store_id VARCHAR(50) NOT NULL,
            sku_id VARCHAR(50) NOT NULL,
            category VARCHAR(100),
            subcategory VARCHAR(100),
            brand VARCHAR(100),
            units_sold INTEGER,
            list_price DECIMAL(10,2),
            discount_pct DECIMAL(5,2),
            gross_sales DECIMAL(12,2),
            net_sales DECIMAL(12,2),
            stock_on_hand INTEGER,
            is_weekend BOOLEAN,
            is_holiday BOOLEAN,
            promo_flag BOOLEAN,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Features table (engineered features)
        CREATE TABLE IF NOT EXISTS fmcg.features (
            id SERIAL PRIMARY KEY,
            date DATE NOT NULL,
            store_id VARCHAR(50) NOT NULL,
            sku_id VARCHAR(50) NOT NULL,
            feature_data JSONB,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Predictions table
        CREATE TABLE IF NOT EXISTS fmcg.predictions (
            id SERIAL PRIMARY KEY,
            date DATE NOT NULL,
            store_id VARCHAR(50) NOT NULL,
            sku_id VARCHAR(50) NOT NULL,
            q_05 INTEGER,
            q_25 INTEGER,
            q_50 INTEGER,
            q_75 INTEGER,
            q_95 INTEGER,
            model_version VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Stores dimension table
        CREATE TABLE IF NOT EXISTS fmcg.dim_stores (
            store_id VARCHAR(50) PRIMARY KEY,
            country VARCHAR(100),
            city VARCHAR(100),
            channel VARCHAR(50),
            latitude DECIMAL(10,6),
            longitude DECIMAL(10,6),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Products dimension table
        CREATE TABLE IF NOT EXISTS fmcg.dim_products (
            sku_id VARCHAR(50) PRIMARY KEY,
            sku_name VARCHAR(255),
            category VARCHAR(100),
            subcategory VARCHAR(100),
            brand VARCHAR(100),
            supplier_id VARCHAR(50),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Create indexes
        CREATE INDEX IF NOT EXISTS idx_raw_transactions_date ON fmcg.raw_transactions(date);
        CREATE INDEX IF NOT EXISTS idx_raw_transactions_store ON fmcg.raw_transactions(store_id);
        CREATE INDEX IF NOT EXISTS idx_raw_transactions_sku ON fmcg.raw_transactions(sku_id);
        CREATE INDEX IF NOT EXISTS idx_transactions_date ON fmcg.transactions(date);
        CREATE INDEX IF NOT EXISTS idx_transactions_store ON fmcg.transactions(store_id);
        CREATE INDEX IF NOT EXISTS idx_transactions_sku ON fmcg.transactions(sku_id);
        CREATE INDEX IF NOT EXISTS idx_transactions_category ON fmcg.transactions(category);
        CREATE INDEX IF NOT EXISTS idx_predictions_date ON fmcg.predictions(date);
        CREATE INDEX IF NOT EXISTS idx_predictions_store_sku ON fmcg.predictions(store_id, sku_id);
        """

        with engine.connect() as conn:
            for statement in create_sql.split(";"):
                statement = statement.strip()
                if statement:
                    conn.execute(text(statement))
            conn.commit()

        logger.info("PostgreSQL tables created successfully")
        return True

    except Exception as e:
        logger.error("Failed to create tables: %s", e)
        return False


def fast_load_dataframe(
    df: pd.DataFrame,
    table_name: str,
    engine,
    schema: str = "fmcg",
    if_exists: str = "append",
) -> bool:
    """
    Load DataFrame to PostgreSQL using COPY command (High Performance).

    Args:
        df: DataFrame to load
        table_name: Target table name
        engine: SQLAlchemy engine
        schema: Database schema
        if_exists: 'append' or 'replace' (reinterpreted as TRUNCATE for COPY)

    Returns:
        True if successful
    """
    try:
        import csv
        import io

        start_time = time.time()
        total_rows = len(df)

        logger.info(
            "Fast Loading %s rows to %s.%s...", f"{total_rows:,}", schema, table_name
        )

        # Get raw connection for psycopg2 COPY
        raw_conn = engine.raw_connection()
        try:
            with raw_conn.cursor() as cur:
                # Handle 'replace' strategy (TRUNCATE instead of DROP to preserve Schema/Indexes)
                if if_exists == "replace":
                    logger.info("Truncating table %s.%s...", schema, table_name)
                    cur.execute(
                        f"TRUNCATE TABLE {schema}.{table_name} RESTART IDENTITY CASCADE"
                    )

                # Convert to CSV in-memory
                output = io.StringIO()
                df.to_csv(
                    output,
                    sep="\t",
                    header=False,
                    index=False,
                    quoting=csv.QUOTE_MINIMAL,
                    na_rep="\\N",  # PostgreSQL NULL format
                )
                output.seek(0)

                # Get column names from DataFrame
                columns = list(df.columns)
                cols_str = ",".join([f'"{c}"' for c in columns])

                # Execute COPY with explicit column mapping
                cur.copy_expert(
                    f"COPY {schema}.{table_name} ({cols_str}) FROM STDIN WITH (FORMAT CSV, DELIMITER '\t', NULL '\\N')",
                    output,
                )
                raw_conn.commit()

        finally:
            raw_conn.close()

        elapsed = time.time() - start_time
        rows_per_sec = total_rows / elapsed if elapsed > 0 else 0

        logger.info(
            "Loaded %s rows in %.1fs (%s rows/sec)",
            f"{total_rows:,}",
            elapsed,
            f"{rows_per_sec:,.0f}",
        )
        return True

    except Exception as e:
        logger.error("Failed to fast load data: %s", e)
        return False


# Alias for backward compatibility if needed, using the new fast implementation
load_dataframe_to_postgres = fast_load_dataframe


def run_postgres_loading(
    config=None, skip_postgres=False, sample_loading=False, raw_only=False
):
    """
    Run PostgreSQL data loading pipeline.

    Loading order:
    1. RAW data (highest priority - original source data)
    2. Cleaned data (processed transactions)
    3. Features (engineered features)
    4. Predictions (model outputs)

    Args:
        config: Pipeline configuration
        skip_postgres: Skip PostgreSQL loading
        sample_loading: Use sample data for testing
        raw_only: Load only raw data (skip processed data)

    Returns:
        True if successful
    """
    if skip_postgres:
        logger.info("Skipping PostgreSQL loading (--skip-postgres flag set)")
        return True

    if config is None:
        config = get_config()

    logger.info("=" * 60)
    logger.info("POSTGRESQL DATA LOADING")
    logger.info("=" * 60)

    # Get connection
    engine = get_postgres_connection(config)
    if engine is None:
        logger.warning("PostgreSQL not available, skipping...")
        logger.info("To start PostgreSQL: docker-compose up postgres -d")
        return True  # Graceful failure in dev mode

    try:
        # Create tables first
        if not create_tables(engine):
            return False

        # ============================================================
        # STEP 1: LOAD RAW DATA (HIGHEST PRIORITY)
        # ============================================================
        logger.info("-" * 50)
        logger.info("STEP 1: LOADING RAW DATA")
        logger.info("-" * 50)

        raw_data_paths = [
            "data/0_raw/data/fmcg_sales_3years_1M_rows.parquet",
            "data/0_raw/fmcg_sales_3years_1M_rows.parquet",
            "data/0_raw/transactions.csv",
        ]

        raw_loaded = False
        for raw_path in raw_data_paths:
            path = Path(raw_path)
            if path.exists():
                logger.info("Loading RAW data from: %s", path)

                # Load data (Parquet prioritized/enforced)
                if path.suffix == ".parquet":
                    df_raw = pd.read_parquet(path)
                elif path.suffix == ".csv" and sample_loading:
                    logger.warning("Using CSV for sample loading: %s", path)
                    df_raw = pd.read_csv(path)
                else:
                    logger.info(
                        "Skipping non-parquet file in production mode: %s", path
                    )
                    continue

                logger.info(
                    "Original shape: %s rows x %d columns",
                    f"{df_raw.shape[0]:,}",
                    df_raw.shape[1],
                )

                # Sample for testing
                if sample_loading and len(df_raw) > 100000:
                    df_raw = df_raw.sample(n=100000, random_state=42)
                    logger.info("Using sample: 100,000 rows")

                # Create raw_transactions table with all columns
                logger.info("Creating table: fmcg.raw_transactions")
                load_dataframe_to_postgres(
                    df_raw, "raw_transactions", engine, if_exists="replace"
                )

                # Extract and load dimension tables from raw data
                logger.info("Extracting dimension tables from raw data...")

                # Stores dimension
                store_cols = [
                    "store_id",
                    "country",
                    "city",
                    "channel",
                    "latitude",
                    "longitude",
                ]
                available_store_cols = [c for c in store_cols if c in df_raw.columns]
                if "store_id" in available_store_cols:
                    df_stores = df_raw[available_store_cols].drop_duplicates(
                        subset=["store_id"]
                    )
                    logger.info("Extracted %s unique stores", f"{len(df_stores):,}")
                    load_dataframe_to_postgres(
                        df_stores, "dim_stores", engine, if_exists="replace"
                    )

                # Products dimension
                prod_cols = [
                    "sku_id",
                    "sku_name",
                    "category",
                    "subcategory",
                    "brand",
                    "supplier_id",
                ]
                available_prod_cols = [c for c in prod_cols if c in df_raw.columns]
                if "sku_id" in available_prod_cols:
                    df_products = df_raw[available_prod_cols].drop_duplicates(
                        subset=["sku_id"]
                    )
                    logger.info("Extracted %s unique products", f"{len(df_products):,}")
                    load_dataframe_to_postgres(
                        df_products, "dim_products", engine, if_exists="replace"
                    )

                raw_loaded = True
                break  # Stop after loading first available raw file

        if not raw_loaded:
            logger.warning("No raw data files found in data/0_raw/")

        # Exit early if raw_only mode
        if raw_only:
            logger.info("Raw data loading completed (raw_only mode)")
            return True

        # ============================================================
        # STEP 2: LOAD CLEANED/PROCESSED DATA
        # ============================================================
        logger.info("-" * 50)
        logger.info("STEP 2: LOADING CLEANED DATA")
        logger.info("-" * 50)

        cleaned_path = Path("data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet")
        if cleaned_path.exists():
            logger.info("Loading cleaned data from: %s", cleaned_path)
            df_cleaned = pd.read_parquet(cleaned_path)

            if sample_loading and len(df_cleaned) > 100000:
                df_cleaned = df_cleaned.sample(n=100000, random_state=42)
                logger.info("Using sample: 100,000 rows")

            # Select transaction columns
            trans_cols = [
                "date",
                "store_id",
                "sku_id",
                "category",
                "subcategory",
                "brand",
                "units_sold",
                "list_price",
                "discount_pct",
                "gross_sales",
                "net_sales",
                "stock_on_hand",
                "is_weekend",
                "is_holiday",
                "promo_flag",
            ]
            available_cols = [c for c in trans_cols if c in df_cleaned.columns]
            df_to_load = df_cleaned[available_cols].copy()

            load_dataframe_to_postgres(
                df_to_load, "transactions", engine, if_exists="replace"
            )
        else:
            logger.warning("Cleaned data not found, skipping...")

        # ============================================================
        # STEP 3: LOAD FEATURES
        # ============================================================
        logger.info("-" * 50)
        logger.info("STEP 3: LOADING FEATURES")
        logger.info("-" * 50)

        features_path = Path("data/3_features/final_selected_features.parquet")
        if features_path.exists():
            logger.info("Loading features from: %s", features_path)
            df_features = pd.read_parquet(features_path)

            if sample_loading and len(df_features) > 100000:
                df_features = df_features.sample(n=100000, random_state=42)

            # Store all features (can be large)
            load_dataframe_to_postgres(
                df_features, "features", engine, if_exists="replace"
            )
        else:
            logger.warning("Features data not found, skipping...")

        # ============================================================
        # STEP 4: LOAD PREDICTIONS
        # ============================================================
        logger.info("-" * 50)
        logger.info("STEP 4: LOADING PREDICTIONS")
        logger.info("-" * 50)

        predictions_path = Path("data/4_predictions/quantile_predictions.parquet")
        if predictions_path.exists():
            logger.info("Loading predictions from: %s", predictions_path)
            df_preds = pd.read_parquet(predictions_path)

            pred_cols = [
                "date",
                "store_id",
                "sku_id",
                "q_05",
                "q_25",
                "q_50",
                "q_75",
                "q_95",
            ]
            available_cols = [c for c in pred_cols if c in df_preds.columns]
            if available_cols:
                df_to_load = df_preds[available_cols].copy()
                df_to_load["model_version"] = "xgboost_quantile_v1"

                load_dataframe_to_postgres(
                    df_to_load, "predictions", engine, if_exists="replace"
                )
        else:
            logger.warning("Predictions data not found, skipping...")

        # ============================================================
        # SUMMARY
        # ============================================================
        logger.info("=" * 60)
        logger.info("POSTGRESQL LOADING COMPLETED!")
        logger.info("=" * 60)
        logger.info("Tables loaded:")
        logger.info("   - fmcg.raw_transactions (original data)")
        logger.info("   - fmcg.transactions (cleaned data)")
        logger.info("   - fmcg.features (engineered features)")
        logger.info("   - fmcg.predictions (model outputs)")
        logger.info("   - fmcg.dim_stores (store dimension)")
        logger.info("   - fmcg.dim_products (product dimension)")
        logger.info("Access pgAdmin at: http://localhost:5050")
        logger.info("   Email: admin@datastorm.local")
        logger.info("   Password: datastorm2025")
        return True

    except Exception as e:
        logger.error("PostgreSQL loading error: %s", e)
        return False

    finally:
        if engine:
            engine.dispose()


def run_postgres_raw_loading(config=None, sample_loading=False):
    """
    Convenience function to load only raw data.

    Args:
        config: Pipeline configuration
        sample_loading: Use sample data

    Returns:
        True if successful
    """
    return run_postgres_loading(config, sample_loading=sample_loading, raw_only=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="PostgreSQL Data Loading")
    parser.add_argument("--raw-only", action="store_true", help="Load only raw data")
    parser.add_argument(
        "--sample", action="store_true", help="Use sample data (100k rows)"
    )
    args = parser.parse_args()

    run_postgres_loading(raw_only=args.raw_only, sample_loading=args.sample)
