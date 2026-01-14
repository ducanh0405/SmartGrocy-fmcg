"""
Insight Generator - Main Orchestrator

Coordinates LLM-based insight generation from all module outputs.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional

import pandas as pd

from .gemini_client import GeminiClient
from .prompt_builder import PromptBuilder


class InsightGenerator:
    """
    Generate business insights using LLM.

    Aggregates outputs from demand forecasting, inventory management,
    and dynamic pricing modules to generate actionable insights.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "gemini-1.5-pro",
        output_dir: str = "data/5_business",
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize insight generator.

        Args:
            api_key: Google API key
            model_name: Gemini model name
            output_dir: Directory to save insights
            logger: Optional logger instance
        """
        self.output_dir = Path(output_dir)
        self.logger = logger or self._setup_logger()

        # Initialize components
        self.gemini_client = GeminiClient(
            api_key=api_key, model_name=model_name, logger=self.logger
        )
        self.prompt_builder = PromptBuilder()

    def _setup_logger(self) -> logging.Logger:
        """Setup default logger."""
        logger = logging.getLogger("InsightGenerator")
        logger.setLevel(logging.INFO)

        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)

        return logger

    def generate_insights(
        self, forecasts: Dict, inventory: Dict, pricing: Dict
    ) -> Dict:
        """
        Generate comprehensive business insights.

        Args:
            forecasts: Demand forecasts from forecasting module
            inventory: Inventory recommendations from inventory module
            pricing: Pricing strategies from pricing module

        Returns:
            Dictionary with LLM-generated insights
        """
        self.logger.info("=" * 60)
        self.logger.info("LLM INSIGHTS GENERATION - Starting")
        self.logger.info("=" * 60)

        # Build prompt
        prompt = self.prompt_builder.build_insights_prompt(
            forecasts=forecasts, inventory=inventory, pricing=pricing
        )

        self.logger.info("Generating insights with LLM...")

        # Generate insights
        try:
            raw_insights = self.gemini_client.generate(prompt)
            self.logger.info("[OK] LLM insights generated successfully")
        except Exception as e:
            self.logger.error(f"Failed to generate insights: {e}")
            raw_insights = (
                "Failed to generate insights. Please check API configuration."
            )

        # Parse and structure insights
        structured_insights = self._structure_insights(
            raw_insights, forecasts, inventory, pricing
        )

        # Build output
        output = {
            "generated_date": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
            "insights": structured_insights,
            "metadata": {
                "llm_model": self.gemini_client.model_name,
                "forecast_count": len(forecasts.get("predictions", [])),
                "inventory_count": len(inventory.get("recommendations", [])),
                "pricing_count": len(pricing.get("pricing_strategies", [])),
            },
        }

        self.logger.info("=" * 60)
        self.logger.info("LLM INSIGHTS COMPLETE")
        self.logger.info(
            f"Generated insights for {output['metadata']['forecast_count']} forecasts"
        )
        self.logger.info("=" * 60)

        return output

    def _structure_insights(
        self, raw_insights: str, forecasts: Dict, inventory: Dict, pricing: Dict
    ) -> Dict:
        """
        Structure raw LLM output into organized format.

        Args:
            raw_insights: Raw text from LLM
            forecasts: Forecasts data
            inventory: Inventory data
            pricing: Pricing data

        Returns:
            Structured insights dictionary
        """
        # For now, use the raw insights as executive summary
        # In production, you could parse the LLM output more sophisticated

        # Extract top risks from inventory
        inventory_recs = inventory.get("recommendations", [])
        high_risk_items = [
            rec for rec in inventory_recs if rec.get("priority") in ["HIGH", "CRITICAL"]
        ][:5]  # Top 5 risks

        # Extract top pricing opportunities
        pricing_strats = pricing.get("pricing_strategies", [])
        clearance_items = [
            strat for strat in pricing_strats if strat.get("strategy") == "CLEARANCE"
        ][:5]

        structured = {
            "executive_summary": raw_insights.strip(),
            "key_findings": self._extract_key_findings(forecasts, inventory, pricing),
            "risk_alerts": self._extract_risk_alerts(high_risk_items),
            "opportunities": self._extract_opportunities(
                clearance_items, pricing.get("summary", {})
            ),
        }

        return structured

    def _extract_key_findings(
        self, forecasts: Dict, inventory: Dict, pricing: Dict
    ) -> list:
        """Extract key findings from data."""
        findings = []

        # Demand finding
        forecast_meta = forecasts.get("metadata", {})
        if forecast_meta.get("total_predictions"):
            findings.append(
                {
                    "category": "DEMAND",
                    "severity": "INFO",
                    "title": "Demand Forecasts Generated",
                    "description": f"{forecast_meta.get('total_predictions')} demand forecasts generated with {forecast_meta.get('coverage', 'N/A')} coverage",
                }
            )

        # Inventory finding
        inventory_summary = inventory.get("summary", {})
        if inventory_summary.get("stockout_risk_count", 0) > 0:
            findings.append(
                {
                    "category": "INVENTORY",
                    "severity": "WARNING",
                    "title": "Stockout Risks Detected",
                    "description": f"{inventory_summary['stockout_risk_count']} SKUs at risk of stockout",
                }
            )

        # Pricing finding
        pricing_summary = pricing.get("summary", {})
        if pricing_summary.get("total_price_changes", 0) > 0:
            findings.append(
                {
                    "category": "PRICING",
                    "severity": "INFO",
                    "title": "Pricing Optimization Opportunities",
                    "description": f"{pricing_summary['total_price_changes']} price adjustments recommended with ${pricing_summary.get('expected_revenue_impact', 0):.2f} expected impact",
                }
            )

        return findings

    def _extract_risk_alerts(self, high_risk_items: list) -> list:
        """Extract risk alerts from high-risk inventory items."""
        alerts = []

        for item in high_risk_items[:3]:  # Top 3 alerts
            alerts.append(
                {
                    "severity": item.get("priority", "MEDIUM"),
                    "title": f"Stockout Risk - {item.get('store_id')}/{item.get('sku_id')}",
                    "description": item.get(
                        "recommendation", "Immediate action required"
                    ),
                    "action_required": f"Reorder {item.get('reorder_quantity', 0)} units",
                }
            )

        return alerts

    def _extract_opportunities(
        self, clearance_items: list, pricing_summary: Dict
    ) -> list:
        """Extract opportunities from pricing strategies."""
        opportunities = []

        if clearance_items:
            opportunities.append(
                {
                    "type": "PRICING",
                    "title": "Clearance Pricing Opportunity",
                    "description": f"{len(clearance_items)} overstocked SKUs can benefit from clearance pricing",
                    "expected_roi": f"${pricing_summary.get('expected_revenue_impact', 0):.2f} revenue potential",
                }
            )

        return opportunities

    def save_insights(self, insights: Dict, output_path: str) -> None:
        """
        Save insights to JSON file.

        Args:
            insights: Insights dictionary
            output_path: Path to save JSON file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(insights, f, indent=2, ensure_ascii=False)

        self.logger.info(f"[OK] Saved insights to {output_file}")
