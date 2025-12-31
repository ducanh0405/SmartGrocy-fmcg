# 🛒 Smart Grocy Dashboard

AI-Powered FMCG Sales Forecasting & Analytics Dashboard built with Next.js 14

![Smart Grocy Home](docs/images/home.png)

---

## ✨ Features

### 📊 Demand Forecasting
Interactive chart visualization of sales predictions with confidence intervals
- **200 SKUs tracked** per store
- **30-day forecast** horizon
- **Quantile regression** (Q02, Q50, Q98) for risk-aware decisions
- Real-time chart updates with SKU selector

![Demand Forecasts](docs/images/forecasts.png)

### 🏪 Multi-Store Management
Track performance across 10 European locations
- Store-level KPI cards
- Real-time inventory health
- Revenue estimates
- Channel performance (Hypermarket, E-commerce, Supermarket, Convenience)

![Stores Overview](docs/images/stores.png)

### 📦 Inventory Management
Intelligent stock optimization with ABC-XYZ classification
- **CRITICAL/WARNING/HEALTHY** status indicators
- Automated reorder recommendations
- Safety stock calculations
- Lead time management

![Inventory](docs/images/inventory.png)

### 🏷️ Dynamic Pricing
Data-driven pricing strategies to maximize revenue
- **MAINTAIN/INCREASE/DECREASE** recommendations
- Price elasticity analysis
- Revenue impact forecasts
- Confidence scores

![Pricing](docs/images/pricing.png)

### 🤖 AI Chatbot (System Bot)
Gemini 2.5 Flash-powered assistant for FMCG domain
- Context-aware responses
- Domain-specific knowledge (forecasting, inventory, pricing)
- Message history with persistence
- Modern UI with bot avatar

![Chatbot](docs/images/chatbot.png)

---

## 🚀 Quick Start

### Prerequisites
- Node.js 18+ and npm
- Google AI API key (for chatbot)

### Installation

```bash
# 1. Install dependencies
npm install

# 2. Configure environment
cp .env.local.example .env.local

# Edit .env.local and add:
GOOGLE_AI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-2.5-flash
NEXT_PUBLIC_SUPABASE_URL=your_supabase_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_supabase_key

# 3. Run development server
npm run dev

# 4. Open browser
# http://localhost:2820
```

---

## 📁 Project Structure

```
dashboard/
├── src/
│   ├── app/                    # Next.js 14 App Router
│   │   ├── page.tsx           # Home page
│   │   ├── stores/            # Stores overview
│   │   ├── forecasts/         # Demand forecasts with charts
│   │   ├── inventory/         # Inventory management
│   │   ├── pricing/           # Pricing strategies
│   │   ├── analytics/         # Channel analytics
│   │   ├── market-basket/     # Basket analysis
│   │   └── api/
│   │       ├── forecasts/     # Forecast API
│   │       ├── inventory/     # Inventory API
│   │       ├── pricing/       # Pricing API
│   │       └── chat/          # Chatbot API (Gemini)
│   ├── components/            # React components
│   │   ├── ChatWidget.tsx     # Main chatbot UI
│   │   ├── ChatMessage.tsx    # Message component
│   │   ├── StoreContext.tsx   # Store state management
│   │   └── Breadcrumb.tsx     # Navigation
│   ├── hooks/                 # Custom React hooks
│   │   └── useChatbot.ts      # Chatbot logic
│   └── lib/
│       └── chat/              # Chatbot infrastructure
│           ├── gemini-config.ts    # Gemini client setup
│           └── chat-tools.ts       # Function calling tools
├── docs/
│   └── images/                # Screenshots for README
└── public/                    # Static assets
```

---

## 🔧 Tech Stack

### Frontend
- **Next.js 14** - React framework with App Router
- **TypeScript** - Type safety
- **Tailwind CSS** - Styling
- **Recharts** - Data visualization
- **React Context** - State management

### Backend & APIs
- **Next.js API Routes** - RESTful endpoints
- **Google Gemini 2.5 Flash** - AI chatbot
- **Supabase** - Database (optional)

### Data
- **JSON files** (development) - `data/5_business/`
- **Supabase** (production) - Scalable database

---

## 📊 Data Schema

### Demand Forecasts
```json
{
  "store_id": "STORE0001",
  "sku_id": "SKU0001",
  "date": "2021-01-01 00:00:00",
  "q_02": 150,  // Conservative (2nd percentile)
  "q_50": 450,  // Expected (median)
  "q_98": 900   // Optimistic (98th percentile)
}
```

