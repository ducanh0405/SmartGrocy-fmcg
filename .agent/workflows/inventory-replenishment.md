---
description: Quy trình tối ưu bổ sung hàng tồn kho cho DataStorm
---

# Inventory Replenishment Workflow

Quy trình quản lý và tối ưu hàng tồn kho dựa trên ABC-XYZ analysis và demand forecasting.

## 1. Chạy Inventory Analysis

// turbo
```bash
python -c "from src.pipeline_steps import step5_business_opt; step5_business_opt.run()"
```

## 2. ABC-XYZ Classification

```python
from src.modules.inventory_management import ABCEOQAnalyzer, XYZAnalyzer

abc_analyzer = ABCEOQAnalyzer(
    revenue_data=df,
    abc_thresholds={"A": 0.8, "B": 0.95, "C": 1.0}
)

xyz_analyzer = XYZAnalyzer(
    demand_data=df,
    cv_thresholds={"X": 0.5, "Y": 1.0, "Z": float("inf")}
)

abc_xyz_matrix = abc_analyzer.merge_with_xyz(xyz_analyzer.results)
```

**ABC Classification (Value):**
- **A**: Top 80% revenue (20% items) → Tight control
- **B**: Next 15% revenue (30% items) → Moderate control
- **C**: Bottom 5% revenue (50% items) → Simple control

**XYZ Classification (Variability):**
- **X**: CV < 0.5 → Stable demand, easy to forecast
- **Y**: 0.5 ≤ CV < 1.0 → Variable demand
- **Z**: CV ≥ 1.0 → Highly unpredictable

## 3. Safety Stock Calculation

```python
from src.modules.inventory_management import InventoryManager

manager = InventoryManager(
    forecasts=demand_forecasts,
    service_level=0.95,  # 95% in-stock target
    lead_time_days=7
)

recommendations = manager.calculate_safety_stock(
    method="demand_uncertainty",  # Uses forecast prediction intervals
    abc_xyz_multipliers={
        "AX": 1.0, "AY": 1.5, "AZ": 2.0,
        "BX": 1.2, "BY": 1.8, "BZ": 2.5,
        "CX": 1.5, "CY": 2.0, "CZ": 3.0
    }
)
```

## 4. EOQ (Economic Order Quantity)

```python
eoq_results = abc_analyzer.calculate_eoq(
    ordering_cost=50,        # Cost per order
    holding_cost_pct=0.25,   # 25% of item value per year
    demand_forecast=forecasts
)
```

**EOQ Formula**: √(2DS/H)
- D = Annual demand
- S = Ordering cost per order
- H = Holding cost per unit per year

## 5. Reorder Point Calculation

```python
reorder_points = manager.calculate_reorder_points(
    lead_time_days=7,
    safety_stock=safety_stock_df,
    avg_daily_demand=forecasts["prediction"] / 7
)
```

**Formula**: ROP = (Lead Time × Average Daily Demand) + Safety Stock

## 6. Output Format

**File**: `data/5_business/inventory_recommendations.json`

```json
{
  "recommendations": [
    {
      "sku_id": "SKU001",
      "store_id": "STORE01",
      "abc_class": "A",
      "xyz_class": "X",
      "abc_xyz_segment": "AX",
      "current_stock": 150,
      "safety_stock": 45,
      "reorder_point": 95,
      "recommended_order_qty": 200,
      "eoq": 180,
      "risk_level": "low",
      "action": "Order when stock reaches 95 units",
      "days_of_supply": 12
    }
  ]
}
```

## 7. Risk Assessment

| Risk Level | Condition | Action |
|------------|-----------|--------|
| **Critical** | Stock < Safety Stock | Immediate reorder |
| **High** | Stock < Reorder Point | Place order today |
| **Medium** | Stock approaching ROP | Schedule order |
| **Low** | Stock > 2× ROP | Monitor only |

## 8. Automated Alerts

```python
from src.core.utils.monitoring import InventoryMonitor

monitor = InventoryMonitor()
alerts = monitor.check_stock_levels(
    inventory_df=current_inventory,
    recommendations=recommendations,
    alert_thresholds={
        "critical": 0.5,   # 50% below safety stock
        "high": 1.0,       # At or below safety stock
        "medium": 1.5      # 1.5× safety stock
    }
)
```

## 9. Neo4j Integration

```cypher
MATCH (s:SKU)-[:HAS_INVENTORY_REC]->(rec:InventoryRecommendation)
WHERE rec.risk_level = 'critical'
RETURN s.sku_id, rec.current_stock, rec.reorder_point, rec.action
ORDER BY rec.days_of_supply ASC
```
