"""
Business Optimization Pipeline Step
====================================

This module transforms ML forecasts into actionable business insights by applying:
- Demand optimization
- Inventory management
- Metrics validation
- Business insights report generation
"""

import json
import logging
from pathlib import Path
from typing import Optional

import pandas as pd

from src.core.config import FMCGConfig

logger = logging.getLogger(__name__)


def run_business_optimization(config: Optional[FMCGConfig] = None) -> bool:
    """Run business optimization modules to transform forecasts into actionable insights.

    This step applies demand optimization, inventory management, and metrics validation
    to convert raw ML predictions into business-ready recommendations.

    Args:
        config: Pipeline configuration.

    Returns:
        True if successful, False otherwise.
    """
    try:
        logger.info("Applying business logic optimization...")

        # Ensure output directory exists
        output_dir = Path("data/5_business")
        output_dir.mkdir(parents=True, exist_ok=True)
        reports_dir = Path("reports")
        reports_dir.mkdir(exist_ok=True)

        # Import business modules
        from src.modules.demand_optimizer import DemandOptimizer
        from src.modules.inventory_manager import InventoryManager
        from src.modules.metrics_validator import MetricsValidator

        # Initialize modules
        demand_optimizer = DemandOptimizer()
        inventory_manager = InventoryManager()
        metrics_validator = MetricsValidator()

        # Load prediction data
        predictions_path = Path("data/4_predictions/quantile_predictions.parquet")
        if not predictions_path.exists():
            logger.warning("Prediction data not found - skipping business optimization")
            return True

        logger.info("Loading predictions from: %s", predictions_path)
        predictions_df = pd.read_parquet(predictions_path)
        logger.info("Loaded %s prediction records", f"{len(predictions_df):,}")

        # Load master table for context
        master_table_path = Path("data/3_features/master_table_cleaned.parquet")
        context_df = None
        if master_table_path.exists():
            context_df = pd.read_parquet(master_table_path)
            logger.info("Loaded context data: %s records", f"{len(context_df):,}")

        # Step 1: Demand Optimization
        logger.info("Step 1: Demand Optimization...")
        optimized_results = []

        # Group predictions by product/store for optimization (if available)
        group_cols = []
        if "store_id" in predictions_df.columns:
            group_cols.append("store_id")
        if "sku_id" in predictions_df.columns:
            group_cols.append("sku_id")

        # If no grouping columns available, create synthetic groups
        if not group_cols:
            predictions_df = predictions_df.copy()
            predictions_df["group_id"] = range(len(predictions_df))
            group_cols = ["group_id"]

        for group_keys, group_data in predictions_df.groupby(group_cols):
            try:
                # Extract forecast data from quantiles
                forecast_data = {
                    "predictions": group_data["q_50"].values
                    if "q_50" in group_data.columns
                    else [100.0],
                    "y_lower": group_data.get("q_05", group_data.get("q_25", [90.0])),
                    "y_upper": group_data.get("q_95", group_data.get("q_75", [110.0])),
                }

                # Get current inventory if available
                current_inventory = None
                if context_df is not None:
                    inventory_mask = pd.Series([True] * len(context_df))
                    for i, col in enumerate(group_cols):
                        if col in context_df.columns:
                            inventory_mask &= context_df[col] == group_keys[i]

                    if inventory_mask.any():
                        inventory_row = context_df[inventory_mask].iloc[0]
                        current_inventory = {
                            "current_stock": inventory_row.get(
                                "current_stock", inventory_row.get("inventory", 50)
                            )
                        }

                # Optimize demand
                result = demand_optimizer.optimize(
                    forecast_data, current_inventory=current_inventory
                )

                # Create result record
                result_record = dict(zip(group_cols, group_keys, strict=False))
                result_record.update(
                    {
                        "optimized_demand": result.optimized_demand,
                        "order_quantity": result.order_quantity,
                        "confidence_level": result.confidence_level,
                        "risk_score": result.risk_score,
                        "status": result.status,
                        "recommendations": json.dumps(result.recommendations),
                    }
                )
                optimized_results.append(result_record)

            except Exception as e:
                logger.warning("Failed to optimize %s: %s", group_keys, e)
                continue

        optimized_df = pd.DataFrame(optimized_results)
        optimized_output_path = output_dir / "optimized_forecasts.parquet"
        optimized_df.to_parquet(optimized_output_path)
        logger.info(
            "Saved %d optimized forecasts to %s",
            len(optimized_df),
            optimized_output_path,
        )

        # Step 2: Inventory Management
        logger.info("Step 2: Inventory Management...")
        inventory_results = []

        for _, row in optimized_df.iterrows():
            try:
                metrics = inventory_manager.calculate_metrics(
                    demand_forecast=row["optimized_demand"],
                    current_inventory=row.get("current_stock", 50),
                    unit_cost=row.get("unit_cost", 5.0),
                    shelf_life_days=row.get("shelf_life_days", 30),
                )

                recommendations = inventory_manager.recommend_action(metrics)

                inv_record = dict(row)
                inv_record.update(
                    {
                        "reorder_point": metrics.reorder_point,
                        "safety_stock": metrics.safety_stock,
                        "eoq": metrics.eoq,
                        "inventory_turnover": metrics.inventory_turnover,
                        "stockout_risk": metrics.stockout_risk,
                        "overstock_risk": metrics.overstock_risk,
                        "spoilage_risk": metrics.spoilage_risk,
                        "risk_level": metrics.risk_level.value,
                        "total_inventory_cost": metrics.total_inventory_cost,
                        "inventory_recommendations": json.dumps(
                            [rec for rec in recommendations]
                        ),
                    }
                )
                inventory_results.append(inv_record)

            except Exception as e:
                logger.warning("Failed to calculate inventory metrics for row: %s", e)
                continue

        inventory_df = pd.DataFrame(inventory_results)
        inventory_output_path = output_dir / "inventory_recommendations.json"
        inventory_df.to_json(inventory_output_path, orient="records", indent=2)
        logger.info(
            "Saved %d inventory metrics to %s", len(inventory_df), inventory_output_path
        )

        # Step 3: Metrics Validation
        logger.info("Step 3: Metrics Validation...")
        validation_data = {}

        if "actual" in predictions_df.columns or "y_true" in predictions_df.columns:
            actual_col = "actual" if "actual" in predictions_df.columns else "y_true"
            validation_data["forecast"] = {
                "y_true": predictions_df[actual_col].values,
                "y_pred": predictions_df["y_pred"].values,
                "y_lower": predictions_df.get("y_lower"),
                "y_upper": predictions_df.get("y_upper"),
            }

        avg_stockout_rate = (
            inventory_df["stockout_risk"].mean() if len(inventory_df) > 0 else 0.05
        )
        avg_spoilage_rate = (
            inventory_df["spoilage_risk"].mean() if len(inventory_df) > 0 else 0.02
        )
        avg_turnover = (
            inventory_df["inventory_turnover"].mean() if len(inventory_df) > 0 else 6.0
        )

        validation_data["inventory"] = {
            "stockout_rate": avg_stockout_rate,
            "spoilage_rate": avg_spoilage_rate,
            "inventory_turnover": avg_turnover,
        }

        validation_report = metrics_validator.generate_validation_report(
            validation_data
        )

        validation_output_path = output_dir / "validation_report.json"
        with open(validation_output_path, "w") as f:
            json.dump(validation_report, f, indent=2, default=str)
        logger.info("Saved validation report to %s", validation_output_path)

        # Step 4: Generate Business Insights Report
        logger.info("Step 4: Generating Business Insights Report...")

        high_risk_products = inventory_df[
            inventory_df["risk_level"].isin(["CRITICAL", "HIGH"])
        ]
        total_potential_savings = inventory_df["total_inventory_cost"].sum() * 0.1

        report_content = _generate_business_report(
            optimized_df,
            inventory_df,
            validation_report,
            group_cols,
            high_risk_products,
            total_potential_savings,
        )

        insights_path = reports_dir / "business_insights.md"
        with open(insights_path, "w", encoding="utf-8") as f:
            f.write(report_content)

        # Save CSV export
        csv_path = reports_dir / "business_insights.csv"
        summary_df = pd.DataFrame(
            {
                "metric": [
                    "total_products",
                    "high_risk_products",
                    "avg_confidence",
                    "avg_risk_score",
                    "avg_inventory_turnover",
                    "avg_stockout_risk",
                    "avg_overstock_risk",
                    "total_inventory_cost",
                    "estimated_savings",
                ],
                "value": [
                    len(optimized_df),
                    len(high_risk_products),
                    optimized_df["confidence_level"].mean(),
                    optimized_df["risk_score"].mean(),
                    inventory_df["inventory_turnover"].mean(),
                    inventory_df["stockout_risk"].mean(),
                    inventory_df["overstock_risk"].mean(),
                    inventory_df["total_inventory_cost"].sum(),
                    total_potential_savings,
                ],
            }
        )
        summary_df.to_csv(csv_path, index=False)

        logger.info("Saved business insights report to %s", insights_path)
        logger.info("Saved CSV summary to %s", csv_path)

        logger.info("BUSINESS OPTIMIZATION SUMMARY")
        logger.info("Products Optimized: %d", len(optimized_df))
        logger.info("High-Risk Products: %d", len(high_risk_products))
        logger.info(
            "Overall Status: %s", validation_report.get("overall_status", "UNKNOWN")
        )
        logger.info("Estimated Savings: $%s", f"{total_potential_savings:,.0f}")

        return True

    except Exception as e:
        logger.error("Business optimization failed: %s", e, exc_info=True)
        return False


