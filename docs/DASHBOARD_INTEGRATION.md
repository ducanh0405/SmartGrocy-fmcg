# Dashboard Integration Guide

**Last Updated**: December 30, 2024

This guide shows how to integrate an external dashboard (Streamlit, React, Vue, etc.) with the DataStorm BI platform via Neo4j database.

---

## 📊 Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    DataStorm Pipeline                        │
│                                                              │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐│
│  │ Demand   │──▶│Inventory │──▶│ Pricing  │──▶│   LLM    ││
│  │Forecast  │   │  Mgmt    │   │          │   │ Insights ││
│  └──────────┘   └──────────┘   └──────────┘   └──────────┘│
│        │              │              │              │       │
│        └──────────────┴──────────────┴──────────────┘       │
│                         │                                   │
│                         ▼                                   │
│              ┌────────────────────┐                         │
│              │  16 Output Files   │                         │
│              │  (JSON/CSV)        │                         │
│              └────────────────────┘                         │
│                         │                                   │
│                         ▼                                   │
│              ┌────────────────────┐                         │
│              │ Export to Neo4j    │◀── scripts/analytics/   │
│              │                    │    export_to_neo4j.py   │
│              └────────────────────┘                         │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
          ┌───────────────────────────────────┐
          │         Neo4j Database             │
          │                                    │
          │  Nodes:                            │
          │  • Forecast                        │
          │  • InventoryRecommendation         │
          │  • PricingStrategy                 │
          │  • Channel                         │
          │  • SKU (with ABC-XYZ)              │
          │  • City (with clusters)            │
          │  • Customer (with RFM)             │
          │  • Category (with weather)         │
          │  • LLMInsight                      │
          └───────────────────────────────────┘
                          │
                          ▼
          ┌───────────────────────────────────┐
          │     External Dashboard             │
          │                                    │
          │  Technologies:                     │
          │  • Streamlit                       │
          │  • React + Recharts                │
          │  • Vue + Chart.js                  │
          │  • Power BI                        │
          │  • Tableau                         │
          └───────────────────────────────────┘
```

---

## 🚀 Quick Start

### Step 1: Export Pipeline Results to Neo4j

```bash
# Run pipeline (if not done yet)
python run_modular_pipeline.py

# Export to Neo4j
python scripts/analytics/export_to_neo4j.py
```

### Step 2: Connect Dashboard to Neo4j

**Python (Streamlit example)**:
```python
from neo4j import GraphDatabase

# Connection
uri = "bolt://localhost:7687"
driver = GraphDatabase.driver(uri, auth=("neo4j", "password"))

# Query forecasts
with driver.session() as session:
    result = session.run("""
        MATCH (f:Forecast)
        RETURN f.sku_id, f.date, f.prediction
        LIMIT 100
    """)
    forecasts = [dict(record) for record in result]

# Display in Streamlit
import streamlit as st
import pandas as pd

df = pd.DataFrame(forecasts)
st.dataframe(df)
```

**JavaScript (React example)**:
```javascript
import neo4j from 'neo4j-driver';

const driver = neo4j.driver(
  'bolt://localhost:7687',
  neo4j.auth.basic('neo4j', 'password')
);

