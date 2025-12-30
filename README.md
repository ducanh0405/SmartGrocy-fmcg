# 🚀 DataStorm - Enterprise FMCG Business Intelligence Platform

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://python.org)
[![XGBoost](https://img.shields.io/badge/model-XGBoost-green.svg)](https://xgboost.ai)
[![Neo4j](https://img.shields.io/badge/database-Neo4j-brightgreen.svg)](https://neo4j.com)

**DataStorm** is an enterprise-grade Business Intelligence platform for FMCG (Fast-Moving Consumer Goods) retail operations. It combines machine learning forecasting, inventory optimization, customer analytics, and AI-powered insights to drive data-driven decision making.

---

## ✨ Key Features

### 📊 Demand Forecasting
- **XGBoost Quantile Regression** with 7 quantiles (Q02-Q98)
- **Multi-step Forecasting**: Predict 1-30 days ahead
- **SMAPE < 35%**, R² > 0.85, Coverage > 85%

### 📦 Inventory Management
- **ABC Analysis**: Pareto 80/20 classification (A/B/C tiers)
- **EOQ Optimization**: 73.7% cost reduction potential
- **Safety Stock & Reorder Points**: Service-level based

### 💰 Dynamic Pricing
- Demand-elasticity pricing
- Competitor-aware strategies
- Margin optimization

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

## 🏗️ Architecture

### Main Data Pipeline

Complete end-to-end pipeline from raw CSV to trained models:

![Main Data Pipeline](docs/images/main_data_pipeline.png)

**Pipeline Workflow**: CSV → Ingestion → Processing → Feature Engineering → Memory Optimization → ETL → Neo4j → Validation → Training

### Modular Business Intelligence System

11 specialized business modules for comprehensive analytics:

![Modular Business Pipeline](docs/images/modular_business_pipeline.png)

**Module Categories**:
- **Core Modules**: Demand Forecasting, Inventory Optimization, Dynamic Pricing, LLM Insights
- **Advanced Analytics**: Channel Analysis, XYZ Volatility, Geographic Clustering, Weather Impact
- **Customer Intelligence**: Market Basket, Product Recommendations, Customer Segmentation (RFM)

### Component Overview

```
┌─────────────────────────────────────────────────────────────┐
│              DataStorm BI Platform                          │
└─────────────────────────────────────────────────────────────┘
                           │
    ┌──────────────────────┼───────────────────────┐
    ▼                      ▼                       ▼
┌──────────┐        ┌──────────────┐        ┌──────────────┐
│ Demand   │   →    │  Inventory   │   →    │   Pricing    │
│Forecasting│       │  Management  │        │ Optimization │
└──────────┘        └──────────────┘        └──────────────┘
    │                      │                       │
    └──────────────────────┼───────────────────────┘
                           ▼
              ┌─────────────────────────┐
              │  Analytics & Insights   │
              │  ┌───────┐ ┌─────────┐  │
              │  │Basket │ │Customer │  │
              │  │Analysis│ │Segment │  │
              │  └───────┘ └─────────┘  │
              │  ┌───────┐ ┌─────────┐  │
              │  │ Recom │ │   LLM   │  │
              │  │-mender│ │Insights │  │
              │  └───────┘ └─────────┘  │
              └─────────────────────────┘
```

---

## 🚀 Quick Start

### 1. Installation

```bash
# Clone repository
git clone https://github.com/your-org/datastorm.git
cd datastorm

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.template .env

# Edit .env with your settings
# Required: NEO4J_URI, GOOGLE_API_KEY (for LLM insights)
```

### 3. Run Full Pipeline

```bash
# Main training pipeline
python pipeline.py

# Modular business pipeline
python run_modular_pipeline.py
```

### 4. Run Demos

```bash
# Demand forecasting (7-day ahead)
python demos/forecast_demo.py

# ABC + EOQ analysis
python demos/inventory_demo.py

# Market basket analysis
python demos/basket_demo.py

# Product recommendations
python demos/recommendation_demo.py

# Customer segmentation
python demos/segmentation_demo.py

# AI-powered insights
python demos/insights_demo.py
```

---

## 📁 Project Structure

```
datastorm/
├── README.md                 # This file
├── TECHNICAL_REPORT.md       # Technical documentation
├── DEPLOYMENT_GUIDE.md       # Production deployment guide
├── pipeline.py               # Main training pipeline
├── run_modular_pipeline.py   # Modular business pipeline
│
├── demos/                    # Demo scripts
│   ├── forecast_demo.py
│   ├── inventory_demo.py
│   ├── insights_demo.py
│   ├── basket_demo.py
│   ├── recommendation_demo.py
│   └── segmentation_demo.py
│
├── src/
│   ├── core/                 # Core utilities
│   │   ├── config/
│   │   └── database/
│   └── modules/              # Business modules
│       ├── demand_forecasting/
│       ├── inventory_management/
│       ├── dynamic_pricing/
│       ├── llm_insights/
│       ├── market_basket/
│       ├── recommendations/
│       └── customer_segmentation/
│
├── data/
│   ├── 1_parquet/            # Raw data
│   ├── 2_cleaned/            # Cleaned data
│   ├── 3_features/           # Engineered features
│   ├── 4_evaluation/         # Model evaluation
│   └── 5_business/           # Business outputs
│
├── models/                   # Trained models
├── scripts/                  # Utility scripts
├── configs/                  # Configuration files
└── archive/                  # Deprecated files
```

---

## 📊 Performance Results

### Model Metrics
| Metric | Target | Achieved |
|--------|--------|----------|
| R² Score | ≥ 0.85 | **0.8587** ✅ |
| SMAPE | < 35% | **30.59%** ✅ |
| Coverage | ≥ 85% | **90.9%** ✅ |

### Business Impact
| Module | Metric | Impact |
|--------|--------|--------|
| Inventory (EOQ) | Cost Savings | **-73.7%** (45M VND/year) |
| ABC Analysis | Focus Efficiency | **49 SKUs = 80% revenue** |
| Recommendations | Basket Size | **+15-25%** |
| Bundles | Revenue Uplift | **+117%** vs random |

---

## 🔧 Configuration

### Environment Variables

```env
# Required
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# Optional (for LLM insights)
GOOGLE_API_KEY=your_gemini_api_key

# Model settings
XGB_N_JOBS=6
MAX_SAMPLE_SIZE=0  # 0 = use all data
```

---

## 📚 Documentation

- [Technical Report](TECHNICAL_REPORT.md) - System architecture & algorithms
- [Deployment Guide](DEPLOYMENT_GUIDE.md) - Production deployment
- [Modular Quickstart](MODULAR_QUICKSTART.md) - Quick module usage
- [Demo Guide](demos/README.md) - Running demo scripts

---

## 🛠️ Development

### Running Tests
```bash
python -m pytest tests/
```

### Adding New Modules
1. Create folder in `src/modules/your_module/`
2. Implement core logic in `your_module.py`
3. Add `__init__.py` with exports
4. Create demo in `demos/your_module_demo.py`

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

## 👥 Contributors

- DataStorm Team

---

## 🙏 Acknowledgments

- XGBoost for gradient boosting
- Neo4j for knowledge graph
- Google Gemini for LLM insights
- Pandas, NumPy, Scikit-learn for data processing