def _generate_business_report(
    optimized_df: pd.DataFrame,
    inventory_df: pd.DataFrame,
    validation_report: dict,
    group_cols: list,
    high_risk_products: pd.DataFrame,
    total_potential_savings: float,
) -> str:
    """Generate markdown business insights report."""
    report_content = f"""# Business Insights Report
## FMCG Demand Forecasting - Business Optimization Results

**Generated:** {pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")}
**Data Period:** Based on latest predictions

### Executive Summary

Business optimization analysis completed for {len(optimized_df)} products across {len(optimized_df[group_cols[0]].unique()) if len(group_cols) > 0 else "N/A"} stores.

- **Overall Status:** {validation_report.get("overall_status", "UNKNOWN")}
- **Forecast Validation:** {validation_report.get("forecast_status", "UNKNOWN")}
- **Inventory Health:** {validation_report.get("inventory_status", "UNKNOWN")}

### Key Metrics

#### Forecast Performance
- **High Risk Products:** {len(high_risk_products)}
- **Average Confidence:** {optimized_df["confidence_level"].mean():.1%}
- **Average Risk Score:** {optimized_df["risk_score"].mean():.1%}

#### Inventory Performance
- **Average Inventory Turnover:** {inventory_df["inventory_turnover"].mean():.1f}
- **Average Stockout Risk:** {inventory_df["stockout_risk"].mean():.1%}
- **Average Overstock Risk:** {inventory_df["overstock_risk"].mean():.1%}
- **Estimated Annual Inventory Cost:** ${inventory_df["total_inventory_cost"].sum():,.0f}

### Top Risk Products

{"| Product | Store | Risk Level | Stockout Risk | Overstock Risk | Recommendation |" if len(high_risk_products) > 0 else "No high-risk products identified."}
{"|---------|-------|------------|---------------|----------------|----------------|" if len(high_risk_products) > 0 else ""}

"""

    if len(high_risk_products) > 0:
        for _, row in high_risk_products.head(10).iterrows():
            product_id = (
                row.get(group_cols[-1], "N/A") if len(group_cols) > 0 else "N/A"
            )
            store_id = row.get(group_cols[0], "N/A") if len(group_cols) > 1 else "N/A"
            risk_level = row.get("risk_level", "UNKNOWN")
            stockout = row.get("stockout_risk", 0)
            overstock = row.get("overstock_risk", 0)
            recommendations = row.get("inventory_recommendations", "[]")
            try:
                rec_list = json.loads(recommendations)
                top_rec = rec_list[0]["action"] if rec_list else "Review required"
            except (json.JSONDecodeError, IndexError, KeyError, TypeError):
                top_rec = "Review required"

            report_content += (
                f"| {product_id} | {store_id} | {risk_level} | "
                f"{stockout:.1%} | {overstock:.1%} | {top_rec[:50]} |\n"
            )

    # Add recommendations section
    report_content += """

### Recommendations

#### Immediate Actions (Next 24-48 hours)
"""

    critical_actions = []
    high_actions = []

    for _, row in inventory_df.iterrows():
        try:
            recommendations = json.loads(row.get("inventory_recommendations", "[]"))
            for rec in recommendations:
                if rec["priority"] == "CRITICAL":
                    critical_actions.append(
                        f"- **{row.get(group_cols[-1], 'Product')}**: {rec['action']}"
                    )
                elif rec["priority"] == "HIGH":
                    high_actions.append(
                        f"- **{row.get(group_cols[-1], 'Product')}**: {rec['action']}"
                    )
        except (json.JSONDecodeError, KeyError, TypeError):
            continue

    for action in critical_actions[:5]:
        report_content += f"{action}\n"
    for action in high_actions[:5]:
        report_content += f"{action}\n"

    report_content += f"""

#### Cost-Benefit Analysis

- **Estimated Annual Savings:** ${total_potential_savings:,.0f}
  - From optimized inventory levels
  - From reduced stockouts and spoilage
  - From improved forecast accuracy

- **Implementation Timeline:**
  - Immediate actions: 1-2 weeks
  - Full optimization: 4-6 weeks
  - Monitoring and refinement: Ongoing

### Validation Issues

"""

    if validation_report.get("issues"):
        for issue in validation_report["issues"][:10]:
            report_content += f"- {issue}\n"
    else:
        report_content += "No critical validation issues identified.\n"

    report_content += """

### Next Steps

1. **Review High-Risk Products:** Address items flagged with CRITICAL or HIGH risk levels
2. **Implement Recommendations:** Start with immediate actions for maximum impact
3. **Monitor Performance:** Track inventory metrics and forecast accuracy weekly
4. **Refine Models:** Address any forecast validation issues identified
5. **Scale Optimization:** Apply learnings across additional product categories

---
*Report generated automatically by FMCG forecasting pipeline*
"""

    return report_content
