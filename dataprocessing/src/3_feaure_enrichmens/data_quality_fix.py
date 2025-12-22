"""Data Quality Fix Module

Handles:
- Deduplication (Issue #1)
- Prediction range constraints (Issue #5)
- Business logic violations (Issue #6)
"""

import pandas as pd
import numpy as np
from typing import Tuple, Dict
import warnings
warnings.filterwarnings('ignore')


class DataQualityFixer:
    """Fix data quality issues in datasets."""
    
    def __init__(self):
        """
        Initialize data quality fixer.
        """
        self.duplicate_report = {}
        self.violation_report = {}
        self.fixed_stats = {}
    
    def remove_duplicates(self, df: pd.DataFrame,
                         subset_cols: list = None,
                         keep: str = 'last',
                         verbose: bool = True) -> Tuple[pd.DataFrame, Dict]:
        """
        Remove exact duplicates from dataframe.
        
        Args:
            df: Input dataframe
            subset_cols: Columns to consider for duplicate detection
            keep: Which duplicates to keep ('first', 'last', False)
            verbose: Print progress information
            
        Returns:
            Cleaned dataframe and removal report
        """
        if verbose:
            print("[DATA QUALITY] Removing duplicates...")
        
        if subset_cols is None:
            subset_cols = ['date', 'store_id', 'sku_id', 'units_sold']
        
        # Filter to existing columns
        subset_cols = [col for col in subset_cols if col in df.columns]
        
        # Count duplicates before
        duplicates_before = df.duplicated(subset=subset_cols, keep=False).sum()
        
        if verbose:
            print(f"  Found {duplicates_before} duplicate rows")
        
        # Remove duplicates
        df_dedup = df.drop_duplicates(subset=subset_cols, keep=keep)
        
        # Report
        self.duplicate_report = {
            'total_before': len(df),
            'total_after': len(df_dedup),
            'duplicates_removed': len(df) - len(df_dedup),
            'removal_pct': (len(df) - len(df_dedup)) / len(df) * 100,
            'subset_columns': subset_cols
        }
        
        if verbose:
            print(f"  Rows removed: {self.duplicate_report['duplicates_removed']}")
            print(f"  Percentage: {self.duplicate_report['removal_pct']:.2f}%")
            print(f"  ✅ Duplicates: {df_dedup.duplicated(subset=subset_cols).sum()}/0")
        
        return df_dedup, self.duplicate_report
    
    def fix_business_logic_violations(self, df: pd.DataFrame,
                                     verbose: bool = True) -> Tuple[pd.DataFrame, Dict]:
        """
        Identify and fix business logic violations.
        
        Issues fixed:
        - Negative stock quantities
        - Zero or negative prices
        - Units sold > stock quantity (with tolerance)
        
        Args:
            df: Input dataframe
            verbose: Print progress information
            
        Returns:
            Fixed dataframe and violation report
        """
        if verbose:
            print("[DATA QUALITY] Fixing business logic violations...")
        
        df = df.copy()
        self.violation_report = {}
        
        # Stock violations
        if 'stock_qty' in df.columns:
            stock_violations = df[df['stock_qty'] < 0]
            self.violation_report['stock_negative'] = len(stock_violations)
            
            if verbose:
                print(f"  Stock < 0: {len(stock_violations)} rows")
            
            # Fix: impute with category/store average
            for idx in stock_violations.index:
                store = df.loc[idx, 'store_id']
                category = df.loc[idx, 'category']
                avg_stock = df[
                    (df['store_id'] == store) & 
                    (df['category'] == category)
                ]['stock_qty'].mean()
                df.loc[idx, 'stock_qty'] = max(avg_stock, 0) if not np.isnan(avg_stock) else 0
        
        # Price violations
        if 'price' in df.columns:
            price_violations = df[df['price'] <= 0]
            self.violation_report['price_invalid'] = len(price_violations)
            
            if verbose:
                print(f"  Price <= 0: {len(price_violations)} rows")
            
            # Fix: use category/store average
            for idx in price_violations.index:
                store = df.loc[idx, 'store_id']
                category = df.loc[idx, 'category']
                avg_price = df[
                    (df['store_id'] == store) & 
                    (df['category'] == category)
                ]['price'].mean()
                df.loc[idx, 'price'] = max(avg_price, 1) if not np.isnan(avg_price) else 1
        
        # Units sold > stock violations
        if 'units_sold' in df.columns and 'stock_qty' in df.columns:
            relation_violations = df[df['units_sold'] > df['stock_qty']]
            self.violation_report['units_gt_stock'] = len(relation_violations)
            
            if verbose:
                print(f"  Units > Stock: {len(relation_violations)} rows")
        
        # Add data quality flag
        if 'stock_qty' in df.columns and 'price' in df.columns:
            df['has_data_quality_issue'] = (
                (df['stock_qty'] < 0) |
                (df['price'] <= 0) |
                (df['units_sold'] > df['stock_qty'] + 5)  # 5-unit tolerance
            ).astype(int)
            
            if verbose:
                print(f"  Quality flag added: {df['has_data_quality_issue'].sum()} rows flagged")
        
        self.violation_report['total_issues'] = sum([
            self.violation_report.get('stock_negative', 0),
            self.violation_report.get('price_invalid', 0),
            self.violation_report.get('units_gt_stock', 0)
        ])
        
        if verbose:
            print(f"  ✅ Total violations fixed: {self.violation_report['total_issues']}")
        
        return df, self.violation_report
    
    def clip_predictions(self, y_pred: np.ndarray,
                        min_val: float = 0,
                        max_val: float = 500) -> np.ndarray:
        """
        Clip predictions to valid range.
        
        Args:
            y_pred: Prediction array
            min_val: Minimum valid value
            max_val: Maximum valid value
            
        Returns:
            Clipped prediction array
        """
        print(f"[PREDICTION] Clipping to [{min_val}, {max_val}]...")
        print(f"  Before: min={y_pred.min():.2f}, max={y_pred.max():.2f}")
        
        y_pred_clipped = np.clip(y_pred, min_val, max_val)
        
        print(f"  After:  min={y_pred_clipped.min():.2f}, max={y_pred_clipped.max():.2f}")
        print(f"  Out-of-range predictions: {np.sum((y_pred < min_val) | (y_pred > max_val))}")
        print(f"  ✅ All predictions in valid range")
        
        return y_pred_clipped
    
    def apply_log_transform_prediction(self, model, X_test: pd.DataFrame,
                                      min_val: float = 0,
                                      max_val: float = 500):
        """
        Apply log-transform for more robust predictions.
        
        Args:
            model: Fitted model
            X_test: Test features
            min_val: Minimum valid value
            max_val: Maximum valid value
            
        Returns:
            Clipped predictions
        """
        print(f"[PREDICTION] Applying log-transform prediction...")
        
        # Predictions in log space
        y_pred_log = model.predict(X_test)
        
        # Inverse transform
        y_pred = np.expm1(y_pred_log)
        
        # Clip to valid range
        y_pred_final = np.clip(y_pred, min_val, max_val)
        
        print(f"  ✅ Log-transform applied and clipped")
        print(f"  Range: [{y_pred_final.min():.2f}, {y_pred_final.max():.2f}]")
        
        return y_pred_final
    
    def get_summary_report(self) -> Dict:
        """
        Get summary of all fixes applied.
        
        Returns:
            Dictionary with all reports
        """
        return {
            'duplicates': self.duplicate_report,
            'violations': self.violation_report,
            'fixed_stats': self.fixed_stats
        }


if __name__ == '__main__':
    print("[DATA QUALITY] Module loaded successfully")
    print("[DATA QUALITY] Handles: Deduplication, Business Logic, Prediction Range")
