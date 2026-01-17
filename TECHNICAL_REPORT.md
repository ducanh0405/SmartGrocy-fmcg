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
3. **Feature Engineering**: 8 workstreams (WS1-WS8) generating 80+ features
4. **Memory Optimization**: Reduce memory footprint to <500MB
5. **ETL Processing**: Data transformation for Neo4j
6. **Neo4j Loading**: Graph database population
7. **Data Validation**: Quality checks and metrics
8. **Business Optimization**: 7 analytical modules
9. **Model Training**: XGBoost quantile regression

### Modular Business Intelligence Architecture

![Modular System Architecture](docs/images/modular_architecture.png)

**Module Layers**:
- **Input**: Features, Transactions, Historical Sales
- **Core Modules**: Forecasting, Inventory, Pricing, LLM Insights
- **Advanced Analytics**: Channel, XYZ, Geographic, Weather
- **Customer Intelligence**: Market Basket, Recommendations, Segmentation
- **Output**: JSON reports, CSV analytics, Dashboard integration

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
├── src/
│   ├── main_orchestrator.py      # 🎯 SINGLE ENTRY POINT
│   │
│   ├── 1_data_ingestion/         # CSV → Parquet conversion
│   ├── 2_data_processing/        # Data cleaning
│   ├── 3_feature_enrichment/     # 8 workstreams (WS1-WS8)
│   │   ├── ws1_temporal.py       # Temporal features (cyclical)
│   │   ├── ws2_aggregated.py     # Store/category aggregations
│   │   ├── ws3_time_series.py    # Lag, rolling, momentum
│   │   ├── ws4_promotional.py    # Discount, price features
│   │   ├── ws5_interaction.py    # Feature crosses
│   │   ├── ws6_selection.py      # Feature selection & scaling
│   │   ├── ws7_graph.py          # Graph-based features
│   │   ├── ws8_advanced_features.py  # Advanced features
│   │   └── pipeline_orchestrator.py
│   │
│   ├── 4_data_validation/        # Quality checks
│   ├── 5_model/                  # XGBoost trainer + calibration
│   ├── core/                     # Config, database, utilities
│   ├── modules/                  # 7 business modules
│   │   ├── demand_forecasting/
│   │   ├── inventory_management/
│   │   ├── dynamic_pricing/
│   │   ├── llm_insights/
│   │   ├── market_basket/
│   │   ├── recommendations/
│   │   └── customer_segmentation/
│   ├── pipeline_steps/           # Modular pipeline steps
│   └── monitoring/               # Performance monitoring
│
├── data/                         # Pipeline stages (0-5)
├── models/                       # Trained models
├── configs/                      # YAML configurations
└── tests/                        # Pytest test suites
```

---

## 🔬 Feature Engineering Workstreams

### WS1: Temporal Features (`ws1_temporal.py`)
- Cyclical encoding (sin/cos for day, week, month)
- Binary flags: `is_weekend`, `is_holiday`, `is_month_end`
- Payday proximity features

### WS2: Aggregated Features (`ws2_aggregated.py`)
- Store-level statistics
- Category-level aggregations
- SKU cross-store metrics

### WS3: Time Series Features (`ws3_time_series.py`)
- Lag features: 1d, 7d, 14d, 28d
- Rolling statistics: mean, std, min, max
- Momentum and trend indicators

### WS4: Promotional Features (`ws4_promotional.py`)
- Discount depth and frequency
- Price change flags
- Promotional lift estimation

### WS5: Interaction Features (`ws5_interaction.py`)
- Feature crosses (price × demand)
- Ratio features (stock/sales)
- Polynomial interactions

### WS6: Feature Selection (`ws6_selection.py`)
- Variance threshold filtering
- Correlation-based selection
- SHAP importance ranking
- RobustScaler for numerical stability

### WS7: Graph Features (`ws7_graph.py`)
- Neo4j-derived features
- Cross-sell affinity scores
- Store similarity embeddings

### WS8: Advanced Features (`ws8_advanced_features.py`)
- Uncertainty-aware features
- Volatility metrics for quantile regression

### Cold Start Handling (`core/utils/cold_start_imputer.py`)

**Problem**: New SKUs/Stores lack sufficient history, causing NaN in lag/rolling features.

**Solution**: ColdStartImputer with hierarchical priors

| Level | Description | Example |
|-------|-------------|---------|
| `store_sku` | Most specific: store + SKU | Store A, SKU 001 |
| `store_category` | Store + category | Store A, Beverages |
| `category` | Category only | Beverages |
| `brand` | Brand only | Coca-Cola |
| `global` | Global fallback | All products |

**Usage**:
```python
from src.core.utils.cold_start_imputer import ColdStartImputer

