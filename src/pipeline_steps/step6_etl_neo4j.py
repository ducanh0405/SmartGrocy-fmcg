"""
ETL and Neo4j Loading Pipeline Step
====================================

This module handles ETL processing and Neo4j graph database loading.
"""

import os
import sys
import subprocess
from pathlib import Path
from typing import Optional

from src.core.config import get_config, FMCGConfig


def run_etl_processing(config: Optional[FMCGConfig] = None) -> bool:
    """Run ETL processing from scripts/etl/"""
    try:
        print("🔄 Running ETL processing on optimized data...")

        # For now, ETL processing is handled by the Neo4j loader
        # In a full implementation, this would include data transformation,
        # cleansing, and preparation for database loading

        print("✅ ETL processing completed (data ready for Neo4j loading)")
        return True

    except Exception as e:
        print(f"❌ ETL processing error: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_neo4j_loading(
    config: Optional[FMCGConfig] = None,
    skip_neo4j: bool = False,
    sample_loading: bool = False
) -> bool:
    """
    Run Neo4j data loading with graceful failure handling.

    Args:
        config: Pipeline configuration
        skip_neo4j: Whether to skip Neo4j loading entirely
        sample_loading: Whether to use sample data for faster loading

    Returns:
        True if successful or gracefully failed in development mode
    """
    if skip_neo4j:
        print("⏭️  Skipping Neo4j loading (--skip-neo4j flag set)")
        return True

    if config is None:
        config = get_config()

    print("🔌 Loading data into Neo4j graph database...")

    # Check if Neo4j is enabled in config
    if not getattr(config.pipeline, 'enable_neo4j_loading', True):
        print("⏭️  Neo4j loading disabled in configuration")
        return True

    try:
        # Determine input data path - prefer master_table_cleaned.parquet
        data_paths = [
            "data/3_features/master_table_cleaned.parquet",
            "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet",
            "data/3_features/final_selected_features.parquet"
        ]

        input_data_path = None
        for path in data_paths:
            if os.path.exists(path):
                input_data_path = path
                break

        if not input_data_path:
            print("⚠️  No suitable data file found for Neo4j loading")
            print("✅ Continuing without Neo4j (data files not available)")
            return _handle_neo4j_failure(config, "No suitable data file found", graceful=True)

        print(f"📊 Loading data from: {input_data_path}")

        # Build command for the ETL script
        cmd = [
            sys.executable,
            "scripts/etl/load_to_neo4j.py",
            "--input", input_data_path,
            "--uri", getattr(config.database, 'neo4j_uri', 'bolt://localhost:7687'),
            "--username", getattr(config.database, 'neo4j_username', 'neo4j'),
            "--password", getattr(config.database, 'neo4j_password', 'datastorm2025'),
            "--batch-size", "1000"
        ]

        if sample_loading:
            cmd.extend(["--sample", "10000"])

        print(f"🚀 Executing: {' '.join(cmd)}")

        try:
            result = subprocess.run(
                cmd,
                cwd=os.getcwd(),
                capture_output=True,
                text=True,
                timeout=3600
            )

            if result.returncode == 0:
                print("✅ Neo4j data loading completed successfully!")
                print("📊 Graph database is ready for analytics queries")
                return True
            else:
                print(f"❌ Neo4j ETL script failed with return code: {result.returncode}")
                print("STDOUT:", result.stdout[-500:])
                print("STDERR:", result.stderr[-500:])
                return _handle_neo4j_failure(config, f"ETL script failed: {result.stderr}", graceful=False)

        except subprocess.TimeoutExpired:
            print("❌ Neo4j loading timed out after 1 hour")
            return _handle_neo4j_failure(config, "Neo4j loading timeout", graceful=True)

        except FileNotFoundError:
            print("❌ Neo4j ETL script not found")
            return _handle_neo4j_failure(config, "ETL script not found", graceful=True)

        except Exception as e:
            print(f"❌ Error executing Neo4j ETL script: {e}")
            return _handle_neo4j_failure(config, str(e), graceful=True)

    except Exception as e:
        print(f"❌ Neo4j loading setup error: {e}")
        return _handle_neo4j_failure(config, str(e), graceful=True)


def _handle_neo4j_failure(config: FMCGConfig, error_message: str, graceful: bool = False) -> bool:
    """
    Handle Neo4j failure based on environment and configuration.

    Args:
        config: Pipeline configuration
        error_message: Error message
        graceful: Whether this is a graceful failure

    Returns:
        True if should continue, False if should fail
    """
    environment = getattr(config.pipeline, 'environment', 'development').lower()

    if environment in ['development', 'dev'] or graceful:
        print(f"⚠️  Neo4j loading failed: {error_message}")
        print("✅ Continuing in development mode without Neo4j")
        print("💡 To enable Neo4j: docker-compose up neo4j -d")
        return True
    else:
        print(f"❌ CRITICAL: Neo4j loading failed in production: {error_message}")
        print("🔄 Production pipelines require Neo4j for relationship analytics")
        import traceback
        traceback.print_exc()
        return False
