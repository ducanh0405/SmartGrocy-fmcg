"""PHASE 1 Execution Script

Orchestrates all Phase 1 tasks:
- Task 1.1: Remove duplicates
- Task 1.2: Add lag features
- Task 1.3: Feature scaling
- Task 1.4: Prediction range fixes
- Task 2.1: Add promotional features
- Task 2.2: Fix business logic
- Task 2.3: Expand expanding features
- Task 2.4: Testing & documentation

Expected outcome: MAPE 0.511 → 0.45 (-12%)
"""

import pandas as pd
import numpy as np
from pathlib import Path
import json
import sys
from typing import Dict, Tuple
import warnings
warnings.filterwarnings('ignore')

# Import custom modules
from lag_features import LagFeatureEngineer
from promotional_features import PromotionalFeatureEngineer
from feature_scaling import FeatureScaler
from data_quality_fix import DataQualityFixer


class Phase1Executor:
    """Execute all Phase 1 tasks for Datastorm project."""
    
    def __init__(self, data_dir: str = None, output_dir: str = None):
        """
        Initialize Phase 1 executor.
        
        Args:
            data_dir: Directory containing input data
            output_dir: Directory for output files
        """
        if data_dir is None:
            data_dir = "../../../data/3_features"
        if output_dir is None:
            output_dir = "../../../data/3_features"
        
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.df = None
        self.phase1_report = {}
        
        print("="*70)
        print("PHASE 1: Data Quality & Feature Foundation Execution")
        print("="*70)
        print(f"Data dir: {self.data_dir}")
        print(f"Output dir: {self.output_dir}")
    
    def load_data(self, filename: str = "final_selected_features.parquet") -> pd.DataFrame:
        """
        Load input data.
        
        Args:
            filename: Input filename
            
        Returns:
            Loaded dataframe
        """
        print("\n[PHASE 1] Loading data...")
        
        data_path = self.data_dir / filename
        
        if not data_path.exists():
            print(f"  ❌ Error: {data_path} not found")
            return None
        
        self.df = pd.read_parquet(data_path)
        
        print(f"  ✅ Loaded: {self.df.shape[0]:,} rows × {self.df.shape[1]} columns")
        print(f"  Memory: {self.df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")
        
        return self.df
    
    def task_1_1_remove_duplicates(self):
        """
        Task 1.1: Remove duplicates
        Expected: 1,620 duplicates removed
        """
        print("\n" + "="*70)
        print("TASK 1.1: Remove Duplicates")
        print("="*70)
        
        fixer = DataQualityFixer()
        self.df, report = fixer.remove_duplicates(self.df, keep='last')
        
        self.phase1_report['task_1_1_duplicates'] = report
        
        return report
    
    def task_1_2_lag_features(self):
        """
        Task 1.2: Add lag features ⭐ CRITICAL
        Expected: 54 → 79 features (+25 lag features)
        """
        print("\n" + "="*70)
        print("TASK 1.2: Add Lag Features ⭐ CRITICAL")
        print("="*70)
        
        engineer = LagFeatureEngineer()
        self.df = engineer.engineer_lag_features(self.df)
        
        # Validate
        validation = engineer.validate_lag_features(self.df)
        print(f"\n[LAG VALIDATION] Total lag features: {validation['total_lag_features']}")
        print(f"[LAG VALIDATION] Max missing %: {validation['max_missing_pct']:.2f}%")
        print(f"[LAG VALIDATION] Avg correlation: {validation['avg_correlation']:.4f}")
        
        self.phase1_report['task_1_2_lag_features'] = validation
        
        return validation
    
    def task_1_3_feature_scaling(self):
        """
        Task 1.3: Implement feature scaling
        Expected: Linear features scaled (mean~0, std~1)
        """
        print("\n" + "="*70)
        print("TASK 1.3: Feature Scaling")
        print("="*70)
        
        scaler = FeatureScaler()
        
        # Identify feature groups
        scaler.identify_feature_groups(self.df)
        
        # Fit and transform
        self.df = scaler.fit_transform(self.df)
        
        # Validate
        validation = scaler.validate_scaling(self.df)
        
        # Save scaler
        scaler.save(str(self.output_dir))
        
        self.phase1_report['task_1_3_scaling'] = validation
        
        return validation
    
    def task_2_1_promotional_features(self):
        """
        Task 2.1: Add promotional features ⭐ CRITICAL
        Expected: 1 → 12+ promotional features
        """
        print("\n" + "="*70)
        print("TASK 2.1: Add Promotional Features ⭐ CRITICAL")
        print("="*70)
        
        engineer = PromotionalFeatureEngineer()
        self.df = engineer.engineer_promotional_features(self.df)
        
        # Validate
        validation = engineer.validate_promo_features(self.df)
        print(f"\n[PROMO VALIDATION] Total promo features: {validation['total_promo_features']}")
        print(f"[PROMO VALIDATION] Avg correlation: {validation['avg_correlation']:.4f}")
        
        self.phase1_report['task_2_1_promotional'] = validation
        
        return validation
    
    def task_2_2_business_logic_fixes(self):
        """
        Task 2.2: Fix business logic violations
        Expected: 0 violations
        """
        print("\n" + "="*70)
        print("TASK 2.2: Fix Business Logic Violations")
        print("="*70)
        
        fixer = DataQualityFixer()
        self.df, report = fixer.fix_business_logic_violations(self.df)
        
        self.phase1_report['task_2_2_business_logic'] = report
        
        return report
    
    def task_2_3_expanding_features(self):
        """
        Task 2.3: Expand expanding features
        Expected: 2/3 → 3/3 expanding features
        """
        print("\n" + "="*70)
        print("TASK 2.3: Expand Expanding Features")
        print("="*70)
        
        print("[EXPANDING] Creating cumulative features...")
        
        # Cumulative sales
        self.df['cumulative_sales'] = (
            self.df.groupby(['store_id', 'sku_id'])['units_sold']
            .expanding()
            .sum()
            .reset_index(drop=True)
        )
        print("  ✅ cumulative_sales")
        
        # Cumulative revenue
        if 'gross_sales' in self.df.columns:
            self.df['cumulative_revenue'] = (
                self.df.groupby(['store_id', 'sku_id'])['gross_sales']
                .expanding()
                .sum()
                .reset_index(drop=True)
            )
            print("  ✅ cumulative_revenue")
        
        # Cumulative std
        self.df['cumulative_sales_std'] = (
            self.df.groupby(['store_id', 'sku_id'])['units_sold']
            .expanding()
            .std()
            .reset_index(drop=True)
        )
        print("  ✅ cumulative_sales_std")
        
        # Trend slope
        def expanding_slope(series):
            slopes = []
            for i in range(1, len(series)):
                if i > 1:
                    x = np.arange(i)
                    y = series[:i].values
                    if len(y) > 1 and not np.all(np.isnan(y)):
                        y_valid = y[~np.isnan(y)]
                        if len(y_valid) > 1:
                            slope = np.polyfit(np.arange(len(y_valid)), y_valid, 1)[0]
                            slopes.append(slope)
                        else:
                            slopes.append(np.nan)
                    else:
                        slopes.append(np.nan)
                else:
                    slopes.append(np.nan)
            return [np.nan] + slopes
        
        self.df['cumulative_trend_slope'] = (
            self.df.groupby(['store_id', 'sku_id'])['units_sold']
            .apply(expanding_slope)
            .reset_index(drop=True)
        )
        print("  ✅ cumulative_trend_slope")
        
        expanding_features = [col for col in self.df.columns if 'cumulative' in col or 'trend_slope' in col]
        report = {
            'expanding_features_count': len(expanding_features),
            'features': expanding_features
        }
        
        self.phase1_report['task_2_3_expanding'] = report
        
        return report
    
    def generate_phase1_report(self):
        """
        Generate final Phase 1 completion report.
        """
        print("\n" + "="*70)
        print("PHASE 1 COMPLETION REPORT")
        print("="*70)
        
        report = {
            'timestamp': pd.Timestamp.now().isoformat(),
            'dataset': {
                'shape': self.df.shape,
                'memory_mb': float(self.df.memory_usage(deep=True).sum() / 1024**2),
                'missing_values': int(self.df.isnull().sum().sum()),
                'duplicates': int(self.df.duplicated().sum())
            },
            'features': {
                'total': self.df.shape[1],
                'lag': sum(1 for col in self.df.columns if 'lag' in col.lower()),
                'promotional': sum(1 for col in self.df.columns if 'promo' in col.lower() or 'discount' in col.lower()),
                'expanding': sum(1 for col in self.df.columns if 'cumulative' in col.lower())
            },
            'tasks': self.phase1_report
        }
        
        print(f"\n📊 DATASET METRICS:")
        print(f"  Shape: {report['dataset']['shape']}")
        print(f"  Memory: {report['dataset']['memory_mb']:.1f} MB")
        print(f"  Missing: {report['dataset']['missing_values']}")
        print(f"  Duplicates: {report['dataset']['duplicates']}")
        
        print(f"\n📝 FEATURE METRICS:")
        print(f"  Total features: {report['features']['total']}")
        print(f"  Lag features: {report['features']['lag']}")
        print(f"  Promotional: {report['features']['promotional']}")
        print(f"  Expanding: {report['features']['expanding']}")
        
        print(f"\n✅ PHASE 1 STATUS: COMPLETE")
        print(f"  Target MAPE: 0.511 → 0.45 (-12%)")
        
        # Save report
        report_path = self.output_dir / 'phase1_completion_report.json'
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"\n  Report saved: {report_path}")
        
        return report
    
    def save_output(self, filename: str = "phase1_processed_data.parquet"):
        """
        Save processed data.
        
        Args:
            filename: Output filename
        """
        print("\n[PHASE 1] Saving output data...")
        
        output_path = self.output_dir / filename
        self.df.to_parquet(output_path)
        
        print(f"  ✅ Saved: {output_path}")
        print(f"  Size: {self.df.shape[0]:,} rows × {self.df.shape[1]} columns")
    
    def execute_all(self):
        """
        Execute all Phase 1 tasks in sequence.
        """
        try:
            # Load data
            self.load_data()
            
            # Task 1.1: Remove duplicates
            self.task_1_1_remove_duplicates()
            
            # Task 1.2: Add lag features
            self.task_1_2_lag_features()
            
            # Task 1.3: Feature scaling
            self.task_1_3_feature_scaling()
            
            # Task 2.1: Add promotional features
            self.task_2_1_promotional_features()
            
            # Task 2.2: Fix business logic
            self.task_2_2_business_logic_fixes()
            
            # Task 2.3: Expand expanding features
            self.task_2_3_expanding_features()
            
            # Generate report
            self.generate_phase1_report()
            
            # Save output
            self.save_output()
            
            print("\n" + "="*70)
            print("🎉 PHASE 1 EXECUTION COMPLETE!")
            print("="*70)
            
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            import traceback
            traceback.print_exc()
            return False
        
        return True


if __name__ == '__main__':
    executor = Phase1Executor()
    success = executor.execute_all()
    
    if success:
        print("\n✅ Ready for Phase 2: Model Optimization")
    else:
        print("\n❌ Phase 1 execution failed")
        sys.exit(1)
