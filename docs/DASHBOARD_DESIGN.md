# 📊 DataStorm BI Dashboard - Design Specification

**Version**: 1.0  
**Date**: December 30, 2024

---

## 🎯 Dashboard Overview

### Purpose
Executive BI dashboard cho FMCG sales forecasting với real-time data từ Supabase/GraphQL.

### Target Users
- **C-Level**: Executive overview, KPIs
- **Sales Managers**: Channel performance, forecasts
- **Inventory Managers**: Stock alerts, recommendations
- **Analysts**: Detailed data exploration

---

## 📐 Layout Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        HEADER + NAVIGATION                           │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │
│  │  💰 TOTAL   │ │  📦 ALERTS  │ │  📈 GROWTH  │ │  🎯 TARGET  │   │
│  │  REVENUE    │ │  COUNT      │ │  RATE       │ │  ACCURACY   │   │
│  │  $485M      │ │  24         │ │  +12.5%     │ │  87%        │   │
│  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │
│                           KPI CARDS (Row 1)                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌────────────────────────────┐  ┌────────────────────────────┐    │
│  │                            │  │                            │    │
│  │   📈 DEMAND FORECAST       │  │   🏪 CHANNEL PERFORMANCE   │    │
│  │      (Line Chart)          │  │       (Pie Chart)          │    │
│  │                            │  │                            │    │
│  │   Shows Q02-Q98 range      │  │   Revenue by channel       │    │
│  │   with prediction line     │  │   Hypermarket: 55%         │    │
│  │                            │  │   E-commerce: 24%          │    │
│  └────────────────────────────┘  └────────────────────────────┘    │
│                           CHARTS (Row 2)                             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌────────────────────────────┐  ┌────────────────────────────┐    │
│  │                            │  │                            │    │
│  │   ⚠️ INVENTORY ALERTS      │  │   💵 PRICING STRATEGY      │    │
│  │      (Table + Status)      │  │       (Bar Chart)          │    │
│  │                            │  │                            │    │
│  │   Critical: 5 items        │  │   INCREASE: 12 SKUs        │    │
│  │   Warning: 15 items        │  │   MAINTAIN: 85 SKUs        │    │
│  │   OK: 80 items             │  │   DISCOUNT: 3 SKUs         │    │
│  └────────────────────────────┘  └────────────────────────────┘    │
│                           ALERTS (Row 3)                             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                        🗺️ GEOGRAPHIC MAP                     │   │
│  │                                                              │   │
│  │   [Interactive Map with Store Clusters]                      │   │
│  │   - 8 Geo Clusters                                           │   │
│  │   - Color by demand index                                    │   │
│  │                                                              │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                           MAP (Row 4)                                │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌────────────────────────────┐  ┌────────────────────────────┐    │
│  │                            │  │                            │    │
│  │   📊 ABC-XYZ MATRIX        │  │   👥 CUSTOMER SEGMENTS     │    │
│  │      (Heatmap)             │  │       (Donut Chart)        │    │
│  │                            │  │                            │    │
│  │   A-X: 12% (Critical)      │  │   Champions: 15%           │    │
│  │   A-Y: 18%                 │  │   Loyal: 25%               │    │
│  │   B-X: 15%                 │  │   At Risk: 30%             │    │
│  │   ...                      │  │   Need Attention: 30%      │    │
│  └────────────────────────────┘  └────────────────────────────┘    │
│                           ANALYTICS (Row 5)                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │   🤖 AI INSIGHTS (LLM Generated)                             │   │
│  │                                                              │   │
│  │   • High stockout risk for 5 SKUs in STORE0001               │   │
│  │   • Recommend price increase 8% for Beverages category       │   │
│  │   • Weather impact: Heavy rain → +7% Beverages sales         │   │
│  │                                                              │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                           AI INSIGHTS (Row 6)                        │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 📋 Content Sections (Detail)

### 1️⃣ KPI Cards (Top Row)

| Card | Data Source | Value | Color |
|------|-------------|-------|-------|
| **Total Revenue** | `channel_analytics.json` | $485M | Blue |
| **Active Alerts** | `inventory_recommendations.json` | Count CRITICAL | Red |
| **Growth Rate** | `channel_analytics.json` | fastest_growing | Green |
| **Forecast Accuracy** | `validation_report.json` | Calculated | Purple |

**GraphQL Query**:
```graphql
query KPIs {
  channel_analyticsCollection {
    edges { node { total_revenue growth_rate_pct } }
  }
  inventory_recommendationsCollection(filter: {priority: {eq: "CRITICAL"}}) {
    totalCount
  }
}
```

