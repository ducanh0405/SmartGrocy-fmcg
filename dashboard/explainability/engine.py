"""
Enhanced Explainability Engine

Combines:
1. Rule-based explanations (business logic heuristics)
2. SHAP-based explanations (from trained model)

This hybrid approach provides both interpretable business rules
and data-driven feature importance explanations.
"""
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np
from enum import Enum
from dataclasses import dataclass
import logging

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import THRESHOLDS, SHAP_CONFIG, SETTINGS

logger = logging.getLogger(__name__)


class ExplanationType(Enum):
    """Types of explanations."""

    STOCK_WARNING = "stock_warning"
    PROMOTION = "promotion"
    CROSS_SELL = "cross_sell"
    HIGH_VARIANCE = "high_variance"
    DEMAND_SURGE = "demand_surge"
    SHAP_IMPORTANCE = "shap_importance"
    NORMAL = "normal"


@dataclass
class Explanation:
    """Structured explanation object."""

    type: ExplanationType
    message: str
    severity: str  # "info", "warning", "critical"
    confidence: float = 1.0
    details: Dict[str, Any] = None

    def to_markdown(self) -> str:
        """Convert to markdown string."""
        icons = {
            "info": "ℹ️",
            "warning": "⚠️",
            "critical": "🔴",
        }
        return f"{icons.get(self.severity, '📌')} **{self.message}**"