### Inventory Recommendations
```json
{
  "store_id": "STORE0001",
  "sku_id": "SKU0001",
  "product_name": "Rice (5kg)",
  "current_stock": 45,
  "reorder_point": 50,
  "safety_stock": 20,
  "recommended_order": 25,
  "priority": "MEDIUM",
  "recommendation": "Monitor closely - reorder soon"
}
```

### Pricing Strategies
```json
{
  "store_id": "STORE0001",
  "sku_id": "SKU0001",
  "product_name": "Rice (5kg)",
  "current_price": 12.50,
  "recommended_price": 12.75,
  "strategy": "INCREASE",
  "price_elasticity": -1.8,
  "revenue_change": 2.5,
  "confidence": 0.85
}
```

---

## 🤖 Chatbot Integration

System Bot is powered by Google Gemini 2.5 Flash with specialized FMCG domain knowledge.

### Features
- **Context-aware**: Only answers Smart Grocy-specific questions
- **Domain expertise**: Demand forecasting, inventory, pricing
- **Message history**: Persistent conversation
- **Function calling** (planned): Query real-time data

### API Endpoint
```typescript
POST /api/chat
{
  "message": "What is demand forecasting?"
}

Response:
{
  "success": true,
  "message": "Demand forecasting in Smart Grocy...",
  "timestamp": "2025-12-31T02:48:33.168Z"
}
```

---

## 📈 Performance

- **60,000 forecasts** generated
- **2,000 inventory items** tracked
- **2,000 pricing strategies** optimized
- **< 3s page load** time
- **Real-time updates** on data changes

---

## 🎨 Screenshots

### Interactive Forecast Chart
![Forecasts Detail](docs/images/forecasts.png)
*SKU selector with 200 products, line chart showing confidence intervals*

### Store Management
![Stores Grid](docs/images/stores.png)
*10 stores with KPI cards: inventory alerts, revenue, status*

### Inventory Alerts
![Inventory Table](docs/images/inventory.png)
*ABC-XYZ classification with reorder recommendations*

### Pricing Strategies
![Pricing Table](docs/images/pricing.png)
*Dynamic pricing with elasticity and revenue impact*

### AI Assistant
![System Bot](docs/images/chatbot.png)
*Gemini-powered chatbot with FMCG expertise*

---

## 🔐 Environment Variables

Required in `.env.local`:

```env
# Google AI (for chatbot)
GOOGLE_AI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash

# Supabase (optional)
NEXT_PUBLIC_SUPABASE_URL=your_supabase_project_url
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_supabase_anon_key
```

---

## 🚀 Deployment

### Vercel (Recommended)
```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel --prod

# Set environment variables in Vercel dashboard
```

### Docker
```bash
# Build image
docker build -t smart-grocy-dashboard .

# Run container
docker run -p 2820:2820 smart-grocy-dashboard
```

---

## 📝 API Documentation

### GET /api/forecasts
Returns demand forecasts for all stores

**Query Parameters:**
- `store_id` (optional): Filter by store

**Response:**
```json
{
  "success": true,
  "data": [/* forecast objects */]
}
```

### GET /api/inventory
Returns inventory recommendations

**Response:**
```json
{
  "success": true,
  "recommendations": [/* inventory objects */]
}
```

### GET /api/pricing
Returns pricing strategies

**Response:**
```json
{
  "success": true,
  "pricing_strategies": [/* pricing objects */]
}
```

### GET /api/stores/summary
Returns summary for a specific store

**Query Parameters:**
- `storeId` (required): Store ID (e.g., "STORE0001")

**Response:**
```json
{
  "storeId": "STORE0001",
  "totalSkus": 200,
  "criticalItems": 40,
  "todayRevenue": 15420,
  "inventoryStatus": {
    "critical": 40,
    "warning": 60,
    "healthy": 100
  }
}
```

### POST /api/chat
Chat with System Bot AI assistant

**Request Body:**
```json
{
  "message": "What is ABC-XYZ classification?"
}
```

**Response:**
```json
{
  "success": true,
  "message": "ABC-XYZ classification is...",
  "timestamp": "2025-12-31T..."
}
```

---

## 🛠️ Development

### Run Tests
```bash
npm run test
```

### Build for Production
```bash
npm run build
npm start
```

### Lint Code
```bash
npm run lint
```

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

---

## 📄 License

MIT License - see [LICENSE](../LICENSE) for details

---

## 🔗 Links

- **Main Project**: [Smart Grocy](https://github.com/ducanh0405/datastorm)
- **Documentation**: [Docs](../docs/)
- **Dashboard Live**: http://localhost:2820

---

**Built with ❤️ using Next.js 14, TypeScript, and Tailwind CSS**