---

### 2️⃣ Demand Forecast Chart

**Type**: Area Chart with Confidence Band  
**Data**: `demand_forecasts.json`

```
Y-axis: Units Sold
X-axis: Date (time series)

Components:
- Upper bound (Q98) - Light blue fill
- Prediction line - Dark blue line
- Lower bound (Q02) - Light blue fill
```

**Interactions**:
- Hover: Show exact values
- Zoom: Date range selector
- Filter: By SKU, Store

---

### 3️⃣ Channel Performance

**Type**: Donut/Pie Chart  
**Data**: `channel_analytics.json`

| Channel | Revenue | Share | Color |
|---------|---------|-------|-------|
| Hypermarket | $265M | 54.7% | #4CAF50 |
| E-commerce | $115M | 23.8% | #2196F3 |
| Supermarket | $91M | 18.8% | #FF9800 |
| Convenience | $13M | 2.7% | #9C27B0 |

**Stats to show**:
- Total revenue
- Avg transaction value
- Growth rate trend

---

### 4️⃣ Inventory Alerts Table

**Type**: Sortable Table with Status Badges  
**Data**: `inventory_recommendations.json`

| Column | Description |
|--------|-------------|
| SKU ID | Product identifier |
| Store ID | Store location |
| Current Stock | Units in stock |
| Reorder Qty | Recommended order |
| Status | CRITICAL/WARNING/OK badge |
| Action | REORDER/MAINTAIN/REDUCE |

**Color Coding**:
- 🔴 CRITICAL: Red background
- 🟡 WARNING: Yellow background
- 🟢 OK: Green background

---

### 5️⃣ Pricing Strategy

**Type**: Horizontal Bar Chart  
**Data**: `pricing_recommendations.json`

```
Categories:
├── INCREASE (Green, +X%)
├── MAINTAIN (Gray, 0%)
└── DISCOUNT (Red, -X%)

Show: Count of SKUs in each strategy
```

**Drill-down**: Click to see SKU list

---

### 6️⃣ Geographic Map

**Type**: Interactive Map (Leaflet/Mapbox)  
**Data**: `geo_clusters.csv`

| Cluster | Cities | Color |
|---------|--------|-------|
| 0 | Warsaw | Blue |
| 1 | Milan x2 | Green |
| 2 | Madrid | Orange |
| 3 | Berlin x2 | Red |
| 4 | Paris, Amsterdam | Purple |
| 5 | Barcelona x2 | Teal |
| 6 | Rome x2 | Pink |
| 7 | Vienna | Yellow |

**Features**:
- Cluster markers
- Popup with city details
- Color by demand index
- Zoom to cluster

---

### 7️⃣ ABC-XYZ Matrix Heatmap

**Type**: 3x3 Heatmap Grid  
**Data**: `abc_xyz_matrix.csv`

```
        X           Y           Z
   ┌─────────┬─────────┬─────────┐
 A │ AX (12%)│ AY (18%)│ AZ (5%) │
   ├─────────┼─────────┼─────────┤
 B │ BX (15%)│ BY (20%)│ BZ (8%) │
   ├─────────┼─────────┼─────────┤
 C │ CX (7%) │ CY (10%)│ CZ (5%) │
   └─────────┴─────────┴─────────┘
   
Color intensity = % of inventory value
```

**Legend**:
- AX: Critical (Daily review)
- AY/BX: Important (Weekly)
- Others: Standard (Monthly)

---

### 8️⃣ Customer Segments

**Type**: Donut Chart + Table  
**Data**: `customer_segmentation.json`

| Segment | Count | Revenue | CLV |
|---------|-------|---------|-----|
| Need Attention | 13 | $485M | High |

**RFM Display**:
- Recency: Days since last purchase
- Frequency: Purchase count
- Monetary: Total spend

---

### 9️⃣ Weather Impact

**Type**: Multi-bar Chart  
**Data**: `weather_impact.json`

```
Categories: Beverages, Snacks, Dairy, Home Care, Personal Care

X-axis: Weather condition (No Rain, Light, Moderate, Heavy)
Y-axis: Avg units sold

Insight: Heavy rain → +7% Beverages
```

---

### 🔟 AI Insights Panel

**Type**: Card with Bullet Points  
**Data**: `llm_insights.json`

**Sections**:
1. **Executive Summary** - 2-3 lines
2. **Key Findings** - Bullet list
3. **Risk Alerts** - Critical actions
4. **Opportunities** - Revenue opportunities

---

## 🎨 Design System

### Color Palette

