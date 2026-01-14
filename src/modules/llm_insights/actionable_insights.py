"""
Actionable Insights Generator

Generates business insights with specific, time-bound actions.
Framework: SITUATION → IMPACT → ACTION → TIMELINE
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd


class ActionableInsightsGenerator:
    """
    Generate actionable business insights from forecast, inventory, and pricing data.

    Output format:
    - SITUATION: What's happening now
    - IMPACT: Business consequence (revenue, cost, risk)
    - ACTION: Specific steps to take
    - TIMELINE: When to act
    - PRIORITY: Critical/High/Medium/Low
    """

    def __init__(
        self,
        revenue_threshold_high: float = 100000,  # High-impact revenue threshold
        revenue_threshold_low: float = 10000,
        logger: Optional[logging.Logger] = None,
    ):
        """
        Initialize insights generator.

        Args:
            revenue_threshold_high: Revenue threshold for high priority
            revenue_threshold_low: Revenue threshold for low priority
            logger: Optional logger instance
        """
        self.revenue_threshold_high = revenue_threshold_high
        self.revenue_threshold_low = revenue_threshold_low
        self.logger = logger or logging.getLogger(__name__)

    def generate_insights(
        self,
        forecasts: Dict,
        inventory: Dict,
        pricing: Dict,
        abc_classification: Optional[pd.DataFrame] = None,
    ) -> Dict:
        """
        Generate comprehensive actionable insights.

        Args:
            forecasts: Demand forecasts data
            inventory: Inventory recommendations
            pricing: Pricing strategies
            abc_classification: Optional ABC analysis results

        Returns:
            Dictionary with categorized insights
        """
        self.logger.info("Generating actionable insights...")

        insights = {
            "generated_at": datetime.now().isoformat(),
            "summary": {
                "total_insights": 0,
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
            },
            "alerts": [],
            "opportunities": [],
            "executive_summary": {},
            "detailed_insights": [],
        }

        # 1. Risk Alerts (Stockout, Overstock, Spoilage)
        risk_alerts = self._generate_risk_alerts(inventory, forecasts)
        insights["alerts"].extend(risk_alerts)

        # 2. Revenue Opportunities
        opportunities = self._identify_opportunities(
            forecasts, pricing, abc_classification
        )
        insights["opportunities"].extend(opportunities)

        # 3. Cost Optimization
        cost_insights = self._analyze_cost_optimization(inventory, pricing)
        insights["detailed_insights"].extend(cost_insights)

        # 4. ABC-based Recommendations
        if abc_classification is not None:
            abc_insights = self._generate_abc_insights(abc_classification, inventory)
            insights["detailed_insights"].extend(abc_insights)

        # Consolidate and prioritize
        all_insights = risk_alerts + opportunities + cost_insights
        if abc_classification is not None:
            all_insights.extend(abc_insights)

        # Sort by priority
        priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        all_insights.sort(key=lambda x: priority_order.get(x["priority"], 99))

        # Update summary
        insights["summary"]["total_insights"] = len(all_insights)
        for insight in all_insights:
            priority = insight["priority"].lower()
            if priority in insights["summary"]:
                insights["summary"][priority] += 1

        # Generate executive summary
        insights["executive_summary"] = self._generate_executive_summary(
            all_insights, forecasts, inventory
        )

        self.logger.info(f"[OK] Generated {len(all_insights)} actionable insights")

        return insights

    def _generate_risk_alerts(self, inventory: Dict, forecasts: Dict) -> List[Dict]:
        """Generate risk alerts for stockout, overstock, spoilage."""
        alerts = []

        inventory_recs = inventory.get("recommendations", [])

        # Stockout risks
        high_risk_skus = [
            rec for rec in inventory_recs if rec.get("stockout_risk", 0) > 0.7
        ]

        if high_risk_skus:
            potential_revenue_loss = sum(
                [rec.get("forecast_revenue", 0) for rec in high_risk_skus]
            )

            alerts.append(
                {
                    "type": "RISK_ALERT",
                    "category": "STOCKOUT",
                    "priority": "CRITICAL",
                    "situation": f"{len(high_risk_skus)} SKUs face imminent stockout (>70% risk)",
                    "impact": f"Potential revenue loss: {potential_revenue_loss:,.0f} VND over next 7 days",
                    "action": f"Emergency reorder for: {', '.join([r['sku_id'] for r in high_risk_skus[:5]])}{'...' if len(high_risk_skus) > 5 else ''}",
                    "timeline": "Within 24 hours",
                    "affected_skus": len(high_risk_skus),
                    "details": {
                        "top_risk_skus": [
                            {
                                "sku_id": r["sku_id"],
                                "stockout_risk": f"{r.get('stockout_risk', 0) * 100:.0f}%",
                                "days_until_stockout": r.get(
                                    "days_until_stockout", "N/A"
                                ),
                            }
                            for r in high_risk_skus[:10]
                        ]
                    },
                }
            )

        # Overstock risks
        overstock_skus = [
            rec for rec in inventory_recs if rec.get("days_of_supply", 0) > 60
        ]

        if overstock_skus:
            tied_capital = sum(
                [rec.get("inventory_value", 0) for rec in overstock_skus]
            )

            alerts.append(
                {
                    "type": "RISK_ALERT",
                    "category": "OVERSTOCK",
                    "priority": "HIGH"
                    if tied_capital > self.revenue_threshold_high
                    else "MEDIUM",
                    "situation": f"{len(overstock_skus)} SKUs with excess inventory (>60 days supply)",
                    "impact": f"Tied-up capital: {tied_capital:,.0f} VND",
                    "action": "Launch 20-30% discount promotion to clear stock",
                    "timeline": "Within 7 days",
                    "affected_skus": len(overstock_skus),
                    "details": {
                        "top_overstock_skus": [
                            {
                                "sku_id": r["sku_id"],
                                "days_of_supply": int(r.get("days_of_supply", 0)),
                                "inventory_value": f"{r.get('inventory_value', 0):,.0f} VND",
                            }
                            for r in sorted(
                                overstock_skus,
                                key=lambda x: x.get("days_of_supply", 0),
                                reverse=True,
                            )[:10]
                        ]
                    },
                }
            )

        return alerts

    def _identify_opportunities(
        self, forecasts: Dict, pricing: Dict, abc_classification: Optional[pd.DataFrame]
    ) -> List[Dict]:
        """Identify revenue and margin opportunities."""
        opportunities = []

        # High-demand opportunities
        forecast_data = forecasts.get("predictions", [])

        if forecast_data:
            # Identify SKUs with increasing demand trend
            growing_demand = [
                f
                for f in forecast_data
                if f.get("q_50", 0) > f.get("historical_avg", 0) * 1.2  # 20% growth
            ]

            if growing_demand:
                revenue_potential = sum(
                    [f.get("q_50", 0) * f.get("unit_price", 0) for f in growing_demand]
                )

                opportunities.append(
                    {
                        "type": "OPPORTUNITY",
                        "category": "DEMAND_GROWTH",
                        "priority": "HIGH",
                        "situation": f"{len(growing_demand)} SKUs show 20%+ demand growth trend",
                        "impact": f"Revenue opportunity: {revenue_potential:,.0f} VND",
                        "action": "Increase inventory levels and secure supplier capacity",
                        "timeline": "Next order cycle (3-7 days)",
                        "affected_skus": len(growing_demand),
                        "details": {
                            "top_growth_skus": [
                                {
                                    "sku_id": f["sku_id"],
                                    "growth_rate": f"{((f.get('q_50', 0) / f.get('historical_avg', 1)) - 1) * 100:.1f}%",
                                    "forecast_units": int(f.get("q_50", 0)),
                                }
                                for f in sorted(
                                    growing_demand,
                                    key=lambda x: x.get("q_50", 0)
                                    / x.get("historical_avg", 1),
                                    reverse=True,
                                )[:10]
                            ]
                        },
                    }
                )

        # Class A focus opportunity
        if abc_classification is not None:
            class_a_skus = abc_classification[abc_classification["abc_class"] == "A"]

            if not class_a_skus.empty:
                opportunities.append(
                    {
                        "type": "OPPORTUNITY",
                        "category": "FOCUS_OPTIMIZATION",
                        "priority": "MEDIUM",
                        "situation": f"{len(class_a_skus)} Class A SKUs drive 80% of revenue",
                        "impact": "Optimizing these SKUs has 4x impact vs others",
                        "action": "Implement daily monitoring, premium placement, and supplier negotiations",
                        "timeline": "Ongoing (weekly review)",
                        "affected_skus": len(class_a_skus),
                        "details": {
                            "recommended_actions": [
                                "Daily inventory checks (never stockout)",
                                "Negotiate volume discounts with suppliers",
                                "Allocate premium shelf space",
                                "Implement automated reorder triggers",
                            ]
                        },
                    }
                )

        return opportunities

    def _analyze_cost_optimization(self, inventory: Dict, pricing: Dict) -> List[Dict]:
        """Analyze cost optimization opportunities."""
        insights = []

        # EOQ-based ordering
        inventory_recs = inventory.get("recommendations", [])

        if inventory_recs:
            # Check if current ordering deviates from EOQ
            non_optimal_orders = [
                rec
                for rec in inventory_recs
                if abs(rec.get("current_order_qty", 0) - rec.get("eoq", 0))
                > rec.get("eoq", 1) * 0.3  # 30% deviation
            ]

            if non_optimal_orders:
                potential_savings = sum(
                    [
                        abs(
                            rec.get("current_annual_cost", 0)
                            - rec.get("optimal_annual_cost", 0)
                        )
                        for rec in non_optimal_orders
                    ]
                )

                insights.append(
                    {
                        "type": "COST_OPTIMIZATION",
                        "category": "ORDERING_EFFICIENCY",
                        "priority": "MEDIUM",
                        "situation": f"{len(non_optimal_orders)} SKUs ordered sub-optimally (>30% from EOQ)",
                        "impact": f"Potential annual savings: {potential_savings:,.0f} VND",
                        "action": "Adjust order quantities to match Economic Order Quantity (EOQ)",
                        "timeline": "Next order cycle",
                        "affected_skus": len(non_optimal_orders),
                    }
                )

        return insights

    def _generate_abc_insights(
        self, abc_classification: pd.DataFrame, inventory: Dict
    ) -> List[Dict]:
        """Generate insights based on ABC classification."""
        insights = []

        # Class C rationalization
        class_c_skus = abc_classification[abc_classification["abc_class"] == "C"]

        if len(class_c_skus) > 20:  # Many low-value SKUs
            total_value = class_c_skus["total_value"].sum()

            insights.append(
                {
                    "type": "STRATEGIC_INSIGHT",
                    "category": "SKU_RATIONALIZATION",
                    "priority": "LOW",
                    "situation": f"{len(class_c_skus)} Class C SKUs contribute only 5% of revenue",
                    "impact": f"Total value: {total_value:,.0f} VND, but high complexity cost",
                    "action": "Review bottom 50% for discontinuation or consolidation",
                    "timeline": "Quarterly review",
                    "affected_skus": len(class_c_skus),
                    "details": {
                        "rationalization_candidates": class_c_skus.nsmallest(
                            10, "total_value"
                        )["sku_id"].tolist()
                    },
                }
            )

        return insights

    def _generate_executive_summary(
        self, all_insights: List[Dict], forecasts: Dict, inventory: Dict
    ) -> Dict:
        """Generate 1-page executive summary."""

        # Extract top priorities
        critical_insights = [i for i in all_insights if i["priority"] == "CRITICAL"]
        high_insights = [i for i in all_insights if i["priority"] == "HIGH"]

        # Calculate key metrics
        total_forecast_revenue = sum(
            [
                p.get("q_50", 0) * p.get("unit_price", 10)
                for p in forecasts.get("predictions", [])
            ]
        )

        summary = {
            "period": "Next 7 Days",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "top_risks": [
                {
                    "issue": i["category"],
                    "action": i["action"],
                    "timeline": i["timeline"],
                }
                for i in critical_insights[:3]
            ],
            "top_opportunities": [
                {
                    "opportunity": i["category"],
                    "action": i["action"],
                    "impact": i["impact"],
                }
                for i in [j for j in all_insights if j["type"] == "OPPORTUNITY"][:3]
            ],
            "key_metrics": {
                "forecast_revenue_7d": f"{total_forecast_revenue:,.0f} VND",
                "critical_alerts": len(critical_insights),
                "high_priority_items": len(high_insights),
            },
            "this_week_actions": [
                f"{i + 1}. {insight['action']}"
                for i, insight in enumerate((critical_insights + high_insights)[:5])
            ],
        }

        return summary


class InsightPrioritizer:
    """Helper class to prioritize insights based on business rules."""

    @staticmethod
    def calculate_priority(
        impact_score: float, urgency_score: float, affected_revenue: float
    ) -> str:
        """
        Calculate priority based on impact, urgency, and revenue.

        Args:
            impact_score: 0-1 scale (0=low, 1=high)
            urgency_score: 0-1 scale (0=can wait, 1=immediate)
            affected_revenue: Revenue at risk/opportunity

        Returns:
            Priority level: CRITICAL, HIGH, MEDIUM, LOW
        """
        # Weighted score
        priority_score = (
            impact_score * 0.4
            + urgency_score * 0.4
            + min(affected_revenue / 1000000, 1.0) * 0.2  # Normalize to 1M VND
        )

        if priority_score > 0.8:
            return "CRITICAL"
        elif priority_score > 0.6:
            return "HIGH"
        elif priority_score > 0.4:
            return "MEDIUM"
        else:
            return "LOW"
