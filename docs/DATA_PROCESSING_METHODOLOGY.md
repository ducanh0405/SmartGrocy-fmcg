# 🧠 Data Processing & Methodology Report

This document details the rigorous data preprocessing, feature engineering, and processing methodologies applied in the DataStorm project to ensure high-quality inputs for our machine learning models.

---

## 1. Data Cleaning & Preprocessing Strategy

### 1.1 Data Ingestion
- **Source**: Raw transactional data containing `date`, `store_id`, `sku_id`, `qty`, `price`, and `channel`.
- **Validation**: Strict schema enforcement to ensure correct data types (e.g., dates parsed efficiently, numeric fields validated).

### 1.2 Handling Missing Values
- **Sales Data**: Missing sales records for a store-SKU combination on a given day are treated as **zero sales**, assuming the store was open but no transaction occurred, rather than missing information.
- **Price Data**: Forward-filling (Last Observation Carried Forward) is used for missing price entries to maintain price continuity.
- **Exclusion**: Stores or SKUs with >80% missing data over the historical period are flagged for exclusion to prevent model noise.

### 1.3 Outlier Detection & Treatment
- **Method**: Interquartile Range (IQR) method.
- **Logic**:
  - Calculate Q1 (25th percentile) and Q3 (75th percentile) of daily sales per SKU.
  - Define Bounds: `Lower = Q1 - 1.5*IQR`, `Upper = Q3 + 1.5*IQR`.
  - **Action**: Extreme spikes (likely bulk errors or B2B transfers disguised as retail) are capped at the 99th percentile to preserve trend information without skewing the model.

---

## 2. Advanced Feature Engineering

### 2.1 Time-Series Features (Temporal Dynamics)
To capture seasonality and purchasing cycles:
- **Calendar Components**: Day of week, Day of month, Month, Year, Quarter.
- **Cyclical Encoding**: Since months (1-12) and days (1-7) are cyclical, we apply sine/cosine transformations:
  - `sin_month = sin(2 * pi * month / 12)`
  - `cos_month = cos(2 * pi * month / 12)`
  This allows the model to understand that "December" and "January" are close in time.

### 2.2 Lag & Rolling Window Features
To capture trends and autocorrelation:
- **Lag Features**: Sales from `t-7`, `t-14`, `t-28` days (capture weekly/monthly patterns).
- **Rolling Statistics**: Mean and Standard Deviation of sales over 7-day and 30-day windows.
  - *Insight*: A rising 7-day rolling mean indicates a short-term upward trend.

### 2.3 Special Events & Holidays
- **Binary Flags**: `is_weekend`, `is_holiday`.
- **Event Impact**: "Days Until Next Holiday" feature to capture pre-holiday shopping spikes (e.g., Tet, Christmas).

---

## 3. Data Transformation & Normalization

### 3.1 Categorical Encoding
- **Store & SKU IDs**: Label Encoded (converted to integers) for tree-based models (XGBoost/LightGBM) which handle ordinality well.
- **Channels**: One-Hot Encoded (e.g., `channel_Hypermarket`, `channel_Ecommerce`) to treat sales channels distinctly without imposing artificial order.

### 3.2 Scaling
- **Tree-based Models**: Input features are largely left unscaled as decision trees are scale-invariant.
- **Target Variable**: Sales quantities are sometimes log-transformed `log1p(sales)` during training to handle skewed distributions and prevent the model from biasedly focusing on high-volume items. (Reverted during inference).

---

## 4. Processing Pipeline Flow

```mermaid
graph TD
    A[Raw Data Ingestion] --> B{Data Validation}
    B -->|Pass| C[Cleaning & Imputation]
    B -->|Fail| Z[Error Log]
    C --> D[Feature Engineering]
    D --> E[Temporal Split]
    E --> F[Training Set (Jan 2021 - Oct 2023)]
    E --> G[Validation Set (Nov 2023 - Dec 2023)]
    F --> H[Model Training (XGBoost/LightGBM)]
```

### 4.1 Train-Validation Split
- **Method**: Time-based splitting (Backtesting).
- **Rationale**: Random splitting is invalid for time-series. We train on the past and validate on the "future" to simulate real-world forecasting conditions.

---

## 5. Technology Stack
- **Pandas/Polars**: High-performance data manipulation.
- **Scikit-learn**: Preprocessing utilities (Scalers, Encoders).
- **XGBoost/LightGBM**: Advanced gradient boosting frameworks used for the forecasting engine.

---
*Created by DataStorm Team for Project Reporting*
