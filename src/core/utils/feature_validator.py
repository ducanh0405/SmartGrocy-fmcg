"""
Feature consistency validation and alignment utilities.

Ensures feature consistency across train/test splits and prevents
model training failures due to mismatched feature sets.
"""

import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


@dataclass
class FeatureAlignmentReport:
    """Report structure for feature alignment results."""

    total_common_features: int
    features_list: List[str]
    features_only_in_train: List[str]
    features_only_in_test: List[str]
    alignment_successful: bool
    metadata_path: Optional[str] = None


class FeatureValidator:
    """
    Validates and aligns features between train/test splits.

    Ensures consistent feature sets for reliable model training and deployment.
    """

    def __init__(self, logger=None):
        """
        Initialize feature validator.

        Args:
            logger: Optional logger instance for logging operations
        """
        self.logger = logger
        self.train_features = None
        self.test_features = None
        self.feature_metadata = {}

    def validate_and_align(
        self,
        X_train: pd.DataFrame,
        X_test: pd.DataFrame,
        save_metadata: bool = True,
        metadata_dir: str = "reports",
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Validate and align features between train and test datasets.

        Args:
            X_train: Training feature DataFrame
            X_test: Test feature DataFrame
            save_metadata: Whether to save alignment metadata
            metadata_dir: Directory to save metadata files

        Returns:
            Tuple of aligned (X_train_aligned, X_test_aligned) DataFrames
        """
        if self.logger:
            self.logger.info(" FEATURE CONSISTENCY VALIDATION")
            self.logger.info("=" * 80)
        else:
            print("\n FEATURE CONSISTENCY VALIDATION")
            print("=" * 80)

        # Get feature lists
        train_cols = set(X_train.columns)
        test_cols = set(X_test.columns)

        # Store original counts
        self.train_features = list(train_cols)
        self.test_features = list(test_cols)

        # Check counts
        if self.logger:
            self.logger.info(f"Train features: {len(train_cols)}")
            self.logger.info(f"Test features: {len(test_cols)}")
        else:
            print(f"Train features: {len(train_cols)}")
            print(f"Test features: {len(test_cols)}")

        # Find mismatches
        only_in_train = train_cols - test_cols
        only_in_test = test_cols - train_cols
        common_features = train_cols & test_cols

        # Report mismatches
        if only_in_train:
            if self.logger:
                self.logger.warning(f"  Features ONLY in train: {len(only_in_train)}")
                self.logger.warning(
                    f"   {sorted(list(only_in_train))[:10]}..."
                    if len(only_in_train) > 10
                    else f"   {sorted(list(only_in_train))}"
                )
            else:
                print(f"\n  Features ONLY in train: {len(only_in_train)}")
                print(
                    f"   {sorted(list(only_in_train))[:10]}..."
                    if len(only_in_train) > 10
                    else f"   {sorted(list(only_in_train))}"
                )

        if only_in_test:
            if self.logger:
                self.logger.warning(f"  Features ONLY in test: {len(only_in_test)}")
                self.logger.warning(
                    f"   {sorted(list(only_in_test))[:10]}..."
                    if len(only_in_test) > 10
                    else f"   {sorted(list(only_in_test))}"
                )
            else:
                print(f"\n  Features ONLY in test: {len(only_in_test)}")
                print(
                    f"   {sorted(list(only_in_test))[:10]}..."
                    if len(only_in_test) > 10
                    else f"   {sorted(list(only_in_test))}"
                )

        # ALIGNMENT STRATEGY: Use only common features
        if self.logger:
            self.logger.info(f"\n Common features: {len(common_features)}")
        else:
            print(f"\n Common features: {len(common_features)}")

        common_features_list = sorted(list(common_features))

        # Align both datasets
        X_train_aligned = X_train[common_features_list].copy()
        X_test_aligned = X_test[common_features_list].copy()

        # Validate alignment
        alignment_successful = X_train_aligned.shape[1] == X_test_aligned.shape[
            1
        ] and list(X_train_aligned.columns) == list(X_test_aligned.columns)

        # Save metadata
        metadata_path = None
        if save_metadata:
            self.feature_metadata = {
                "total_common_features": len(common_features_list),
                "features_list": common_features_list,
                "features_only_in_train": sorted(list(only_in_train)),
                "features_only_in_test": sorted(list(only_in_test)),
                "alignment_successful": alignment_successful,
                "original_train_features": len(train_cols),
                "original_test_features": len(test_cols),
            }

            # Ensure metadata directory exists
            os.makedirs(metadata_dir, exist_ok=True)
            metadata_path = os.path.join(
                metadata_dir, "feature_alignment_metadata.json"
            )

            with open(metadata_path, "w") as f:
                json.dump(self.feature_metadata, f, indent=2)

            if self.logger:
                self.logger.info(f"\n Feature metadata saved to {metadata_path}")
            else:
                print(f"\n Feature metadata saved to {metadata_path}")

        if alignment_successful:
            if self.logger:
                self.logger.info(
                    f"\n ALIGNED: Both datasets now have {len(common_features_list)} features"
                )
            else:
                print(
                    f"\n ALIGNED: Both datasets now have {len(common_features_list)} features"
                )
        else:
            if self.logger:
                self.logger.error(
                    "\n ALIGNMENT FAILED: Feature sets still inconsistent"
                )
            else:
                print("\n ALIGNMENT FAILED: Feature sets still inconsistent")

        return X_train_aligned, X_test_aligned

    def validate_feature_consistency(
        self, X_train: pd.DataFrame, X_test: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Validate feature consistency without alignment.

        Args:
            X_train: Training feature DataFrame
            X_test: Test feature DataFrame

        Returns:
            Validation results dictionary
        """
        train_cols = set(X_train.columns)
        test_cols = set(X_test.columns)

        common_features = train_cols & test_cols
        only_in_train = train_cols - test_cols
        only_in_test = test_cols - train_cols

        validation_results = {
            "train_feature_count": len(train_cols),
            "test_feature_count": len(test_cols),
            "common_feature_count": len(common_features),
            "features_only_in_train": sorted(list(only_in_train)),
            "features_only_in_test": sorted(list(only_in_test)),
            "is_consistent": len(only_in_train) == 0 and len(only_in_test) == 0,
            "consistency_score": len(common_features)
            / max(len(train_cols), len(test_cols)),
        }

        return validation_results

    def get_alignment_report(self) -> FeatureAlignmentReport:
        """
        Get the latest alignment report.

        Returns:
            FeatureAlignmentReport object
        """
        if not self.feature_metadata:
            return FeatureAlignmentReport(
                total_common_features=0,
                features_list=[],
                features_only_in_train=[],
                features_only_in_test=[],
                alignment_successful=False,
            )

        return FeatureAlignmentReport(
            total_common_features=self.feature_metadata["total_common_features"],
            features_list=self.feature_metadata["features_list"],
            features_only_in_train=self.feature_metadata["features_only_in_train"],
            features_only_in_test=self.feature_metadata["features_only_in_test"],
            alignment_successful=self.feature_metadata["alignment_successful"],
            metadata_path=self.feature_metadata.get("metadata_path"),
        )

    def load_previous_alignment(
        self, metadata_path: str = "reports/feature_alignment_metadata.json"
    ) -> bool:
        """
        Load previously saved alignment metadata.

        Args:
            metadata_path: Path to the metadata JSON file

        Returns:
            True if loaded successfully, False otherwise
        """
        try:
            if os.path.exists(metadata_path):
                with open(metadata_path, "r") as f:
                    self.feature_metadata = json.load(f)

                if self.logger:
                    self.logger.info(
                        f" Loaded previous alignment metadata from {metadata_path}"
                    )
                else:
                    print(f" Loaded previous alignment metadata from {metadata_path}")

                return True
            else:
                if self.logger:
                    self.logger.warning(
                        f"  Alignment metadata not found: {metadata_path}"
                    )
                else:
                    print(f"  Alignment metadata not found: {metadata_path}")

                return False

        except Exception as e:
            if self.logger:
                self.logger.error(f" Error loading alignment metadata: {e}")
            else:
                print(f" Error loading alignment metadata: {e}")

            return False
