# FMCG Feature Engineering Pipeline

Complete feature engineering pipeline for FMCG sales forecasting with 6 workstreams.

## 🚀 Quick Start

### Run Complete Pipeline
```bash
cd src/3_feaure_enrichmens
python feature_pipeline.py
```

### With Custom Options
```bash
python feature_pipeline.py \
    --input data/2_cleaned/fmcg_sales_cleaned.parquet \
    --output data/3_features \
    --target-features 100 \
    --target-column units_sold
```

## 📋 Pipeline Overview

The pipeline runs 6 workstreams in sequence:

1. **WORKSTREAM 1: Temporal Features ⏰** - Time-based patterns, lags, seasonality
2. **WORKSTREAM 2: Aggregated Features 📊** - Store/category aggregations
3. **WORKSTREAM 3: Exogenous Features 🌦️** - Weather, stock, supply chain
4. **WORKSTREAM 4: Promotional Features 🎉** - Promotion effects, discounts
5. **WORKSTREAM 5: Interaction Features 🔗** - Cross-variable interactions
6. **WORKSTREAM 6: Feature Selection ✅** - Quality checks & selection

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