async function getForecast() {
  const session = driver.session();
  const result = await session.run(`
    MATCH (f:Forecast)
    RETURN f.sku_id, f.prediction
    LIMIT 100
  `);
  
  const forecasts = result.records.map(r => ({
    sku_id: r.get('f.sku_id'),
    prediction: r.get('f.prediction')
  }));
  
  session.close();
  return forecasts;
}
```

---

## 📋 Available Data in Neo4j

### 1. Demand Forecasts

**Node**: `Forecast`

**Properties**:
- `forecast_id` - Unique identifier
- `sku_id` - Product SKU
- `date` - Forecast date
- `prediction` - Point forecast
- `lower_bound` - Lower confidence bound
- `upper_bound` - Upper confidence bound
- `confidence_interval_width` - CI width

**Sample Query**:
```cypher
// Get forecasts for next 7 days
MATCH (f:Forecast)
WHERE f.date >= date() AND f.date <= date() + duration({days: 7})
RETURN f.sku_id, f.date, f.prediction, f.lower_bound, f.upper_bound
ORDER BY f.date
LIMIT 100
```

**Dashboard Use Case**: Line chart showing demand trend with confidence bands

---

### 2. Inventory Recommendations

**Node**: `InventoryRecommendation`

**Properties**:
- `sku_id` - Product SKU
- `recommended_order_qty` - Order quantity
- `reorder_point` - When to reorder
- `safety_stock` - Safety stock level
- `risk_level` - HIGH/MEDIUM/LOW
- `action` - Recommended action

**Sample Query**:
```cypher
// Get high-risk inventory items
MATCH (rec:InventoryRecommendation)
WHERE rec.risk_level = 'HIGH'
RETURN rec.sku_id, rec.recommended_order_qty, rec.action
ORDER BY rec.recommended_order_qty DESC
LIMIT 20
```

**Dashboard Use Case**: Alert table showing stockout risks

---

### 3. Pricing Strategies

**Node**: `PricingStrategy`

**Properties**:
- `sku_id` - Product SKU
- `current_price` - Current price
- `recommended_price` - Recommended price
- `price_change_pct` - Change percentage
- `strategy` - Strategy type
- `expected_impact` - Expected revenue impact

**Sample Query**:
```cypher
// Get pricing opportunities
MATCH (ps:PricingStrategy)
WHERE abs(ps.price_change_pct) > 5
RETURN ps.sku_id, ps.current_price, ps.recommended_price, ps.expected_impact
ORDER BY ps.expected_impact DESC
LIMIT 50
```

**Dashboard Use Case**: Table showing pricing optimization opportunities

---

### 4. Channel Performance

**Node**: `Channel`

**Properties**:
- `name` - Channel name (Hypermarket, E-commerce, etc.)
- `total_revenue` - Total revenue
- `revenue_share_pct` - Revenue share
- `avg_margin_pct` - Average margin
- `growth_rate_pct` - Growth rate

**Sample Query**:
```cypher
// Get channel performance metrics
MATCH (c:Channel)
RETURN c.name, c.total_revenue, c.revenue_share_pct, c.avg_margin_pct
ORDER BY c.total_revenue DESC
```

**Dashboard Use Case**: Pie chart for revenue distribution, bar chart for margins

---

### 5. ABC-XYZ Classification

**Node**: `SKU` (enriched with ABC-XYZ properties)

**Properties**:
- `sku_id` - Product SKU
- `abc_class` - A/B/C classification
- `xyz_class` - X/Y/Z classification
- `abc_xyz_segment` - Combined segment (AX, AY, BX, etc.)
- `coefficient_of_variation` - Demand volatility
- `safety_stock_multiplier` - Safety stock factor

**Sample Query**:
```cypher
// Get ABC-XYZ matrix distribution
MATCH (s:SKU)
WHERE s.abc_xyz_segment IS NOT NULL
RETURN s.abc_xyz_segment, count(*) as count
ORDER BY count DESC
```

**Dashboard Use Case**: Heatmap showing ABC-XYZ matrix distribution

---

### 6. Geographic Clusters

**Node**: `City`

**Properties**:
- `name` - City name
- `latitude` - Latitude
- `longitude` - Longitude
- `geo_cluster_id` - Cluster ID
- `distance_to_center_km` - Distance to cluster center

**Sample Query**:
```cypher
// Get cities by cluster for map visualization
MATCH (c:City)
RETURN c.name, c.latitude, c.longitude, c.geo_cluster_id
ORDER BY c.geo_cluster_id
```

**Dashboard Use Case**: Interactive map with cluster markers

---

### 7. Weather Impact

**Node**: `Category` (enriched with weather properties)

**Properties**:
- `name` - Category name
- `temp_correlation` - Temperature correlation
- `rain_correlation` - Rainfall correlation
- `temp_sensitivity` - Sensitivity level (High/Medium/Low/None)
- `rain_sensitivity` - Rain sensitivity level

**Sample Query**:
```cypher
// Get weather-sensitive categories
MATCH (c:Category)
WHERE c.temp_sensitivity IN ['High', 'Medium']
   OR c.rain_sensitivity IN ['High', 'Medium']
