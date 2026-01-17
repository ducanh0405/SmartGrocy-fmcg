# 🚀 DataStorm - Enterprise FMCG Business Intelligence Platform

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![XGBoost](https://img.shields.io/badge/model-XGBoost-green.svg)](https://xgboost.ai)
[![Neo4j](https://img.shields.io/badge/database-Neo4j-brightgreen.svg)](https://neo4j.com)

**DataStorm** is an enterprise-grade Business Intelligence platform for FMCG (Fast-Moving Consumer Goods) retail operations. It combines machine learning forecasting, inventory optimization, customer analytics, and AI-powered insights to drive data-driven decision making.

---

## DATA PIPELINE
![Main Data Pipeline](docs/images/main_data_pipeline.png)

## ✨ Key Features
![Modular Business Pipeline](docs/images/modular_architecture.png)

### 📊 Demand Forecasting
- **XGBoost Quantile Regression** with 7 quantiles (Q02-Q98)
- **Multi-step Forecasting**: Predict 1-30 days ahead
- **SMAPE < 35%**, R² > 0.85, Coverage > 85%

### 📦 Inventory Management
- **ABC Analysis**: Pareto 80/20 classification (A/B/C tiers)
- **Dynamic Service Levels**: A=98%, B=95%, C=85% (Z-score based)
- **EOQ Optimization**: 73.7% cost reduction potential
- **Safety Stock Formula**: `Z × σ_demand × √(lead_time)`
- **Capacity Constraints**: Warehouse overflow protection (Class C reduced first)

### 🧊 Cold Start Handling
- **ColdStartEstimator**: Vectorized 3-level hierarchical fallback
- **Cascade**: Category+Brand → Category → Global
- **O(1) Lookups**: `pd.Series.map()` for performance
- **Hybrid Prediction**: XGBoost + Cold Start fallback for new SKUs

### 💰 Dynamic Pricing
- **Closed-Loop Feedback**: Pricing → Forecasting → Inventory
- **Price Elasticity of Demand (PED)**: Category-specific (-0.5 to -1.8)
- **Margin Protection**: Min margin constraint (5%)
- **Competitor Capping**: Max premium over competitor (20%)

### 🧠 AI-Powered Insights
- **Actionable Recommendations** with SITUATION-IMPACT-ACTION framework
- **Executive Summaries** (1-page reports)
- **Risk Alerts**: Stockout, overstock, churn warnings

### 🛒 Market Basket Analysis
- Product affinity discovery (Apriori algorithm)
- Bundle opportunities (+117% uplift potential)
- Shelf layout optimization

### 🔗 Product Recommendations
- Collaborative filtering (item-based)
- Cross-sell matrix (102 products)
- Basket-aware suggestions

### 👥 Customer Segmentation
- **RFM Analysis** (Recency, Frequency, Monetary)
- **11 Customer Segments** (Champions → Lost)
- **CLV Prediction** (Customer Lifetime Value)

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Enterprise Pipeline

> **Single Entry Point**: The entire system is orchestrated via `src/main_orchestrator.py`.

```bash
# Enterprise Daily Pipeline (Production)
python src/main_orchestrator.py
```

> **Note on Dashboard Data:** For demonstration purposes, the `localhost:2820` dashboard renders a curated **English-language sample dataset** to ensure a smooth, consistent visual experience during presentations. The underlying Python pipeline processes the full, raw Vietnamese transaction dataset (1.1M+ rows) to train the actual XGBoost models.

### 3. Run Tests
```bash
python -m pytest tests/
```

---

## 📁 Project Structure

```
datastorm/
├── README.md                   # This file
├── TECHNICAL_REPORT.md         # Technical documentation
├── DEPLOYMENT_GUIDE.md         # Production deployment guide
│
├── src/
│   ├── main_orchestrator.py    # 🎯 SINGLE ENTRY POINT
│   │
│   ├── 1_data_ingestion/       # CSV → Parquet conversion
│   ├── 2_data_processing/      # Data cleaning & validation
│   ├── 3_feature_enrichment/   # 8 Workstreams (WS1-WS8)
│   │   ├── ws1_temporal.py     # Temporal features
│   │   ├── ws2_aggregated.py   # Aggregated features
│   │   ├── ws3_time_series.py  # Time series features
│   │   ├── ws4_promotional.py  # Promotional features
│   │   ├── ws5_interaction.py  # Interaction features
│   │   ├── ws6_selection.py    # Feature selection & scaling
│   │   ├── ws7_graph.py        # Graph-based features
│   │   ├── ws8_advanced_features.py  # Advanced features
│   │   └── pipeline_orchestrator.py
│   │
│   ├── 4_data_validation/      # Quality checks & metrics
│   ├── 5_model/                # XGBoost trainer + CQR calibration
│   │
│   ├── core/                   # Configuration & utilities
│   │   ├── config/             # YAML configuration loaders
│   │   ├── database/           # Neo4j connectors
│   │   └── utils/              # Alerting, logging, memory, cold_start_imputer
│   │
│   ├── modules/                # 7 Business Intelligence Modules
│   │   ├── demand_forecasting/
│   │   ├── inventory_management/
│   │   ├── dynamic_pricing/
│   │   ├── llm_insights/
│   │   ├── market_basket/
│   │   ├── recommendations/
│   │   └── customer_segmentation/
│   │
│   ├── pipeline_steps/         # Modular pipeline steps
│   └── monitoring/             # Performance monitoring
│
├── data/
│   ├── 1_parquet/              # Raw data
│   ├── 2_cleaned/              # Cleaned data
│   ├── 3_features/             # Engineered features
│   ├── 4_evaluation/           # Model evaluation
│   └── 5_business/             # Business outputs
│
├── models/                     # Trained models (.pkl)
├── configs/                    # YAML configuration files
├── scripts/                    # Utility scripts
├── tests/                      # Pytest test suites
│   ├── unit/                   # Unit tests
│   ├── integration/            # Integration tests
│   └── conftest.py             # Shared fixtures
│
├── dashboard/                  # React/Next.js frontend
├── docs/                       # Documentation & images
├── Dockerfile                  # Container definition
└── docker-compose.yml          # Service orchestration
```

---

## 📊 Performance Results

### Model Metrics
| Metric | Target | Achieved |
|--------|--------|----------|
| R² Score | ≥ 0.85 | **0.8587** |
| SMAPE | < 35% | **30.59%** |
| Coverage | ≥ 85% | **90.9%** |

---

## 🔮 Future Roadmap

### Phase 2: Hyper-Automation & MLOps
- **Workflow Orchestration with n8n**: Migrate pipeline steps to visual workflows
- **Event-Driven Architecture**: Apache Kafka for real-time updates
- **Auto-Retraining**: EvidentlyAI drift detection + automatic model refresh

---

## 📚 Documentation

- [Technical Report](TECHNICAL_REPORT.md) - System architecture & algorithms
- [Deployment Guide](DEPLOYMENT_GUIDE.md) - Production deployment
- [Supabase Setup](docs/SUPABASE_SETUP.md) - Database configuration

---

## 🛠️ Development

### Running Tests
```bash
python -m pytest tests/
```

### Code Quality
```bash
python -m ruff check .
python -m ruff format .
```

### Docker Deployment
```bash
docker-compose up -d
docker build -t datastorm .
docker run -p 8000:8000 datastorm
```

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 👥 Contributors

- **Team Lunous** - DataStorm 2025 Competition

---

## 🙏 Acknowledgments

- XGBoost for gradient boosting
- Neo4j for knowledge graph
- Google Gemini for LLM insights
- Pandas, NumPy, Scikit-learn for data processing

---

*DataStorm 2025 Competition | Updated: January 2026*
