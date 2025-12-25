# FMCG Data Ingestion & Statistical Analysis

This module provides comprehensive data ingestion and statistical analysis capabilities for FMCG (Fast-Moving Consumer Goods) sales data.

## Features

### 1. Basic Statistical Analysis
- **Distributions**: Min, max, mean, median, std, skewness, kurtosis for all numeric variables
- **Missing Values**: Analysis of missing value patterns across all columns
- **Correlations**: Pearson (linear) and Spearman (monotonic) correlation analysis

### 2. Hierarchical Analysis
- **Multi-level Aggregation**: Analysis at Total, Country, City, Store, Store×Product, Store×Product×Date levels
- **Consistency Checks**: Verification that product totals equal store sales
- **Data Density**: Analysis of data completeness at different hierarchical levels

### 3. Time Series Analysis
- **Trend Analysis**: Linear, quadratic, and non-linear trend identification
- **Seasonality Detection**: Weekly, monthly, yearly patterns
- **ACF/PACF**: Autocorrelation and partial autocorrelation functions
- **Top Products**: Time series plots for best-selling SKUs

### 4. Outlier Detection
- **IQR Method**: Interquartile range based outlier detection (1.5×IQR rule)
- **Z-Score Method**: Standard deviation based outlier detection (|z| > 3)
- **Stratified Analysis**: Outlier detection by store, product category
- **Root Cause Analysis**: Investigation of promotion, stock-out, and data error impacts

### 5. Exogenous Factor Analysis
- **Weather Impact**: Correlation between temperature/rainfall and sales
- **Promotion Analysis**: Impact of promo_flag on sales performance
- **Discount Elasticity**: Price elasticity analysis (demand sensitivity to discounts)
- **Stock-Out Impact**: Analysis of sales losses due to stock-outs

## Installation

Install required dependencies:

```bash
pip install -r requirements.txt
```

## Quick Start

### Basic Usage

```python
import polars as pl
from src.data_ingestion import run_comprehensive_statistical_analysis

# Load FMCG sales data from transactions.parquet
df = pl.read_parquet("data/1_parquet/transactions.parquet")

# Run comprehensive analysis
results = run_comprehensive_statistical_analysis(df, output_dir="reports")
```

### Individual Analyzers

```python
from src.1_data_ingestion import (
    BasicStatisticalAnalyzer,
    HierarchicalAnalyzer,
    TimeSeriesAnalyzer,
    OutlierAnalyzer,
    ExogenousFactorAnalyzer
)

# Initialize analyzers
basic_analyzer = BasicStatisticalAnalyzer(df)

# Run specific analyses
distributions = basic_analyzer.analyze_distributions()
missing_analysis = basic_analyzer.analyze_missing_values()
correlations = basic_analyzer.analyze_correlations()

# Create distribution plots
basic_analyzer.create_distribution_plots("distribution_plots.html")
```

### Example with Sample Data

```python
from src.data_ingestion import run_example_analysis

# Run complete analysis on sample data
run_example_analysis()
```

## Data Requirements

The analyzer expects FMCG sales data with the following recommended columns:

### Core Sales Data
- `date`: Transaction date
- `product_id`: Product identifier
- `store_id`: Store identifier
- `country`: Country name
- `city`: City name
- `units_sold`: Quantity sold
- `net_sales`: Sales amount (after discounts)
- `gross_sales`: Sales amount (before discounts)

### Optional but Recommended
- `promo_flag`: Boolean indicating promotional period
- `discount_pct`: Discount percentage applied
- `stock_out_flag`: Boolean indicating stock-out situation
- `temperature`: Weather temperature
- `rain_mm`: Rainfall amount
- `product_category`: Product category classification
- `store_type`: Store type classification

## Output

The analysis generates:

1. **Console Output**: Detailed statistical summaries and insights
2. **Interactive Plots**: HTML files with distribution and time series visualizations
3. **Results Dictionary**: Comprehensive analysis results for further processing

### Sample Output Structure

```
analysis_output/
├── distribution_plots.html      # Interactive distribution plots
├── time_series_plots.html       # Time series analysis plots
└── [analysis results in memory] # Dictionary with all statistical results
```

## Key Analysis Insights

### Data Quality Indicators
- **Missing Values**: Identify columns with high missing rates
- **Distribution Skewness**: Detect heavily skewed variables needing transformation
- **Outlier Percentage**: Assess data cleanliness

### Business Insights
- **Top Products**: Best-selling SKUs and their sales patterns
- **Seasonal Patterns**: Weekly/monthly sales cycles
- **Promotion Effectiveness**: Sales uplift during promotional periods
- **Weather Sensitivity**: Impact of external factors on sales

### Statistical Validation
- **Correlation Strength**: Linear vs monotonic relationships
- **Hierarchical Consistency**: Data integrity across aggregation levels
- **Time Series Stationarity**: Trend and seasonality characteristics

## Advanced Usage

### Custom Analysis Parameters

```python
# Time series analysis for specific number of top products
ts_analyzer = TimeSeriesAnalyzer(df)
results = ts_analyzer.analyze_time_series_patterns(top_n_products=5)

# Outlier detection with custom thresholds
outlier_analyzer = OutlierAnalyzer(df)
iqr_results = outlier_analyzer.detect_outliers_iqr(multiplier=2.0)  # 2.0 * IQR
zscore_results = outlier_analyzer.detect_outliers_zscore(threshold=2.5)  # |z| > 2.5
```

### Integration with Data Pipeline

```python
# Use in data processing pipeline
from src.data_ingestion import run_comprehensive_statistical_analysis

def process_fmcg_data(df: pl.DataFrame) -> pl.DataFrame:
    # Run statistical analysis
    analysis_results = run_comprehensive_statistical_analysis(df)

    # Check data quality thresholds
    if analysis_results['distributions']['net_sales']['missing_percentage'] > 5:
        print("Warning: High missing values in sales data")

    # Proceed with cleaning based on insights
    return df  # or cleaned version
```

## Performance Notes

- Uses Polars for high-performance data processing
- Lazy evaluation for memory efficiency
- Parallel processing for correlation analysis
- Optimized for large datasets (millions of rows)

## Troubleshooting

### Common Issues

1. **Memory Errors**: Use Polars lazy evaluation or sample data
2. **Missing Dependencies**: Run `pip install -r requirements.txt`
3. **Date Format Issues**: Ensure date columns are properly parsed
4. **Large Datasets**: Consider sampling for initial analysis

### Data Validation

Before analysis, ensure:
- Numeric columns are properly typed (Float32, Int32, etc.)
- Date columns are in datetime format
- Categorical columns are consistently formatted
- No duplicate critical identifiers

## Contributing

When adding new analysis methods:

1. Follow the class structure (inherit from FMCGStatisticalAnalyzer)
2. Include comprehensive docstrings
3. Add error handling for missing columns
4. Update the main `run_comprehensive_statistical_analysis` function
5. Add corresponding methods to `__init__.py`