RETURN c.name, c.temp_sensitivity, c.rain_sensitivity
```

**Dashboard Use Case**: Scatter plot showing temperature correlation

---

### 8. Customer Segments (RFM)

**Node**: `Customer`

**Properties**:
- `customer_id` - Customer ID (store_id)
- `rfm_score` - RFM score
- `segment` - Segment name (Champions, Loyal, At Risk, etc.)
- `recency_days` - Days since last purchase
- `frequency` - Purchase frequency
- `monetary` - Total spend
- `clv_npv` - Customer lifetime value (NPV)

**Sample Query**:
```cypher
// Get customer segment distribution
MATCH (c:Customer)
RETURN c.segment, count(*) as count, avg(c.clv_npv) as avg_clv
ORDER BY count DESC
```

**Dashboard Use Case**: Pie chart for segment distribution, table for high-value customers

---

### 9. LLM Insights

**Node**: `LLMInsight`

**Properties**:
- `timestamp` - Generation timestamp
- `executive_summary` - AI-generated summary
- `key_findings` - List of findings
- `recommendations` - List of recommendations

**Sample Query**:
```cypher
// Get latest AI insights
MATCH (i:LLMInsight)
RETURN i.executive_summary, i.timestamp
ORDER BY i.timestamp DESC
LIMIT 1
```

**Dashboard Use Case**: Executive summary card with AI recommendations

---

## 🎨 Dashboard Examples

### Example 1: Streamlit Dashboard

```python
import streamlit as st
import pandas as pd
from neo4j import GraphDatabase

st.set_page_config(layout="wide")
st.title("DataStorm BI Dashboard")

# Neo4j connection
driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "password"))

# Section 1: Demand Forecasts
st.header("📈 Demand Forecasts")
with driver.session() as session:
    result = session.run("""
        MATCH (f:Forecast)
        RETURN f.sku_id, f.date, f.prediction
        ORDER BY f.date
        LIMIT 100
    """)
    forecasts_df = pd.DataFrame([dict(r) for r in result])
    st.line_chart(forecasts_df.set_index('f.date')['f.prediction'])

# Section 2: High-Risk Inventory
st.header("⚠️ High-Risk Inventory")
with driver.session() as session:
    result = session.run("""
        MATCH (rec:InventoryRecommendation)
        WHERE rec.risk_level = 'HIGH'
        RETURN rec.sku_id, rec.action
        LIMIT 20
    """)
    risk_df = pd.DataFrame([dict(r) for r in result])
    st.dataframe(risk_df)

# Section 3: Channel Performance
st.header("📺 Channel Performance")
with driver.session() as session:
    result = session.run("""
        MATCH (c:Channel)
        RETURN c.name, c.total_revenue
    """)
    channels_df = pd.DataFrame([dict(r) for r in result])
    st.bar_chart(channels_df.set_index('c.name')['c.total_revenue'])

driver.close()
```

### Example 2: React Dashboard (TypeScript)

```typescript
import React, { useEffect, useState } from 'react';
import { LineChart, Line, BarChart, Bar } from 'recharts';
import neo4j from 'neo4j-driver';