class ExplanationGenerator:
    """
    Hybrid explainability engine combining rules and SHAP.

    Logic Mapping:
    1. Forecast > Inventory → Stock-out warning
    2. Promotion active → Promotion-based boost explanation
    3. SKU in cross-sell list → Cross-sell opportunity
    4. High variance → Volatility warning
    5. SHAP importance → Feature-driven explanation
    """

    def __init__(
        self,
        cross_sell_df: Optional[pd.DataFrame] = None,
        shap_df: Optional[pd.DataFrame] = None,
    ):
        """
        Initialize generator.

        Args:
            cross_sell_df: DataFrame with cross-sell recommendations
            shap_df: DataFrame with SHAP feature importance values
        """
        self.cross_sell_df = cross_sell_df
        self.shap_df = shap_df
        self.cross_sell_skus = set()

        if cross_sell_df is not None and len(cross_sell_df) > 0:
            if "product1_sku" in cross_sell_df.columns:
                self.cross_sell_skus.update(cross_sell_df["product1_sku"].tolist())
            if "product2_sku" in cross_sell_df.columns:
                self.cross_sell_skus.update(cross_sell_df["product2_sku"].tolist())

    def generate(self, row: Dict[str, Any]) -> List[str]:
        """
        Generate explanations for a single row/record.

        Args:
            row: Dictionary with keys like forecast, inventory, is_promotion, etc.

        Returns:
            List of explanation strings (markdown formatted)
        """
        explanations = []

        # Rule 1: Stock-out warning
        explanation = self._check_stockout(row)
        if explanation:
            explanations.append(explanation.to_markdown())

        # Rule 2: Promotion explanation
        explanation = self._check_promotion(row)
        if explanation:
            explanations.append(explanation.to_markdown())

        # Rule 3: Cross-sell opportunity
        explanation = self._check_cross_sell(row)
        if explanation:
            explanations.append(explanation.to_markdown())

        # Rule 4: High variance warning
        explanation = self._check_high_variance(row)
        if explanation:
            explanations.append(explanation.to_markdown())

        # Rule 5: Demand surge detection
        explanation = self._check_demand_surge(row)
        if explanation:
            explanations.append(explanation.to_markdown())

        # SHAP-based explanation (if available)
        if SETTINGS.get("enable_shap_explainability") and self.shap_df is not None:
            shap_explanation = self._generate_shap_explanation(row)
            if shap_explanation:
                explanations.append(shap_explanation)

        # Default message if no specific explanation
        if not explanations:
            explanations.append("✅ Trạng thái bình thường, không có cảnh báo đặc biệt")

        return explanations

    def generate_structured(self, row: Dict[str, Any]) -> List[Explanation]:
        """
        Generate structured explanations for a single row.

        Returns list of Explanation objects for more control.
        """
        explanations = []

        for check_fn in [
            self._check_stockout,
            self._check_promotion,
            self._check_cross_sell,
            self._check_high_variance,
            self._check_demand_surge,
        ]:
            result = check_fn(row)
            if result:
                explanations.append(result)

        if not explanations:
            explanations.append(
                Explanation(
                    type=ExplanationType.NORMAL,
                    message="Trạng thái bình thường",
                    severity="info",
                )
            )

        return explanations

    def generate_batch(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Generate explanations for entire DataFrame.

        Args:
            df: DataFrame with forecast data

        Returns:
            DataFrame with added 'explanation' column
        """
        df = df.copy()
        df["explanation"] = df.apply(
            lambda row: " | ".join(self.generate(row.to_dict())), axis=1
        )
        return df

    # =========================================================================
    # RULE-BASED CHECKS
    # =========================================================================

    def _check_stockout(self, row: Dict[str, Any]) -> Optional[Explanation]:
        """Rule 1: Stock-out warning."""
        forecast = row.get("forecast", 0)
        inventory = row.get("inventory_current", row.get("inventory", 0))

        if (
            inventory > 0
            and forecast > inventory * THRESHOLDS["stockout_warning_ratio"]
        ):
            pct_over = ((forecast / inventory) - 1) * 100
            days_remaining = int(inventory / (forecast / 7)) if forecast > 0 else 99

            severity = "critical" if pct_over > 50 else "warning"

            return Explanation(
                type=ExplanationType.STOCK_WARNING,
                message=f"Cảnh báo nguy cơ đứt hàng: Dự báo vượt tồn kho {pct_over:.0f}%",
                severity=severity,
                confidence=min(pct_over / 100, 1.0),
                details={
                    "forecast": forecast,
                    "inventory": inventory,
                    "pct_over": pct_over,
                    "days_remaining": days_remaining,
                },
            )
        return None

    def _check_promotion(self, row: Dict[str, Any]) -> Optional[Explanation]:
        """Rule 2: Promotion-based explanation."""
        is_promo = row.get("is_promotion", 0)

        if is_promo:  # Truthy check: works for 1, True, or any truthy value
            boost = THRESHOLDS["promotion_boost_pct"]
            discount = row.get("discount_pct", 0)

            if discount > 0:
                message = f"Khuyến mãi đang hoạt động: Giảm giá {discount*100:.0f}%, dự kiến tăng {boost}% đơn hàng"
            else:
                message = f"Đang trong đợt Promotion: Dự kiến tăng ~{boost}% doanh số"

            return Explanation(
                type=ExplanationType.PROMOTION,
                message=message,
                severity="info",
                confidence=0.8,
                details={"discount_pct": discount, "expected_boost": boost},
            )
        return None

    def _check_cross_sell(self, row: Dict[str, Any]) -> Optional[Explanation]:
        """Rule 3: Cross-sell opportunity."""
        sku = row.get("sku_encoded", row.get("sku", ""))

        if sku in self.cross_sell_skus:
            related = self._get_cross_sell_partner(sku)
            if related:
                return Explanation(
                    type=ExplanationType.CROSS_SELL,
                    message=f"Cơ hội bán chéo: Thường bán kèm với {related}",
                    severity="info",
                    confidence=0.7,
                    details={"related_product": related},
                )
        return None

    def _check_high_variance(self, row: Dict[str, Any]) -> Optional[Explanation]:
        """Rule 4: High variance warning."""
        cv = row.get("cv", row.get("variance", 0))

        if cv > THRESHOLDS["high_variance_cv"]:
            return Explanation(
                type=ExplanationType.HIGH_VARIANCE,
                message=f"Biến động cao (CV={cv:.2f}): Cần theo dõi sát để điều chỉnh",
                severity="warning",
                confidence=0.9,
                details={"cv": cv, "threshold": THRESHOLDS["high_variance_cv"]},
            )
        return None

    def _check_demand_surge(self, row: Dict[str, Any]) -> Optional[Explanation]:
        """Rule 5: Demand surge detection."""
        forecast = row.get("forecast", 0)
        avg_sales = row.get("units_sold_rolling_mean_7", row.get("avg_sales", 0))

        if avg_sales > 0:
            surge_ratio = forecast / avg_sales
            if surge_ratio > THRESHOLDS["demand_surge_threshold"]:
                pct_increase = (surge_ratio - 1) * 100
                return Explanation(
                    type=ExplanationType.DEMAND_SURGE,
                    message=f"Phát hiện tăng đột biến: Dự báo tăng {pct_increase:.0f}% so với trung bình",
                    severity="warning",
                    confidence=0.85,
                    details={"surge_ratio": surge_ratio, "pct_increase": pct_increase},
                )
        return None

    # =========================================================================
    # SHAP-BASED EXPLANATION
    # =========================================================================

    def _generate_shap_explanation(self, row: Dict[str, Any]) -> Optional[str]:
        """
        Generate explanation based on SHAP feature importance.

        Shows top N contributing features to the forecast.
        """
        if self.shap_df is None or len(self.shap_df) == 0:
            return None

        top_n = SHAP_CONFIG.get("top_features_to_explain", 5)
        translations = SHAP_CONFIG.get("feature_translations", {})

        try:
            # Get top features
            top_features = self.shap_df.head(top_n)

            if len(top_features) == 0:
                return None

            # Build explanation string
            feature_parts = []
            for i in range(len(top_features)):
                feat_row = top_features.iloc[i]
                feature_name = feat_row.get("feature", "Unknown")
                importance = feat_row.get("shap_importance", 0)

                # Translate feature name
                translated = translations.get(feature_name, feature_name)
                feature_parts.append(f"{translated} ({importance:.2f})")

            features_str = ", ".join(feature_parts[:3])  # Show top 3

            return f"📊 **Yếu tố ảnh hưởng chính**: {features_str}"

        except Exception as e:
            logger.warning(f"SHAP explanation generation failed: {e}")
            return None

    def _get_cross_sell_partner(self, sku: str) -> Optional[str]:
        """Get cross-sell partner product name."""
        if self.cross_sell_df is None or len(self.cross_sell_df) == 0:
            return None

        matches = self.cross_sell_df[
            (self.cross_sell_df["product1_sku"] == sku)
            | (self.cross_sell_df["product2_sku"] == sku)
        ]

        if len(matches) > 0:
            row = matches.iloc[0]
            if row["product1_sku"] == sku:
                return row.get("product2_name", row.get("product2_sku", "N/A"))
            else:
                return row.get("product1_name", row.get("product1_sku", "N/A"))

        return None

    # =========================================================================
    # ADVANCED EXPLANATION METHODS
    # =========================================================================

    def get_explanation_summary(self, df: pd.DataFrame) -> Dict[str, int]:
        """
        Get summary of explanation types across all rows.
        Uses vectorized apply() instead of slow iterrows().

        Returns count of each explanation type.
        """
        if df.empty:
            return {
                "stockout_warnings": 0,
                "promotions_active": 0,
                "cross_sell_opportunities": 0,
                "high_variance_items": 0,
                "demand_surges": 0,
                "normal": 0,
            }

        # Use apply() for better performance than iterrows()
        type_counts = df.apply(
            lambda row: pd.Series(self._count_explanation_types(row.to_dict())), axis=1
        )
        return type_counts.sum().astype(int).to_dict()

    def _count_explanation_types(self, row_dict: Dict[str, Any]) -> Dict[str, int]:
        """Helper to count explanation types for a single row."""
        counts = {
            "stockout_warnings": 0,
            "promotions_active": 0,
            "cross_sell_opportunities": 0,
            "high_variance_items": 0,
            "demand_surges": 0,
            "normal": 0,
        }
        explanations = self.generate_structured(row_dict)
        for exp in explanations:
            if exp.type == ExplanationType.STOCK_WARNING:
                counts["stockout_warnings"] = 1
            elif exp.type == ExplanationType.PROMOTION:
                counts["promotions_active"] = 1
            elif exp.type == ExplanationType.CROSS_SELL:
                counts["cross_sell_opportunities"] = 1
            elif exp.type == ExplanationType.HIGH_VARIANCE:
                counts["high_variance_items"] = 1
            elif exp.type == ExplanationType.DEMAND_SURGE:
                counts["demand_surges"] = 1
            elif exp.type == ExplanationType.NORMAL:
                counts["normal"] = 1
        return counts

    def get_top_risks(self, df: pd.DataFrame, top_n: int = 10) -> pd.DataFrame:
        """
        Get top N highest risk items based on explanations.
        Uses apply() for better performance than iterrows().

        Ranks by severity and confidence.
        """
        if df.empty:
            return pd.DataFrame()

        def extract_risks(row):
            """Extract risks from a single row."""
            risks = []
            explanations = self.generate_structured(row.to_dict())
            for exp in explanations:
                if exp.severity in ["warning", "critical"]:
                    risks.append(
                        {
                            "sku": row.get("sku_encoded", "Unknown"),
                            "type": exp.type.value,
                            "message": exp.message,
                            "severity": exp.severity,
                            "confidence": exp.confidence,
                            "details": str(exp.details) if exp.details else "",
                        }
                    )
            return risks

        # Apply to each row and flatten the list of lists
        all_risks = df.apply(extract_risks, axis=1).tolist()
        risks = [risk for row_risks in all_risks for risk in row_risks]

        if not risks:
            return pd.DataFrame()

        risk_df = pd.DataFrame(risks)

        # Sort by severity (critical first) then confidence
        severity_order = {"critical": 0, "warning": 1, "info": 2}
        risk_df["severity_order"] = risk_df["severity"].map(severity_order)
        risk_df = risk_df.sort_values(
            ["severity_order", "confidence"], ascending=[True, False]
        ).head(top_n)

        return risk_df.drop("severity_order", axis=1)


def generate_explanation_mock(row: Dict[str, Any]) -> str:
    """
    Standalone function for quick explanation generation.

    This is a convenience wrapper that can be used without
    initializing the full ExplanationGenerator class.
    """
    generator = ExplanationGenerator()
    explanations = generator.generate(row)
    return " | ".join(explanations)
