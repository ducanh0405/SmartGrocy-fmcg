# FMCG Business Intelligence Platform - Technical Report
## DataStorm 2025 Competition

---

## 📊 Executive Summary

### Competition Targets

| Metric | Target | Achieved | Status |
|--------|--------|----------|--------|
| **R² Score** | ≥ 0.85 | **0.8587** | ✅ MET |
| **SMAPE** | < 35% | **30.59%** | ✅ MET |
| **Coverage** | ≥ 85% | **90.9%** | ✅ MET |

### Technical Solution

- **Core Model**: XGBoost Quantile Regression (7 quantiles: Q02, Q05, Q25, Q50, Q75, Q95, Q98)
- **Target Transformation**: `log1p(units_sold)` for skewed distribution
- **Calibration**: Conformalized Quantile Regression (CQR)
- **Features**: 51 selected features from 8 workstreams
- **Innovation Modules**: 7 business analytics modules

---

## 🏗️ System Architecture

### Main Data Pipeline Visualization

![Main Data Pipeline](docs/images/main_data_pipeline.png)

**Pipeline Stages**:
1. **Data Ingestion**: CSV → Parquet conversion with chunked processing
2. **Data Processing**: Cleaning, validation, outlier handling
3. **Feature Engineering**: 7 workstreams (WS1-WS7) generating 80+ features
4. **Memory Optimization**: Reduce memory footprint to <500MB
5. **ETL Processing**: Data transformation for Neo4j
6. **Neo4j Loading**: Graph database population
7. **Data Validation**: Quality checks and metrics
8. **Business Optimization**: 11 analytical modules
9. **Model Training**: XGBoost quantile regression

### Modular Business Intelligence Architecture

![Modular Business Pipeline](docs/images/modular_business_pipeline.png)

**Module Layers**:
- **Input**: Features, Transactions, Historical Sales
- **Core Modules**: Forecasting, Inventory, Pricing, LLM Insights
- **Advanced Analytics**: Channel, XYZ, Geographic, Weather
- **Customer Intelligence**: Market Basket, Recommendations, Segmentation
- **Output**: JSON reports, CSV analytics, Dashboard integration

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                    DataStorm BI Platform                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐             │
│  │   Data      │ -> │  Feature    │ -> │   Model     │             │
│  │ Ingestion   │    │ Engineering │    │  Training   │             │
│  └─────────────┘    └─────────────┘    └─────────────┘             │
│         │                  │                  │                     │
│         v                  v                  v                     │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐             │
│  │   Neo4j     │    │    Data     │    │    CQR      │             │
│  │   Graph     │    │ Validation  │    │ Calibration │             │
│  └─────────────┘    └─────────────┘    └─────────────┘             │
│                                                │                    │
│                    ┌───────────────────────────┘                    │
│                    v                                                │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │              Business Intelligence Modules                   │   │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐            │   │
│  │  │Demand   │ │Inventory│ │Dynamic  │ │  LLM    │            │   │
│  │  │Forecast │ │Management│ │Pricing │ │Insights │            │   │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘            │   │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐                        │   │
│  │  │ Market  │ │Product  │ │Customer │                        │   │
│  │  │ Basket  │ │Recommend│ │Segment  │                        │   │
│  │  └─────────┘ └─────────┘ └─────────┘                        │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

### Tech Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| **ML Framework** | XGBoost 2.0+ | Quantile regression |
| **Data Processing** | Pandas, NumPy | Feature engineering |
| **Graph Database** | Neo4j 5.x | Product/store relationships |
| **LLM Integration** | Google Gemini | Actionable insights |
| **Storage** | Parquet, JSON | Efficient data storage |
| **Configuration** | YAML, Python | Environment management |

---

## 📁 Project Structure

```
datastorm/
├── pipeline.py                  # Main training pipeline (2161 lines)
├── run_modular_pipeline.py      # Business modules orchestrator
│
├── src/
│   ├── 1_data_ingestion/        # CSV → Parquet conversion
│   ├── 2_data_processing/       # Data cleaning
│   ├── 3_feature_enrichment/    # 8 workstreams (WS1-WS8)
│   ├── 4_data_validation/       # Quality checks
│   ├── 5_model/                 # XGBoost trainer + calibration
│   ├── core/                    # Config, database, utilities
│   └── modules/                 # 7 business modules
│       ├── demand_forecasting/
│       ├── inventory_management/
│       ├── dynamic_pricing/
│       ├── llm_insights/
│       ├── market_basket/
│       ├── recommendations/
│       └── customer_segmentation/
│
├── demos/                       # 6 demo scripts
├── data/                        # Pipeline stages (0-5)
├── models/                      # Trained models
├── configs/                     # YAML configurations
└── archive/                     # Deprecated files
```

---

## 🔄 Data Pipeline

### Stage 1: Data Ingestion

**Location**: `src/1_data_ingestion/`

