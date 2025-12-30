# Supabase Setup Guide

**EASY 3-STEP SETUP** - Just copy credentials and run!

---

## 🚀 Step 1: Get Supabase Credentials (5 minutes)

### 1.1 Create Supabase Project

1. Go to https://supabase.com/
2. Click "Start your project"
3. Sign in with GitHub/Google
4. Click "New Project"
5. Fill in:
   - **Name**: `datastorm-dashboard`
   - **Database Password**: Create strong password
   - **Region**: Choose closest to you
6. Click "Create new project" (wait 2 minutes)

### 1.2 Get API Credentials

1. In Supabase Dashboard, go to **Settings** (⚙️ icon)
2. Click **API** in left sidebar
3. Copy these values:
   ```
   Project URL: https://xxxxx.supabase.co
   anon/public key: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
   service_role key: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
   ```

---

## 📝 Step 2: Add to .env File

Open `.env` and add:

```bash
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...  # anon key
SUPABASE_SERVICE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...  # service_role key
```

⚠️ **IMPORTANT**: Use `service_role` key (has full access for imports)

---

## 🗄️ Step 3: Create Database Tables

### 3.1 Open SQL Editor

1. In Supabase Dashboard, click **SQL Editor**
2. Click **New Query**

### 3.2 Run This SQL (Copy-Paste All)