const Dashboard: React.FC = () => {
  const [forecasts, setForecasts] = useState([]);
  const [channels, setChannels] = useState([]);

  useEffect(() => {
    const driver = neo4j.driver(
      'bolt://localhost:7687',
      neo4j.auth.basic('neo4j', 'password')
    );

    // Fetch forecasts
    const session = driver.session();
    session.run(`
      MATCH (f:Forecast)
      RETURN f.sku_id, f.prediction
      LIMIT 100
    `).then(result => {
      setForecasts(result.records.map(r => ({
        sku: r.get('f.sku_id'),
        value: r.get('f.prediction')
      })));
    });

    // Fetch channels
    session.run(`
      MATCH (c:Channel)
      RETURN c.name, c.total_revenue
    `).then(result => {
      setChannels(result.records.map(r => ({
        name: r.get('c.name'),
        revenue: r.get('c.total_revenue')
      })));
    });

    session.close();
  }, []);

  return (
    <div>
      <h1>DataStorm Dashboard</h1>
      <LineChart data={forecasts}>
        <Line dataKey="value" />
      </LineChart>
      <BarChart data={channels}>
        <Bar dataKey="revenue" />
      </BarChart>
    </div>
  );
};

export default Dashboard;
```

---

## 🔐 Security Best Practices

### 1. Use Environment Variables

```bash
# .env file
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
```

```python
import os
from dotenv import load_dotenv

load_dotenv()

driver = GraphDatabase.driver(
    os.getenv('NEO4J_URI'),
    auth=(os.getenv('NEO4J_USER'), os.getenv('NEO4J_PASSWORD'))
)
```

### 2. Use Read-Only User for Dashboard

```cypher
// Create read-only user
CREATE USER dashboard_reader SET PASSWORD 'secure_password';
GRANT MATCH {*} ON GRAPH * TO dashboard_reader;
DENY WRITE ON GRAPH * TO dashboard_reader;
```

### 3. Enable SSL/TLS

```python
driver = GraphDatabase.driver(
    "neo4j+s://localhost:7687",  # Use neo4j+s for SSL
    auth=("neo4j", "password"),
    encrypted=True
)
```

---

## 🔄 Data Refresh Strategy

### Option 1: Manual Refresh

```bash
# Run pipeline → Export to Neo4j
python run_modular_pipeline.py && python scripts/analytics/export_to_neo4j.py
```

### Option 2: Scheduled Refresh (Daily)

**Windows Task Scheduler**:
```powershell
# Create scheduled task
$action = New-ScheduledTaskAction -Execute 'python' -Argument 'scripts/analytics/export_to_neo4j.py'
$trigger = New-ScheduledTaskTrigger -Daily -At 2am
Register-ScheduledTask -Action $action -Trigger $trigger -TaskName "DataStorm Export"
```

**Linux Cron**:
```bash
# Add to crontab
0 2 * * * cd /path/to/datastorm && python scripts/analytics/export_to_neo4j.py
```

### Option 3: Real-Time Updates (Advanced)

Use Neo4j change data capture or trigger-based updates.

---

## 📚 Additional Resources

- **Neo4j Browser**: http://localhost:7474 (explore data visually)
- **Neo4j Python Driver**: https://neo4j.com/docs/python-manual/current/
- **Cypher Query Language**: https://neo4j.com/docs/cypher-manual/current/
- **Streamlit**: https://streamlit.io/
- **React + Neo4j**: https://neo4j.com/developer/react/

---

## 🆘 Troubleshooting

**Problem**: Can't connect to Neo4j

**Solution**:
```bash
# Check if Neo4j is running
docker ps | grep neo4j

# Restart Neo4j
docker-compose restart neo4j
```

**Problem**: No data in dashboard

**Solution**:
```bash
# Re-export data
python scripts/analytics/export_to_neo4j.py
```

**Problem**: Slow queries

**Solution**:
```cypher
// Create indexes (already done by export script)
CREATE INDEX forecast_sku_idx IF NOT EXISTS FOR (f:Forecast) ON (f.sku_id);
```

---

**Last Updated**: December 30, 2024  
**Contact**: DataStorm Team
