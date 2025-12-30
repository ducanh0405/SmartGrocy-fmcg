# Demos - Business Intelligence Platform

This folder contains demo scripts for all business modules.

## Available Demos

### 📊 Demand Forecasting
```bash
python demos/forecast_demo.py --mode single
python demos/forecast_demo.py --mode batch
```
- Multi-step forecasting (7 days ahead)
- Quantile predictions (Q02-Q98)
- Recursive feature generation

### 📦 Inventory Management
```bash
python demos/inventory_demo.py --mode abc
python demos/inventory_demo.py --mode eoq
python demos/inventory_demo.py --mode both
```
- ABC Analysis (Pareto classification)
- EOQ Optimization (73.7% cost savings)
- Service level recommendations

### 💡 Actionable Insights
```bash
python demos/insights_demo.py --mode sample
python demos/insights_demo.py --mode real
```
- Risk alerts (stockout, overstock)
- Executive summary generation
- Priority-based recommendations

### 🧺 Market Basket Analysis
```bash
python demos/basket_demo.py
```
- Product affinity discovery
- Bundle opportunities
- Shelf layout suggestions

### 🔗 Product Recommendations
```bash
python demos/recommendation_demo.py --mode standard
python demos/recommendation_demo.py --mode hybrid
```
- Collaborative filtering
- Cross-sell matrix
- Basket-aware recommendations

### 👥 Customer Segmentation
```bash
python demos/segmentation_demo.py
```
- RFM Analysis
- 11 customer segments
- CLV calculation
- Marketing recommendations

## Running All Demos

```bash
# Run from project root
cd d:\datastorm\datastorm

# Each demo
python demos/forecast_demo.py
python demos/inventory_demo.py
python demos/insights_demo.py
python demos/basket_demo.py
python demos/recommendation_demo.py
python demos/segmentation_demo.py
```

## Output Files

All demo outputs are saved to `data/5_business/`:
- `demand_forecasts.json`
- `abc_analysis.csv`
- `eoq_optimization.csv`
- `actionable_insights_demo.json`
- `market_basket_analysis.json`
- `product_recommendations.json`
- `customer_segmentation.json`
- `rfm_analysis.csv`
