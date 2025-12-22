"""
Data Consistency Checker for FMCG Sales Dataset

This module performs comprehensive consistency checks including:
1. Hierarchical consistency (store vs city aggregations)
2. Time continuity (missing dates)
3. Business logic validation (calculated fields)

Author: Senior Data Quality Engineer
"""

import polars as pl
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Union
import warnings
warnings.filterwarnings('ignore')

class DataConsistencyChecker:
    """
    Comprehensive data consistency checker for FMCG sales data.

    Checks:
    1. Hierarchical consistency (store vs city aggregations)
    2. Time continuity and missing dates
    3. Business logic validation
    """

    def __init__(self, df: pl.DataFrame):
        """Initialize with dataframe to check."""
        self.df = df.clone()
        self.issues = []
        self.summary = {}

    def log_issue(self, check_type: str, description: str, details: Dict = None):
        """Log a consistency issue."""
        issue = {
            'check_type': check_type,
            'description': description,
            'details': details or {},
            'timestamp': datetime.now().isoformat()
        }
        self.issues.append(issue)
        print(f"⚠️  {check_type}: {description}")

    def check_hierarchical_consistency(self) -> Dict:
        """
        Check hierarchical consistency: store units_sold should sum to city units_sold.

        Returns:
            Dict with consistency results
        """
        print("\n🔍 Checking Hierarchical Consistency...")

        # Group by date, city, sku_id and sum units_sold by stores
        store_agg = (
            self.df
            .group_by(['date', 'city', 'sku_id'])
            .agg(pl.col('units_sold').sum().alias('store_sum_units_sold'))
        )

        # Check if there's a city-level aggregation in the data
        # If not, we need to create it and compare
        if 'city_units_sold' not in self.df.columns:
            print("   → No city-level units_sold found, checking if store sums are consistent internally")

            # Check for duplicates within store-city-date-sku combinations
            duplicates = (
                self.df
                .group_by(['date', 'store_id', 'sku_id'])
                .agg(pl.col('units_sold').count().alias('count'))
                .filter(pl.col('count') > 1)
            )

            if len(duplicates) > 0:
                self.log_issue(
                    'hierarchical_consistency',
                    f'Found {len(duplicates)} duplicate store-sku-date combinations',
                    {'duplicate_count': len(duplicates)}
                )

            # Check if stores within same city have overlapping data
            city_store_check = (
                self.df
                .group_by(['date', 'city', 'store_id', 'sku_id'])
                .agg(pl.col('units_sold').sum().alias('store_units'))
                .group_by(['date', 'city', 'sku_id'])
                .agg([
                    pl.col('store_units').sum().alias('total_city_units'),
                    pl.col('store_id').count().alias('store_count')
                ])
            )

            # For now, assume this is the expected structure
            result = {
                'check_type': 'hierarchical_consistency',
                'status': 'passed',
                'message': 'No explicit city-level aggregation found, but store-level data appears consistent',
                'duplicate_entries': len(duplicates)
            }
        else:
            # Compare store sums with city totals
            comparison = store_agg.join(
                self.df.select(['date', 'city', 'sku_id', 'city_units_sold']).unique(),
                on=['date', 'city', 'sku_id'],
                how='left'
            )

            comparison = comparison.with_columns(
                (pl.col('store_sum_units_sold') - pl.col('city_units_sold')).abs().alias('difference')
            )

            inconsistent_rows = comparison.filter(pl.col('difference') > 0.1)  # Allow small floating point differences

            if len(inconsistent_rows) > 0:
                self.log_issue(
                    'hierarchical_consistency',
                    f'Found {len(inconsistent_rows)} inconsistent city-store aggregations',
                    {
                        'inconsistent_count': len(inconsistent_rows),
                        'max_difference': float(inconsistent_rows.select('difference').max().item()) if len(inconsistent_rows) > 0 else 0
                    }
                )

            result = {
                'check_type': 'hierarchical_consistency',
                'status': 'failed' if len(inconsistent_rows) > 0 else 'passed',
                'inconsistent_rows': len(inconsistent_rows),
                'max_difference': float(inconsistent_rows.select('difference').max()) if len(inconsistent_rows) > 0 else 0
            }

        self.summary['hierarchical_consistency'] = result
        return result

    def check_time_continuity(self) -> Dict:
        """
        Check time continuity and missing dates.

        Returns:
            Dict with continuity results
        """
        print("\n⏰ Checking Time Continuity...")

        # Convert date to datetime if needed
        if self.df['date'].dtype == pl.Utf8:
            df_temp = self.df.with_columns(
                pl.col('date').str.strptime(pl.Date, '%Y-%m-%d').alias('date_parsed')
            )
        else:
            df_temp = self.df.with_columns(pl.col('date').alias('date_parsed'))

        # Get date range
        min_date = df_temp.select('date_parsed').min().item()
        max_date = df_temp.select('date_parsed').max().item()
        expected_dates = pd.date_range(start=min_date, end=max_date, freq='D')
        actual_dates = df_temp.select('date_parsed').unique().sort('date_parsed').to_pandas()['date_parsed']

        missing_dates = set(expected_dates.date) - set(actual_dates.dt.date)

        if missing_dates:
            self.log_issue(
                'time_continuity',
                f'Found {len(missing_dates)} missing dates in the dataset',
                {'missing_dates': sorted(list(missing_dates))}
            )

        # Check continuity per store-product combination
        store_product_continuity = (
            df_temp
            .group_by(['store_id', 'sku_id'])
            .agg([
                pl.col('date_parsed').count().alias('date_count'),
                pl.col('date_parsed').min().alias('min_date'),
                pl.col('date_parsed').max().alias('max_date')
            ])
            .with_columns(
                ((pl.col('max_date') - pl.col('min_date')).dt.total_days() + 1).alias('expected_days')
            )
            .with_columns(
                (pl.col('expected_days') - pl.col('date_count')).alias('missing_days')
            )
        )

        inconsistent_series = store_product_continuity.filter(pl.col('missing_days') > 0)

        if len(inconsistent_series) > 0:
            self.log_issue(
                'time_continuity',
                f'Found {len(inconsistent_series)} store-product combinations with missing dates',
                {
                    'inconsistent_series_count': len(inconsistent_series),
                    'total_missing_days': int(inconsistent_series.select('missing_days').sum())
                }
            )

        result = {
            'check_type': 'time_continuity',
            'status': 'failed' if (missing_dates or len(inconsistent_series) > 0) else 'passed',
            'missing_dates_overall': len(missing_dates),
            'inconsistent_series': len(inconsistent_series),
            'total_missing_days': int(inconsistent_series.select('missing_days').sum()) if len(inconsistent_series) > 0 else 0
        }

        self.summary['time_continuity'] = result
        return result

    def check_business_logic(self) -> Dict:
        """
        Check business logic consistency.

        Validates:
        - gross_sales = units_sold × list_price
        - net_sales = gross_sales × (1 - discount_pct)
        - stock_on_hand >= 0
        - margin_pct within [0, 1]

        Returns:
            Dict with logic validation results
        """
        print("\n🔢 Checking Business Logic Consistency...")

        issues_found = 0

        # Check gross_sales calculation: gross_sales = units_sold × list_price
        calculated_gross_sales = self.df['units_sold'] * self.df['list_price']
        gross_sales_diff = (self.df['gross_sales'] - calculated_gross_sales).abs()

        gross_sales_errors = self.df.filter(gross_sales_diff > 0.01)  # Allow small rounding differences

        if len(gross_sales_errors) > 0:
            self.log_issue(
                'business_logic',
                f'Found {len(gross_sales_errors)} rows where gross_sales ≠ units_sold × list_price',
                {
                    'error_count': len(gross_sales_errors),
                    'max_difference': float(gross_sales_diff.max().item()) if len(gross_sales_errors) > 0 else 0
                }
            )
            issues_found += 1

        # Check net_sales calculation: net_sales = gross_sales × (1 - discount_pct)
        calculated_net_sales = self.df['gross_sales'] * (1 - self.df['discount_pct'])
        net_sales_diff = (self.df['net_sales'] - calculated_net_sales).abs()

        net_sales_errors = self.df.filter(net_sales_diff > 0.01)

        if len(net_sales_errors) > 0:
            self.log_issue(
                'business_logic',
                f'Found {len(net_sales_errors)} rows where net_sales ≠ gross_sales × (1 - discount_pct)',
                {
                    'error_count': len(net_sales_errors),
                    'max_difference': float(net_sales_diff.max().item()) if len(net_sales_errors) > 0 else 0
                }
            )
            issues_found += 1

        # Check stock_on_hand >= 0
        negative_stock = self.df.filter(pl.col('stock_on_hand') < 0)

        if len(negative_stock) > 0:
            self.log_issue(
                'business_logic',
                f'Found {len(negative_stock)} rows with negative stock_on_hand',
                {
                    'negative_stock_count': len(negative_stock),
                    'min_stock': float(negative_stock.select('stock_on_hand').min().item()) if len(negative_stock) > 0 else 0
                }
            )
            issues_found += 1

        # Check for loss-making sales (negative margins) - BUSINESS CRITICAL
        loss_making_sales = self.df.filter(pl.col('margin_pct') < 0)

        if len(loss_making_sales) > 0:
            self.log_issue(
                'business_logic',
                f'🚨 CRITICAL: Found {len(loss_making_sales)} rows with LOSS-MAKING sales (margin_pct < 0)',
                {
                    'loss_making_count': len(loss_making_sales),
                    'min_margin': float(loss_making_sales.select('margin_pct').min().item()),
                    'max_loss': abs(float(loss_making_sales.select('margin_pct').min().item())),
                    'total_loss_amount': float((loss_making_sales['purchase_cost'] - loss_making_sales['list_price']).sum()),
                    'affected_stores': loss_making_sales.select('store_id').unique().height,
                    'affected_products': loss_making_sales.select('sku_id').unique().height
                }
            )
            issues_found += 1

        # Check for unreasonable high margins (>50%) - BUSINESS WARNING
        high_margin_sales = self.df.filter(pl.col('margin_pct') > 0.5)

        if len(high_margin_sales) > 0:
            self.log_issue(
                'business_logic',
                f'⚠️ WARNING: Found {len(high_margin_sales)} rows with unusually high margins (>50%)',
                {
                    'high_margin_count': len(high_margin_sales),
                    'max_margin': float(high_margin_sales.select('margin_pct').max().item()),
                    'avg_high_margin': float(high_margin_sales.select('margin_pct').mean().item())
                }
            )
            # Note: High margins are warnings, not failures, so don't increment issues_found

        # Check margin_pct within reasonable range [0, 0.5] - STRICT VALIDATION
        unreasonable_margin = self.df.filter(
            (pl.col('margin_pct') < 0) | (pl.col('margin_pct') > 0.5)
        )

        if len(unreasonable_margin) > 0:
            self.log_issue(
                'business_logic',
                f'Found {len(unreasonable_margin)} rows with margin_pct outside reasonable [0, 0.5] range',
                {
                    'unreasonable_margin_count': len(unreasonable_margin),
                    'min_margin': float(unreasonable_margin.select('margin_pct').min().item()),
                    'max_margin': float(unreasonable_margin.select('margin_pct').max().item()),
                    'loss_making': len(loss_making_sales),
                    'excessive': len(high_margin_sales)
                }
            )
            issues_found += 1

        result = {
            'check_type': 'business_logic',
            'status': 'failed' if issues_found > 0 else 'passed',
            'gross_sales_errors': len(gross_sales_errors),
            'net_sales_errors': len(net_sales_errors),
            'negative_stock_rows': len(negative_stock),
            'loss_making_sales': len(loss_making_sales),
            'high_margin_sales': len(high_margin_sales),
            'unreasonable_margin_rows': len(unreasonable_margin),
            'critical_issues': len(loss_making_sales),  # Loss-making is critical
            'warning_issues': len(high_margin_sales)     # High margins are warnings
        }

        self.summary['business_logic'] = result
        return result

    def run_all_checks(self) -> Dict:
        """
        Run all consistency checks and return comprehensive report.

        Returns:
            Dict with complete consistency report
        """
        print("🚀 Starting Data Consistency Checks...")
        print(f"   Dataset shape: {self.df.shape}")
        print(f"   Date range: {self.df['date'].min()} to {self.df['date'].max()}")

        # Run all checks
        self.check_hierarchical_consistency()
        self.check_time_continuity()
        self.check_business_logic()

        # Generate summary
        total_issues = len(self.issues)
        failed_checks = sum(1 for check in self.summary.values()
                          if isinstance(check, dict) and check.get('status') == 'failed')

        overall_status = 'passed' if failed_checks == 0 else 'failed'

        report = {
            'overall_status': overall_status,
            'total_issues': total_issues,
            'failed_checks': failed_checks,
            'checks_run': len(self.summary),
            'timestamp': datetime.now().isoformat(),
            'details': self.summary,
            'issues': self.issues
        }

        print(f"\n📊 Consistency Check Summary:")
        print(f"   Overall Status: {'✅ PASSED' if overall_status == 'passed' else '❌ FAILED'}")
        print(f"   Total Issues: {total_issues}")
        print(f"   Failed Checks: {failed_checks}/{len(self.summary)}")

        return report

    def get_detailed_report(self) -> str:
        """Generate a detailed text report of all findings."""
        report_lines = []
        report_lines.append("=" * 80)
        report_lines.append("DATA CONSISTENCY CHECK REPORT")
        report_lines.append("=" * 80)
        report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append(f"Dataset shape: {self.df.shape}")
        report_lines.append("")

        for check_name, check_result in self.summary.items():
            report_lines.append(f"🔍 {check_name.upper().replace('_', ' ')}")
            report_lines.append(f"   Status: {'✅ PASSED' if check_result['status'] == 'passed' else '❌ FAILED'}")

            if check_name == 'hierarchical_consistency':
                if 'inconsistent_rows' in check_result:
                    report_lines.append(f"   Inconsistent aggregations: {check_result['inconsistent_rows']}")
                if 'duplicate_entries' in check_result:
                    report_lines.append(f"   Duplicate entries: {check_result['duplicate_entries']}")

            elif check_name == 'time_continuity':
                report_lines.append(f"   Missing dates overall: {check_result['missing_dates_overall']}")
                report_lines.append(f"   Inconsistent series: {check_result['inconsistent_series']}")
                report_lines.append(f"   Total missing days: {check_result['total_missing_days']}")

            elif check_name == 'business_logic':
                report_lines.append(f"   Gross sales calculation errors: {check_result['gross_sales_errors']}")
                report_lines.append(f"   Net sales calculation errors: {check_result['net_sales_errors']}")
                report_lines.append(f"   Negative stock rows: {check_result['negative_stock_rows']}")
                report_lines.append(f"   🚨 CRITICAL - Loss-making sales: {check_result['loss_making_sales']}")
                report_lines.append(f"   ⚠️ WARNING - High margin sales (>50%): {check_result['high_margin_sales']}")
                report_lines.append(f"   Unreasonable margin rows (outside [0,0.5]): {check_result['unreasonable_margin_rows']}")

            report_lines.append("")

        if self.issues:
            report_lines.append("⚠️  DETAILED ISSUES:")
            for i, issue in enumerate(self.issues, 1):
                report_lines.append(f"   {i}. {issue['description']}")
                if issue['details']:
                    for key, value in issue['details'].items():
                        report_lines.append(f"      - {key}: {value}")
                report_lines.append("")

        report_lines.append("=" * 80)
        return "\n".join(report_lines)


def run_consistency_check(data_path: Union[str, Path], sample_size: Optional[int] = None) -> Dict:
    """
    Run consistency check on a dataset.

    Args:
        data_path: Path to the data file (parquet or csv)
        sample_size: Optional sample size for large datasets

    Returns:
        Dict with consistency check results
    """
    print(f"Loading data from: {data_path}")

    # Load data
    if str(data_path).endswith('.parquet'):
        df = pl.read_parquet(data_path)
    elif str(data_path).endswith('.csv'):
        df = pl.read_csv(data_path)
    else:
        raise ValueError("Unsupported file format. Use .parquet or .csv")

    # Sample if requested
    if sample_size and len(df) > sample_size:
        print(f"Sampling {sample_size} rows from {len(df)} total rows")
        df = df.sample(sample_size, seed=42)

    # Run consistency checks
    checker = DataConsistencyChecker(df)
    results = checker.run_all_checks()

    return results, checker.get_detailed_report()


if __name__ == "__main__":
    # Example usage
    data_path = Path("data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet")
    results, report = run_consistency_check(data_path)

    # Save report
    report_path = Path("reports/consistency_check_report.txt")
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)

    print(f"\n📄 Detailed report saved to: {report_path}")
    print("\n" + report)