# Training (leakage-safe)
imputer = ColdStartImputer()
imputer.fit(X_train)  # Fit on train-only
X_train_clean = imputer.transform(X_train)
imputer.save_priors("models/cold_start_priors.json")

# Inference
imputer.load_priors("models/cold_start_priors.json")
X_test_clean = imputer.transform(X_test)
```

**Diagnostic Features Added**:
- `history_len_days`: Number of days of history
- `is_cold_start_sku`: Flag for SKUs with < 30 days history
- `days_since_first_sale`: Days since first transaction

## 🤖 Model Architecture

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

- `DemandForecaster`: Single-day predictions
- `MultiStepForecaster`: 1-30 day recursive predictions
- `TemporalFeatureGenerator`: Auto-generate time features

### Module 2: Inventory Management (ABC + EOQ)
**Location**: `src/modules/inventory_management/`

**Dynamic Service Levels** (Phase 1 Upgrade):
| Class | SKUs | Revenue % | Service Level | Z-Score |
|-------|------|-----------|---------------|--------|
| A | 49 (48%) | 79.4% | **98%** | 2.05 |
| B | 29 (28%) | 15.6% | **95%** | 1.65 |
| C | 24 (24%) | 5.0% | **85%** | 1.04 |

**Safety Stock Formula**:
```python
SafetyStock = Z × σ_demand × √(lead_time)

# Example (Class A):
SS = 2.05 × 5 × √7 = 28 units
```

**Capacity Constraints**:
- When warehouse is full, reduce orders by priority: **C → B → A**
- Class A items are NEVER reduced unless critical

**EOQ Savings**: 45M VND/year (-73.7%)

### Module 3: Market Basket Analysis
**Location**: `src/modules/market_basket/`

- 176,924 frequent itemsets
- 106,876 association rules
- Top lift: 2.17x (+117% vs random)

### Module 4: Product Recommendations
**Location**: `src/modules/recommendations/`

- Item-based Collaborative Filtering
- 102 products with recommendations
- Cosine similarity-based scoring

### Module 5: Customer Segmentation (RFM)
**Location**: `src/modules/customer_segmentation/`

- 11 customer segments (Champions → Lost)
- RFM scoring with weighted combinations

### Module 6: LLM Insights
**Location**: `src/modules/llm_insights/`

- Google Gemini integration
- SITUATION → IMPACT → ACTION framework
- Batch caching for efficiency

### Module 7: Dynamic Pricing
**Location**: `src/modules/dynamic_pricing/`

**Closed-Loop Feedback Pipeline** (Phase 1 Upgrade):
```mermaid
graph LR
    A[Pricing Module] -->|price_updates| B[Forecasting Module]
    B -->|adjusted_forecast| C[Inventory Module]
```

**Price Elasticity of Demand (PED)**:
| Category | Elasticity | Meaning |
|----------|------------|--------|
| Beverages | -1.8 | Elastic (price-sensitive) |
| Snacks | -1.6 | Elastic |
| Dairy | -1.2 | Unit elastic |
| Staples | -0.5 | Inelastic (price-insensitive) |

**Demand Adjustment Formula**:
```
Demand Change % = Elasticity × Price Change %

Example: -15% price × (-1.5) = +22.5% demand increase
```

**Constraints**:
- Margin Protection: Min margin 5%
- Competitor Capping: Max premium 20%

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

## 🚀 Deployment

### Running the Pipeline

```bash
# Enterprise Daily Pipeline (Single Entry Point)
python src/main_orchestrator.py
```

### Docker Deployment

```bash
docker-compose up -d  # Start Neo4j
docker build -t datastorm .
docker run -p 8000:8000 datastorm
```

---

*DataStorm 2025 Competition | Updated: January 2026*