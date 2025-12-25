# FMCG Feature Engineering Workstreams

Modular feature engineering workstreams for FMCG sales forecasting. Each workstream focuses on specific feature types and can be run independently or as part of the complete pipeline.

## 🚀 Quick Start

### Run Complete Pipeline
```bash
# From project root
python run_complete_pipeline_new.py
```

### Run Individual Workstreams
```bash
cd src/3_feaure_enrichmens

# Run specific workstream
python -c "
from WS1 import TemporalWorkstream
import pandas as pd

df = pd.read_parquet('../../../data/2_cleaned/fmcg_sales_cleaned_clean.parquet')
ws = TemporalWorkstream()
df_result = ws.execute(df)
print(f'Created {len(ws.created_features)} temporal features')
"
```

## 📋 Workstreams Overview

The feature engineering pipeline consists of 6 modular workstreams:

1. **WS1: Temporal Features** (`ws1_temporal.py`) ⏰
   - Lag features (1, 3, 7, 14, 28, 60, 90 days)
   - Rolling statistics (mean, std, median)
   - Seasonal patterns (YoY, WoW, MoM)
   - Trend indicators

2. **WS2: Aggregated Features** (`WS2.py`) 📊
   - Store-level aggregations
   - Category-level aggregations
   - SKU-level aggregations
   - Brand-level aggregations
   - Ranking features

3. **WS3: Exogenous Features** (`WS3.py`) 🌦️
   - Stock/inventory features
   - Calendar features
   - Holiday features
   - Seasonal features

4. **WS4: Promotional Features** (`WS4.py`) 🎉
   - Promotion effectiveness
   - Discount analysis
   - Price elasticity
   - Promotional timing

5. **WS5: Interaction Features** (`WS5.py`) 🔗
   - Feature interactions
   - Polynomial features
   - Ratio features
   - Cross-variable effects

6. **WS6: Feature Selection** (`WS6.py`) ✅
   - Correlation analysis
   - Variance filtering
   - Feature scaling
   - Quality validation

## 🎯 Command Line Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--input` | `-i` | `data/sample/sample_fmcg_sales_cleaned_1percent_timebased.parquet` | Input data path (sample for testing) |
| `--output` | `-o` | `data/3_features_sample` | Output directory |
| `--target-features` | `-n` | `50` | Number of features to select (optimized for sample) |
| `--target-column` | `-t` | `units_sold` | Target column name |
| `--save-intermediates` | | `True` | Save intermediate features |

## 📊 Expected Input Data

The pipeline expects data with these columns (flexible - adapts to available data):

### Required
- `date` - Date column for temporal features
- `units_sold` - Target variable

### Recommended
- `store_id` - Store identifier
- `sku_id` - Product identifier
- `category` - Product category
- `promo_flag` - Promotion indicator (0/1)
- `discount_pct` - Discount percentage
- `temperature` - Weather data
- `stock_on_hand` - Inventory data
- `supplier_id` - Supplier information

## 📂 Output Files

Pipeline saves results to `data/3_features/`:

- `final_selected_features.parquet` - Final selected features
- `ws1_temporal_features.parquet` - Temporal features
- `ws2_aggregated_features.parquet` - Aggregated features
- `ws3_exogenous_features.parquet` - Exogenous features
- `ws4_promotional_features.parquet` - Promotional features
- `ws5_interaction_features.parquet` - Interaction features

## 🔧 Programmatic Usage

```python
from src.feaure_enrichmens.feature_pipeline import FMCGFeaturePipeline

# Initialize pipeline
pipeline = FMCGFeaturePipeline(
    input_path="data/2_cleaned/fmcg_sales_cleaned.parquet",
    output_dir="data/3_features",
    target_column="units_sold"
)

# Run complete pipeline
success = pipeline.run_complete_pipeline(
    target_features=100,
    save_intermediates=True
)
```

## 🧪 Testing

Run the test to verify pipeline functionality:

```bash
cd src/3_feaure_enrichmens
python -c "
import sys
sys.path.append('.')
from feature_pipeline import FMCGFeaturePipeline
pipeline = FMCGFeaturePipeline()
print('✅ Pipeline import successful')
"
```

## 📈 Feature Engineering Summary

| Workstream | Features | Description |
|------------|----------|-------------|
| WS1 Temporal | 68 | Time patterns, lags, rolling stats |
| WS2 Aggregated | 32 | Store/category aggregations |
| WS3 Exogenous | 52 | Weather, stock, supply chain |
| WS4 Promotional | 53 | Promotion effects, discounts |
| WS5 Interaction | 39 | Cross-variable interactions |
| **Total** | **244+** | **Complete feature set** |

## ⚡ Performance Notes

- **Memory**: Uses Polars lazy evaluation for efficiency
- **Speed**: Optimized for large datasets
- **Scalability**: Parallel processing ready
- **Robustness**: Handles missing data gracefully
- **Scaling**: Standardizes all continuous features (mean=0, std=1) for ML compatibility
- **Data Leakage Protection**: All temporal features use shift(1) to prevent future information leakage

## 🚨 Troubleshooting

### Import Errors
```bash
# Ensure you're in the correct directory
cd src/3_feaure_enrichmens

# Check Python path
python -c "import sys; print(sys.path)"
```

### Data Loading Issues
- Pipeline tries multiple default paths
- Check file permissions and formats
- Ensure data has required columns

### Memory Issues
- Reduce `target_features` parameter
- Process data in chunks
- Use `save_intermediates=False`

## 🎯 Next Steps

After running the pipeline:

1. **Model Training**: Use `final_selected_features.parquet`
2. **Feature Analysis**: Examine intermediate files
3. **A/B Testing**: Compare different feature sets
4. **Model Evaluation**: Assess feature importance

## 📞 Support

For issues or questions:
- Check the workstream files (WS1.py - WS6.py) for detailed implementation
- Review logs for error details
- Ensure all dependencies are installed

---

**🎉 Happy Feature Engineering!**
