"""
Metrics Validator Module
========================

Validates forecast accuracy and business KPIs against Datastorm 2025 thresholds.

This module implements comprehensive validation of machine learning forecasts and
business metrics, ensuring they meet the competition's quality standards and
providing actionable feedback for model improvement.

Example:
    >>> validator = MetricsValidator()
    >>> is_valid, metrics, issues = validator.validate_forecast_metrics(y_true, y_pred, y_lower, y_upper)
    >>> print(f"Validation: {'PASS' if is_valid else 'FAIL'}")
    >>> if issues:
    ...     print("Issues found:", issues)
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Tuple, Optional, Union
from sklearn.metrics import r2_score, mean_absolute_percentage_error, mean_absolute_error
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class MetricsValidator:
    """
    Validates forecast accuracy and business KPIs against Datastorm 2025 thresholds.

    This class implements comprehensive validation of forecasts and business metrics
    using the competition's quality standards and provides detailed feedback for
    model improvement and business decision-making.

    Attributes:
        forecast_thresholds: Validation thresholds for forecast metrics
        inventory_thresholds: Validation thresholds for inventory metrics
        logger: Logger instance for tracking operations

    Time Complexity: O(n) for validation operations where n is sample size
    Space Complexity: O(n) for storing validation results
    """

    # Datastorm 2025 Competition Thresholds
    FORECAST_R2_THRESHOLD = 0.85
    FORECAST_MAPE_THRESHOLD = 0.30  # 30% MAPE threshold
    COVERAGE_90_THRESHOLD = 0.85    # 85% of actuals within 90% prediction interval

    # Inventory Management Thresholds
    INVENTORY_STOCKOUT_THRESHOLD = 0.075  # 7.5% maximum stockout rate
    INVENTORY_SPOILAGE_THRESHOLD = 0.05   # 5% maximum spoilage rate

    # Additional validation thresholds
    FORECAST_BIAS_THRESHOLD = 0.10        # Maximum 10% bias
    INVENTORY_TURNOVER_MIN = 4.0          # Minimum 4 inventory turns per year
    INVENTORY_TURNOVER_MAX = 12.0         # Maximum 12 inventory turns per year

    def __init__(self):
        """Initialize the metrics validator with competition thresholds."""
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

        # Forecast validation thresholds
        self.forecast_thresholds = {
            'r2': self.FORECAST_R2_THRESHOLD,
            'mape': self.FORECAST_MAPE_THRESHOLD,
            'coverage_90': self.COVERAGE_90_THRESHOLD,
            'bias': self.FORECAST_BIAS_THRESHOLD
        }

        # Inventory validation thresholds
        self.inventory_thresholds = {
            'stockout_rate': self.INVENTORY_STOCKOUT_THRESHOLD,
            'spoilage_rate': self.INVENTORY_SPOILAGE_THRESHOLD,
            'inventory_turnover_min': self.INVENTORY_TURNOVER_MIN,
            'inventory_turnover_max': self.INVENTORY_TURNOVER_MAX
        }

    def validate_forecast_metrics(self,
                                 y_true: Union[np.ndarray, pd.Series, List],
                                 y_pred: Union[np.ndarray, pd.Series, List],
                                 y_lower: Optional[Union[np.ndarray, pd.Series, List]] = None,
                                 y_upper: Optional[Union[np.ndarray, pd.Series, List]] = None) -> Tuple[bool, Dict[str, Any], List[str]]:
        """
        Validate forecast accuracy metrics against Datastorm 2025 thresholds.

        Args:
            y_true: Actual values
            y_pred: Predicted values
            y_lower: Lower prediction interval bounds (optional)
            y_upper: Upper prediction interval bounds (optional)

        Returns:
            Tuple of (is_valid, metrics_dict, issues_list)

        Example:
            >>> is_valid, metrics, issues = validator.validate_forecast_metrics(
            ...     y_true=[100, 110, 95], y_pred=[105, 108, 98]
            ... )
            >>> print(f"Forecast validation: {'PASS' if is_valid else 'FAIL'}")
        """
        try:
            # Convert inputs to numpy arrays
            y_true = np.asarray(y_true)
            y_pred = np.asarray(y_pred)

            if len(y_true) != len(y_pred):
                raise ValueError("y_true and y_pred must have the same length")

            if len(y_true) == 0:
                error_msg = "Empty input arrays"
                self.logger.error(f"Forecast validation failed: {error_msg}")
                raise ValueError(error_msg)

            # Calculate core metrics
            r2 = r2_score(y_true, y_pred)
            mape = mean_absolute_percentage_error(y_true, y_pred)
            mae = mean_absolute_error(y_true, y_pred)
            rmse = np.sqrt(np.mean((y_true - y_pred)**2))

            # Calculate bias (mean percentage error)
            bias = np.mean((y_pred - y_true) / y_true)

            # Calculate prediction interval coverage if available
            coverage_90 = None
            if y_lower is not None and y_upper is not None:
                y_lower = np.asarray(y_lower)
                y_upper = np.asarray(y_upper)
                coverage_90 = np.mean((y_true >= y_lower) & (y_true <= y_upper))

            # Calculate additional metrics
            accuracy_within_10pct = np.mean(np.abs(y_true - y_pred) / y_true <= 0.10)
            accuracy_within_20pct = np.mean(np.abs(y_true - y_pred) / y_true <= 0.20)

            # Compile metrics
            metrics = {
                'r2': float(r2),
                'mape': float(mape),
                'mae': float(mae),
                'rmse': float(rmse),
                'bias': float(bias),
                'coverage_90': float(coverage_90) if coverage_90 is not None else None,
                'accuracy_within_10pct': float(accuracy_within_10pct),
                'accuracy_within_20pct': float(accuracy_within_20pct),
                'sample_size': len(y_true),
                'validation_timestamp': pd.Timestamp.now().isoformat()
            }

            # Validate against thresholds
            issues = []
            is_valid = True

            # R² validation
            if r2 < self.FORECAST_R2_THRESHOLD:
                is_valid = False
                issues.append(f"R² ({r2:.3f}) below threshold ({self.FORECAST_R2_THRESHOLD:.3f})")

            # MAPE validation
            if mape > self.FORECAST_MAPE_THRESHOLD:
                is_valid = False
                issues.append(f"MAPE ({mape:.1%}) above threshold ({self.FORECAST_MAPE_THRESHOLD:.1%})")

            # Coverage validation (if available)
            if coverage_90 is not None and coverage_90 < self.COVERAGE_90_THRESHOLD:
                is_valid = False
                issues.append(f"90% coverage ({coverage_90:.1%}) below threshold ({self.COVERAGE_90_THRESHOLD:.1%})")

            # Bias validation
            if abs(bias) > self.FORECAST_BIAS_THRESHOLD:
                issues.append(f"High bias detected ({bias:.1%}) - consider bias correction")

            # Additional warnings
            if accuracy_within_10pct < 0.5:
                issues.append(f"Only {accuracy_within_10pct:.1%} of predictions within 10% of actual")

            if metrics['rmse'] > np.std(y_true):
                issues.append("RMSE higher than actual variance - poor model fit")

            self.logger.info(f"Forecast validation: {'PASS' if is_valid else 'FAIL'} - R²: {r2:.3f}, MAPE: {mape:.1%}")
            return is_valid, metrics, issues

        except Exception as e:
            error_msg = f"Forecast validation failed: {str(e)}"
            self.logger.error(error_msg)
            return False, {}, [error_msg]

    def validate_inventory_metrics(self,
                                  stockout_rate: float,
                                  spoilage_rate: float,
                                  inventory_turnover: Optional[float] = None,
                                  avg_inventory_days: Optional[float] = None) -> Tuple[bool, Dict[str, Any], List[str]]:
        """
        Validate inventory performance metrics against operational thresholds.

        Args:
            stockout_rate: Fraction of time/demand with stockouts (0-1)
            spoilage_rate: Fraction of inventory lost to spoilage (0-1)
            inventory_turnover: Annual inventory turnover ratio
            avg_inventory_days: Average days of inventory outstanding

        Returns:
            Tuple of (is_valid, metrics_dict, issues_list)

        Example:
            >>> is_valid, metrics, issues = validator.validate_inventory_metrics(
            ...     stockout_rate=0.05, spoilage_rate=0.03, inventory_turnover=6.0
            ... )
            >>> print(f"Inventory validation: {'PASS' if is_valid else 'FAIL'}")
        """
        try:
            metrics = {
                'stockout_rate': stockout_rate,
                'spoilage_rate': spoilage_rate,
                'inventory_turnover': inventory_turnover,
                'avg_inventory_days': avg_inventory_days,
                'validation_timestamp': pd.Timestamp.now().isoformat()
            }

            issues = []
            is_valid = True

            # Stockout rate validation
            if stockout_rate > self.INVENTORY_STOCKOUT_THRESHOLD:
                is_valid = False
                issues.append(f"Stockout rate ({stockout_rate:.1%}) exceeds threshold ({self.INVENTORY_STOCKOUT_THRESHOLD:.1%})")

            # Spoilage rate validation
            if spoilage_rate > self.INVENTORY_SPOILAGE_THRESHOLD:
                is_valid = False
                issues.append(f"Spoilage rate ({spoilage_rate:.1%}) exceeds threshold ({self.INVENTORY_SPOILAGE_THRESHOLD:.1%})")

            # Inventory turnover validation
            if inventory_turnover is not None:
                if inventory_turnover < self.INVENTORY_TURNOVER_MIN:
                    issues.append(f"Low inventory turnover ({inventory_turnover:.1f}) - consider inventory optimization")
                elif inventory_turnover > self.INVENTORY_TURNOVER_MAX:
                    issues.append(f"High inventory turnover ({inventory_turnover:.1f}) - potential stockout risk")

            # Days inventory outstanding validation
            if avg_inventory_days is not None:
                if avg_inventory_days > 90:
                    issues.append(f"High DIO ({avg_inventory_days:.1f} days) - excess inventory")
                elif avg_inventory_days < 20:
                    issues.append(f"Low DIO ({avg_inventory_days:.1f} days) - stockout risk")

            # Calculate risk scores
            stockout_risk_score = min(1.0, stockout_rate / self.INVENTORY_STOCKOUT_THRESHOLD)
            spoilage_risk_score = min(1.0, spoilage_rate / self.INVENTORY_SPOILAGE_THRESHOLD)

            metrics.update({
                'stockout_risk_score': stockout_risk_score,
                'spoilage_risk_score': spoilage_risk_score,
                'overall_inventory_health': 1.0 - (stockout_risk_score + spoilage_risk_score) / 2.0
            })

            self.logger.info(f"Inventory validation: {'PASS' if is_valid else 'FAIL'} - Stockout: {stockout_rate:.1%}, Spoilage: {spoilage_rate:.1%}")
            return is_valid, metrics, issues

        except Exception as e:
            error_msg = f"Inventory validation failed: {str(e)}"
            self.logger.error(error_msg)
            return False, {}, [error_msg]

    def generate_validation_report(self, all_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate comprehensive validation report from all metrics.

        Args:
            all_metrics: Dictionary containing forecast and inventory metrics

        Returns:
            Comprehensive validation report dictionary

        Example:
            >>> report = validator.generate_validation_report({
            ...     'forecast': forecast_metrics,
            ...     'inventory': inventory_metrics
            ... })
            >>> print(f"Overall status: {report['overall_status']}")
        """
        try:
            report = {
                'report_generated': pd.Timestamp.now().isoformat(),
                'overall_status': 'PASS',
                'forecast_status': 'UNKNOWN',
                'inventory_status': 'UNKNOWN',
                'issues': [],
                'recommendations': [],
                'summary_metrics': {},
                'detailed_results': all_metrics
            }

            # Validate forecast metrics
            if 'forecast' in all_metrics:
                forecast_data = all_metrics['forecast']
                forecast_valid, forecast_metrics, forecast_issues = self.validate_forecast_metrics(
                    forecast_data.get('y_true', []),
                    forecast_data.get('y_pred', []),
                    forecast_data.get('y_lower'),
                    forecast_data.get('y_upper')
                )

                report['forecast_status'] = 'PASS' if forecast_valid else 'FAIL'
                report['issues'].extend([f"Forecast: {issue}" for issue in forecast_issues])
                report['summary_metrics']['forecast'] = forecast_metrics

            # Validate inventory metrics
            if 'inventory' in all_metrics:
                inventory_data = all_metrics['inventory']
                inventory_valid, inventory_metrics, inventory_issues = self.validate_inventory_metrics(
                    inventory_data.get('stockout_rate', 0),
                    inventory_data.get('spoilage_rate', 0),
                    inventory_data.get('inventory_turnover'),
                    inventory_data.get('avg_inventory_days')
                )

                report['inventory_status'] = 'PASS' if inventory_valid else 'FAIL'
                report['issues'].extend([f"Inventory: {issue}" for issue in inventory_issues])
                report['summary_metrics']['inventory'] = inventory_metrics

            # Determine overall status
            if report['forecast_status'] == 'FAIL' or report['inventory_status'] == 'FAIL':
                report['overall_status'] = 'FAIL'

            # Generate recommendations based on issues
            report['recommendations'] = self._generate_recommendations(report['issues'])

            # Add summary statistics
            report['summary_metrics'].update({
                'total_issues': len(report['issues']),
                'total_recommendations': len(report['recommendations']),
                'validation_coverage': {
                    'forecast': 'forecast' in all_metrics,
                    'inventory': 'inventory' in all_metrics
                }
            })

            self.logger.info(f"Validation report generated: {report['overall_status']} - {len(report['issues'])} issues found")
            return report

        except Exception as e:
            error_msg = f"Report generation failed: {str(e)}"
            self.logger.error(error_msg)
            return {
                'report_generated': pd.Timestamp.now().isoformat(),
                'overall_status': 'ERROR',
                'issues': [error_msg],
                'recommendations': ['Review system logs and contact technical support']
            }

    def _generate_recommendations(self, issues: List[str]) -> List[str]:
        """Generate actionable recommendations based on validation issues."""
        recommendations = []

        # Forecast-related recommendations
        forecast_issues = [issue for issue in issues if 'Forecast:' in issue]
        if forecast_issues:
            recommendations.append("Improve forecast model accuracy:")
            recommendations.append("  - Review feature engineering and selection")
            recommendations.append("  - Consider ensemble methods or model stacking")
            recommendations.append("  - Implement bias correction techniques")
            recommendations.append("  - Validate prediction intervals calibration")

        # Inventory-related recommendations
        inventory_issues = [issue for issue in issues if 'Inventory:' in issue]
        if inventory_issues:
            recommendations.append("Optimize inventory management:")
            recommendations.append("  - Review reorder point calculations")
            recommendations.append("  - Implement ABC inventory classification")
            recommendations.append("  - Consider demand forecasting integration")
            recommendations.append("  - Review supplier lead times and reliability")

        # High-level recommendations
        if len(issues) > 5:
            recommendations.insert(0, "Critical: Multiple validation failures detected - comprehensive review required")

        if not recommendations:
            recommendations.append("All metrics within acceptable ranges - continue monitoring")

        return recommendations

    def batch_validate_forecasts(self,
                                forecast_results: pd.DataFrame,
                                groupby_cols: List[str] = None) -> pd.DataFrame:
        """
        Validate forecasts across multiple products/stores in batch.

        Args:
            forecast_results: DataFrame with forecast results and actuals
            groupby_cols: Columns to group by for separate validations

        Returns:
            DataFrame with validation results for each group
        """
        if groupby_cols is None:
            groupby_cols = ['store_id', 'sku_id']

        results = []

        for group_keys, group_data in forecast_results.groupby(groupby_cols):
            try:
                # Extract validation data
                y_true = group_data['actual'].values if 'actual' in group_data.columns else group_data['y_true'].values
                y_pred = group_data['prediction'].values if 'prediction' in group_data.columns else group_data['y_pred'].values

                y_lower = group_data.get('y_lower', group_data.get('lower_bound'))
                y_upper = group_data.get('y_upper', group_data.get('upper_bound'))

                if y_lower is not None:
                    y_lower = y_lower.values
                if y_upper is not None:
                    y_upper = y_upper.values

                # Validate
                is_valid, metrics, issues = self.validate_forecast_metrics(y_true, y_pred, y_lower, y_upper)

                # Create result row
                result_row = dict(zip(groupby_cols, group_keys))
                result_row.update({
                    'forecast_valid': is_valid,
                    'r2_score': metrics.get('r2'),
                    'mape_score': metrics.get('mape'),
                    'mae_score': metrics.get('mae'),
                    'bias_score': metrics.get('bias'),
                    'coverage_90': metrics.get('coverage_90'),
                    'issues_count': len(issues),
                    'issues': '; '.join(issues),
                    'sample_size': metrics.get('sample_size', 0)
                })
                results.append(result_row)

            except Exception as e:
                self.logger.warning(f"Failed to validate forecasts for group {group_keys}: {e}")
                result_row = dict(zip(groupby_cols, group_keys))
                result_row.update({
                    'forecast_valid': False,
                    'error': str(e)
                })
                results.append(result_row)

        return pd.DataFrame(results)

    def calculate_business_impact(self,
                                 validation_results: Dict[str, Any],
                                 baseline_metrics: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Calculate business impact of validation results.

        Args:
            validation_results: Results from generate_validation_report
            baseline_metrics: Optional baseline metrics for comparison

        Returns:
            Business impact assessment
        """
        impact = {
            'forecast_accuracy_impact': 'UNKNOWN',
            'inventory_efficiency_impact': 'UNKNOWN',
            'estimated_cost_savings': 0,
            'estimated_revenue_impact': 0,
            'priority_actions': []
        }

        # Forecast accuracy impact
        if validation_results.get('forecast_status') == 'FAIL':
            forecast_issues = [issue for issue in validation_results.get('issues', []) if 'Forecast:' in issue]
            if len(forecast_issues) > 2:
                impact['forecast_accuracy_impact'] = 'HIGH_NEGATIVE'
                impact['estimated_revenue_impact'] = -50000  # Rough estimate
                impact['priority_actions'].append("Immediate forecast model improvement required")
            else:
                impact['forecast_accuracy_impact'] = 'MODERATE_NEGATIVE'
                impact['estimated_revenue_impact'] = -20000
                impact['priority_actions'].append("Forecast accuracy optimization needed")

        # Inventory efficiency impact
        if validation_results.get('inventory_status') == 'FAIL':
            inventory_issues = [issue for issue in validation_results.get('issues', []) if 'Inventory:' in issue]
            if len(inventory_issues) > 1:
                impact['inventory_efficiency_impact'] = 'HIGH_NEGATIVE'
                impact['estimated_cost_savings'] = -30000  # Cost of poor inventory management
                impact['priority_actions'].append("Urgent inventory optimization required")
            else:
                impact['inventory_efficiency_impact'] = 'MODERATE_NEGATIVE'
                impact['estimated_cost_savings'] = -15000
                impact['priority_actions'].append("Inventory management review needed")

        # Overall assessment
        if validation_results.get('overall_status') == 'PASS':
            impact['overall_assessment'] = 'OPTIMAL'
            impact['estimated_cost_savings'] = 50000  # Savings from good performance
        else:
            impact['overall_assessment'] = 'NEEDS_IMPROVEMENT'

        return impact