```css
/* Primary */
--primary: #1976D2;      /* Blue - main actions */
--secondary: #424242;    /* Gray - secondary */

/* Status */
--success: #4CAF50;      /* Green - good */
--warning: #FF9800;      /* Orange - attention */
--error: #F44336;        /* Red - critical */
--info: #2196F3;         /* Blue - info */

/* Background */
--bg-primary: #FFFFFF;
--bg-secondary: #F5F5F5;
--bg-card: #FFFFFF;

/* Dark Mode */
--dark-bg: #121212;
--dark-card: #1E1E1E;
--dark-text: #FFFFFF;
```

### Typography

```css
/* Font Family */
font-family: 'Inter', 'Roboto', sans-serif;

/* Sizes */
--h1: 2.5rem;    /* Page title */
--h2: 1.75rem;   /* Section title */
--h3: 1.25rem;   /* Card title */
--body: 1rem;    /* Body text */
--small: 0.875rem; /* Labels */
```

### Spacing

```css
--spacing-xs: 4px;
--spacing-sm: 8px;
--spacing-md: 16px;
--spacing-lg: 24px;
--spacing-xl: 32px;

/* Card */
--card-padding: 24px;
--card-radius: 12px;
--card-shadow: 0 2px 8px rgba(0,0,0,0.1);
```

---

## 📱 Responsive Breakpoints

| Breakpoint | Width | Layout |
|------------|-------|--------|
| Mobile | < 768px | 1 column, stacked |
| Tablet | 768-1024px | 2 columns |
| Desktop | 1024-1440px | 3 columns |
| Large | > 1440px | 4 columns + sidebar |

---

## 🔄 Data Refresh Strategy

| Data Type | Refresh Rate | Method |
|-----------|--------------|--------|
| KPIs | 5 minutes | Polling |
| Forecasts | 1 hour | GraphQL subscription |
| Alerts | Real-time | Supabase Realtime |
| AI Insights | On demand | Manual refresh |

---

## 🛠️ Tech Stack Recommendation

### Frontend
- **Framework**: Next.js 14 (App Router)
- **Styling**: Tailwind CSS + shadcn/ui
- **Charts**: Recharts or Chart.js
- **Maps**: Leaflet + React-Leaflet
- **State**: React Query (TanStack)
- **GraphQL**: urql or Apollo Client

### Backend (Already done)
- **Database**: Supabase (PostgreSQL)
- **API**: GraphQL + REST
- **Auth**: Supabase Auth

---

## 📂 Folder Structure

```
dashboard/
├── app/
│   ├── layout.tsx           # Root layout
│   ├── page.tsx             # Dashboard home
│   ├── forecasts/
│   ├── inventory/
│   ├── pricing/
│   └── analytics/
├── components/
│   ├── ui/                  # Base components
│   ├── charts/
│   │   ├── ForecastChart.tsx
│   │   ├── ChannelPieChart.tsx
│   │   └── ABCHeatmap.tsx
│   ├── cards/
│   │   ├── KPICard.tsx
│   │   └── AlertCard.tsx
│   ├── tables/
│   │   └── InventoryTable.tsx
│   └── maps/
│       └── GeoClusterMap.tsx
├── lib/
│   ├── supabase.ts          # Client setup
│   ├── graphql/
│   │   └── queries.ts
│   └── utils.ts
├── hooks/
│   ├── useForecasts.ts
│   ├── useInventory.ts
│   └── useChannels.ts
└── styles/
    └── globals.css
```

---

## ✅ Implementation Priority

### Phase 1: Core Dashboard (Week 1)
- [ ] Layout skeleton
- [ ] KPI cards
- [ ] Demand forecast chart
- [ ] Channel performance pie

### Phase 2: Operations (Week 2)
- [ ] Inventory alerts table
- [ ] Pricing strategy chart
- [ ] Real-time updates

### Phase 3: Analytics (Week 3)
- [ ] ABC-XYZ heatmap
- [ ] Customer segments
- [ ] Geographic map

### Phase 4: AI & Polish (Week 4)
- [ ] AI Insights panel
- [ ] Weather impact chart
- [ ] Dark mode
- [ ] Mobile responsive

---

## 🎯 Success Metrics

| Metric | Target |
|--------|--------|
| Page Load | < 2 seconds |
| Time to Interactive | < 3 seconds |
| Largest Contentful Paint | < 2.5 seconds |
| Mobile Score | > 90 (Lighthouse) |

---

**Next Steps**: 
1. Review and approve design
2. Set up Next.js project
3. Implement Phase 1 components
4. Connect to Supabase GraphQL

---

**Created by**: DataStorm Team  
**Last Updated**: December 30, 2024
