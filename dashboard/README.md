# DataStorm Executive Dashboard

Real-time analytics dashboard for the DataStorm retail intelligence platform.

## Tech Stack

- **Framework**: React 18 + TypeScript
- **Build Tool**: Vite
- **Styling**: TailwindCSS + shadcn/ui components
- **Charts**: Recharts
- **State Management**: React Context API

## Features

- 📊 **Executive Dashboard** - KPIs, revenue trends, real-time metrics
- 💰 **Dynamic Pricing** - Price optimization recommendations & elasticity analysis
- 📦 **Inventory Center** - Stock levels, reorder alerts, EOQ recommendations
- 🛒 **Merchandising Lab** - Market basket analysis, cross-sell recommendations
- 👥 **Customer Growth** - Segmentation, LTV analysis, acquisition metrics
- 🤖 **AI Copilot** - Natural language insights powered by Gemini

## Getting Started

### Prerequisites

- Node.js 18+
- npm or yarn

### Installation

```bash
# Install dependencies
npm install

# Start development server
npm run dev
```

The dashboard will be available at `http://localhost:5174`

### Build for Production

```bash
npm run build
npm run preview
```

## Project Structure

```
dashboard/
├── src/
│   ├── app/
│   │   ├── components/       # Feature components
│   │   │   ├── ui/          # Base UI components (shadcn)
│   │   │   └── figma/       # Figma design components
│   │   └── App.tsx          # Main app component
│   ├── context/             # React contexts
│   ├── services/            # Data loading & API services
│   └── styles/              # Global styles & theme
├── index.html
├── vite.config.ts
└── tailwind.config.ts
```

## Data Sources

The dashboard loads data from `data/` directory:

| Module | Data Path |
|--------|-----------|
| Forecasting | `data/4_analytics/demand_forecasting/` |
| Pricing | `data/4_analytics/dynamic_pricing/` |
| Inventory | `data/4_analytics/inventory_management/` |
| Customer | `data/4_analytics/customer_analytics/` |
| Cross-sell | `data/4_analytics/neo4j_core/` |
| Insights | `data/5_business/` |

## Environment Variables

Create `.env.local` for API keys:

```env
VITE_GEMINI_API_KEY=your_gemini_api_key
```

## License

Proprietary - DataStorm Project