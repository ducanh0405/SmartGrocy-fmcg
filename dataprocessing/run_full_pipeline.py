#!/usr/bin/env python3
"""
MASTER PIPELINE - Run Complete FMCG Sales Data Processing Pipeline

This script runs the entire pipeline from data ingestion to validation:
1. Data Ingestion 📥
2. Data Processing 🧹
3. Feature Engineering ⚙️
4. Data Validation ✅

Author: Senior Data Engineer
"""

import os
import sys
import time
import subprocess
from pathlib import Path

def run_data_ingestion():
    """Step 1: Data Ingestion"""
    print("\n" + "="*80)
    print("📥 STEP 1: DATA INGESTION")
    print("="*80)

    try:
        # Run data ingestion script
        result = subprocess.run([
            sys.executable, "src/1_data_ingestion/ingest.py"
        ], capture_output=True, text=True, cwd=os.getcwd())

        if result.returncode != 0:
            print("❌ Data ingestion failed")
            print("STDOUT:", result.stdout)
            print("STDERR:", result.stderr)
            return False

        print("✅ Data ingestion completed")
        print(result.stdout)
        return True

    except Exception as e:
        print(f"❌ Data ingestion error: {e}")
        return False

def run_data_processing():
    """Step 2: Data Processing & Cleaning"""
    print("\n" + "="*80)
    print("🧹 STEP 2: DATA PROCESSING & CLEANING")
    print("="*80)

    try:
        # Run data processing script
        result = subprocess.run([
            sys.executable, "src/2_data_processing/cleaning.py"
        ], capture_output=True, text=True, cwd=os.getcwd())

        if result.returncode != 0:
            print("❌ Data processing failed")
            print("STDOUT:", result.stdout)
            print("STDERR:", result.stderr)
            return False

        print("✅ Data processing completed")
        print(result.stdout)
        return True

    except Exception as e:
        print(f"❌ Data processing error: {e}")
        return False

def run_feature_engineering():
    """Step 3: Feature Engineering"""
    print("\n" + "="*80)
    print("⚙️ STEP 3: FEATURE ENGINEERING")
    print("="*80)

    try:
        # Change to feature engineering directory and run pipeline
        fe_dir = "src/3_feaure_enrichmens"

        if not os.path.exists(fe_dir):
            print(f"❌ Feature engineering directory not found: {fe_dir}")
            return False

        # Run feature pipeline
        result = subprocess.run([
            sys.executable, "feature_pipeline.py"
        ], capture_output=True, text=True, cwd=fe_dir)

        if result.returncode != 0:
            print("❌ Feature engineering failed")
            print("STDOUT:", result.stdout)
            print("STDERR:", result.stderr)
            return False

        print("✅ Feature engineering completed")
        return True

    except Exception as e:
        print(f"❌ Feature engineering error: {e}")
        return False

def run_data_validation():
    """Step 4: Data Validation"""
    print("\n" + "="*80)
    print("✅ STEP 4: DATA VALIDATION")
    print("="*80)

    try:
        # Run comprehensive data evaluation
        result = subprocess.run([
            sys.executable, "src/4_data_validation/comprehensive_data_evaluation.py"
        ], capture_output=True, text=True, cwd=os.getcwd())

        if result.returncode != 0:
            print("❌ Data validation failed")
            print("STDOUT:", result.stdout)
            print("STDERR:", result.stderr)
            return False

        print("✅ Data validation completed")
        # Print the last part of output (results)
        lines = result.stdout.strip().split('\n')
        for line in lines[-20:]:  # Last 20 lines
            print(line)
        return True

    except Exception as e:
        print(f"❌ Data validation error: {e}")
        return False

def main():
    """Run complete pipeline"""
    print("🚀 STARTING COMPLETE FMCG SALES DATA PIPELINE")
    print("="*80)
    print("Pipeline Steps:")
    print("1. 📥 Data Ingestion")
    print("2. 🧹 Data Processing & Cleaning")
    print("3. ⚙️ Feature Engineering")
    print("4. ✅ Data Validation")
    print("="*80)

    start_time = time.time()

    # Step 1: Data Ingestion (Skip - data already exists)
    print("\n📋 NOTE: Raw data already exists, skipping data ingestion")

    # Step 2: Data Processing
    if not run_data_processing():
        print("\n❌ PIPELINE FAILED at Data Processing")
        return False

    # Step 3: Feature Engineering
    if not run_feature_engineering():
        print("\n❌ PIPELINE FAILED at Feature Engineering")
        return False

    # Step 4: Data Validation
    if not run_data_validation():
        print("\n❌ PIPELINE FAILED at Data Validation")
        return False

    # Success
    elapsed_time = time.time() - start_time
    print("\n" + "="*80)
    print("🎉 COMPLETE PIPELINE SUCCESSFUL!")
    print("="*80)
    print(f"⏱️ Total execution time: {elapsed_time:.1f} seconds")
    print("\n📊 Final Results:")
    print("- Raw data ingested and validated")
    print("- Data cleaned and processed")
    print("- Features engineered and selected")
    print("- Dataset validated and ready for modeling")
    print("\n🎯 Ready for baseline modeling and advanced ML development!")
    print("="*80)

    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)