```sql
-- ============================================
-- DATASTORM BI PLATFORM - DATABASE SCHEMA
-- ============================================

-- 1. Demand Forecasts
CREATE TABLE IF NOT EXISTS demand_forecasts (
    id BIGSERIAL PRIMARY KEY,
    forecast_id TEXT UNIQUE NOT NULL,
    sku_id TEXT NOT NULL,
    date DATE NOT NULL,
    prediction INTEGER NOT NULL,
    lower_bound INTEGER NOT NULL,
    upper_bound INTEGER NOT NULL,
    confidence_interval_width INTEGER NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_forecasts_sku ON demand_forecasts(sku_id);
CREATE INDEX idx_forecasts_date ON demand_forecasts(date);

-- 2. Inventory Recommendations
CREATE TABLE IF NOT EXISTS inventory_recommendations (
    id BIGSERIAL PRIMARY KEY,
    sku_id TEXT UNIQUE NOT NULL,
    recommended_order_qty INTEGER NOT NULL,
    reorder_point INTEGER NOT NULL,
    safety_stock INTEGER NOT NULL,
    risk_level TEXT NOT NULL,
    action TEXT NOT NULL,
    current_stock INTEGER,
    days_until_stockout INTEGER,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_inventory_risk ON inventory_recommendations(risk_level);

-- 3. Pricing Strategies
CREATE TABLE IF NOT EXISTS pricing_strategies (
    id BIGSERIAL PRIMARY KEY,
    sku_id TEXT UNIQUE NOT NULL,
    current_price DECIMAL(10,2) NOT NULL,
    recommended_price DECIMAL(10,2) NOT NULL,
    price_change_pct DECIMAL(5,2) NOT NULL,
    strategy TEXT NOT NULL,
    expected_impact DECIMAL(12,2),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_pricing_strategy ON pricing_strategies(strategy);

-- 4. Channel Analytics
CREATE TABLE IF NOT EXISTS channel_analytics (
    id BIGSERIAL PRIMARY KEY,
    channel_name TEXT UNIQUE NOT NULL,
    total_revenue DECIMAL(15,2) NOT NULL,
    revenue_share_pct DECIMAL(5,2) NOT NULL,
    avg_margin_pct DECIMAL(5,2) NOT NULL,
    growth_rate_pct DECIMAL(5,2) NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 5. ABC-XYZ Classifications
CREATE TABLE IF NOT EXISTS abc_xyz_matrix (
    id BIGSERIAL PRIMARY KEY,
    sku_id TEXT UNIQUE NOT NULL,
    abc_class TEXT NOT NULL,
    xyz_class TEXT NOT NULL,
    abc_xyz_segment TEXT NOT NULL,
    total_value DECIMAL(12,2) NOT NULL,
    coefficient_of_variation DECIMAL(5,3) NOT NULL,
    safety_stock_multiplier DECIMAL(4,2) NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_abc_xyz_segment ON abc_xyz_matrix(abc_xyz_segment);

-- 6. Geographic Clusters
CREATE TABLE IF NOT EXISTS geographic_clusters (
    id BIGSERIAL PRIMARY KEY,
    city_name TEXT NOT NULL,
    country TEXT NOT NULL,
    latitude DECIMAL(9,6) NOT NULL,
    longitude DECIMAL(9,6) NOT NULL,
    geo_cluster_id INTEGER NOT NULL,
    distance_to_center_km DECIMAL(8,2),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_geo_cluster ON geographic_clusters(geo_cluster_id);

-- 7. Regional Demand
CREATE TABLE IF NOT EXISTS regional_demand (
    id BIGSERIAL PRIMARY KEY,
    geo_cluster_id INTEGER NOT NULL,
    demand_index DECIMAL(6,2) NOT NULL,
    region_type TEXT NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 8. Weather Impact
CREATE TABLE IF NOT EXISTS weather_impact (
    id BIGSERIAL PRIMARY KEY,
    category_name TEXT UNIQUE NOT NULL,
    temp_correlation DECIMAL(5,3),
    rain_correlation DECIMAL(5,3),
    temp_sensitivity TEXT,
    rain_sensitivity TEXT,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- 9. Customer Segments
CREATE TABLE IF NOT EXISTS customer_segments (
    id BIGSERIAL PRIMARY KEY,
    customer_id TEXT UNIQUE NOT NULL,
    rfm_score INTEGER NOT NULL,
    segment TEXT NOT NULL,
    recency_days INTEGER NOT NULL,
    frequency INTEGER NOT NULL,
    monetary DECIMAL(12,2) NOT NULL,
    clv_npv DECIMAL(12,2),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX idx_customer_segment ON customer_segments(segment);

-- 10. LLM Insights
CREATE TABLE IF NOT EXISTS llm_insights (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    executive_summary TEXT,
    key_findings JSONB,
    recommendations JSONB,
    risk_alerts JSONB
);

-- Enable Row Level Security (RLS)
ALTER TABLE demand_forecasts ENABLE ROW LEVEL SECURITY;
ALTER TABLE inventory_recommendations ENABLE ROW LEVEL SECURITY;
ALTER TABLE pricing_strategies ENABLE ROW LEVEL SECURITY;
ALTER TABLE channel_analytics ENABLE ROW LEVEL SECURITY;
ALTER TABLE abc_xyz_matrix ENABLE ROW LEVEL SECURITY;
ALTER TABLE geographic_clusters ENABLE ROW LEVEL SECURITY;
ALTER TABLE regional_demand ENABLE ROW LEVEL SECURITY;
ALTER TABLE weather_impact ENABLE ROW LEVEL SECURITY;
ALTER TABLE customer_segments ENABLE ROW LEVEL SECURITY;
ALTER TABLE llm_insights ENABLE ROW LEVEL SECURITY;

-- Create read-only policies (anyone can read, only service_role can write)
CREATE POLICY "Enable read access for all users" ON demand_forecasts FOR SELECT USING (true);
CREATE POLICY "Enable read access for all users" ON inventory_recommendations FOR SELECT USING (true);
CREATE POLICY "Enable read access for all users" ON pricing_strategies FOR SELECT USING (true);
CREATE POLICY "Enable read access for all users" ON channel_analytics FOR SELECT USING (true);
CREATE POLICY "Enable read access for all users" ON abc_xyz_matrix FOR SELECT USING (true);
CREATE POLICY "Enable read access for all users" ON geographic_clusters FOR SELECT USING (true);
CREATE POLICY "Enable read access for all users" ON regional_demand FOR SELECT USING (true);
CREATE POLICY "Enable read access for all users" ON weather_impact FOR SELECT USING (true);
CREATE POLICY "Enable read access for all users" ON customer_segments FOR SELECT USING (true);
CREATE POLICY "Enable read access for all users" ON llm_insights FOR SELECT USING (true);
```

3. Click **RUN** (bottom-right)
4. Wait for "Success" message

---

## 📤 Step 4: Export Data to Supabase

### 4.1 Install Supabase Library

```bash
pip install supabase
```

### 4.2 Run Export Script

```bash
python scripts/analytics/export_to_supabase.py
```

**Output**:
```
✅ Connected to Supabase: https://xxxxx.supabase.co
📤 Exporting data...
  ✅ Exported 100 forecasts
  ✅ Exported 100 inventory recommendations
  ✅ Exported 100 pricing strategies
  ✅ Exported 4 channels
  ... (etc)
✅ Export complete!
```

---

## 🎨 Step 5: Query from Dashboard

### Example: React/Next.js Dashboard

#### Install Supabase Client

```bash
npm install @supabase/supabase-js
```

#### Create Supabase Client

```typescript
// lib/supabase.ts
import { createClient } from '@supabase/supabase-js'

const supabaseUrl = process.env.NEXT_PUBLIC_SUPABASE_URL!
const supabaseKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!

export const supabase = createClient(supabaseUrl, supabaseKey)
```

#### Fetch Demand Forecasts

