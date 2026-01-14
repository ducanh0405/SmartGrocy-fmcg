"""
Data Quality Engineering Pipeline for FMCG Sales Data

This module provides comprehensive data cleaning and quality assurance following
the workflow: Profiling → Cleaning → QA → Baseline Modeling

This is the main coordinator module that orchestrates the cleaning process
using the specialized modules: cleaning.py, normalization.py, and outlier_handling.py
"""

import os

# Import the specialized modules with absolute paths
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from cleaning import DataCleaner
    from normalization import DataNormalizer
    from outlier_handling import OutlierTreatmentEngine

    print("Successfully imported data processing modules")
except ImportError as e:
    print(f"Error importing data processing modules: {e}")

    # Create dummy classes to prevent crashes
    class DataCleaner:
        def __init__(self, path):
            self.data_path = Path(path)

        def load_data(self):
            print(f"Dummy DataCleaner: Would load from {self.data_path}")
            return None

        def profile_data(self):
            return {}

        def clean_data_types(self):
            return None

    class DataNormalizer:
        def __init__(self):
            pass

        def normalize_data(self, df):
            return df

    class OutlierTreatmentEngine:
        def __init__(self):
            pass

        def treat_outliers(self, df):
            return df


class FMCGDataCleaner:
    """
    Main coordinator class for FMCG data quality engineering pipeline.

    Orchestrates the complete data cleaning workflow:
    1. Data Loading & Profiling (DataCleaner)
    2. Data Type Cleaning & Missing Values (DataCleaner)
    3. Outlier Treatment & Normalization (DataNormalizer)
    4. Validation & Baseline Modeling (DataNormalizer)
    """

    def __init__(self, data_path: Optional[str] = None):
        """
        Initialize the data cleaning coordinator.

        Args:
            data_path: Path to the data file (optional, can be set later)
        """
        self.data_path = (
            data_path or "data/sample/sample_fmcg_sales_1percent_timebased.csv"
        )

        # Initialize sub-components
        try:
            self.data_cleaner = DataCleaner(self.data_path)
            self.data_normalizer = None  # Will be initialized later with cleaned data
            print("Data processing components initialized successfully")
        except Exception as e:
            print(f"Error initializing data processing components: {e}")
            raise

        # Results storage
        self.raw_df = None
        self.clean_df = None
        self.normalized_df = None
        self.data_profile = {}
        self.validation_results = {}
        self.baseline_results = {}
        self.outlier_treatment_results = {}

    def load_and_profile_data(self) -> bool:
        """
        Phase 1: Load data and perform initial profiling.

        Returns:
            bool: True if successful, False otherwise
        """
        print("=" * 70)
        print("PHASE 1: DATA INGESTION & PROFILING")
        print("=" * 70)

        try:
            # Load data using DataCleaner
            print(f"   Loading data from path: {self.data_path}")
            self.raw_df = self.data_cleaner.load_data()
            if self.raw_df is None:
                print(" Data loading returned None")
                print(f"   DataCleaner path: {self.data_cleaner.data_path}")
                return False

            print(f" Data loaded successfully: {self.raw_df.shape}")

            # Profile data
            self.data_profile = self.data_cleaner.profile_data()
            if not self.data_profile:
                return False

            print(" Phase 1 completed successfully")
            return True

        except Exception as e:
            print(f" Error in Phase 1: {e}")
            return False

    def clean_data_types_and_missing(self) -> bool:
        """
        Phase 2: Clean data types and handle missing values.

        Returns:
            bool: True if successful, False otherwise
        """
        print("\n" + "=" * 70)
        print("PHASE 2: DATA TYPE CLEANING & MISSING VALUE HANDLING")
        print("=" * 70)

        try:
            # Clean data types and handle missing values
            self.clean_df = self.data_cleaner.clean_data_types()
            if self.clean_df is None:
                return False

            # Validate cleaning results
            self.validation_results = self.data_cleaner.validate_cleaning()
            if not self.validation_results:
                return False

            print(" Phase 2 completed successfully")
            return True

        except Exception as e:
            print(f" Error in Phase 2: {e}")
            return False

        except Exception as e:
            print(f" Error in Phase 2: {e}")
            return False

    def apply_normalization_and_outliers(self) -> bool:
        """
        Phase 3: Apply outlier treatment and normalization.

        Returns:
            bool: True if successful, False otherwise
        """
        print("\n" + "=" * 70)
        print("PHASE 3: OUTLIER TREATMENT & NORMALIZATION")
        print("=" * 70)

        try:
            # Check if clean_df is available
            if self.clean_df is None:
                print(" Clean data not available for normalization")
                return False

            # Initialize normalizer with cleaned data
            self.data_normalizer = DataNormalizer(self.clean_df)

            # Apply outlier treatment and normalization
            self.normalized_df = self.data_normalizer.apply_outlier_treatment()
            if self.normalized_df is None:
                return False

            # Store outlier treatment results
            self.outlier_treatment_results = (
                self.data_normalizer.outlier_treatment_results
            )

            print(" Phase 3 completed successfully")
            return True

        except Exception as e:
            print(f" Error in Phase 3: {e}")
            return False

    def run_baseline_modeling(self) -> bool:
        """
        Phase 4: Run baseline modeling for quality assessment.

        Returns:
            bool: True if successful, False otherwise
        """
        print("\n" + "=" * 70)
        print("PHASE 4: BASELINE MODELING & QUALITY ASSESSMENT")
        print("=" * 70)

        try:
            if self.data_normalizer is None:
                print(" Normalizer not initialized")
                return False

            # Run baseline modeling
            self.baseline_results = self.data_normalizer.run_baseline_modeling()
            if not self.baseline_results:
                return False

            print(" Phase 4 completed successfully")
            return True

        except Exception as e:
            print(f" Error in Phase 4: {e}")
            return False

    def create_comprehensive_report(self) -> Dict[str, Any]:
        """
        Create comprehensive data quality report.

        Returns:
            Dict containing complete quality assessment report
        """
        print("\n" + "=" * 70)
        print("FINAL REPORT: COMPREHENSIVE DATA QUALITY ASSESSMENT")
        print("=" * 70)

        report = {
            "timestamp": datetime.now().isoformat(),
            "data_path": self.data_path,
            "phases_completed": [],
            "data_characteristics": {},
            "quality_assessment": {},
            "transformations_applied": [],
            "recommendations": [],
        }

        # Record completed phases
        if self.raw_df is not None:
            report["phases_completed"].append("data_loading")
        if self.data_profile:
            report["phases_completed"].append("profiling")
        if self.clean_df is not None:
            report["phases_completed"].append("data_cleaning")
        if self.normalized_df is not None:
            report["phases_completed"].append("normalization")
        if self.baseline_results:
            report["phases_completed"].append("baseline_modeling")

        # Data characteristics
        report["data_characteristics"] = {
            "original_shape": self.raw_df.shape if self.raw_df is not None else None,
            "cleaned_shape": self.clean_df.shape if self.clean_df is not None else None,
            "normalized_shape": self.normalized_df.shape
            if self.normalized_df is not None
            else None,
            "data_quality_issues": self.data_profile.get("data_quality_issues", []),
            "validation_results": self.validation_results,
        }

        # Quality assessment from baseline results
        if self.baseline_results and "quality_assessment" in self.baseline_results:
            qa = self.baseline_results["quality_assessment"]
            report["quality_assessment"] = {
                "overall_rating": qa.get("assessment", "UNKNOWN"),
                "improvement_over_baseline": qa.get("improvement_over_dummy", 0),
                "recommendation": qa.get("recommendation", ""),
            }

        # Transformations applied
        transformations = []

        # Data cleaning transformations
        if self.validation_results and "validation_checks" in self.validation_results:
            transformations.extend(
                [
                    check
                    for check in self.validation_results["validation_checks"]
                    if "" in check
                ]
            )

        # Outlier treatment transformations
        if (
            self.outlier_treatment_results
            and "engine_log" in self.outlier_treatment_results
        ):
            transformations.extend(self.outlier_treatment_results["engine_log"])

        # Baseline modeling
        if self.baseline_results:
            transformations.append("Applied baseline modeling for quality assessment")

        report["transformations_applied"] = transformations

        # Generate recommendations
        recommendations = []

        # From baseline results
        if self.baseline_results and "quality_assessment" in self.baseline_results:
            rec = self.baseline_results["quality_assessment"].get("recommendation", "")
            if rec:
                recommendations.append(rec)

        # From data quality issues
        issues = self.data_profile.get("data_quality_issues", [])
        critical_issues = [issue for issue in issues if "" in issue]
        if critical_issues:
            recommendations.append(
                f"Address {len(critical_issues)} critical data quality issues"
            )

        # From validation
        if self.validation_results and "validation_checks" in self.validation_results:
            failed_checks = [
                check
                for check in self.validation_results["validation_checks"]
                if "" in check
            ]
            if failed_checks:
                recommendations.append(
                    f"Review {len(failed_checks)} validation failures"
                )

        report["recommendations"] = recommendations

        # Print summary
        print("\n EXECUTION SUMMARY")
        print(f"   Phases completed: {len(report['phases_completed'])}/5")
        print(
            f"   Data quality issues: {len(report['data_characteristics']['data_quality_issues'])}"
        )
        print(f"   Transformations applied: {len(transformations)}")
        print(f"   Recommendations: {len(recommendations)}")

        if report["quality_assessment"]:
            qa = report["quality_assessment"]
            print(f"\n QUALITY ASSESSMENT: {qa.get('overall_rating', 'UNKNOWN')}")
            print(".1%")

        if recommendations:
            print("\n RECOMMENDATIONS:")
            for rec in recommendations:
                print(f"   • {rec}")

        return report

    def save_cleaned_data(self, output_path: Optional[str] = None) -> bool:
        """
        Save the cleaned and normalized data.

        Args:
            output_path: Custom output path (optional)

        Returns:
            bool: True if successful, False otherwise
        """
        if self.normalized_df is None:
            print(" No normalized data to save")
            return False

        # Determine output path
        if output_path is None:
            if "1M_rows" in self.data_path:
                output_path = "data/2_cleaned/fmcg_sales_3years_1M_cleaned.parquet"
            else:
                output_path = "data/2_cleaned/fmcg_sales_cleaned.parquet"

        try:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            self.normalized_df.write_parquet(output_path)
            print(f" Cleaned data saved to: {output_path}")
            print(f"   Shape: {self.normalized_df.shape}")
            return True
        except Exception as e:
            print(f" Error saving data: {e}")
            return False

    def run_complete_pipeline(self) -> Dict[str, Any]:
        """
        Run the complete data quality engineering pipeline.

        Returns:
            Dict containing comprehensive quality report
        """
        print(" FMCG DATA QUALITY ENGINEERING PIPELINE")
        print("=" * 70)

        success = True

        # Execute all phases
        if not self.load_and_profile_data():
            success = False

        if success and not self.clean_data_types_and_missing():
            success = False

        if success and not self.apply_normalization_and_outliers():
            success = False

        if success and not self.run_baseline_modeling():
            success = False

        # Generate final report
        report = self.create_comprehensive_report()

        # Save cleaned data
        if success and self.normalized_df is not None:
            self.save_cleaned_data()

        print("\n PIPELINE EXECUTION COMPLETED")
        print(f"   Status: {'SUCCESS' if success else 'PARTIAL SUCCESS'}")
        print(
            f"   Final data shape: {self.normalized_df.shape if self.normalized_df is not None else 'N/A'}"
        )

        return report


def main():
    """Main execution function for backward compatibility."""
    print(" FMCG Data Quality Engineering Pipeline")
    print("=========================================")

    # Initialize coordinator
    cleaner = FMCGDataCleaner()

    # Run complete pipeline
    report = cleaner.run_complete_pipeline()

    print("\n Pipeline execution completed!")


if __name__ == "__main__":
    # Entry point: Run the pipeline end-to-end with clear separators
    main()
