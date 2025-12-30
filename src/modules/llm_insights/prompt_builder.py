"""
Prompt Builder

Builds context-aware prompts for LLM insight generation.
"""

from typing import Dict, List
import json


class PromptBuilder:
    """Build prompts for LLM insight generation."""
    
    def build_insights_prompt(
        self,
        forecasts: Dict,
        inventory: Dict,
        pricing: Dict
    ) -> str:
        """
        Build comprehensive prompt for insights generation.
        
        Args:
            forecasts: Demand forecasts data
            inventory: Inventory recommendations
            pricing: Pricing strategies
            
        Returns:
            Formatted prompt string
        """
        # Extract key statistics
        forecast_meta = forecasts.get('metadata', {})
        inventory_summary = inventory.get('summary', {})
        pricing_summary = pricing.get('summary', {})
        
        # Build context
        prompt = f"""You are an expert FMCG business analyst. Analyze the following data and generate actionable business insights.

## DEMAND FORECASTS
Total predictions: {forecast_meta.get('total_predictions', 0)}
Model performance:
- R² Score: {forecast_meta.get('r2_score', 'N/A')}
- WMAPE: {forecast_meta.get('wmape', 'N/A')}
- Coverage: {forecast_meta.get('coverage', 'N/A')}

## INVENTORY STATUS
Total SKUs: {inventory_summary.get('total_skus', 0)}
Reorders needed: {inventory_summary.get('reorder_needed', 0)}
Stockout risks: {inventory_summary.get('stockout_risk_count', 0)}
Overstock risks: {inventory_summary.get('overstock_risk_count', 0)}

Risk distribution:
{json.dumps(inventory_summary.get('risk_distribution', {}), indent=2)}

## PRICING STRATEGY
Total price changes recommended: {pricing_summary.get('total_price_changes', 0)}
Average price change: {pricing_summary.get('average_price_change_pct', 0):.1f}%
Expected revenue impact: ${pricing_summary.get('expected_revenue_impact', 0):.2f}

Strategy distribution:
- Clearance pricing: {pricing_summary.get('clearance_count', 0)}
- Premium pricing: {pricing_summary.get('premium_count', 0)}
- Competitive pricing: {pricing_summary.get('competitive_count', 0)}

## TASK
Generate a comprehensive business insights report with:

1. **Executive Summary** (2-3 sentences): Key takeaways and overall business health

2. **Key Findings** (3-5 bullet points): Most important insights from the data
   - Each finding should include category (DEMAND/INVENTORY/PRICING)
   - Severity level (INFO/WARNING/HIGH)
   - Specific metrics and trends

3. **Risk Alerts** (2-3 items): Critical issues requiring immediate attention
   - Severity (HIGH/MEDIUM)
   - Specific problem description
   - Recommended action with timeline

4. **Opportunities** (2-3 items): Revenue or efficiency improvement opportunities
   - Type (PRICING/INVENTORY/DEMAND)
   - Description of the opportunity
   - Expected ROI or impact

Format your response in clear, business-friendly language. Be specific with numbers and actionable recommendations.
"""
        
        return prompt
    
    def build_category_analysis_prompt(self, category_data: Dict) -> str:
        """Build prompt for category-specific analysis."""
        return f"""Analyze the following category performance data and provide insights:

{json.dumps(category_data, indent=2)}

Provide: 1) Category trends, 2) Top performers, 3) Underperformers, 4) Recommendations
"""
    
    def build_store_analysis_prompt(self, store_data: Dict) -> str:
        """Build prompt for store-specific analysis."""
        return f"""Analyze the following store performance data:

{json.dumps(store_data, indent=2)}

Provide: 1) Store performance assessment, 2) Inventory health, 3) Pricing effectiveness, 4) Action items
"""
