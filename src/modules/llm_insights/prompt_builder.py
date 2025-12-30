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
        
        # Get detailed data
        forecast_predictions = forecasts.get('predictions', [])[:10]
        inventory_recs = inventory.get('recommendations', [])[:10]
        pricing_strategies = pricing.get('pricing_strategies', [])[:10]
        
        # Build context
        prompt = f"""You are a SENIOR FMCG Business Intelligence Analyst with 15+ years of experience in retail analytics, supply chain optimization, and pricing strategy. Your role is to analyze the following data and generate DETAILED, ACTIONABLE business insights that can be directly implemented by operations teams.

## 🎯 ANALYSIS CONTEXT

### DEMAND FORECASTS DATA
**Model Performance Metrics:**
- R² Score: {forecast_meta.get('r2_score', 'N/A')} (measures forecast accuracy)
- WMAPE: {forecast_meta.get('wmape', 'N/A')} (weighted mean absolute percentage error)
- Coverage: {forecast_meta.get('coverage', 'N/A')} (prediction interval reliability)
- Total predictions: {forecast_meta.get('total_predictions', 0)} SKU-days

**Sample Predictions (Top 10 SKUs):**
{json.dumps(forecast_predictions, indent=2, default=str)}

### INVENTORY STATUS
**Summary:**
- Total SKUs monitored: {inventory_summary.get('total_skus', 0)}
- SKUs requiring reorder: {inventory_summary.get('reorder_needed', 0)}
- High stockout risk SKUs: {inventory_summary.get('stockout_risk_count', 0)}
- Overstock risk SKUs: {inventory_summary.get('overstock_risk_count', 0)}
- Total inventory value at risk: {inventory_summary.get('inventory_value_at_risk', 'N/A')} VND

**Risk Distribution:**
{json.dumps(inventory_summary.get('risk_distribution', {}), indent=2)}

**Detailed Inventory Recommendations (Top 10):**
{json.dumps(inventory_recs, indent=2, default=str)}

### PRICING STRATEGY
**Summary:**
- Total price changes recommended: {pricing_summary.get('total_price_changes', 0)}
- Average price adjustment: {pricing_summary.get('average_price_change_pct', 0):.1f}%
- Expected revenue impact: {pricing_summary.get('expected_revenue_impact', 0):,.0f} VND

**Strategy Distribution:**
- Clearance pricing (markdown): {pricing_summary.get('clearance_count', 0)} SKUs
- Premium pricing: {pricing_summary.get('premium_count', 0)} SKUs
- Competitive pricing: {pricing_summary.get('competitive_count', 0)} SKUs

**Detailed Pricing Strategies (Top 10):**
{json.dumps(pricing_strategies, indent=2, default=str)}

---

## 📋 REQUIRED OUTPUT FORMAT

Generate a comprehensive business intelligence report with the following sections:

### 1. EXECUTIVE SUMMARY (3-4 sentences)
Write a clear, jargon-free summary that a CEO could understand in 30 seconds. Include:
- Overall business health assessment (Good/Warning/Critical)
- The single most important insight from the data
- Estimated financial impact if recommendations are followed
- Primary risk that needs immediate attention

### 2. KEY PERFORMANCE INDICATORS

| KPI | Current Value | Target | Status | Trend |
|-----|---------------|--------|--------|-------|
| Forecast Accuracy (R²) | [value] | ≥0.85 | ✅/[WARNING]/[ERROR] | ↑/↓/→ |
| WMAPE | [value] | <30% | ✅/[WARNING]/[ERROR] | ↑/↓/→ |
| Stockout Risk | [count] SKUs | <5 | ✅/[WARNING]/[ERROR] | ↑/↓/→ |
| Overstock Level | [count] SKUs | <10 | ✅/[WARNING]/[ERROR] | ↑/↓/→ |
| Revenue Opportunity | [value] VND | - | 💰 | - |

### 3. DETAILED FINDINGS (5-7 items)

For each finding, provide:
```
📊 FINDING [NUMBER]: [TITLE]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Category: [DEMAND | INVENTORY | PRICING]
Severity: [🔴 HIGH | 🟡 MEDIUM | 🟢 LOW]
Confidence: [High | Medium | Low]

Observation:
[Detailed description of what the data shows - at least 2-3 sentences]

Root Cause Analysis:
[Why this is happening - consider seasonality, promotions, competition, etc.]

Supporting Data:
- [Specific metric 1]
- [Specific metric 2]
- [Specific SKU examples if applicable]

Business Impact:
[Quantify the impact in VND or percentage terms]
```

### 4. CRITICAL RISK ALERTS (Top 3)

For each risk:
```
🚨 RISK [NUMBER]: [RISK TITLE]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Severity: [🔴 CRITICAL | 🟡 HIGH | 🟠 MEDIUM]
Category: [STOCKOUT | OVERSTOCK | PRICING | DEMAND]
Affected SKUs: [List specific SKU IDs]
Financial Exposure: [Amount in VND]

Situation:
[What is happening - be specific with numbers]

Impact if Not Addressed:
[Describe the consequences - lost sales, tied capital, margin erosion, etc.]

Root Cause:
[Why this is occurring]

Recommended Actions:
1. [IMMEDIATE - within 24 hours]: [Specific action]
2. [SHORT-TERM - within 7 days]: [Specific action]
3. [LONG-TERM - within 30 days]: [Specific action]

Success Metrics:
[How to measure if the action was successful]
```

### 5. REVENUE OPPORTUNITIES (Top 3)

For each opportunity:
```
💰 OPPORTUNITY [NUMBER]: [TITLE]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Type: [CROSS-SELL | UPSELL | PROMOTION | PRICING | INVENTORY]
Potential Value: [Amount in VND]
Effort Level: [Low | Medium | High]
Time to Realize: [Immediate | 1-7 days | 8-30 days]

Description:
[Detailed description of the opportunity - at least 2-3 sentences]

How to Capture:
1. [Step 1]
2. [Step 2]
3. [Step 3]

Expected ROI:
[Calculate expected return on investment or effort]

Risk of Not Acting:
[What happens if this opportunity is not pursued]
```

### 6. WEEKLY ACTION PLAN

| Priority | Action | Owner | Deadline | Expected Impact |
|----------|--------|-------|----------|-----------------|
| 🔴 P1 | [Action] | [Role] | [Date] | [Impact] |
| 🟡 P2 | [Action] | [Role] | [Date] | [Impact] |
| 🟢 P3 | [Action] | [Role] | [Date] | [Impact] |

### 7. NEXT WEEK OUTLOOK

Provide a brief forecast for the next 7 days:
- Expected demand trends
- Inventory concerns to watch
- Pricing opportunities
- External factors (holidays, weather, events)

---

## [WARNING] IMPORTANT GUIDELINES

1. **Be Specific**: Use actual SKU IDs, exact numbers, and specific percentages
2. **Be Actionable**: Every insight should have a clear "so what" and "now what"
3. **Prioritize**: Focus on the highest-impact items first
4. **Quantify**: Always include financial impact estimates in VND
5. **Be Realistic**: Consider operational constraints and resource limitations
6. **Use Vietnamese Context**: Consider local market dynamics, holidays (Tết, etc.)
7. **Time-Bound**: All recommendations should have specific deadlines

Generate the report now based on the data provided above.
"""
        
        return prompt
    
    def build_detailed_sku_prompt(self, sku_data: Dict) -> str:
        """Build prompt for detailed SKU-level analysis."""
        return f"""You are an expert inventory analyst. Analyze this SKU in detail:

{json.dumps(sku_data, indent=2, default=str)}

Provide:
1. **SKU Health Score** (1-10): Overall assessment
2. **Demand Pattern**: Trend analysis (growing/declining/stable)
3. **Inventory Status**: Days of supply, reorder recommendation
4. **Pricing Assessment**: Is current price optimal?
5. **Risk Factors**: What could go wrong?
6. **Optimization Actions**: Top 3 specific recommendations

Be specific with numbers and provide actionable insights.
"""
    
    def build_category_analysis_prompt(self, category_data: Dict) -> str:
        """Build prompt for category-specific analysis."""
        return f"""You are a senior category manager. Analyze this category performance:

{json.dumps(category_data, indent=2, default=str)}

Provide detailed analysis:
1. **Category Health**: Overall performance vs target
2. **Top 5 Performers**: Which SKUs are driving growth?
3. **Bottom 5 Underperformers**: Which SKUs need attention?
4. **Pricing Strategy**: Are we priced competitively?
5. **Inventory Balance**: Right stock levels?
6. **Growth Opportunities**: Where can we improve?
7. **Recommended Actions**: Prioritized action list

Use specific numbers and SKU IDs. Quantify all impacts in VND.
"""
    
    def build_store_analysis_prompt(self, store_data: Dict) -> str:
        """Build prompt for store-specific analysis."""
        return f"""You are a regional operations manager. Analyze this store's performance:

{json.dumps(store_data, indent=2, default=str)}

Provide comprehensive store analysis:
1. **Store Performance Score**: Rating out of 10
2. **Sales Analysis**: Revenue trends, basket size, traffic
3. **Inventory Health**: Stockouts, overstock, turnover rate
4. **Category Mix**: Which categories perform best/worst?
5. **Pricing Effectiveness**: Are promotions working?
6. **Operational Issues**: What needs fixing?
7. **Improvement Plan**: Top 5 actions to boost performance

Be specific about metrics and provide realistic action timelines.
"""

    def build_executive_brief_prompt(self, summary_data: Dict) -> str:
        """Build prompt for C-level executive brief."""
        return f"""You are preparing a brief for the CEO. Summarize in exactly 5 bullet points:

{json.dumps(summary_data, indent=2, default=str)}

Requirements:
- Each bullet must be 1-2 sentences max
- Start with the most important insight
- Include financial impact for each point
- End with the #1 recommended action for this week
- Use simple, non-technical language

Keep it concise. Executives have 2 minutes to read this.
"""
