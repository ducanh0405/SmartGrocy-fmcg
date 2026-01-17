# 🏗️ DataStorm Dashboard - Cấu Trúc & Workflow

**Version**: 1.0 | **Port**: 3001 | **URL**: http://localhost:3000

---

## 📂 Cấu Trúc Project

```
dashboard/
├── src/
│   ├── app/                    # Pages (Next.js App Router)
│   │   ├── layout.tsx          # Root layout (Header + Navigation)
│   │   ├── page.tsx            # 🏠 Home (/)
│   │   ├── forecasts/          # 📈 Forecasts (/forecasts)
│   │   ├── inventory/          # 📦 Inventory (/inventory)
│   │   ├── pricing/            # 💵 Pricing (/pricing)
│   │   ├── market-basket/      # 🛒 Market Basket (/market-basket)
│   │   ├── analytics/          # 📊 Analytics (/analytics)
│   │   ├── products/           # 📦 Products (/products)
│   │   └── stores/             # 🏪 Stores (/stores)
│   │
│   ├── components/             # Reusable Components
│   │   ├── KPICards.tsx        # Metric cards
│   │   ├── ChannelChart.tsx    # Pie chart
│   │   ├── ForecastChart.tsx   # Area chart
│   │   ├── InventoryTable.tsx  # Data table
│   │   └── StoreSelector.tsx   # Store dropdown
│   │
│   └── lib/
│       └── supabase.ts         # Supabase client (future)
│
├── package.json                # Dependencies
├── tailwind.config.js          # Tailwind CSS
└── next.config.js              # Next.js config
```

**Tổng**: 8 pages | 5 components | ~30 files

---

## 🏛️ Kiến Trúc Hệ Thống

```
┌──────────────────────┐
│   USER BROWSER       │
│  (Desktop/Mobile)    │
└──────────┬───────────┘
           │ HTTP Request
           ▼
┌──────────────────────────────────────┐
│      NEXT.JS 14 SERVER               │
│  ┌────────────────────────────────┐  │
│  │   App Router (src/app/)        │  │
│  │                                 │  │
│  │  /            → page.tsx        │  │
│  │  /forecasts  → forecasts/       │  │
│  │  /inventory  → inventory/       │  │
│  │  /pricing    → pricing/         │  │
│  │  /stores     → stores/          │  │
│  └────────────────────────────────┘  │
│           │                           │
│  ┌────────┴────────┐                 │
│  │   Components    │                 │
│  │  - KPICards     │                 │
│  │  - Charts       │ ◄── Recharts   │
│  │  - Tables       │ ◄── Tailwind   │
│  └─────────────────┘                 │
└───────────────────────────────────────┘
```

---

## � Workflow (User Journey)

### 1. Accessing Dashboard

```
User Opens Browser
    ↓
Navigate to: http://localhost:3000
    ↓
Next.js Renders layout.tsx
    ↓
Display Header + Navigation Bar
    ↓
Render Home Page (page.tsx)
```

### 2. Navigation Flow

```
Click Navigation Link
    ↓
Next.js Router Changes URL
    ↓
Load Corresponding Page Component
    ↓
Execute 'use client' React Code
    ↓
Fetch/Generate Sample Data
    ↓
Update Component State (useState)
    ↓
Recharts Renders Visualization
    ↓
Browser Displays Interactive Charts
```

### 3. Data Flow (Current - Static)

```
Page Component Loads
    ↓
Sample Data Embedded in Component
    ↓
useState() Initializes Data
    ↓
Recharts Receives Data Props
    ↓
Chart Renders on Screen
    ↓
User Interacts (Hover, Click)
    ↓
Recharts Updates Tooltip/Legend
```

### 4. Data Flow (Future - Dynamic)

```
Page Component Loads
    ↓
Call API Route: /api/forecasts
    ↓
Supabase Client Queries PostgreSQL
    ↓
GraphQL Fetches Data
    ↓
JSON Response Returns
    ↓
useState() Updates with Real Data
    ↓
Recharts Re-renders Chart
    ↓
Real-time Updates via Subscriptions
```

---

## 🗺️ Page Routing

| URL | File | Description |
|-----|------|-------------|
| `/` | `app/page.tsx` | Home dashboard with KPIs |
| `/forecasts` | `app/forecasts/page.tsx` | Demand forecasting |
| `/inventory` | `app/inventory/page.tsx` | Stock management |
| `/pricing` | `app/pricing/page.tsx` | Dynamic pricing |
| `/market-basket` | `app/market-basket/page.tsx` | Product affinity |
| `/analytics` | `app/analytics/page.tsx` | Advanced analytics |
| `/products` | `app/products/page.tsx` | Recommendations |
| `/stores` | `app/stores/page.tsx` | Store performance |

**Navigation**: Click links in header → Next.js routes to page

---

## 🧩 Component Workflow

### Example: KPICards Component

```
1. Import Component
   import { KPICards } from '@/components/KPICards'

2. Prepare Data
   const data = {
     totalRevenue: 485000000,
     activeAlerts: 24,
     growthRate: 12.5,
     accuracy: 87
   }

3. Render Component
   <KPICards data={data} />

4. Component Displays
   → 4 metric cards with icons
   → Formatted numbers
   → Color-coded badges
```

### Example: Chart Component

```
1. Import Recharts
   import { LineChart, Line } from 'recharts'

2. Prepare Data
   const data = [
     { month: 'Jan', value: 100 },
     { month: 'Feb', value: 200 }
   ]

3. Render Chart
   <LineChart data={data}>
     <Line dataKey='value' />
   </LineChart>

4. User Interaction
   → Hover shows tooltip
   → Click legend toggles line
```

---

## �️ Tech Stack

```
Next.js 14 (App Router)
├── React 18 (UI)
├── TypeScript (Type Safety)
└── Tailwind CSS (Styling)

Recharts 2.12
├── LineChart (Trends)
├── AreaChart (Forecasts)
├── PieChart (Distribution)
└── BarChart (Comparison)

State: React Hooks
├── useState()
└── useEffect()
```

---

## � Quick Start

```bash
# 1. Install dependencies
cd dashboard
npm install

# 2. Start server
npm run dev

# 3. Open browser
http://localhost:3000
```

**Development**: Code changes → Hot reload → Instant preview  
**Production**: `npm run build` → Deploy to Vercel

---

## � Page Features Overview

| Page | Charts | Filters | Actions |
|------|--------|---------|---------|
| Home | Area, Pie, Table | - | - |
| Forecasts | Multi-line | Time, SKU | Export |
| Inventory | Bar chart | Status tabs | Reorder |
| Pricing | Pie chart | - | Apply |
| Market Basket | Custom viz | - | Bundle |
| Analytics | Pie, Bar, Scatter | - | - |
| Stores | Line chart | Store dropdown | View details |

---

**Created by**: DataStorm Team  
**Last Updated**: Dec 30, 2024