```typescript
// pages/forecasts.tsx
import { useState, useEffect } from 'react'
import { supabase } from '../lib/supabase'

export default function Forecasts() {
  const [forecasts, setForecasts] = useState([])

  useEffect(() => {
    async function fetchForecasts() {
      const { data, error } = await supabase
        .from('demand_forecasts')
        .select('*')
        .limit(100)
      
      if (data) setForecasts(data)
    }
    
    fetchForecasts()
  }, [])

  return (
    <div>
      <h1>Demand Forecasts</h1>
      <table>
        <thead>
          <tr>
            <th>SKU</th>
            <th>Date</th>
            <th>Prediction</th>
          </tr>
        </thead>
        <tbody>
          {forecasts.map(f => (
            <tr key={f.id}>
              <td>{f.sku_id}</td>
              <td>{f.date}</td>
              <td>{f.prediction}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
```

#### Real-Time Updates

```typescript
// Subscribe to changes
supabase
  .channel('forecasts')
  .on('postgres_changes', {
    event: 'INSERT',
    schema: 'public',
    table: 'demand_forecasts'
  }, (payload) => {
    console.log('New forecast!', payload.new)
    setForecasts(prev => [...prev, payload.new])
  })
  .subscribe()
```

---

## 🔐 Security Best Practices

### Use Anon Key in Frontend

```typescript
// ✅ GOOD - Use anon key (limited access)
const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL,
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY  // ✅
)
```

### Keep Service Key in Backend Only

```bash
# .env (backend only - NEVER expose to frontend)
SUPABASE_SERVICE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Use Environment Variables

```bash
# Next.js .env.local
NEXT_PUBLIC_SUPABASE_URL=https://xxxxx.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

## 📊 Available Tables

| Table | Records | Use Case |
|-------|---------|----------|
| `demand_forecasts` | 1000+ | Line charts, trend analysis |
| `inventory_recommendations` | 500+ | Alert tables, risk dashboard |
| `pricing_strategies` | 500+ | Price optimization tables |
| `channel_analytics` | 4 | Revenue pie charts |
| `abc_xyz_matrix` | 500+ | Heatmap, segmentation |
| `geographic_clusters` | 20+ | Interactive maps |
| `regional_demand` | 8+ | Regional performance |
| `weather_impact` | 5 | Weather correlation charts |
| `customer_segments` | 500+ | RFM analysis, CLV tables |
| `llm_insights` | 1+ | AI recommendations |

---

## 🔄 Data Refresh Schedule

### Manual Refresh

```bash
# Run pipeline + export
python run_modular_pipeline.py && python scripts/analytics/export_to_supabase.py
```

### Automated Daily Refresh

**Windows Task Scheduler**:
```powershell
$action = New-ScheduledTaskAction -Execute 'python' -Argument 'scripts/analytics/export_to_supabase.py'
$trigger = New-ScheduledTaskTrigger -Daily -At 3am
Register-ScheduledTask -Action $action -Trigger $trigger -TaskName "Supabase Export"
```

**Linux Cron**:
```bash
0 3 * * * cd /path/to/datastorm && python scripts/analytics/export_to_supabase.py
```

---

## 🆘 Troubleshooting

### Error: "Missing Supabase credentials"

**Solution**: Check `.env` file has:
```bash
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_SERVICE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### Error: "relation does not exist"

**Solution**: Run SQL schema in Step 3 again

### Error: "new row violates row-level security policy"

**Solution**: Check RLS policies are created (Step 3.2)

---

## 🚀 GraphQL API (Alternative to REST)

Supabase also provides a **GraphQL API** for more flexible querying!

### Enable GraphQL

1. Go to **Database** → **Extensions**
2. Enable `pg_graphql`
3. GraphQL endpoint: `https://xxxxx.supabase.co/graphql/v1`

### Example Query

```graphql
query GetForecasts {
  demand_forecastsCollection(first: 100) {
    edges {
      node {
        sku_id
        date
        prediction
        lower_bound
        upper_bound
      }
    }
  }
}
```

### Benefits

- ✅ **Single endpoint** for all data
- ✅ **No over-fetching** - request only needed fields
- ✅ **Type-safe** with auto-generated schema
- ✅ **Real-time subscriptions**

**📖 Full Guide**: See [GRAPHQL_SETUP.md](./GRAPHQL_SETUP.md)

---

## ✅ **THAT'S IT!**

You now have:
- ✅ All data in Supabase
- ✅ REST API at `/rest/v1/table_name`
- ✅ Real-time subscriptions
- ✅ Row Level Security
- ✅ Ready for any dashboard framework!

---

**Last Updated**: December 30, 2024  
**Contact**: DataStorm Team
