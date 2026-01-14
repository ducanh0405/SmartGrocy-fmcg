---
description: Quy trình tối ưu giá động cho DataStorm
---

# Dynamic Pricing Strategy Workflow

Quy trình xây dựng và áp dụng chiến lược giá động dựa trên demand forecasting và market conditions.

## 1. Chạy Pricing Optimizer

// turbo
```bash
python -c "from src.pipeline_steps import step5_business_opt; step5_business_opt.run()"
```

## 2. Pricing Module

```python
from src.modules.dynamic_pricing import PricingOptimizer

optimizer = PricingOptimizer(
    demand_forecasts_path="data/4_predictions/demand_forecasts.json",
    inventory_data_path="data/5_business/inventory_status.csv"
)

strategies = optimizer.generate_strategies(
    margin_target=0.25,
    elasticity_threshold=-1.5
)
```

## 3. Pricing Strategies

| Strategy | Condition | Price Action |
|----------|-----------|--------------|
| **Premium** | High demand + Low stock | +10-15% |
| **Promotional** | Low demand + High stock | -5-15% |
| **Competitive** | Market price pressure | Match competitors |
| **Seasonal** | Peak season | Dynamic adjustment |
| **Clearance** | End of season/Expiry | -20-40% |

## 4. Price Elasticity Analysis

```python
from src.modules.dynamic_pricing.pricing_optimizer import calculate_elasticity

elasticity = calculate_elasticity(
    price_history=df["price"],
    demand_history=df["quantity_sold"],
    window=30
)

# Elasticity interpretation:
# < -1: Elastic (price sensitive)
# > -1: Inelastic (price insensitive)
```

## 5. Competitive Intelligence Integration

```python
# Khi có dữ liệu competitor pricing
competitor_data = {
    "SKU001": {"competitor_a": 25.99, "competitor_b": 24.50},
    "SKU002": {"competitor_a": 18.00, "competitor_b": 19.25}
}

strategies = optimizer.adjust_for_competition(
    strategies=strategies,
    competitor_prices=competitor_data,
    positioning="value_leader"  # hoặc "premium", "match"
)
```

## 6. Margin Constraints

```python
pricing_config = {
    "min_margin_pct": 0.15,      # Minimum 15% margin
    "max_discount_pct": 0.30,    # Maximum 30% discount
    "price_floor_multiplier": 1.1,  # 10% above cost
    "rounding": 0.99             # Psychological pricing (.99)
}
```

## 7. Output Format

**File**: `data/5_business/pricing_recommendations.json`

```json
{
  "pricing_strategies": [
    {
      "sku_id": "SKU001",
      "store_id": "STORE01",
      "current_price": 25.00,
      "recommended_price": 27.99,
      "price_change_pct": 11.96,
      "strategy": "premium",
      "expected_impact": {
        "revenue_change_pct": 8.5,
        "margin_change_pct": 15.2,
        "demand_change_pct": -3.0
      },
      "confidence": 0.85
    }
  ]
}
```

## 8. A/B Testing Framework

```python
# Chia stores thành control/test groups
ab_test_config = {
    "control_stores": ["STORE01", "STORE03", "STORE05"],
    "test_stores": ["STORE02", "STORE04", "STORE06"],
    "duration_days": 14,
    "success_metric": "revenue_per_unit"
}
```

## 9. Dashboard Integration

Pricing recommendations được export to Neo4j:
```cypher
MATCH (s:SKU {sku_id: $sku_id})
MATCH (ps:PricingStrategy {sku_id: $sku_id})
RETURN s.current_price, ps.recommended_price, ps.strategy
```
