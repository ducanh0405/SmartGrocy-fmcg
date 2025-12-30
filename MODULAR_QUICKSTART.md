# Quick Start Guide: Modular Pipeline

## Run theFull Modular Pipeline

```bash
# Ensure models are trained first
python pipeline.py full

# Run the modular business pipeline
python run_modular_pipeline.py
```

## Outputs

All outputs will be saved to `data/5_business/`:
- `demand_forecasts.json` - Sales predictions with 7 quantiles
- `inventory_recommendations.json` - Reorder points and safety stock
- `pricing_recommendations.json` - Dynamic pricing strategies
- `llm_insights.json` - AI-generated business insights

## Optional: Google Gemini API

For real LLM insights (not mock mode):

```bash
# Install LLM dependencies
pip install -r requirements_llm.txt

# Set API key
set GOOGLE_API_KEY=your_key_here
```

## Module Usage

```python
# Use modules independently
from src.modules.demand_forecasting import DemandForecaster
from src.modules.inventory_management import InventoryOptimizer
from src.modules.dynamic_pricing import PricingOptimizer
from src.modules.llm_insights import InsightGenerator
```

See **walkthrough.md** for detailed documentation.