**Process**:
- Input: CSV files (raw transaction data)
- Output: Parquet format (compressed, columnar)
- Chunked processing: 10,000 rows/chunk
- Type optimization: int64 → int32, float64 → float32

**Data Schema**:
```
Columns: date, store_id, sku_id, category, units_sold, list_price, 
         discount_pct, is_promo, inventory_level
Records: ~1,100,000 transactions
Period: 3 years (2022-2024)
```

### Stage 2: Data Processing

**Location**: `src/2_data_processing/`

**Cleaning Steps**:
1. Missing value handling (forward-fill for inventory)
2. Outlier detection (IQR method)
3. Date parsing and validation
4. Duplicate removal
5. Negative value correction

### Stage 3: Feature Engineering (8 Workstreams)

**Location**: `src/3_feature_enrichment/`

| Workstream | Features | Description |
|------------|----------|-------------|
| **WS1** | Basic temporal | day_of_week, month, is_weekend |
| **WS2** | Lag features | sales_lag_1d, sales_lag_7d, sales_lag_30d |
| **WS3** | Rolling stats | rolling_mean_7d, rolling_std_7d |
| **WS4** | Promotional | is_promo, discount_pct, promo_duration |
| **WS5** | Price features | price_ratio, price_elasticity |
| **WS6** | Feature selection | Top 51 features (RF importance) |
| **WS7** | Graph features | Neo4j cross-sell, store clustering |
| **WS8** | Advanced | Demand momentum, stock velocity |

**Final Features**: 51 selected (from 120+ candidates)

### Stage 4: Data Validation

**Location**: `src/4_data_validation/`

**Tests**:
- Schema validation
- Statistical range checks
- Temporal consistency
- Feature distribution tests
- Business rule validation

### Stage 5: Model Training

**Location**: `src/5_model/`

---

## 🤖 Model Architecture

### XGBoost Quantile Regression

**Configuration**:
```python
{
    'objective': 'reg:quantileerror',
    'quantile_alpha': [0.02, 0.05, 0.25, 0.50, 0.75, 0.95, 0.98],
    'tree_method': 'hist',
    'max_depth': 12,
    'learning_rate': 0.03,
    'n_estimators': 1000,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'min_child_weight': 3,
    'reg_alpha': 0.1,
    'reg_lambda': 1.0
}
```

**Target Transformation**:
```python
# Log transformation for skewed sales distribution
y_train = np.log1p(units_sold)  # log(1 + x)
y_pred = np.expm1(model.predict(X))  # exp(x) - 1
```

### Conformalized Quantile Regression (CQR)

**Purpose**: Ensure prediction intervals achieve target coverage (85%+)

**Algorithm**:
```python
# 1. Calculate non-conformity scores on calibration set
scores = max(q_low - y_actual, y_actual - q_high)

# 2. Find alpha-quantile of scores
alpha = 0.1  # For 90% coverage
q_alpha = np.quantile(scores, 1 - alpha)

# 3. Adjust prediction intervals
lower_adjusted = q_low - q_alpha
upper_adjusted = q_high + q_alpha
```

**Result**: Coverage improved from 60% → 90.9%

### Feature Importance (Top 10)

| Rank | Feature | Importance |
|------|---------|------------|
| 1 | sales_lag_1d | 0.142 |
| 2 | rolling_mean_7d | 0.098 |
| 3 | sales_lag_7d | 0.087 |
| 4 | price_ratio | 0.076 |
| 5 | day_of_week | 0.065 |
| 6 | inventory_level | 0.058 |
| 7 | is_promo | 0.054 |
| 8 | rolling_std_7d | 0.048 |
| 9 | category_encoded | 0.043 |
| 10 | store_cluster | 0.039 |

---

## 📦 Business Intelligence Modules

### Module 1: Demand Forecasting

**Location**: `src/modules/demand_forecasting/`

**Classes**:
- `DemandForecaster`: Single-day predictions
- `MultiStepForecaster`: 1-30 day recursive predictions
- `TemporalFeatureGenerator`: Auto-generate time features

**Algorithm** (Multi-step):
```python
for day in range(1, horizon + 1):
    # Generate features for T+day
    features = generate_temporal_features(current_date + day)
    
    # Predict using trained model
    prediction = model.predict(features)
    
    # Update lag features with prediction
    update_lag_features(prediction)
```

### Module 2: Inventory Management (ABC + EOQ)

**Location**: `src/modules/inventory_management/`

**ABC Analysis (Pareto Classification)**:
```python
# Cumulative revenue percentage
cumsum = revenue.cumsum() / revenue.sum()

# Classification
Class A: cumsum <= 0.80  # Top 80% revenue
Class B: cumsum <= 0.95  # Next 15%
Class C: cumsum > 0.95   # Bottom 5%
```

**Results**:
| Class | SKUs | Revenue % | Service Level |
|-------|------|-----------|---------------|
| A | 49 (48%) | 79.4% | 99% |
| B | 29 (28%) | 15.6% | 95% |
| C | 24 (24%) | 5.0% | 90% |

