#!/usr/bin/env python3
"""
ETL Script: Load FMCG Data to Neo4j Graph Database
==================================================

Transforms tabular FMCG sales data into a graph database structure
for advanced relationship-based analytics and demand forecasting.

Features:
- Batch processing for large datasets
- Progress tracking and error handling
- Relationship creation between products and stores
- Optimized for FMCG demand forecasting use cases

Usage:
    python scripts/etl/load_to_neo4j.py --input data/2_cleaned/fmcg_sales_cleaned.parquet --batch-size 1000
    python scripts/etl/load_to_neo4j.py --sample 10000  # Load first 10K rows
"""

import argparse
import logging
import sys
import time
from pathlib import Path
from typing import Optional

import pandas as pd

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "src"))

from core.database.neo4j_manager import Neo4jManager

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class FMCGNeo4jLoader:
    """
    ETL loader for transforming FMCG tabular data into Neo4j graph structure.

    Handles the complete ETL pipeline from tabular data to graph relationships
    optimized for FMCG demand forecasting analytics.
    """

    def __init__(
        self,
        uri: str = "bolt://localhost:7687",
        username: str = "neo4j",
        password: str = "datastorm2025",
        batch_size: int = 1000,
    ):
        """
        Initialize the ETL loader.

        Args:
            uri: Neo4j connection URI
            username: Neo4j username
            password: Neo4j password
            batch_size: Batch size for processing transactions
        """
        self.batch_size = batch_size
        self.neo4j = Neo4jManager(uri, username, password)
        self.stats = {
            "start_time": None,
            "end_time": None,
            "products_loaded": 0,
            "stores_loaded": 0,
            "transactions_loaded": 0,
            "relationships_created": 0,
            "errors": [],
        }

    def load_data(self, data_path: str, sample_size: Optional[int] = None) -> bool:
        """
        Execute the complete ETL pipeline.

        Args:
            data_path: Path to the input parquet file
            sample_size: Optional sample size for testing

        Returns:
            True if successful
        """
        self.stats["start_time"] = time.time()
        logger.info("🚀 Starting FMCG Neo4j ETL Pipeline")
        logger.info(f"   Data source: {data_path}")
        logger.info(f"   Sample size: {sample_size or 'Full dataset'}")
        logger.info(f"   Batch size: {self.batch_size}")

        try:
            # Step 1: Load and prepare data
            logger.info("📂 Step 1: Loading and preparing data...")
            df = self._load_and_prepare_data(data_path, sample_size)
            if df is None or df.empty:
                logger.error("❌ Failed to load data")
                return False

            # Step 2: Create schema
            logger.info("🏗️  Step 2: Creating graph schema...")
            if not self.neo4j.create_schema():
                logger.error("❌ Failed to create schema")
                return False

            # Step 3: Extract and load entities
            logger.info("🏪 Step 3: Loading entities (products, stores)...")
            success = self._load_entities(df)
            if not success:
                logger.error("❌ Failed to load entities")
                return False

            # Step 4: Load transactions
            logger.info("💰 Step 4: Loading transactions...")
            success = self._load_transactions(df)
            if not success:
                logger.error("❌ Failed to load transactions")
                return False

            # Step 4.5: Load Temporal Dynamics (NEW)
            logger.info("⏰ Step 4.5: Loading temporal dynamics (Weekly Sales)...")
            success = self._load_temporal_sales(df)
            if not success:
                logger.warning("⚠️ Failed to load temporal sales (continuing anyway)")

            # Step 5: Create relationships
            logger.info("🔗 Step 5: Creating product and store relationships...")
            success = self._create_relationships()
            if not success:
                logger.error("❌ Failed to create relationships")
                return False

            self.stats["end_time"] = time.time()

            # Step 6: Validate and report
            logger.info("✅ Step 6: Validating data load...")
            self._validate_and_report()

            logger.info("🎉 ETL Pipeline completed successfully!")

            return True

        except Exception as e:
            logger.error(f"❌ ETL Pipeline failed: {e}")
            self.stats["errors"].append(str(e))
            return False
        finally:
            self.neo4j.close()

    def _load_and_prepare_data(
        self, data_path: str, sample_size: Optional[int]
    ) -> Optional[pd.DataFrame]:
        """
        Load and prepare the FMCG data for ETL processing.

        Args:
            data_path: Path to the data file
            sample_size: Optional sample size

        Returns:
            Prepared DataFrame or None if failed
        """
        try:
            # Load data
            if data_path.endswith(".parquet"):
                df = pd.read_parquet(data_path)
            elif data_path.endswith(".csv"):
                df = pd.read_csv(data_path)
            else:
                raise ValueError(f"Unsupported file format: {data_path}")

            logger.info(f"   Loaded {len(df):,} rows, {len(df.columns)} columns")

            # Apply sampling if requested
            if sample_size and len(df) > sample_size:
                df = df.sample(n=sample_size, random_state=42).reset_index(drop=True)
                logger.info(f"   Sampled to {len(df):,} rows for testing")

            # Data validation and cleaning
            df = self._clean_and_validate_data(df)

            return df

        except Exception as e:
            logger.error(f"Failed to load data: {e}")
            return None

    def _clean_and_validate_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Clean and validate the FMCG data.

        Args:
            df: Input DataFrame

        Returns:
            Cleaned DataFrame
        """
        logger.info("🧹 Cleaning and validating data...")

        # Required columns mapping
        required_cols = {
            "date": ["date"],
            "store_id": ["store_id", "store"],
            "sku_id": ["sku_id", "product_id", "product"],
            "units_sold": ["units_sold", "quantity", "qty"],
        }

        # Check for required columns
        missing_required = []
        for logical_col, possible_names in required_cols.items():
            if not any(col in df.columns for col in possible_names):
                missing_required.append(logical_col)

        if missing_required:
            raise ValueError(f"Missing required columns: {missing_required}")

        # Standardize column names
        column_mapping = {}
        for logical_col, possible_names in required_cols.items():
            for col_name in possible_names:
                if col_name in df.columns:
                    column_mapping[col_name] = logical_col
                    break

        df = df.rename(columns=column_mapping)

        # Data type conversions
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["store_id"] = df["store_id"].astype(str)
        df["sku_id"] = df["sku_id"].astype(str)
        df["units_sold"] = (
            pd.to_numeric(df["units_sold"], errors="coerce").fillna(0).astype(int)
        )

        # Optional columns with defaults
        if "list_price" in df.columns:
            df["list_price"] = pd.to_numeric(df["list_price"], errors="coerce").fillna(
                0
            )
        else:
            df["list_price"] = 0.0

        if "category" in df.columns:
            df["category"] = df["category"].astype(str)
        else:
            df["category"] = "Unknown"

        if "brand" in df.columns:
            df["brand"] = df["brand"].astype(str)
        else:
            df["brand"] = "Unknown"

        # Remove rows with invalid data
        initial_count = len(df)
        df = df.dropna(subset=["date", "store_id", "sku_id"])
        df = df[df["units_sold"] >= 0]

        if len(df) < initial_count:
            logger.warning(
                f"   Removed {initial_count - len(df)} rows with invalid data"
            )

        logger.info(f"   Final dataset: {len(df):,} rows, {len(df.columns)} columns")
        return df

    def _load_entities(self, df: pd.DataFrame) -> bool:
        """
        Extract and load unique entities (products and stores).

        Args:
            df: Prepared DataFrame

        Returns:
            True if successful
        """
        try:
            # Extract unique products
            products_df = df[
                ["sku_id", "category", "brand", "list_price"]
            ].drop_duplicates()
            products_df = products_df.rename(columns={"list_price": "price"})

            # Load products
            products_loaded = self.neo4j.load_products(
                products_df, batch_size=self.batch_size
            )
            self.stats["products_loaded"] = products_loaded
            logger.info(f"   ✅ Loaded {products_loaded} products")

            # Load categories
            logger.info("   📂 Loading categories...")
            categories_loaded = self.neo4j.load_categories(products_df)
            logger.info(f"   ✅ Loaded {categories_loaded} categories")

            # Extract unique stores
            stores_df = df[["store_id"]].drop_duplicates()

            # Add location data if available
            if "country" in df.columns:
                stores_df = df[["store_id", "country", "city"]].drop_duplicates()
                stores_df = stores_df.rename(
                    columns={"city": "location", "country": "region"}
                )
            else:
                stores_df["location"] = "Unknown"
                stores_df["region"] = "Unknown"

            # Add coordinates if available
            if "latitude" in df.columns and "longitude" in df.columns:
                coord_df = df[["store_id", "latitude", "longitude"]].drop_duplicates()
                stores_df = stores_df.merge(coord_df, on="store_id", how="left")
            else:
                stores_df["latitude"] = 0.0
                stores_df["longitude"] = 0.0

            # Load stores
            stores_loaded = self.neo4j.load_stores(stores_df)
            self.stats["stores_loaded"] = stores_loaded
            logger.info(f"   ✅ Loaded {stores_loaded} stores")

            # Load cities
            logger.info("   🏙️ Loading cities...")
            cities_loaded = self.neo4j.load_cities(stores_df)
            logger.info(f"   ✅ Loaded {cities_loaded} cities")

            # Create Time Structure (NEW)
            if not df.empty:
                min_date = df["date"].min()
                max_date = df["date"].max()
                logger.info(
                    f"   ⏳ Creating time periods from {min_date.date()} to {max_date.date()}"
                )

                # Initialize temporal schema
                self.neo4j.create_time_schema()

                # Create periods
                periods_created = self.neo4j.create_time_periods(
                    str(min_date.date()), str(max_date.date())
                )
                logger.info(f"   ✅ Created {periods_created} time periods")

            return True

        except Exception as e:
            logger.error(f"Failed to load entities: {e}")
            return False

    def _load_transactions(self, df: pd.DataFrame) -> bool:
        """
        Load aggregated STOCKS relationships (Knowledge Graph approach).
        Instead of loading 1M+ individual transactions, aggregates into Store-Product pairs.

        Args:
            df: Prepared DataFrame

        Returns:
            True if successful
        """
        try:
            # Prepare transaction data
            transactions_df = df.copy()

            # Ensure product_id column exists for relationship matching
            if "product_id" not in transactions_df.columns:
                transactions_df["product_id"] = transactions_df["sku_id"]

            # Add optional fields with defaults
            if "discount_pct" not in transactions_df.columns:
                transactions_df["discount_pct"] = 0.0
            if "list_price" not in transactions_df.columns:
                transactions_df["list_price"] = 0.0

            # Load aggregated STOCKS relationships (Knowledge Graph!)
            stocks_loaded = self.neo4j.load_aggregated_stocks(
                transactions_df, batch_size=5000
            )
            self.stats["transactions_loaded"] = stocks_loaded
            logger.info(
                f"   ✅ Created {stocks_loaded} aggregated STOCKS relationships"
            )

            return True

        except Exception as e:
            logger.error(f"Failed to load aggregated stocks: {e}")
            return False

    def _create_relationships(self) -> bool:
        """
        Create relationships between products and stores.

        Returns:
            True if successful
        """
        try:
            # Create static relationships (Knowledge Graph)
            logger.info(
                "   🔗 Creating BELONGS_TO relationships (Product->Category)..."
            )
            belongs_to_count = self.neo4j.create_belongs_to_relationships()

            logger.info("   🔗 Creating LOCATED_IN relationships (Store->City)...")
            located_in_count = self.neo4j.create_located_in_relationships()

            # Create product relationships
            logger.info(
                "   🔗 Creating product relationships (SIMILAR_TO, SUBSTITUTES)..."
            )
            product_relationships = self.neo4j.create_product_relationships()
            logger.info(
                f"     COMPLEMENTS: {product_relationships.get('complements', 0)}"
            )
            logger.info(
                f"     SUBSTITUTES: {product_relationships.get('substitutes', 0)}"
            )

            # Create store relationships
            logger.info("   🏪 Creating store relationships (NEARBY, IN_REGION)...")
            store_relationships = self.neo4j.create_store_relationships()
            logger.info(f"     NEARBY: {store_relationships.get('nearby', 0)}")
            logger.info(f"     IN_REGION: {store_relationships.get('in_region', 0)}")

            # Create demand spillover relationships
            logger.info("   🌊 Creating demand spillover relationships...")
            spillover_count = self.neo4j.create_demand_spillover_relationships()

            total_relationships = (
                sum(product_relationships.values())
                + sum(store_relationships.values())
                + spillover_count
            )
            self.stats["relationships_created"] = total_relationships
            logger.info(f"   ✅ Created {total_relationships} total relationships")

            return True

        except Exception as e:
            logger.error(f"Failed to create relationships: {e}")
            return False

    def _load_temporal_sales(self, df: pd.DataFrame) -> bool:
        """
        Load weekly aggregated sales data for temporal analysis.

        Args:
            df: Prepared DataFrame

        Returns:
            True if successful
        """
        try:
            # Prepare data
            temp_df = df.copy()

            # Ensure datetime properties
            temp_df["year"] = temp_df["date"].dt.isocalendar().year
            temp_df["week"] = temp_df["date"].dt.isocalendar().week

            # Create period_id (YYYY-W##)
            temp_df["period_id"] = temp_df.apply(
                lambda x: f"{x['year']}-W{x['week']:02d}", axis=1
            )

            # Aggregate by Store, SKU, and Week
            logger.info("   Aggregating data by week...")
            weekly_sales = (
                temp_df.groupby(["store_id", "sku_id", "period_id", "year", "week"])
                .agg({"units_sold": "sum", "list_price": "mean"})
                .reset_index()
            )

            # Calculate appx revenue if not exists
            if "gross_sales" in df.columns:
                # Re-agg to get sum of gross_sales
                revenue_agg = (
                    temp_df.groupby(["store_id", "sku_id", "period_id"])["gross_sales"]
                    .sum()
                    .reset_index()
                )
                weekly_sales = weekly_sales.merge(
                    revenue_agg, on=["store_id", "sku_id", "period_id"], how="left"
                )
            else:
                weekly_sales["gross_sales"] = (
                    weekly_sales["units_sold"] * weekly_sales["list_price"]
                )

            logger.info(f"   Prepared {len(weekly_sales)} weekly sales records")

            # Load into Neo4j
            loaded_count = self.neo4j.load_weekly_sales_data(
                weekly_sales, batch_size=5000
            )

            return True

        except Exception as e:
            logger.error(f"Failed to load temporal sales: {e}")
            import traceback

            traceback.print_exc()
            return False

    def _validate_and_report(self) -> None:
        """Validate the loaded data and generate a summary report."""
        logger.info("[REPORT] Generating ETL summary report...")

        # Get database statistics
        db_stats = self.neo4j.get_database_stats()

        # Calculate timing with safeguard
        end = self.stats.get("end_time") or time.time()
        start = self.stats.get("start_time") or time.time()
        duration = end - start

        # Log summary (using logger to avoid encoding issues)
        logger.info("=" * 60)
        logger.info("FMCG NEO4J ETL SUMMARY REPORT")
        logger.info("=" * 60)
        logger.info(f"Total Duration:        {duration:.2f} seconds")
        logger.info(f"Products Loaded:       {self.stats['products_loaded']:,}")
        logger.info(f"Stores Loaded:         {self.stats['stores_loaded']:,}")
        logger.info(f"Transactions:          {self.stats['transactions_loaded']:,}")
        logger.info(f"Relationships:         {self.stats['relationships_created']:,}")
        logger.info("")
        logger.info("DATABASE STATISTICS:")
        logger.info(f"   Total Nodes:         {db_stats.get('total_nodes', 0):,}")
        logger.info(
            f"   Total Relationships: {db_stats.get('total_relationships', 0):,}"
        )
        logger.info("")
        logger.info("NODE TYPES:")
        for node_type, count in db_stats.get("nodes_by_label", {}).items():
            logger.info(f"   {node_type}: {count:,}")
            if node_type == "TimePeriod":
                logger.info("     (Weekly granularity enabled)")
        logger.info("")
        logger.info("RELATIONSHIP TYPES:")
        for rel_type, count in db_stats.get("relationships_by_type", {}).items():
            logger.info(f"   {rel_type}: {count:,}")
            if rel_type == "DEMAND_SPILLOVER":
                logger.info("     (Network effects active)")
        logger.info("")
        logger.info("ETL Pipeline Status: SUCCESS")
        logger.info("=" * 60)

        # Log any errors
        if self.stats["errors"]:
            logger.warning("WARNINGS/ENHANCEMENT OPPORTUNITIES:")
            for error in self.stats["errors"]:
                logger.warning(f"   - {error}")
            logger.info("")


def main():
    """Main entry point for the ETL script."""
    parser = argparse.ArgumentParser(
        description="ETL Script: Load FMCG Data to Neo4j Graph Database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Load full dataset
  python scripts/etl/load_to_neo4j.py --input data/2_cleaned/fmcg_sales_cleaned.parquet

  # Load sample for testing
  python scripts/etl/load_to_neo4j.py --input data/2_cleaned/fmcg_sales_cleaned.parquet --sample 10000

  # Custom batch size and connection
  python scripts/etl/load_to_neo4j.py --input data/3_features/final_selected_features.parquet --batch-size 500 --uri bolt://localhost:7687
        """,
    )

    parser.add_argument(
        "--input", "-i", required=True, help="Path to input data file (parquet or csv)"
    )

    parser.add_argument(
        "--sample", "-s", type=int, help="Sample size for testing (optional)"
    )

    parser.add_argument(
        "--batch-size",
        "-b",
        type=int,
        default=1000,
        help="Batch size for processing (default: 1000)",
    )

    parser.add_argument(
        "--uri",
        "-u",
        default="bolt://localhost:7687",
        help="Neo4j connection URI (default: bolt://localhost:7687)",
    )

    parser.add_argument(
        "--username", default="neo4j", help="Neo4j username (default: neo4j)"
    )

    parser.add_argument(
        "--password",
        default="datastorm2025",
        help="Neo4j password (default: datastorm2025)",
    )

    parser.add_argument(
        "--clear-db",
        action="store_true",
        help="Clear database before loading (WARNING: destructive)",
    )

    args = parser.parse_args()

    # Validate input file
    if not Path(args.input).exists():
        logger.error(f"Input file not found: {args.input}")
        sys.exit(1)

    # Initialize loader
    loader = FMCGNeo4jLoader(
        uri=args.uri,
        username=args.username,
        password=args.password,
        batch_size=args.batch_size,
    )

    try:
        # Clear database if requested
        if args.clear_db:
            logger.warning("🧹 Clearing existing database...")
            if not loader.neo4j.clear_database():
                logger.error("Failed to clear database")
                sys.exit(1)

        # Execute ETL pipeline
        success = loader.load_data(args.input, args.sample)

        if success:
            logger.info("🎉 ETL process completed successfully!")
            sys.exit(0)
        else:
            logger.error("❌ ETL process failed!")
            sys.exit(1)

    except KeyboardInterrupt:
        logger.info("⏹️  ETL process interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}")
        sys.exit(1)
    finally:
        loader.neo4j.close()


if __name__ == "__main__":
    main()
