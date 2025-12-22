#!/usr/bin/env python3
"""
Complete Feature Engineering Pipeline for FMCG Sales Data

This script runs the complete feature engineering pipeline from WORKSTREAM 1 to 6:
1. Temporal Features
2. Aggregated Features
3. Exogenous Features
4. Promotional Features
5. Interaction Features
6. Feature Selection & Quality

Input: Raw/cleaned data
Output: Selected features saved to data/3_features/
"""

import polars as pl
import sys
import os
from pathlib import Path
from typing import Optional
import warnings
warnings.filterwarnings('ignore')

# Add src to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    # Import workstream modules from current directory
    import importlib.util

    def load_ws_module(ws_num):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        spec = importlib.util.spec_from_file_location(
            f"WS{ws_num}",
            os.path.join(current_dir, f"WS{ws_num}.py")
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    WS1 = load_ws_module(1)
    WS2 = load_ws_module(2)
    WS3 = load_ws_module(3)
    WS4 = load_ws_module(4)
    WS5 = load_ws_module(5)
    WS6 = load_ws_module(6)

    TemporalFeatureEnrichment = WS1.TemporalFeatureEnrichment
    AggregatedFeatureEnrichment = WS2.AggregatedFeatureEnrichment
    ExogenousFeatureEnrichment = WS3.ExogenousFeatureEnrichment
    PromotionalFeatureEnrichment = WS4.PromotionalFeatureEnrichment
    InteractionFeatureEnrichment = WS5.InteractionFeatureEnrichment
    FeatureSelector = WS6.FeatureSelector

    class FMCGFeaturePipeline:
        """Complete feature engineering pipeline for FMCG data."""

        def __init__(self, input_path: str = "../../data/2_cleaned/fmcg_sales_cleaned.parquet",
                     output_dir: str = "../../data/3_features",
                     target_column: str = "units_sold"):

            self.input_path = input_path
            self.output_dir = output_dir
            self.target_column = target_column

            # Initialize workstreams
            self.ws1 = TemporalFeatureEnrichment()
            self.ws2 = AggregatedFeatureEnrichment()
            self.ws3 = ExogenousFeatureEnrichment()
            self.ws4 = PromotionalFeatureEnrichment()
            self.ws5 = InteractionFeatureEnrichment()
            self.ws6 = FeatureSelector()

            # Pipeline state
            self.raw_data = None
            self.ws1_features = None
            self.ws2_features = None
            self.ws3_features = None
            self.ws4_features = None
            self.ws5_features = None
            self.final_features = None

        def load_data(self) -> bool:
            """Load input data."""
            print("[START] Starting FMCG Feature Engineering Pipeline")
            print("=" * 50)

            if not os.path.exists(self.input_path):
                print(f"[ERROR] Input file not found: {self.input_path}")
                return False

            print(f"Loading data from: {self.input_path}")
            self.raw_data = pl.read_parquet(self.input_path)
            print(f"[OK] Loaded {self.raw_data.shape[0]:,} rows × {self.raw_data.shape[1]} columns")

            return True

        def run_workstream_1(self) -> bool:
            """Run Temporal Features (WS1)."""
            print("\n[TIME] WORKSTREAM 1: Temporal Features")
            print("-" * 40)

            if self.raw_data is None:
                print("[ERROR] No data loaded")
                return False

            try:
                self.ws1_features = self.ws1.create_all_temporal_features(self.raw_data)
                print(f"[OK] Created {self.ws1_features.shape[1]} temporal features")
                return True
            except Exception as e:
                print(f"[ERROR] WS1 failed: {e}")
                return False

        def run_workstream_2(self) -> bool:
            """Run Aggregated Features (WS2)."""
            print("\n[STATS] WORKSTREAM 2: Aggregated Features")
            print("-" * 40)

            if self.ws1_features is None:
                print("[ERROR] WS1 features not available")
                return False

            try:
                self.ws2_features = self.ws2.create_all_aggregated_features(self.ws1_features)
                print(f"[OK] Created {self.ws2_features.shape[1]} aggregated features")
                return True
            except Exception as e:
                print(f"[ERROR] WS2 failed: {e}")
                return False

        def run_workstream_3(self) -> bool:
            """Run Exogenous Features (WS3)."""
            print("\n[WEATHER] WORKSTREAM 3: Exogenous Features")
            print("-" * 40)

            if self.ws2_features is None:
                print("[ERROR] WS2 features not available")
                return False

            try:
                self.ws3_features = self.ws3.create_all_exogenous_features(self.ws2_features)
                print(f"[OK] Created {self.ws3_features.shape[1]} exogenous features")
                return True
            except Exception as e:
                print(f"[ERROR] WS3 failed: {e}")
                return False

        def run_workstream_4(self) -> bool:
            """Run Promotional Features (WS4)."""
            print("\n[PROMO] WORKSTREAM 4: Promotional Features")
            print("-" * 40)

            if self.ws3_features is None:
                print("[ERROR] WS3 features not available")
                return False

            try:
                self.ws4_features = self.ws4.create_all_promotional_features(self.ws3_features)
                print(f"[OK] Created {self.ws4_features.shape[1]} promotional features")
                return True
            except Exception as e:
                print(f"[ERROR] WS4 failed: {e}")
                return False

        def run_workstream_5(self) -> bool:
            """Run Interaction Features (WS5)."""
            print("\n[INTERACT] WORKSTREAM 5: Interaction Features")
            print("-" * 40)

            if self.ws4_features is None:
                print("[ERROR] WS4 features not available")
                return False

            try:
                self.ws5_features = self.ws5.create_all_interaction_features(self.ws4_features)
                print(f"[OK] Created {self.ws5_features.shape[1]} interaction features")
                return True
            except Exception as e:
                print(f"[ERROR] WS5 failed: {e}")
                return False

        def run_workstream_6(self) -> bool:
            """Run Feature Selection & Quality (WS6)."""
            print("\n[TARGET] WORKSTREAM 6: Feature Selection & Quality")
            print("-" * 50)

            if self.ws5_features is None:
                print("[ERROR] WS5 features not available")
                return False

            try:
                # Initialize with WS5 features
                self.ws6 = FeatureSelector(self.ws5_features)

                # Select features
                selected_df = self.ws6.select_all_features(target_features=100)

                if selected_df is None:
                    print("[ERROR] Feature selection failed")
                    return False

                # Apply scaling
                scaled_df = self.ws6.apply_feature_scaling()

                if scaled_df is None:
                    print("[ERROR] Feature scaling failed")
                    return False

                self.final_features = scaled_df
                print(f"[OK] Final features: {self.final_features.shape[1]} columns")

                # Save results
                success = self.ws6.save_selected_features(
                    output_dir=self.output_dir,
                    filename="final_selected_features.parquet"
                )

                return success

            except Exception as e:
                print(f"[ERROR] WS6 failed: {e}")
                import traceback
                traceback.print_exc()
                return False

        def run_complete_pipeline(self, target_features: int = 100, save_intermediates: bool = False) -> Optional[pl.DataFrame]:
            """Run the complete feature engineering pipeline."""

            # Step 1: Load data
            if not self.load_data():
                return None

            # Step 2: WS1 - Temporal
            if not self.run_workstream_1():
                return None

            # Step 3: WS2 - Aggregated
            if not self.run_workstream_2():
                return None

            # Step 4: WS3 - Exogenous
            if not self.run_workstream_3():
                return None

            # Step 5: WS4 - Promotional
            if not self.run_workstream_4():
                return None

            # Step 6: WS5 - Interaction
            if not self.run_workstream_5():
                return None

            # Step 7: WS6 - Selection & Scaling
            if not self.run_workstream_6():
                return None

            print("\n[OK] Complete feature engineering pipeline successful!")
            return self.final_features

    def main():
        """Main execution function."""
        import argparse

        parser = argparse.ArgumentParser(description='FMCG Feature Engineering Pipeline')
        parser.add_argument('--input', type=str, default='../../data/2_cleaned/fmcg_sales_cleaned.parquet',
                           help='Input data path')
        parser.add_argument('--output', type=str, default='../../data/3_features',
                           help='Output directory')
        parser.add_argument('--target_column', type=str, default='units_sold',
                           help='Target column name')
        parser.add_argument('--target_features', type=int, default=100,
                           help='Target number of features')

        args = parser.parse_args()

        # Initialize pipeline
        pipeline = FMCGFeaturePipeline(
            input_path=args.input,
            output_dir=args.output,
            target_column=args.target_column
        )

        # Run complete pipeline
        result = pipeline.run_complete_pipeline(
            target_features=args.target_features,
            save_intermediates=False
        )

        if result is not None:
            print("\n[SUCCESS] Feature engineering completed!")
            print(f"Final dataset: {result.shape[0]:,} rows × {result.shape[1]} columns")
        else:
            print("\n[ERROR] Feature engineering failed")
            sys.exit(1)

except ImportError as e:
    print(f"[ERROR] Import error: {e}")
    print("Make sure all workstream modules (WS1.py, WS2.py, etc.) exist in the same directory")
    sys.exit(1)


if __name__ == "__main__":
    main()