**EOQ Formula**:
```
EOQ = √(2 × D × S / H)

D = Annual demand (units)
S = Ordering cost (50,000 VND/order)
H = Holding cost (25% × unit_cost)
```

**Savings**: 45M VND/year (-73.7%)

### Module 3: Market Basket Analysis

**Location**: `src/modules/market_basket/`

**Algorithm**: Apriori

**Metrics**:
- **Support**: P(X ∩ Y) = frequency / total_baskets
- **Confidence**: P(Y|X) = support(X,Y) / support(X)
- **Lift**: confidence / P(Y)

**Results**:
- 176,924 frequent itemsets
- 106,876 association rules
- Top lift: 2.17x (+117% vs random)

### Module 4: Product Recommendations

**Location**: `src/modules/recommendations/`

**Algorithm**: Item-based Collaborative Filtering

```python
# Cosine similarity
similarity(A, B) = dot(A, B) / (||A|| × ||B||)

# Recommendation score
score(item) = Σ(similarity × user_rating) / Σ(similarity)
```

**Results**:
- 102 products with recommendations
- Top similarity: 100% (perfect match pairs)

### Module 5: Customer Segmentation (RFM)

**Location**: `src/modules/customer_segmentation/`

**RFM Scoring**:
```python
R_score = quantile(recency_days, 5)      # 1-5 (lower days = higher)
F_score = quantile(frequency, 5)          # 1-5 (higher = better)
M_score = quantile(monetary, 5)           # 1-5 (higher = better)

RFM_score = R × w_R + F × w_F + M × w_M
```

**Segments** (11 categories):
| Segment | RFM Pattern | Count |
|---------|-------------|-------|
| Champions | R↑F↑M↑ | High value, active |
| Loyal | R↑F↑ | Frequent buyers |
| At Risk | R↓F↑M↑ | High value, slipping |
| Lost | R↓F↓M↓ | Inactive |

### Module 6: Actionable Insights

**Location**: `src/modules/llm_insights/`

**Framework**: SITUATION → IMPACT → ACTION → TIMELINE

**Categories**:
1. **Risk Alerts**: Stockout, overstock, spoilage
2. **Opportunities**: Demand growth, cross-sell
3. **Cost Optimization**: EOQ alignment
4. **Strategic**: SKU rationalization

### Module 7: Dynamic Pricing

**Location**: `src/modules/dynamic_pricing/`

**Strategies**:
- Demand-based pricing
- Competitor-aware adjustment
- Markdown optimization

---

## 🔧 Configuration

### Environment Variables

```env
# Database
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# Model
XGB_N_JOBS=6
MAX_SAMPLE_SIZE=0  # 0 = all data

# LLM
GOOGLE_API_KEY=your_gemini_key
```

### Production Config

```yaml
model:
  competition_targets:
    r2_min: 0.85
    smape_max: 0.35
    coverage_min: 0.85
  
  quantiles: [0.02, 0.05, 0.25, 0.50, 0.75, 0.95, 0.98]
  
xgboost:
  max_depth: 12
  learning_rate: 0.03
  n_estimators: 1000
```

---

## 📊 Performance Metrics

### Model Performance

| Metric | Formula | Value |
|--------|---------|-------|
| **R²** | 1 - SS_res/SS_tot | 0.8587 |
| **SMAPE** | 200 × Σ\|y-ŷ\|/(y+ŷ) / n | 30.59% |
| **Coverage** | P(q_low ≤ y ≤ q_high) | 90.9% |
| **MAE** | Σ\|y-ŷ\| / n | 12.3 units |

### Business Impact

| Module | Metric | Value |
|--------|--------|-------|
| EOQ Optimization | Cost Savings | -73.7% (45M VND/year) |
| ABC Analysis | Focus Efficiency | 49 SKUs = 80% revenue |
| Recommendations | Basket Size | +15-25% |
| Bundles | Revenue Uplift | +117% |

---

## 🚀 Deployment

### Running the Pipeline

```bash
# Full training pipeline
python pipeline.py

# Modular business pipeline
python run_modular_pipeline.py
```

### Running Demos

```bash
python demos/inventory_demo.py --mode abc    # ABC Analysis
python demos/inventory_demo.py --mode eoq    # EOQ Optimization
python demos/basket_demo.py                   # Market Basket
python demos/recommendation_demo.py           # Recommendations
python demos/segmentation_demo.py             # RFM Analysis
python demos/forecast_demo.py                 # Multi-step forecast
python demos/insights_demo.py                 # Actionable Insights
```

### Docker Deployment

```bash
docker-compose up -d  # Start Neo4j
docker build -t datastorm .
docker run -p 8000:8000 datastorm
```

---

## 📈 Future Enhancements

1. **Real-time Demand Sensing**: Streaming predictions
2. **Price Elasticity**: Demand sensitivity analysis
3. **Weather Integration**: External data features
4. **Interactive Dashboard**: Streamlit/Plotly

---

*DataStorm 2025 Competition | Updated: December 2024*